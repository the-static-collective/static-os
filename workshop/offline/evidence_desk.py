"""Local evidence-copy examination. Never connects to or images a device."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, os, stat, shutil, sqlite3, tempfile, threading, secrets, time, csv, wave, subprocess, re, zipfile
from contextlib import closing
SCHEMA='static.evidence-desk/v1'
MAX_FILES=100000; MAX_DEPTH=64; CHUNK=1024*1024
TOOL_SPECS=[
 ('ALEAPP',r'aleapp|leapp','Interpret supported Android artifacts in acquired files.','Acquired filesystem folder or supported archive/image copy; review exact version options.','Separate report folder; preserve logs, TSV/CSV and provenance.'),
 ('PhotoRec / TestDisk',r'testdisk|photorec','Carve candidate files from a suitable unencrypted storage image.','Verified working image only, never the original phone or original media.','Separate output folder/filesystem; carving may lose names/times.'),
 ('Autopsy',r'autopsy|sleuthkit','Examine file systems, image contents and timelines.','Working image or logical file copy.','New case and output folder; preserve report and examiner notes.'),
 ('SQLite Browser',r'db[. _-]*browser|sqlitebrowser','Inspect database copies and schemas.','Working DB together with existing WAL/SHM/journal sidecars.','Do not save edits; export rows separately; live rows do not prove deletion.'),
 ('FFmpeg / FFprobe',r'ffmpeg|ffprobe','Probe audio/container metadata; audition or derive copies.','Verified working media file with recognized signature.','Derived files only, leave original unchanged; record command/version.'),
 ('ADB Platform Tools',r'platform[. _-]*tools|^adb(?:\.exe)?$','Device communication; not a deep internal-storage acquisition guarantee.','HOLD: device-state and acquisition plan reviewed by qualified examiner first.','Not launched by this desk.'),
 ('Samsung USB Driver',r'samsung.*usb','Windows device driver.','HOLD: no phone connection needed to examine copies.','Not installed or launched by this desk.')
]
def now():return datetime.now(timezone.utc).isoformat()
def ensure(x,msg):
 if not x:raise ValueError(msg)
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def filehash(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(CHUNK),b''):h.update(b)
 return h.hexdigest()
def clean(v,n=1000):
 ensure(isinstance(v,str) and 0<len(v.strip())<=n,'Enter a short source/custody note.');return v.strip()
def abs_path(raw):
 ensure(isinstance(raw,str) and 0<len(raw)<=4096,'Enter an absolute local filesystem path.')
 p=Path(raw).expanduser()
 ensure(p.is_absolute() and not str(p).startswith(('\\\\','//','/dev/','\\\\.','\\\\?')),'Local file or directory only, not a device/network path.')
 for a in [p,*p.parents]:
  if a.exists():
   s=a.lstat();ensure(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400,'Symlink/junction/reparse path refused.')
 p=p.resolve(strict=True)
 ensure(p!=p.anchor and p!=Path(p.anchor),'Choose a specific folder/file, not a volume root.')
 return p
def is_reparse(s):return bool(stat.S_ISLNK(s.st_mode) or getattr(s,'st_file_attributes',0)&0x400)
def under(p,parent):return p==parent or parent in p.parents
def collect(source):
 rows=[]; skipped=[]
 def walk(p,rel,depth):
  ensure(depth<=MAX_DEPTH,'Folder nesting exceeds limit.')
  st=p.lstat()
  if is_reparse(st) or not (stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode)):
   skipped.append(str(rel));return
  if stat.S_ISDIR(st.st_mode):
   for q in sorted(p.iterdir(),key=lambda q:q.name.casefold()):walk(q,rel/q.name,depth+1)
  else:
   ensure(len(rows)<MAX_FILES,'More than 100,000 files; use bounded batches.')
   rows.append({'rel':rel.as_posix(),'size':st.st_size,'mtime_ns':st.st_mtime_ns})
 if source.is_file():walk(source,Path(source.name),0)
 else:
  for q in sorted(source.iterdir(),key=lambda q:q.name.casefold()):walk(q,Path(q.name),1)
 ensure(rows,'No regular files found.');return rows,skipped
def sourcefile(source,rel):
 p=source if source.is_file() else source/Path(rel)
 ensure(not is_reparse(p.lstat()) and stat.S_ISREG(p.lstat().st_mode),'Source changed or is no longer a regular file.')
 ensure(p.resolve()==p and (p==source or under(p,source)),'Source path changed.')
 return p
def classify(p):
 with p.open('rb') as f:b=f.read(64)
 suffix=p.suffix.lower()
 if b.startswith(b'SQLite format 3\x00'):return 'sqlite'
 if p.name.endswith(('-wal','-shm','-journal')):return 'database-sidecar'
 if b.startswith(b'RIFF') and b[8:12]==b'WAVE':return 'wav'
 if b.startswith(b'fLaC'):return 'flac'
 if b.startswith(b'OggS'):return 'ogg-container'
 if b.startswith((b'#!AMR\n',b'#!AMR-WB\n')):return 'amr'
 if b.startswith(b'ID3') or len(b)>1 and b[0]==0xff and b[1]&0xe0==0xe0:return 'mp3-like'
 if len(b)>12 and b[4:8]==b'ftyp':return 'iso-media-container'
 if b.startswith(b'PK\x03\x04'):return 'zip'
 if suffix in ('.img','.dd','.raw','.e01','.001'):return 'image-candidate'
 if b.startswith(b'%PDF'):return 'pdf'
 if b.startswith(b'\xff\xd8\xff'):return 'jpeg'
 if b.startswith(b'\x89PNG\r\n\x1a\n'):return 'png'
 if suffix in ('.csv','.tsv','.txt','.json','.xml','.html'):return 'report-or-text'
 return 'unidentified'
MEDIA={'wav','flac','ogg-container','amr','mp3-like','iso-media-container'}
def wav_length(p):
 try:
  with wave.open(str(p),'rb') as w:
   return round(w.getnframes()/w.getframerate(),3)
 except (wave.Error,EOFError,ZeroDivisionError,OSError):return None
def idfor(batch,rel):return hashlib.sha256((batch+'\0'+rel).encode()).hexdigest()[:24]
def write_new(path,data):
 with path.open('x',encoding='utf-8',newline='\n') as f:f.write(data);f.flush();os.fsync(f.fileno())
def new_manifest(root,m):
 temp=root/('manifest-'+secrets.token_hex(10)+'.tmp')
 write_new(temp,canonical({'body':m,'sha256':digest(m)})+'\n')
 os.replace(temp,root/'manifest.json')
def safe_rel(s):
 ensure(isinstance(s,str) and s and '\\' not in s and ':' not in s,'Invalid relative path.')
 p=Path(s);ensure(not p.is_absolute() and all(x not in ('..','.') for x in p.parts),'Invalid relative path');return p
def open_manifest(root):
 p=root/'manifest.json';ensure(p.is_file() and not is_reparse(p.lstat()) and p.stat().st_size<=100*1024*1024,'Not a bounded Evidence Desk case.')
 rec=json.loads(p.read_text(encoding='utf-8'));m=rec['body'];ensure(rec['sha256']==digest(m) and m['schema']==SCHEMA,'Manifest changed or incompatible.')
 ensure(isinstance(m['batches'],list) and len(m['batches'])<=200,'Invalid batches.')
 ids=set()
 for batch in m['batches']:
  ensure(re.fullmatch(r'b-[0-9a-f]{16}',batch['id']),'Invalid batch id.')
  for r in batch['files']:
   safe_rel(r['rel']);ensure(r['id']==idfor(batch['id'],r['rel']) and r['id'] not in ids and re.fullmatch('[0-9a-f]{64}',r['sha256']),'Invalid item identity.');ids.add(r['id'])
 return m
def file_at(root,b,r,which):
 p=root/which/b['id']/safe_rel(r['rel']);ensure(p.is_file() and p.resolve()==p and not is_reparse(p.lstat()) and under(p,root),'File missing or unsafe path.')
 return p
def lookup(m,item):
 for b in m['batches']:
  for r in b['files']:
   if r['id']==item:return b,r
 raise ValueError('Unknown evidence item.')
def copy_one(src,dst,expected):
 dst.parent.mkdir(parents=True,exist_ok=True)
 h=hashlib.sha256()
 with src.open('rb') as f,dst.open('xb') as o:
  for chunk in iter(lambda:f.read(CHUNK),b''):
   h.update(chunk);o.write(chunk)
  o.flush();os.fsync(o.fileno())
 ensure(dst.stat().st_size==expected['size'] and filehash(dst)==h.hexdigest(),'Copied bytes failed independent verification.')
 return h.hexdigest()
def create_case(parent,label):
 root=parent/('Evidence-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(4))
 root.mkdir(mode=0o700); 
 for n in ['01-preserved','02-working','03-tool-output','04-reports','05-custody']: (root/n).mkdir(mode=0o700)
 m={'schema':SCHEMA,'case_id':root.name,'label':clean(label,120),'created_utc':now(),'batches':[],'notes':[],'boundary':'Logical copy of supplied local files only; not a device acquisition, independent chain of custody, or legal conclusion.'}
 new_manifest(root,m);return root
def record_batch(root,source,preview,kind,note,parent,progress=lambda s:None):
 m=open_manifest(root);ensure(kind in ('acquired-copy','historical-backup','tool-output','practice'),'Choose source type.')
 if kind=='tool-output':ensure(parent and any(b['id']==parent for b in m['batches']),'Select the source batch that produced this tool output.')
 else:
  ensure(parent is None,'Only a derived batch has a parent.')
  roots=[x for x in m['batches'] if x['parent'] is None];ensure(not roots or all((x['kind']=='practice')==(kind=='practice') for x in roots),'Keep practice and real source batches in separate cases.')
 ensure(len(m['batches'])<200,'Case batch limit reached.')
 rows,skipped=collect(source);ensure(rows==preview['files'] and skipped==preview['skipped'],'Source inventory changed since review; inspect again.')
 size=sum(x['size'] for x in rows);ensure(shutil.disk_usage(root).free>2*size+16*1024*1024,'Need space for two complete copies plus reports.')
 # Only tool-output is allowed inside the case's dedicated tool output tree; never import manifests or preserved/working trees recursively.
 ensure(not under(root,source) and (not under(source,root) or (kind=='tool-output' and under(source,root/'03-tool-output'))),'Choose a source outside the case, or a derived output folder within 03-tool-output.')
 bid='b-'+secrets.token_hex(8);pres=root/'01-preserved'/bid;work=root/'02-working'/bid
 pres.mkdir();work.mkdir();files=[]
 for i,r in enumerate(rows):
  src=sourcefile(source,r['rel']);before=src.stat();ensure((before.st_size,before.st_mtime_ns)==(r['size'],r['mtime_ns']),'Source changed; incomplete batch left unadmitted.')
  dest=pres/safe_rel(r['rel']);h=copy_one(src,dest,r);ensure(filehash(src)==h and (src.stat().st_size,src.stat().st_mtime_ns)==(r['size'],r['mtime_ns']),'Source changed during copy; batch not admitted.')
  h2=copy_one(dest,work/safe_rel(r['rel']),r);ensure(h==h2,'Working copy differs.')
  ty=classify(dest)
  files.append({**r,'id':idfor(bid,r['rel']),'sha256':h,'type':ty,'wav_header_seconds':wav_length(dest) if ty=='wav' else None})
  progress('Copied and verified '+str(i+1)+' / '+str(len(rows))+' files')
 # Recheck source manifest as a set after copy; this still is not a write-blocked snapshot.
 end,sk2=collect(source);ensure(end==rows and sk2==skipped,'Source inventory changed; batch not admitted.')
 b={'id':bid,'kind':kind,'parent':parent,'practice_lineage':kind=='practice' or bool(parent and next(x for x in m['batches'] if x['id']==parent).get('practice_lineage')),'source':str(source),'note':clean(note),'recorded_utc':now(),'files':files,'skipped':skipped,'bytes':size}
 m['batches'].append(b);new_manifest(root,m);return b
def summary(root):
 m=open_manifest(root);return {'case':str(root),'label':m['label'],'practice':any(b['kind']=='practice' for b in m['batches']),'batches':[{'id':b['id'],'kind':b['kind'],'parent':b['parent'],'note':b['note'],'count':len(b['files']),'bytes':b['bytes'],'skipped':len(b['skipped']),'working':str(root/'02-working'/b['id'])} for b in m['batches']],'files':sum(len(b['files']) for b in m['batches']),'output':str(root/'03-tool-output'),'manifest_sha256':digest(m)}
def list_items(root,query='',kind='all',offset=0,from_date='',to_date='',minimum_seconds='',maximum_seconds=''):
 m=open_manifest(root);q=str(query).casefold()[:240];offset=max(0,int(offset));items=[]
 def day(v):return datetime.strptime(v,'%Y-%m-%d').replace(tzinfo=timezone.utc).timestamp()*1e9 if v else None
 lo=day(from_date);hi=day(to_date);ensure(lo is None or hi is None or lo<=hi,'Date range reversed.')
 low=float(minimum_seconds) if minimum_seconds!='' else None;high=float(maximum_seconds) if maximum_seconds!='' else None
 ensure((low is None or 0<=low<=1e8) and (high is None or 0<=high<=1e8) and (low is None or high is None or low<=high),'Invalid WAV duration filter.')
 for b in m['batches']:
  for r in b['files']:
   if (lo is not None or hi is not None) and r['mtime_ns'] is None:continue
   if lo is not None and r['mtime_ns']<lo or hi is not None and r['mtime_ns']>=hi+86400*1e9:continue
   if (low is not None or high is not None) and (r['wav_header_seconds'] is None or low is not None and r['wav_header_seconds']<low or high is not None and r['wav_header_seconds']>high):continue
   if (not q or q in r['rel'].casefold() or q in r['sha256']) and (kind=='all' or kind=='media' and r['type'] in MEDIA or r['type']==kind):
    items.append({**r,'batch':b['id'],'kind':b['kind'],'mtime_utc':datetime.fromtimestamp(r['mtime_ns']/1e9,timezone.utc).isoformat() if isinstance(r['mtime_ns'],int) and 0<=r['mtime_ns']<253402300000000000000 else 'unknown (archive member time has no timezone)'})
 counts={}
 for b in m['batches']:
  for r in b['files']:counts[r['sha256']]=counts.get(r['sha256'],0)+1
 for r in items:r['identical_copies']=counts[r['sha256']]
 return {'total':len(items),'offset':offset,'items':items[offset:offset+60]}
def verify_case(root,progress=lambda s:None):
 m=open_manifest(root);bad=[];n=0
 for b in m['batches']:
  for r in b['files']:
   for which in ['01-preserved','02-working']:
    try:
     p=file_at(root,b,r,which)
     if abs(p.stat().st_size-r['size']) or filehash(p)!=r['sha256']:raise ValueError('Changed bytes')
    except (OSError,ValueError) as e:bad.append({'id':r['id'],'path':r['rel'],'copy':which,'reason':str(e)[:160]})
   n+=1;progress('Rechecked '+str(n)+' files')
 report={'scope':'SHA-256 byte recheck only, not independent custody or original-device validity.','checked_utc':now(),'manifest_sha256':digest(m),'files':n,'mismatches':bad,'all_match':not bad}
 p=root/'05-custody'/('verify-'+secrets.token_hex(8)+'.json');write_new(p,canonical(report)+'\n');return {'result':report,'receipt':str(p)}
def report(root):
 m=open_manifest(root);stamp=secrets.token_hex(8);p=root/'04-reports'/('inventory-'+stamp+'.csv')
 def cell(v):
  text=str(v)
  return "'"+text if text[:1] in ('=','+','-','@','\t','\r') else text
 with p.open('x',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['batch','source kind','relative path','bytes','source mtime ns (not event time)','sha256','signature candidate','WAV header seconds'])
  for b in m['batches']:
   for r in b['files']:w.writerow([cell(v) for v in [b['id'],b['kind'],r['rel'],r['size'],r['mtime_ns'],r['sha256'],r['type'],r['wav_header_seconds'] or '']])
 return {'path':str(p),'sha256':filehash(p),'manifest_sha256':digest(m),'scope':'Inventory only; no media contents, messages, or attribution.'}
def tool_plan(root,batch_id,tool,item=None):
 m=open_manifest(root);b=next((x for x in m['batches'] if x['id']==batch_id),None)
 ensure(b is not None,'Choose the parent batch.')
 ensure(tool in ('ALEAPP','Autopsy','PhotoRec / TestDisk'),'Select an examination tool, not a device acquisition tool.')
 inp=root/'02-working'/b['id'];ensure(inp.is_dir() and inp.resolve()==inp,'Working folder unavailable.')
 if tool=='PhotoRec / TestDisk':
  bb,r=lookup(m,item);ensure(bb['id']==b['id'] and r['type']=='image-candidate','Select a storage-image candidate in this batch (not original media).')
  inp=file_at(root,b,r,'02-working')
  ensure(filehash(inp)==r['sha256'],'Working image bytes changed.')
 if tool=='ALEAPP' and item:
  bb,r=lookup(m,item);ensure(bb['id']==b['id'] and r['type'] in ('zip','image-candidate'),'Select the supported working archive/image candidate.')
  inp=file_at(root,b,r,'02-working')
  ensure(filehash(inp)==r['sha256'],'Working file bytes changed.')
 out=root/'03-tool-output'/('run-'+secrets.token_hex(8));out.mkdir(mode=0o700)
 r={'tool':tool,'parent_batch':batch_id,'input':str(inp),'output':str(out),'manifest_sha256':digest(m),'prepared_utc':now(),'status':'PLANNED_NOT_EXECUTED','note':'Check installed version and supported input. Verify copies first; use only authorized working input and separate output. Never select an original or live device. Import output as a derived batch with this parent; record tool version/settings/logs.'}
 f=root/'05-custody'/('plan-'+out.name+'.json');write_new(f,canonical(r)+'\n')
 return {**r,'receipt':str(f)}
def tools_inventory(folder=None):
 hits={s[0]:[] for s in TOOL_SPECS}
 if folder:
  root=abs_path(folder);ensure(root.is_dir(),'Choose a tools download/extraction folder.')
  n=0
  def walk(p,depth):
   nonlocal n
   for f in p.iterdir():
    n+=1
    if n>10000:return
    st=f.lstat()
    if is_reparse(st):continue
    for name,pat,*_ in TOOL_SPECS:
     if re.search(pat,f.name,re.I) and len(hits[name])<12:hits[name].append({'name':str(f.relative_to(root)),'state':'folder' if f.is_dir() else 'downloaded package' if f.suffix.lower() in ('.zip','.msi','.7z','.gz') or 'driver' in f.name.lower() else 'file present'})
    if depth<2 and f.is_dir() and any(re.search(s[1],f.name,re.I) for s in TOOL_SPECS):walk(f,depth+1)
  walk(root,0)
 for exe in ['adb','ffprobe','ffmpeg','photorec','testdisk','autopsy','aleapp','sqlitebrowser']:
  p=shutil.which(exe)
  if p:
   for name,pat,*_ in TOOL_SPECS:
    if re.search(pat,Path(p).name,re.I):hits[name].append({'name':p,'state':'PATH candidate (not executed)'})
 return [{'name':name,'purpose':purpose,'input':inp,'output':out,'found':hits[name]} for name,pat,purpose,inp,out in TOOL_SPECS]
def read_sqlite(root,item,search=None,save=False):
 m=open_manifest(root);batch,r=lookup(m,item);ensure(r['type']=='sqlite','Select a SQLite signature candidate.')
 # Use a private temporary working copy, incl. present sidecars; never open the preserved file as SQLite.
 related=[x for x in batch['files'] if x['rel']==r['rel'] or x['rel'] in [r['rel']+suffix for suffix in ('-wal','-shm','-journal')]]
 ensure(sum(x['size'] for x in related)<=512*1024*1024,'Database group exceeds native review limit; use specialist tool on the working copy.')
 with tempfile.TemporaryDirectory(prefix='db-review-',dir=root/'04-reports') as d:
  for x in related:
   p=file_at(root,batch,x,'01-preserved');ensure(filehash(p)==x['sha256'],'Preserved database group changed.');copy_one(p,Path(d)/Path(x['rel']).name,x)
  dbpath=Path(d)/Path(r['rel']).name
  with closing(sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True,timeout=1)) as db:
   db.execute('PRAGMA query_only=ON');db.execute('PRAGMA trusted_schema=OFF');st=time.monotonic();db.set_progress_handler(lambda:int(time.monotonic()-st>4),10000)
   tables=[x[1] for x in db.execute('PRAGMA table_list') if x[2]=='table' and not x[1].startswith('sqlite_')][:100]
   out={'item':item,'tables':tables,'sidecars':[x['rel'] for x in related if x!=r],'sha256':r['sha256'],'note':'Readable current schema/rows on fresh database copy. Sidecars retained when supplied; no deleted-row recovery.'}
   if search is not None:
    ensure(isinstance(search,str) and 1<=len(search.strip())<=160,'Enter a specific text search (1–160 characters).')
    ensure('sms' in tables,'No recognized native sms table; use ALEAPP or a specialist schema review.')
    cols={x[1] for x in db.execute('PRAGMA table_info(sms)')};ensure({'_id','date','body','address'}<=cols,'Unexpected SMS schema; not guessing column meaning.')
    def value(v):return {'blob_omitted_bytes':len(v)} if isinstance(v,bytes) else v
    out['rows']=[{'row_id':value(v[0]),'raw_date':value(v[1]),'address':value(v[2]),'body_excerpt':value(v[3])} for v in db.execute('SELECT _id,date,substr(address,1,240),substr(body,1,1500) FROM sms WHERE instr(lower(body),lower(?))>0 ORDER BY date LIMIT 100',(search,))]
    out['note']+=' All dates are raw stored values; max 100 matching current rows. Case-insensitive SQLite text comparison is limited. No claim of completeness.'
   if save is True:
    p=root/'04-reports'/('sqlite-review-'+secrets.token_hex(8)+'.json');write_new(p,canonical({'reviewed_utc':now(),'input_batch':batch['id'],'query':search,'database_group':[{k:x[k] for k in ('rel','sha256','size')} for x in related],'result':out})+'\n');out['private_receipt']=str(p)
   return out
def media_probe(root,item,consent):
 ensure(consent is True,'Confirm the installed FFprobe is trusted and may examine this working file.')
 exe=shutil.which('ffprobe');ensure(exe,'FFprobe not found on PATH.')
 m=open_manifest(root);b,r=lookup(m,item);ensure(r['type'] in MEDIA,'Recognized media signature required.')
 p=file_at(root,b,r,'02-working');ensure(filehash(p)==r['sha256'],'Working file changed; verify first.')
 # On this recognized container only, no network protocol, no shell. Does not decode/play audio.
 cmd=[exe,'-v','error','-protocol_whitelist','file,pipe','-format_whitelist','wav,mp3,mov,ogg,flac,amr','-show_entries','format=duration,format_name:stream=codec_type,codec_name,sample_rate,channels,duration','-of','json',str(p)]
 ret=subprocess.run(cmd,capture_output=True,timeout=20,check=False)
 ensure(ret.returncode==0 and 0<len(ret.stdout)<=256000,'FFprobe could not identify supported media metadata.')
 info=json.loads(ret.stdout);ensure(filehash(p)==r['sha256'],'Working file changed during probe.')
 result={'item':item,'sha256':r['sha256'],'metadata':info,'tool':exe,'note':'Container metadata only; duration may be estimated; no recording identity, date, speaker or deletion attribution inferred.'}
 p=root/'04-reports'/('ffprobe-'+secrets.token_hex(8)+'.json');write_new(p,canonical({'reviewed_utc':now(),'input_batch':b['id'],'command':cmd,'result':result})+'\n');return {**result,'private_receipt':str(p)}
class Desk:
 def __init__(self):self.lock=threading.Lock();self.previews={};self.root=None;self.job={'state':'idle'};self.pipeline_plan=None;self.aleapp_preview=None;self.archive_preview=None
 def case(self):
  ensure(self.root is not None,'Create or reopen a local case first.');return self.root
 def dispatch(self,op,a):
  if op=='evidence_tools':return tools_inventory(a.get('folder') or None)
  if op=='evidence_defaults':
   exports=list((Path.home()/'Documents').glob('CHATGPTEXPORT*.zip')) if (Path.home()/'Documents').is_dir() else []
   return {'archive_hint':str(exports[0]) if len(exports)==1 else '', 'downloads':str(Path.home()/'Downloads') if (Path.home()/'Downloads').is_dir() else '', 'documents':str(Path.home()/'Documents') if (Path.home()/'Documents').is_dir() else '', 'practice':str(Path(__file__).resolve().parent/'practice'/'evidence-demo'), 'pipeline_practice':str(Path(__file__).resolve().parent/'practice'/'pipeline-demo')}
  if op=='evidence_job':
   with self.lock:return dict(self.job)
  with self.lock:
   ensure(self.job['state']!='running','A local case operation is already running.')
   if op=='evidence_create':
    ensure(a.get('consent') is True,'Confirm this is a separate, private computer workspace.')
    parent=abs_path(a['parent']);ensure(parent.is_dir(),'Choose an existing folder for the case.');self.root=create_case(parent,a['label']);self.pipeline_plan=None;self.aleapp_preview=None;return summary(self.root)
   if op=='evidence_open':
    root=abs_path(a['path']);out=summary(root);self.root=root;self.pipeline_plan=None;self.aleapp_preview=None;return out
   if op=='evidence_preview':
    ensure(a.get('consent') is True,'Confirm you are authorized to examine these acquired copies, not a live phone or original media.')
    root=self.case();p=abs_path(a['source']);ensure(not under(root,p) and (not under(p,root) or under(p,root/'03-tool-output')),'Source must be separate from preserved and working folders.')
    if p.is_file() and classify(p)=='sqlite' and any(Path(str(p)+x).exists() for x in ('-wal','-shm','-journal')):raise ValueError('Select the containing folder to preserve database sidecars together.')
    rows,skip=collect(p);token=secrets.token_urlsafe(24);self.previews={token:(self.root,p,{'files':rows,'skipped':skip},time.monotonic())};size=sum(x['size'] for x in rows)
    return {'token':token,'files':len(rows),'bytes':size,'needed_bytes':2*size+16*1024*1024,'free_bytes':shutil.disk_usage(root).free,'skipped':len(skip),'source':str(p),'case':str(root),'examples':[x['rel'] for x in rows[:8]]}
   if op=='evidence_start':
    ensure(a.get('confirmed') is True,'Review and confirm the exact source and separate destination first.')
    v=self.previews.pop(a.get('token'),None);ensure(v and v[0]==self.root and time.monotonic()-v[3]<900,'Preview expired; inspect again.');root,p,prev,_=v
    kind=a.get('kind');note=clean(a.get('note'));parent=a.get('parent') or None
    self.job={'state':'running','progress':'Preserving selected local copies'}
    # summary must follow the copy rather than precede it.
    def task(progress):
     b=record_batch(root,p,prev,kind,note,parent,progress);return {'case':summary(root),'batch':{k:v for k,v in b.items() if k!='files'}}
    self.launch(task);return dict(self.job)
   if op=='evidence_verify':
    root=self.case();self.job={'state':'running','progress':'Checking case copies'};self.launch(lambda progress:verify_case(root,progress));return dict(self.job)
   if op.startswith('evidence_pipeline_') or op.startswith('evidence_aleapp_') or op.startswith('evidence_archive_'):
    import evidence_pipeline as P
    root=self.case()
    if op=='evidence_archive_scan':
     ensure(a.get('consent') is True,'Confirm authorized archive examination.')
     self.archive_preview=P.archive_candidates(a['path']);return self.archive_preview
    if op=='evidence_archive_import':
     ensure(a.get('confirmed') is True and self.archive_preview is not None,'Inspect and confirm one exact member first.')
     preview=self.archive_preview;self.archive_preview=None;candidate=a.get('candidate');note=clean(a.get('note'))
     self.job={'state':'running','progress':'Preserving selected archive member only'}
     def task(progress):
      b=P.archive_import(root,preview,candidate,note,progress);return {'case':summary(root),'batch':{k:v for k,v in b.items() if k!='files'}}
     self.launch(task);return dict(self.job)
    if op=='evidence_pipeline_plan':
     self.pipeline_plan=P.build_plan(root,a.get('options',{}));return self.pipeline_plan
    if op=='evidence_pipeline_run':
     ensure(a.get('confirmed') is True and self.pipeline_plan is not None,'Review and confirm the assembled tool plan first.')
     plan=self.pipeline_plan;self.pipeline_plan=None;self.job={'state':'running','progress':'Rechecking source-linked copies'};self.launch(lambda progress:P.run(root,plan,progress));return dict(self.job)
    if op=='evidence_pipeline_saved':return P.list_saved(root)
    if op=='evidence_pipeline_view':return P.timeline_view(root,a['name'],a.get('category','all'),a.get('start',''),a.get('end',''),a.get('offset',0),a.get('query',''))
    if op=='evidence_pipeline_export':return P.export_timeline(root,a['name'])
    if op=='evidence_pipeline_columns':return P.table_columns(root,a['item'])
    if op=='evidence_aleapp_preview':
     self.aleapp_preview=P.aleapp_preview(root,a['batch'],a['executable']);return self.aleapp_preview
    if op=='evidence_aleapp_run':
     ensure(a.get('confirmed') is True and self.aleapp_preview is not None,'Explicit trust confirmation and reviewed executable required.')
     preview=self.aleapp_preview;self.aleapp_preview=None;self.job={'state':'running','progress':'Verify working copy before approved ALEAPP run'};self.launch(lambda progress:P.aleapp_run(root,preview,progress));return dict(self.job)
   if op=='evidence_summary':return summary(self.case())
   if op=='evidence_list':return list_items(self.case(),a.get('query',''),a.get('kind','all'),a.get('offset',0),a.get('from_date',''),a.get('to_date',''),a.get('minimum_seconds',''),a.get('maximum_seconds',''))
   if op=='evidence_report':return report(self.case())
   if op=='evidence_tool_plan':return tool_plan(self.case(),a['batch'],a['tool'],a.get('item'))
   if op=='evidence_db':return read_sqlite(self.case(),a['item'],a.get('query'),a.get('save') is True)
   if op=='evidence_probe':return media_probe(self.case(),a['item'],a.get('consent'))
   raise ValueError('Unknown Evidence Desk operation.')
 def launch(self,task):
  def progress(s):
   with self.lock:self.job['progress']=s
  def worker():
   try:
    r=task(progress)
    with self.lock:self.job={'state':'complete','result':r,'progress':'Local operation finished.'}
   except Exception as e:
    with self.lock:self.job={'state':'failed','progress':str(e)[:350]+' Incomplete files may remain; no partial batch admitted.'}
  threading.Thread(target=worker,daemon=True).start()
