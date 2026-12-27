"""Private archive catalog, separate from the native Compost conversation index."""
import base64, collections, hashlib, io, json, mimetypes, os, re, secrets, sqlite3, stat, threading, time, zipfile, subprocess, sys
from pathlib import Path, PurePosixPath
from html.parser import HTMLParser

SHARD=re.compile(r'conversations(?:[-_]?\d+)?\.json$',re.I)
TEXT_EXT={'.md','.txt','.py','.js','.mjs','.cjs','.ts','.tsx','.jsx','.rs','.c','.h','.cpp','.hpp','.java','.kt','.html','.htm','.css','.json','.jsonl','.ndjson','.csv','.tsv','.xml','.yaml','.yml','.toml','.ini','.sql','.sh','.ps1','.bat','.cmd','.vtt','.srt','.svg','.rtf','.log'}
PROTECTED={'user.json','user_settings.json','ads.json','message_feedback.json','shared_conversations.json','conversation_asset_file_names.json','library_files.json','export_manifest.json'}
MAX_TEXT=4*1024*1024
MAX_META=32*1024*1024
MAX_PDF=16*1024*1024
MAX_RECOVER=16*1024*1024
MAX_ENTRIES=100000
def safe_name(n):
 return str(n).replace('\\','/').split('/')[-1][:500]
def sig(p):
 s=p.stat()
 with zipfile.ZipFile(p) as z:
  entries=[i for i in z.infolist() if not i.is_dir()]
  if len(entries)>MAX_ENTRIES:raise ValueError('Archive entry count exceeds bound.')
  if len({i.filename for i in entries})!=len(entries):raise ValueError('Duplicate ZIP member addresses. Use an unambiguous export.')
  # Central-directory identity (not a byte-for-byte archive hash).
  h=hashlib.sha256()
  for i in entries:h.update(json.dumps([i.filename,i.CRC,i.file_size,i.compress_size,i.header_offset],ensure_ascii=True,separators=(',',':')).encode()+b'\n')
 return {'bytes':s.st_size,'mtime_ns':s.st_mtime_ns,'directory_sha256':h.hexdigest(),'entries':len(entries)}
def read_member(z,i,limit):
 if i.file_size>limit:raise ValueError('Above extraction bound.')
 if i.flag_bits&1:raise ValueError('Encrypted member.')
 with z.open(i) as f:raw=f.read(limit+1)
 if len(raw)!=i.file_size or len(raw)>limit:raise ValueError('Member length mismatch.')
 return raw
def load_json(z,name,limit=MAX_META):
 try:return json.loads(read_member(z,z.getinfo(name),limit))
 except KeyError:return None

def classify(b):
 if b.startswith(b'%PDF-'):return 'application/pdf'
 if b.startswith(b'\x89PNG\r\n\x1a\n'):return 'image/png'
 if b.startswith(b'\xff\xd8\xff'):return 'image/jpeg'
 if b.startswith((b'GIF87a',b'GIF89a')):return 'image/gif'
 if b.startswith(b'RIFF'):return {b'WEBP':'image/webp',b'WAVE':'audio/wav',b'AVI ':'video/avi'}.get(b[8:12],'application/octet-stream')
 if b.startswith(b'PK\x03\x04'):return 'application/zip'
 if b.startswith(b'ID3') or b[:2] in (b'\xff\xfb',b'\xff\xf3',b'\xff\xf2'):return 'audio/mpeg'
 if b[4:8]==b'ftyp':return 'video/mp4'
 if b.startswith(b'OggS'):return 'audio/ogg'
 if b.startswith(b'fLaC'):return 'audio/flac'
 if b.startswith(b'\x1a\x45\xdf\xa3'):return 'video/webm'
 if b.startswith(b'MZ'):return 'application/x-executable'
 if b.startswith(b'\x7fELF'):return 'application/x-executable'
 return 'unknown'
class HTMLText(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.parts=[];self.skip=0
 def handle_starttag(self,t,a):
  if t in ('script','style'):self.skip+=1
  elif t in ('p','br','div','li','h1','h2','h3','tr'):self.parts.append('\n')
 def handle_endtag(self,t):
  if t in ('script','style') and self.skip:self.skip-=1
  elif t in ('p','div','li','tr'):self.parts.append('\n')
 def handle_data(self,d):
  if not self.skip:self.parts.append(d)
def decode_text(raw):
 if b'\0' in raw[:4096] and not raw.startswith((b'\xff\xfe',b'\xfe\xff')):raise ValueError('Binary data.')
 try:s=raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig')
 except UnicodeError:raise ValueError('Not supported UTF text.')
 if s and sum(c.isprintable() or c in '\r\n\t' for c in s[:4096])/len(s[:4096])<.92:raise ValueError('Not supported text.')
 return s
def category(name,filename,mime):
 n=PurePosixPath(name);base=n.name.lower();head=n.parts[0].lower()
 if SHARD.fullmatch(n.name):return 'conversations'
 if base in PROTECTED:return 'account and metadata'
 if head=='pages':return 'pages'
 if head=='sites':return 'sites'
 if head=='spaces':return 'spaces'
 if base=='codex.json':return 'codex'
 if base in ('group_chats.json','conversation_summaries.json','sectioned_conversations.json'):return 'other chat records'
 if mime.startswith(('image/','audio/','video/')):return 'media'
 if mime=='application/pdf':return 'pdf'
 if mime in ('application/zip','application/x-zip-compressed') or name.endswith('.bundle'):return 'packages'
 if mime.startswith('text/') or PurePosixPath(filename).suffix.lower() in TEXT_EXT:return 'text and code'
 return 'other files'
def projection(raw,cat,name):
 # Only explicit user-facing projections from complex platform records.
 if cat in ('pages','spaces'):
  d=json.loads(raw)
  if not isinstance(d,dict):return '', 'metadata only: history/events'
  p=d.get('projection') or d.get('root_projection')
  if isinstance(p,dict):
   return '\n'.join(x for x in (p.get('title'),p.get('preview')) if isinstance(x,str)), 'page preview only; CRDT source retained'
  return '', 'metadata only: CRDT state or history'
 if cat=='sites':
  d=json.loads(raw)
  if not isinstance(d,dict):return '', 'metadata only'
  m=d.get('metadata')
  if isinstance(m,dict):
   return '\n'.join(x for k in ('title','name','description') if isinstance((x:=m.get(k)),str)), 'site descriptive metadata only'
  return '', 'metadata only: site inventory'
 if cat=='codex':
  d=json.loads(raw)
  return '\n'.join(str(x['title']) for x in d if isinstance(x,dict) and isinstance(x.get('title'),str)) if isinstance(d,list) else '', 'Codex titles only; turns retained'
 if cat=='other chat records':return '', 'metadata only: separate chat format'
 return '', 'metadata only'
def text_from(raw,name,mime):
 s=decode_text(raw)
 if mime=='text/html' or name.lower().endswith(('.html','.htm')):
  p=HTMLText();p.feed(s);s=''.join(p.parts)
 return s
def package_index(raw):
 # One inner ZIP only. Never extract paths or run package code.
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  members=[i for i in z.infolist() if not i.is_dir()]
  if len(members)>5000:raise ValueError('Inner ZIP exceeds 5000-entry limit.')
  if len({i.filename for i in members})!=len(members):raise ValueError('Ambiguous inner ZIP member names.')
  names= '\n'.join(i.filename[:500] for i in members)[:250000]
  pieces=['[Inner ZIP member names]\n'+names];budget=750000;readbytes=0;count=0
  for i in members:
   n=PurePosixPath(i.filename);name=n.name.lower()
   if any(x in name for x in ('.env','credential','private_key','secret','token','password')) or n.suffix.lower() in ('.pem','.key','.pfx','.p12'):continue
   if n.suffix.lower() not in TEXT_EXT or i.file_size>128*1024 or i.file_size>budget or readbytes+i.file_size>2*1024*1024:continue
   try:
    part=read_member(z,i,128*1024);readbytes+=len(part);text=text_from(part,n.name,mimetypes.guess_type(n.name)[0] or 'unknown')
   except Exception:continue
   piece='\n[Inner member: '+i.filename[:500]+']\n'+text;pieces.append(piece[:budget]);budget-=min(budget,len(piece));count+=1
   if budget<=0:break
  return ''.join(pieces),f'One-level ZIP inventory: {len(members)} member names, {count} bounded text derivatives; not recursive'
SCHEMA="""CREATE TABLE IF NOT EXISTS archive(id INTEGER PRIMARY KEY,identity TEXT UNIQUE,path TEXT,name TEXT,bytes INTEGER,mtime INTEGER,entries INTEGER,phase TEXT);
CREATE TABLE IF NOT EXISTS entry(id INTEGER PRIMARY KEY,archive_id INTEGER,member TEXT,filename TEXT,mime TEXT,category TEXT,bytes INTEGER,crc TEXT,thread TEXT,status TEXT,sha256 TEXT,detail TEXT, UNIQUE(archive_id,member));
CREATE TABLE IF NOT EXISTS library(id INTEGER PRIMARY KEY,archive_id INTEGER,file_id TEXT,filename TEXT,mime TEXT,bytes INTEGER,thread TEXT,member TEXT,status TEXT);
CREATE INDEX IF NOT EXISTS entry_arch ON entry(archive_id,status);
CREATE INDEX IF NOT EXISTS lib_arch ON library(archive_id);
CREATE VIRTUAL TABLE IF NOT EXISTS shelf_text USING fts5(name, body, tokenize='unicode61');
"""
def connect(path):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
 db=sqlite3.connect(p,timeout=30);db.row_factory=sqlite3.Row
 db.executescript(SCHEMA);db.execute('PRAGMA journal_mode=WAL');return db
def ro(path):
 db=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,timeout=4);db.row_factory=sqlite3.Row;return db
def inspect(p):
 p=Path(p).resolve();s=sig(p)
 with zipfile.ZipFile(p) as z:
  counts=collections.Counter()
  for i in z.infolist():
   if i.is_dir():continue
   n=PurePosixPath(i.filename);counts['conversation shards' if SHARD.fullmatch(n.name) else 'attachment .dat' if n.suffix.lower()=='.dat' else 'other JSON' if n.suffix.lower()=='.json' else 'other files']+=1
 return {**s,'name':p.name,'counts':dict(counts)}
def catalog(db,p,expected,progress=lambda *_:None,content=True,pdfs=False):
 p=Path(p).resolve();s=sig(p)
 if s!=expected:raise ValueError('Source changed after review. Inspect it again.')
 ident=s['directory_sha256']+':'+str(s['bytes'])
 db.execute("INSERT OR IGNORE INTO archive(identity,path,name,bytes,mtime,entries,phase) VALUES(?,?,?,?,?,?,'cataloguing')",(ident,str(p),p.name,s['bytes'],s['mtime_ns'],s['entries']))
 a=db.execute('SELECT * FROM archive WHERE identity=?',(ident,)).fetchone();aid=a['id']
 db.execute('UPDATE archive SET path=?,mtime=? WHERE id=?',(str(p),s['mtime_ns'],aid));db.commit()
 with zipfile.ZipFile(p) as z:
  infos=[i for i in z.infolist() if not i.is_dir()];names={i.filename for i in infos};basenames=collections.defaultdict(list)
  for i in infos:basenames[safe_name(i.filename)].append(i.filename)
  def member_for(fid):
   if not isinstance(fid,str):return None
   choices=basenames.get(safe_name(fid)+'.dat',[])
   return choices[0] if len(choices)==1 else None
  meta=load_json(z,'library_files.json') or []
  aliases=load_json(z,'conversation_asset_file_names.json') or {}
  if not isinstance(meta,list):meta=[]
  if not isinstance(aliases,dict):aliases={}
  bymember={}
  librows=[]
  for m in meta:
   if not isinstance(m,dict):continue
   fid=m.get('file_id');member=member_for(fid)
   name=safe_name(m.get('file_name') or fid or '(unnamed)');mime=str(m.get('mime_type') or 'unknown')[:120];thread=str(m.get('origination_thread_id') or '')[:160];size=m.get('file_size_bytes')
   if not isinstance(size,int):size=None
   librows.append((aid,str(fid or '')[:160],name,mime,size,thread,member,'payload present' if member else 'metadata only'))
   if member:bymember.setdefault(member,(name,mime,thread))
  db.execute('DELETE FROM library WHERE archive_id=?',(aid,));db.executemany('INSERT INTO library(archive_id,file_id,filename,mime,bytes,thread,member,status) VALUES(?,?,?,?,?,?,?,?)',librows)
  for i in infos:
   name,mime,thread=bymember.get(i.filename,(safe_name(aliases.get(safe_name(i.filename)) or i.filename),'unknown',''))
   if mime=='unknown':mime=mimetypes.guess_type(name)[0] or 'unknown'
   cat=category(i.filename,name,mime)
   db.execute("INSERT OR IGNORE INTO entry(archive_id,member,filename,mime,category,bytes,crc,thread,status,sha256,detail) VALUES(?,?,?,?,?,?,?,?,'catalogued','','central directory only')",(aid,i.filename,name,mime,cat,i.file_size,f'{i.CRC:08x}',thread))
  db.execute("UPDATE archive SET phase='catalogued' WHERE id=?",(aid,));db.commit()
  progress('Catalogued '+str(len(infos))+' ZIP entries and '+str(len(librows))+' Library records.')
  if content:
   rows=list(db.execute("SELECT * FROM entry WHERE archive_id=? AND (status='catalogued' OR (? AND category='pdf' AND status='metadata only' AND detail LIKE 'PDF catalogued%')) ORDER BY id",(aid,int(pdfs))))
   for n,r in enumerate(rows,1):
    i=z.getinfo(r['member']);cat=r['category'];mime=r['mime'];detail='catalogued metadata; payload not read';status='metadata only';sha='';body=''
    if cat=='conversations':detail='Native Compost conversation shelf; not duplicated'
    elif cat=='account and metadata':detail='Account/metadata intentionally not full-text indexed'
    else:
     try:
      # Detect header on non-account members without reading the full payload.
      with z.open(i) as f:head=f.read(64)
      actual=classify(head)
      if actual!='unknown':mime=actual;cat=category(r['member'],r['filename'],mime)
      projected=cat in ('pages','spaces','sites','codex','other chat records')
      maybe_text=False
      if actual=='unknown' and r['mime']=='unknown' and i.file_size<=MAX_TEXT:
       try:maybe_text=bool(decode_text(head))
       except ValueError:pass
      textual=(actual=='unknown' and (maybe_text or mime.startswith('text/') or mime in ('application/json','application/xml','application/javascript') or PurePosixPath(r['filename']).suffix.lower() in TEXT_EXT))
      if projected or textual:
       if i.file_size>MAX_TEXT:detail='Above text-index limit; original retained';status='held size'
       else:
        raw=read_member(z,i,MAX_TEXT);sha=hashlib.sha256(raw).hexdigest()
        if projected:body,detail=projection(raw,cat,r['filename'])
        else:
         body=text_from(raw,r['filename'],mime);cat='text and code';detail='Supported text; exact member SHA-256'
        status='text indexed' if body.strip() else 'metadata only'
      elif actual=='application/zip' and cat=='packages':
       if i.file_size>MAX_PDF:status='held size';detail='Package exceeds 16 MiB; original retained'
       else:
        raw=read_member(z,i,MAX_PDF);sha=hashlib.sha256(raw).hexdigest();body,detail=package_index(raw);status='text indexed'
      elif cat=='pdf':
       if not pdfs:detail='PDF catalogued; page text/OCR not run'
       elif i.file_size>MAX_PDF:status='held size';detail='PDF exceeds 16 MiB; use selected reader'
       else:
        raw=read_member(z,i,MAX_PDF);sha=hashlib.sha256(raw).hexdigest()
        result=subprocess.run([sys.executable,str(Path(__file__).with_name('pdf_shelf_worker.py'))],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=12,check=True)
        found=json.loads(result.stdout);body=found['body'];status='text indexed' if body.strip() else 'held OCR'
        detail=f"PDF selectable text, {found['scanned_pages']}/{found['pages']} pages checked"+('; partial bound' if found['truncated'] else '')+('; OCR required or no extractable text' if not body.strip() else '')

      elif cat=='media':detail='Media catalogued; no transcription or recognition run'
      else:detail='Binary/package catalogued; no execution or recursive extraction'
     except Exception as e:status='held unreadable';detail=str(e)[:180]
    db.execute('UPDATE entry SET mime=?,category=?,status=?,sha256=?,detail=? WHERE id=?',(mime,cat,status,sha,detail,r['id']))
    if body.strip():db.execute('INSERT OR REPLACE INTO shelf_text(rowid,name,body) VALUES(?,?,?)',(r['id'],r['filename'],body))
    if n%50==0:db.commit();progress(f'Text and type pass: {n}/{len(rows)} remaining entries checked')
   db.commit();db.execute("UPDATE archive SET phase='complete' WHERE id=?",(aid,));db.commit()
 if sig(p)!=s:
  db.execute("UPDATE archive SET phase='held source changed' WHERE id=?",(aid,));db.commit();raise ValueError('Archive changed while scanning; results held. Inspect a stable ZIP again.')
 return summary(db,aid)
def summary(db,aid=None):
 a=db.execute('SELECT * FROM archive '+('WHERE id=?' if aid else 'ORDER BY id DESC LIMIT 1'),(aid,) if aid else ()).fetchone()
 if not a:return {'state':'missing'}
 aid=a['id']
 return {'state':a['phase'],'archive':a['name'],'entries':db.execute('SELECT count(*) FROM entry WHERE archive_id=?',(aid,)).fetchone()[0],'library_records':db.execute('SELECT count(*) FROM library WHERE archive_id=?',(aid,)).fetchone()[0],'library_payloads':db.execute("SELECT count(*) FROM library WHERE archive_id=? AND member IS NOT NULL",(aid,)).fetchone()[0],'types':dict(db.execute('SELECT category,count(*) FROM entry WHERE archive_id=? GROUP BY category',(aid,)).fetchall()),'statuses':dict(db.execute('SELECT status,count(*) FROM entry WHERE archive_id=? GROUP BY status',(aid,)).fetchall()),'authority':'NONE'}
def search(db,q,limit=35):
 q=q.strip()[:300]
 if not q:return {'entries':[],'missing':[]}
 terms=re.findall(r'[\w]+',q,flags=re.UNICODE)[:12];out=[]
 if terms:
  match=' AND '.join('"'+x+'"' for x in terms)
  out=[dict(r) for r in db.execute("SELECT e.*, snippet(shelf_text,1,'[',']',' … ',25) AS snippet FROM shelf_text JOIN entry e ON e.id=shelf_text.rowid WHERE shelf_text MATCH ? AND e.archive_id IN (SELECT id FROM archive WHERE phase!='held source changed') ORDER BY rank LIMIT ?",(match,limit))]
 # Names, file categories, declared MIME and physical path search also find non-text payloads.
 like='%'+q.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%'
 seen={r['id'] for r in out}
 for r in db.execute("SELECT * FROM entry WHERE filename LIKE ? ESCAPE '\\' OR category LIKE ? ESCAPE '\\' OR mime LIKE ? ESCAPE '\\' LIMIT ?",(like,like,like,limit)):
  if r['id'] not in seen:out.append(dict(r))
 missing=[dict(r) for r in db.execute("SELECT filename,mime,bytes,thread,status FROM library WHERE member IS NULL AND (filename LIKE ? ESCAPE '\\' OR mime LIKE ? ESCAPE '\\') LIMIT 15",(like,like))]
 return {'entries':out[:limit],'missing':missing}
def verify_member(db,id,recover=False):
 if type(id) is not int:raise ValueError('Select a catalogued entry.')
 row=db.execute('SELECT e.*,a.path,a.identity,a.mtime,a.bytes archive_bytes FROM entry e JOIN archive a ON a.id=e.archive_id WHERE e.id=?',(id,)).fetchone()
 if not row:raise ValueError('Unknown entry.')
 # Refuse recovery of account metadata and raw conversation/CRDT platform internals via this convenience door.
 if recover and row['category'] in ('account and metadata','conversations','pages','sites','spaces','codex','other chat records'):raise ValueError('Use original export for platform/account records; no convenience extraction.')
 p=Path(row['path']);s=sig(p)
 if s['directory_sha256']+':'+str(s['bytes'])!=row['identity'] or s['mtime_ns']!=row['mtime']:raise ValueError('Source archive moved or changed. Reinspect original.')
 with zipfile.ZipFile(p) as z:
  i=z.getinfo(row['member'])
  if i.file_size!=row['bytes'] or f'{i.CRC:08x}'!=row['crc']:raise ValueError('Member address changed.')
  if i.file_size>512*1024*1024:raise ValueError('Selected member exceeds 512 MiB read bound.')
  if recover and i.file_size>MAX_RECOVER:raise ValueError('Use original ZIP for files over 16 MiB.')
  h=hashlib.sha256();size=0;raw=bytearray()
  with z.open(i) as f:
   while chunk:=f.read(1024*1024):
    h.update(chunk);size+=len(chunk)
    if recover:raw.extend(chunk)
  if size!=i.file_size or (row['sha256'] and row['sha256']!=h.hexdigest()):raise ValueError('Payload changed.')
  result={'filename':row['filename'],'member':row['member'],'bytes':size,'sha256':h.hexdigest(),'boundary':'Exact ZIP member read and CRC checked; not independent proof or publication permission.'}
  if recover:result['data']=base64.b64encode(raw).decode()
  return result
