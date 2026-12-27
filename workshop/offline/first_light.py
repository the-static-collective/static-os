"""First Light: focused local photo workshop over exact Photo Quarry v2.
Source bytes remain read-only; only owned catalog, thumbnails and explicit private artifacts are written.
"""
import base64,collections,hashlib,io,zipfile,importlib.util,json,os,pathlib,re,secrets,shutil,sqlite3,stat,tempfile,threading,time,uuid
from contextlib import closing
import ghot_archive as ghot
from static_memory import MemoryHome,validate_home,canonical,digest
ROOT=pathlib.Path(__file__).resolve().parent;DONOR=ROOT/'donors/quarry-041';APP='first-light-041'
PINS=DONOR/'pins.json'
PIN_SHA='3bea38be3468d0cfb6569801aaa186092564bea1c13238f7b85a5bb040800054'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify():
 need(sha(PINS)==PIN_SHA,'Photo Quarry source-manifest changed.')
 d=json.loads(PINS.read_bytes())
 for n,h in d['pins'].items():
  p=DONOR/n;need(p.is_file() and not ghot.is_link(p.lstat()) and sha(p)==h,'Photo Quarry source pin changed: '+n)
 return d
def modules():
 verify()
 def load(n,p):
  spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
 q=load('firstlight_original_quarry',DONOR/'quarry.py');h=load('firstlight_original_handoff',DONOR/'handoff.py')
 need(q.Image is not None,'Pillow is missing. Run INSTALL-FIRST-LIGHT-PILLOW.cmd or install the original requirements locally.')
 return q,h
def safe_home(home):
 h=validate_home(pathlib.Path(home).absolute())/APP
 if h.exists():need(h.is_dir() and not ghot.is_link(h.lstat()),'Unsafe photo room.')
 h.mkdir(mode=0o700,exist_ok=True);return h
def local_folder(value):
 need(isinstance(value,str),'Enter an absolute folder path.');v=value.strip()
 if len(v)>1 and v[0]==v[-1]=='"':v=v[1:-1]
 r=ghot.root_path(v);need(r!=pathlib.Path(r.anchor),'Choose a specific photography folder, not the whole drive.');return r
def write_new(p,obj):
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'wb') as f:f.write(canonical(obj));f.flush();os.fsync(f.fileno())
def read_json(p):
 need(p.is_file() and not ghot.is_link(p.lstat()) and p.stat().st_size<8*1024**2,'Missing or unsafe private receipt.')
 return json.loads(p.read_bytes())
def room_id(volume):return digest(canonical([volume['token'],volume['scope']]))[:32]
def safe_sub(p):
 if p.exists():need(p.is_dir() and not ghot.is_link(p.lstat()),'Unsafe photo workroom subdirectory.')
 p.mkdir(mode=0o700,exist_ok=True);return p
def room(home,id):
 need(isinstance(id,str) and re.fullmatch('[a-f0-9]{32}',id),'Choose a valid photo room.')
 p=safe_home(home)/id;need(p.is_dir() and not ghot.is_link(p.lstat()),'Photo room not available.')
 for n in ('thumbs','sheets','handoffs'):
  if (p/n).exists():need((p/n).is_dir() and not ghot.is_link((p/n).lstat()),'Unsafe photo room.')
 if (p/'photo_quarry.sqlite3').exists():need((p/'photo_quarry.sqlite3').is_file() and not ghot.is_link((p/'photo_quarry.sqlite3').lstat()),'Unsafe photo database.')
 return p
def candidates(root,limit,extensions):
 """Deterministic filename-ordered capped developed-image selection. No image bytes read."""
 found=[];skipped=0;visited=0;raw=0;total=0;dev=root.stat().st_dev;more=False
 def visit(p,depth):
  nonlocal skipped,visited,raw,total,more
  if depth>60:skipped+=1;return
  try:entries=sorted(os.scandir(p),key=lambda e:e.name.casefold())
  except OSError:skipped+=1;return
  for e in entries:
   if len(found)>=limit:
    more=True;return
   visited+=1;need(visited<=50000,'Folder metadata walk too large; choose a smaller folder.')
   q=pathlib.Path(e.path)
   if e.name.startswith('.'):continue
   try:s=e.stat(follow_symlinks=False)
   except OSError:skipped+=1;continue
   if ghot.is_link(s) or s.st_dev!=dev:skipped+=1;continue
   if stat.S_ISDIR(s.st_mode):visit(q,depth+1);continue
   if not stat.S_ISREG(s.st_mode):skipped+=1;continue
   if q.suffix.lower() not in extensions:
    raw+=1;continue
   total+=s.st_size;need(total<=4*1024**3,'Selected images exceed 4 GiB; choose a smaller batch.')
   found.append({'rel':q.relative_to(root).as_posix(),'signature':list(ghot.sig(s)),'size':s.st_size})
 visit(root,0)
 return {'files':found,'skipped':skipped,'nondeveloped':raw,'more_possible':more,'bytes':total}
def gh_connect(path):
 p=pathlib.Path(path)
 need(p.is_file() and not ghot.is_link(p.lstat()),'No remembered GHoT catalog at this location.')
 db=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True,timeout=5);db.row_factory=sqlite3.Row;return db
def remembered(path):
 if not pathlib.Path(path).is_file():return []
 with closing(gh_connect(path)) as db:
  out=[]
  for row in ghot.source_info(db):
   scan=row.get('completed');n=0
   if scan:
    n=db.execute("SELECT count(*) FROM files WHERE scan=? AND (lower(rel) LIKE '%.jpg' OR lower(rel) LIKE '%.jpeg' OR lower(rel) LIKE '%.png' OR lower(rel) LIKE '%.tiff' OR lower(rel) LIKE '%.webp' OR lower(rel) LIKE '%.tif' OR lower(rel) LIKE '%.heic')",(scan['id'],)).fetchone()[0]
   out.append({'id':row['id'],'alias':row['alias'],'last_path':row['last_path'],'photo_candidates':n,'scan':scan['id'] if scan else None,'presence':'historical; reconnect and verify volume'})
  return out
def resolved_source(path,root,source_id):
 if not source_id:return None
 with closing(gh_connect(path)) as db:
  s=ghot.source(db,source_id);ghot.bound(root,s)
  return {'id':s['id'],'alias':s['alias'],'token':s['token'],'scope':s['scope'],'authority':'remembered GHoT source verified against currently selected folder; not an execution grant'}
def room_list(home):
 result=[]
 for p in safe_home(home).iterdir():
  if not p.is_dir() or ghot.is_link(p.lstat()) or not re.fullmatch('[a-f0-9]{32}',p.name):continue
  try:
   d=read_json(p/'room.json');result.append({'id':p.name,'label':d['label'],'last_root':d['initial_root'],'source':d.get('source'),'standing':'historical catalog; original media may be disconnected'})
  except (OSError,ValueError,KeyError):continue
 return sorted(result,key=lambda r:r['label'])
def conn_for(q,p):
 c=q.connect(p)
 c.execute('CREATE TABLE IF NOT EXISTS firstlight_witness(photo INTEGER PRIMARY KEY,sha TEXT NOT NULL,thumb_sha TEXT NOT NULL,checked_at TEXT NOT NULL)')
 c.execute('CREATE TABLE IF NOT EXISTS firstlight_prior(review_id TEXT PRIMARY KEY,photo INTEGER,sha TEXT,snapshot BLOB)')
 c.commit();return c
def stamp():return __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat()
def scan(home,root,selection,volume,source):
 q,_=modules();name=room_id(volume);p=safe_home(home)/name
 need(root not in p.parents and p!=root and p not in root.parents,'Select a source folder outside the memory home.')
 need(ghot.volume(root)['token']==volume['token'] and ghot.volume(root)['scope']==volume['scope'],'Selected volume or scope changed.')
 if not p.exists():
  p.mkdir(mode=0o700);write_new(p/'room.json',{'schema':'firstlight.room/1','id':name,'label':source['alias'] if source else root.name,'initial_root':str(root),'volume':{'token':volume['token'],'scope':volume['scope']},'source':source})
 p=room(home,name);meta=read_json(p/'room.json');need(meta['volume']=={'token':volume['token'],'scope':volume['scope']},'Photo room identity mismatch.')
 checked=unchanged=changed=unreadable=0
 with closing(conn_for(q,p)) as c:
  for item in selection['files']:
   rel=item['rel'];photo=ghot.file_path(root,rel);original_sig=tuple(item['signature'])
   need(ghot.sig(photo.lstat())==original_sig,'File metadata changed after preview; preview again.')
   actual,n,signature=ghot.hash_file(photo,original_sig)
   need(n==item['size'],'Source length changed.')
   old=c.execute('SELECT * FROM photos WHERE relative_path=?',(rel,)).fetchone()
   if old:
    prev=c.execute('SELECT * FROM firstlight_witness WHERE photo=?',(old['id'],)).fetchone()
    thumb=p/'thumbs'/str(old['thumbnail'] or 'absent')
    if old['sha256']==actual and prev and thumb.is_file() and not ghot.is_link(thumb.lstat()) and prev['thumb_sha']==sha(thumb):
     c.execute('UPDATE photos SET root=?,path=?,modified_ns=? WHERE id=?',(str(root),str(photo),photo.stat().st_mtime_ns,old['id']))
     c.execute('UPDATE firstlight_witness SET checked_at=? WHERE photo=?',(stamp(),old['id']));c.commit();unchanged+=1;checked+=1;continue
    pid=old['id']
   else:
    cursor=c.execute('INSERT INTO photos(path,root,relative_path,filename,extension,kind,bytes,modified_ns) VALUES(?,?,?,?,?,?,?,?)',(str(photo),str(root),rel,photo.name,photo.suffix.lower(),'JPEG/other',n,photo.stat().st_mtime_ns));pid=cursor.lastrowid
   # Exact native parser decodes one explicitly selected developed image; GHoT independently fingerprints it.
   with tempfile.TemporaryDirectory(dir=p,prefix='parse-') as tmp:
    temp=pathlib.Path(tmp);info=q.parse_one(photo,root,photo.stat(),pid,temp)
    need(ghot.sig(photo.lstat())==signature and info['sha256']==actual,'Native and GHoT original byte witnesses disagree.')
    thumb_sha=''
    if info['thumbnail']:
     src=temp/'thumbs'/info['thumbnail']
     need(src.is_file(),'Native thumbnail missing.')
     with q.Image.open(src) as im:need(not im.getexif(),'A thumbnail unexpectedly retained EXIF.')
     th=safe_sub(p/'thumbs')/info['thumbnail'];need(not th.exists() or not ghot.is_link(th.lstat()),'Unsafe thumbnail target.')
     shutil.copyfile(src,th);thumb_sha=sha(th)
    else:unreadable+=1
    if old and old['sha256']!=actual:
     snapshot=dict(old);prev_id=digest(canonical(snapshot))
     c.execute('INSERT OR IGNORE INTO firstlight_prior VALUES(?,?,?,?)',(prev_id,pid,old['sha256'],canonical(snapshot)))
     # Preserve old decisions as historical; reset review on materially changed bytes.
     c.execute("UPDATE photos SET status='unreviewed',rating=0,category='untagged',lane='undecided',rights='unchecked',title='',keywords='',notes='',suggested_category='',suggested_lane='',suggested_keywords='',ai_confidence=NULL WHERE id=?",(pid,));changed+=1
    c.execute('UPDATE photos SET '+','.join(k+'=?' for k in info)+' WHERE id=?',(*info.values(),pid))
    c.execute('INSERT OR REPLACE INTO firstlight_witness VALUES(?,?,?,?)',(pid,actual,thumb_sha,stamp()));c.commit();checked+=1
  result={'room':name,'stats':q.stats(c),'selected':len(selection['files']),'checked':checked,'unchanged':unchanged,'changed_review_held':changed,'unreadable_previews':unreadable,'skipped_paths':selection['skipped'],'scope':'bounded first developed images, filename order; not a complete inventory','source':source,'method':'exact native Quarry parser + independent GHoT streamed SHA256 comparison; original bytes read only'}
 return result
def gallery(home,id,page,status=''):
 q,_=modules();p=room(home,id);need(type(page)is int and 1<=page<=10000,'Invalid gallery page.')
 need(status in q.STATUSES or not status,'Invalid filter.')
 with closing(conn_for(q,p)) as c:
  data=q.query_photos(c,{'page':[str(page)],'status':[status],'sort':['filename']})
  result=[]
  for r in data['photos']:
   result.append({k:r[k] for k in ('id','filename','relative_path','capture_date','date_source','sha256','rating','status','category','lane','rights','title','keywords','thumbnail','gps_present','width','height','error')})
  data['photos']=result;data['stats']=q.stats(c);return data
def review(home,id,a):
 q,_=modules();p=room(home,id);i=a.get('photo');need(type(i)is int,'Choose a frame.')
 vals=a.get('values');need(isinstance(vals,dict) and vals and set(vals)<=set(('rating','status','category','lane','rights','title','keywords')),'Unknown editorial change.')
 for k,v in vals.items():
  if k=='rating':need(type(v)is int and 0<=v<=5,'Rating 0–5.')
  elif k in ('status','category','lane','rights'):need(v in {'status':q.STATUSES,'category':q.CATEGORIES,'lane':q.LANES,'rights':q.RIGHTS}[k],'Invalid review value.')
  else:need(isinstance(v,str) and len(v)<=1000,'Short annotation only.')
 with closing(conn_for(q,p)) as c:
  r=c.execute('SELECT * FROM photos WHERE id=?',(i,)).fetchone();need(r and r['sha256']==a.get('sha256'),'Frame changed; reload.')
  c.execute('UPDATE photos SET '+','.join(k+'=?' for k in vals)+' WHERE id=?',(*vals.values(),i));c.commit();st=q.stats(c)
 return {'id':i,'changes':vals,'stats':st,'note':'Human editorial decision; not publication approval.'}
def thumbs(home,id,ids):
 q,_=modules();p=room(home,id);need(isinstance(ids,list) and len(ids)<=12 and all(type(x)is int for x in ids),'Choose at most 12 preview IDs.')
 out={}
 with closing(conn_for(q,p)) as c:
  for i in ids:
   r=c.execute('SELECT x.thumbnail,w.thumb_sha FROM photos x JOIN firstlight_witness w ON x.id=w.photo WHERE x.id=?',(i,)).fetchone()
   if not r or not r['thumbnail']:continue
   need(re.fullmatch(r'\d+\.jpg',r['thumbnail']),'Unsafe thumbnail filename.')
   t=p/'thumbs'/r['thumbnail'];need(t.is_file() and not ghot.is_link(t.lstat()) and t.stat().st_size<2*1024**2 and sha(t)==r['thumb_sha'],'Thumbnail changed; rescan.')
   out[str(i)]=base64.b64encode(t.read_bytes()).decode()
 return out
def sheets(home,id,confirmed):
 need(confirmed is True,'Choose to build local contact sheets.')
 q,_=modules();p=room(home,id);out=safe_sub(p/'sheets')/uuid.uuid4().hex;out.mkdir()
 with closing(conn_for(q,p)) as c:
  rows=c.execute("SELECT x.*,w.thumb_sha FROM photos x JOIN firstlight_witness w ON x.id=w.photo WHERE x.thumbnail IS NOT NULL AND x.status NOT IN ('private','hold') AND x.rights!='restricted' ORDER BY x.id LIMIT 100").fetchall()
  need(rows,'No eligible previews.')
  # Native Quarry generates contact sheets from a bounded projection of reviewed eligibility only.
  with tempfile.TemporaryDirectory(dir=p,prefix='sheet-projection-') as t:
   temp=pathlib.Path(t);td=safe_sub(temp/'thumbs')
   with closing(q.connect(temp)) as db:
    for row in rows:
     n=row['thumbnail'];need(re.fullmatch(r'\d+\.jpg',n),'Unsafe preview name.');src=p/'thumbs'/n
     need(src.is_file() and not ghot.is_link(src.lstat()) and sha(src)==row['thumb_sha'],'Thumbnail integrity changed.')
     shutil.copyfile(src,td/n)
     db.execute('INSERT INTO photos(id,path,root,relative_path,filename,extension,kind,bytes,modified_ns,capture_date,thumbnail) VALUES(?,?,?,?,?,?,?,?,?,?,?)',tuple(row[k] for k in ('id','path','root','relative_path','filename','extension','kind','bytes','modified_ns','capture_date','thumbnail')))
    db.commit()
   q.contact_sheets(temp,count=100,sample='oldest')
   files=[]
   for f in sorted((temp/'contact-sheets').glob('*.jpg')):
    dest=out/f.name;shutil.copyfile(f,dest);files.append({'name':dest.name,'sha256':sha(dest),'bytes':dest.stat().st_size})
 record={'id':out.name,'room':id,'frames':len(rows),'ids':[r['id'] for r in rows],'pages':files,'scope':'private test sheet from non-held/non-private/nonrestricted previews; check visually before any sharing'}
 write_new(out/'receipt.json',record);return record
def sheet_bytes(home,id,a):
 p=room(home,id);sid=a.get('sheet');name=a.get('name')
 need(isinstance(sid,str) and re.fullmatch('[a-f0-9]{32}',sid) and isinstance(name,str) and re.fullmatch(r'contact_sheet_\d{3}\.jpg',name),'Choose an actual sheet.')
 d=p/'sheets'/sid;need(d.is_dir() and not ghot.is_link(d.lstat()),'Sheet folder missing.')
 rec=read_json(d/'receipt.json');r=next((x for x in rec['pages'] if x['name']==name),None);f=d/name
 need(r and f.is_file() and not ghot.is_link(f.lstat()) and f.stat().st_size<8*1024**2 and sha(f)==r['sha256'],'Sheet integrity changed.')
 return {'base64':base64.b64encode(f.read_bytes()).decode(),'name':name,'sha256':r['sha256']}
def handoff(home,id,name,confirmed):
 need(confirmed is True,'Explicitly build a private shortlist handoff.')
 need(isinstance(name,str) and 1<=len(name.strip())<=120,'Name the collection.')
 q,h=modules();p=room(home,id)
 with closing(conn_for(q,p)) as c:
  # Validate all eligible cached preview bytes against our independent witness before native packaging.
  for row in c.execute("SELECT x.thumbnail,w.thumb_sha FROM photos x LEFT JOIN firstlight_witness w ON x.id=w.photo WHERE x.status IN ('shortlist','ready') AND x.rights!='restricted' AND x.thumbnail IS NOT NULL"):
   n=row['thumbnail'];need(re.fullmatch(r'\d+\.jpg',n),'Unsafe preview name.')
   f=p/'thumbs'/n;need(f.is_file() and not ghot.is_link(f.lstat()) and sha(f)==row['thumb_sha'],'Preview integrity changed.')
  result=h.create_handoff(c,p,name,limit=30,include_previews=True,include_sources=False)
 folder=pathlib.Path(result['path']);manifest=read_json(folder/'handoff.json')
 need(all(not i['publication_gate']['approved'] and not i['source_witness']['original_file_included'] for i in manifest['items']),'Unexpected publication/source-copy claim.')
 files={}
 for f in folder.rglob('*'):
  if f.is_file() and not ghot.is_link(f.lstat()):files[f.relative_to(folder).as_posix()]=sha(f)
 rec={'room':id,'folder':folder.name,'manifest_sha256':sha(folder/'handoff.json'),'files':files,'images':result['images'],'relations':result['relations'],'collection':name,'manifest':manifest,'scope':'historical fingerprints and private previews; no source copies, no publication, no admitted world'}
 return rec
class Desk:
 def __init__(self,w):self.w=w;self.home=w.memory.mem.home;self.mem=MemoryHome(self.home);self.tokens={};self.pending={};self.lock=threading.Lock();self.busy=threading.Lock()
 def returns(self):
  return [r for r in self.mem.rows(APP,limit=100) if r['app']==APP and r['kind']=='photo-handoff']
 def dispatch(self,op,a):
  if op=='status':
   verify();return {'rooms':room_list(self.home),'remembered':remembered(self.w.fleet.path),'returns':self.returns(),'source':verify()['original']}
  if op=='returns':return self.returns()
  if op=='preview':
   q,_=modules();root=local_folder(a.get('path'));home=safe_home(self.home);need(root not in home.parents and root!=home and home not in root.parents,'Select a photo folder outside the memory home.')
   count=a.get('count');need(count in (30,100,250),'Choose 30, 100 or 250 developed frames.')
   source=resolved_source(self.w.fleet.path,root,a.get('source_id'));v=ghot.volume(root);selection=candidates(root,count,q.PHOTO_EXT)
   need(selection['files'],'No developed images in this selected folder.')
   token=secrets.token_hex(20)
   with self.lock:self.tokens.clear();self.tokens[token]=(root,selection,v,source,time.monotonic())
   return {'token':token,'count':len(selection['files']),'bytes':selection['bytes'],'skipped':selection['skipped'],'nondeveloped_seen':selection['nondeveloped'],'first_names':[x['rel'] for x in selection['files'][:5]],'more_possible':selection['more_possible'],'source':source,'scope':'Metadata only; first eligible developed frames in deterministic filename order; no original bytes read yet.'}
  if op=='scan':
   need(a.get('confirmed') is True,'Confirm reading these selected images.')
   with self.lock:v=self.tokens.pop(a.get('token'),None)
   need(v and time.monotonic()-v[4]<600,'Preview expired or already used.')
   need(self.busy.acquire(False),'A photo scan is active.')
   try:return scan(self.home,*v[:4])
   finally:self.busy.release()
  id=a.get('room')
  if op=='gallery':return gallery(self.home,id,a.get('page',1),a.get('status',''))
  if op=='thumbs':return thumbs(self.home,id,a.get('ids'))
  if op=='review':return review(self.home,id,a)
  if op=='sheets':return sheets(self.home,id,a.get('confirmed'))
  if op=='sheet_bytes':return sheet_bytes(self.home,id,a)
  if op=='handoff':
   rec=handoff(self.home,id,a.get('name'),a.get('confirmed'));key=rec['manifest_sha256']
   self.pending[key]=rec;return rec
  if op=='keep':
   need(a.get('confirmed') is True,'Explicitly keep the private collection return.')
   r=self.pending.get(a.get('id'));need(r,'Build a private handoff in this session first.')
   key=r['manifest_sha256'];prior=self.mem.head(APP,key)
   return self.mem.put(app=APP,key=key,kind='photo-handoff',title=r['collection'],summary=f"{r['images']} shortlisted images · {r['relations']} proposed connections · private",payload=r,visibility='private',source={'manifest_sha256':key},expected_parent=prior['id'] if prior else None,confirmed=True)
  if op in ('manifest_bytes','handoff_zip'):
   key=a.get('id');rec=self.pending.get(key)
   if not rec:
    v=self.mem.head(APP,key);need(v,'Choose a pending or kept private handoff.');rec=self.mem.read(v['id'],APP)['payload']
   folder=room(self.home,rec['room'])/'handoffs'/rec['folder'];need(folder.is_dir() and not ghot.is_link(folder.lstat()),'Unsafe handoff folder.')
   if op=='manifest_bytes':
    p=folder/'handoff.json';need(p.is_file() and not ghot.is_link(p.lstat()) and sha(p)==rec['manifest_sha256'],'Native manifest changed.');return {'base64':base64.b64encode(p.read_bytes()).decode(),'sha256':rec['manifest_sha256']}
   output=io.BytesIO();total=0
   with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
    for n,d in rec['files'].items():
     need(n in ('handoff.json','income_candidates.csv','README.txt') or re.fullmatch(r'previews/[0-9a-f]{20}\.jpg',n),'Unexpected private packet path.')
     p=ghot.file_path(folder,n);b=p.read_bytes();total+=len(b);need(total<=16*1024**2 and hashlib.sha256(b).hexdigest()==d,'Private handoff changed or exceeds download limit.');z.writestr(n,b)
   return {'base64':base64.b64encode(output.getvalue()).decode(),'name':'private-photo-handoff.zip'}
  if op=='return':
   v=self.mem.read(a.get('id'),APP);need(v['app']==APP and v['kind']=='photo-handoff','Not a First Light return.');rec=v['payload'];folder=room(self.home,rec['room'])/'handoffs'/rec['folder'];need(folder.is_dir() and not ghot.is_link(folder.lstat()),'Unsafe saved handoff folder.');p=folder/'handoff.json'
   need(p.is_file() and not ghot.is_link(p.lstat()) and sha(p)==rec['manifest_sha256'],'Saved handoff bytes unavailable or changed.')
   need(read_json(p)==rec['manifest'],'Saved memory disagrees with native handoff.')
   return rec
  raise ValueError('Unknown First Light action.')
def dispatch(w,op,a):
 if not hasattr(w,'firstlight041'):w.firstlight041=Desk(w)
 return w.firstlight041.dispatch(op,a)
