"""HOUSE 039: held source discovery, checked local recovery, read-only desk and private return."""
import collections, datetime, hashlib, json, os, pathlib, re, secrets, shutil, stat, subprocess, sys, threading
from static_memory import MemoryHome, validate_home, digest, canonical
import ghot_archive as ghot
ROOT=pathlib.Path(__file__).resolve().parent
DONOR=ROOT/'donors/house-039'
COMMIT='ef102e8a2739ccffec4c87cba95cbc9b53672cde'
LEX_SHA='35823f8a162b752ffb52b033267199593d84f229ac218e65d4cfc0db91f05f24'
LEX_BLOB='b9dbaaf981bf2f71cde97d5308759efa423d6b43'
PINS_SHA='f4ee5b24b1e8ee530bb8026fff98ce12154aecf1aa5b2c3c688203c42f059863'
APP='house-039'
CAP='human-terminal.local-files'
AUDIO={'.wav','.wave','.mp3','.flac','.m4a','.aac','.ogg','.opus','.aif','.aiff','.wma','.alac','.m4b','.amr','.ape','.caf','.au','.dsf','.dff','.mid','.midi'}
MAX_FILES=10000; MAX_BYTES=32*1024**3
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def gitblob(p):
 b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def timestamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def source_check():
 need(sha(DONOR/'pins.json')==PINS_SHA,'House source-manifest mismatch.')
 pins=json.loads((DONOR/'pins.json').read_text())
 for k,v in pins['pins'].items():
  p=(DONOR/k).resolve();need(p.is_relative_to(ROOT) and p.is_file() and sha(p)==v['sha256'],'Source pin mismatch: '+k)
  if 'blob'in v:need(gitblob(p)==v['blob'],'Git blob mismatch: '+k)
 need(pins['commit']==COMMIT and sha(DONOR/'archive/living-lexicon.js')==LEX_SHA,'Unexpected source coordinate.')
 return pins
def discover(goal=CAP):
 source_check()
 sys.path.insert(0,str(ROOT/'atlas/native'))
 try:
  from static_workbench.capillary_gap import route_gap
 finally:sys.path.pop(0)
 cached=json.loads((ROOT/'atlas/native-routing-receipts.json').read_bytes())
 atlas=cached['atlas'];radar=cached['radar']
 # Real owner-authored descriptor, not the older Atlas-authored candidate metadata.
 descfile=DONOR/'archive/TEACHME.json';d=json.loads(descfile.read_bytes())
 proofs=[];mapping={'static_workbench/web/living-lexicon.js':'living-lexicon.js','scripts/readme-run.cjs':'readme-run.cjs'}
 for c in d['capabilities']:
  proofs.append({'id':c['id'],'source':c['source'],'observation':'source-file-present','sourceBlob':gitblob(DONOR/'archive'/mapping[c['source']])})
 atlas['nodes']=[n for n in atlas['nodes'] if n.get('commit')!=COMMIT]+[{'repository':d['repository'],'commit':COMMIT,'sha256':sha(descfile),'descriptor':d,'status':'described','capabilityEvidence':proofs,'missingReferences':[]}]
 result=route_gap(goal,radar,atlas)
 return result
def source_dir(home):
 root=validate_home(pathlib.Path(home).absolute())/APP
 if root.exists():need(root.is_dir() and not ghot.is_link(root.lstat()),'Unsafe House room.')
 root.mkdir(mode=0o700,exist_ok=True)
 return root
def recovered(home):return source_dir(home)/'recovered-living-lexicon.cjs'
def native(mode,path,arg=None):
 node=shutil.which('node');need(node,'Install local Node.js 20+ to recover this native instrument.')
 need(path.is_file() and not ghot.is_link(path.lstat()) and sha(path)==LEX_SHA,'Recovered source missing or modified. Recover a verified copy.')
 res=subprocess.run([node,str(ROOT/'house_native.cjs'),mode,str(path)],input=json.dumps(arg or {},ensure_ascii=True),encoding='utf-8',capture_output=True,timeout=30,cwd=ROOT)
 need(res.returncode==0,(res.stderr or 'Native instrument failed.')[:500]);return json.loads(res.stdout)
def status(home):
 p=recovered(home);rp=p.parent/'recovery-proof.json'
 if not p.exists() and not rp.exists():return {'state':'recoverable','note':'Source bytes are on the inherited shelf; not active.'}
 if not p.is_file() or ghot.is_link(p.lstat()) or sha(p)!=LEX_SHA or not rp.is_file() or ghot.is_link(rp.lstat()):return {'state':'held','note':'Missing or modified recovered bytes or proof. Preserve them; use a fresh local memory room.'}
 try:
  d=json.loads(rp.read_bytes());need(d['digest']==digest(canonical(d['body'])) and d['body']['source_sha256']==LEX_SHA,'Recovery proof mismatch.')
  return {'state':'prepared','proof':d['body'],'note':'Exact bytes and saved synthetic proof; fresh source check before every run.'}
 except (ValueError,TypeError,KeyError,OSError):return {'state':'held','note':'Recovery proof mismatch.'}
def prepare(home,confirmed):
 need(confirmed is True,'Choose to recover and test the exact instrument.')
 route=discover();need(route['status']=='HELD_REUSE_CANDIDATE' and route['lookup']['candidate']['source_blob']==LEX_BLOB,'No exact candidate; held.')
 s=status(home)
 if s['state']=='prepared':return s
 need(s['state']=='recoverable','Existing recovery is held; no overwrite.')
 need(shutil.which('node'),'Install local Node.js 20+ first; no recovered file was created.')
 p=recovered(home);raw=(DONOR/'archive/living-lexicon.js').read_bytes()
 fd=os.open(p,os.O_WRONLY|os.O_EXCL|os.O_CREAT,0o600)
 with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
 proof=native('prove',p);body={'source_sha256':LEX_SHA,'git_blob':LEX_BLOB,'commit':COMMIT,'discovery_receipt':route['receipt_sha256'],'proof':proof}
 rp=p.parent/'recovery-proof.json';fd=os.open(rp,os.O_WRONLY|os.O_EXCL|os.O_CREAT,0o600)
 with os.fdopen(fd,'wb') as f:f.write(canonical({'body':body,'digest':digest(canonical(body))}));f.flush();os.fsync(f.fileno())
 return status(home)
def collect(root,scope,hashes):
 root_dev=root.stat().st_dev;rows=[];skips=[];total=0;nonmatching=0
 def skip(p,why):
  if len(skips)<200:skips.append({'path':p.relative_to(root).as_posix(),'reason':why})
  else:raise ValueError('Too many inaccessible or unsafe paths. Choose a smaller folder.')
 def walk(p,depth):
  nonlocal total,nonmatching
  if depth>80:skip(p,'Depth limit');return
  try:entries=sorted(os.scandir(p),key=lambda x:x.name)
  except OSError:skip(p,'Cannot read directory');return
  for entry in entries:
   q=pathlib.Path(entry.path)
   try:s=entry.stat(follow_symlinks=False)
   except OSError:skip(q,'Cannot inspect path');continue
   if ghot.is_link(s) or s.st_dev!=root_dev:skip(q,'Link, junction or nested volume ignored');continue
   if stat.S_ISDIR(s.st_mode):
    if entry.name.casefold() in ('system volume information','$recycle.bin'):skip(q,'System metadata ignored')
    else:walk(q,depth+1)
    continue
   if not stat.S_ISREG(s.st_mode):skip(q,'Special file ignored');continue
   if scope=='audio' and q.suffix.lower() not in AUDIO:nonmatching+=1;continue
   total+=s.st_size;need(len(rows)<MAX_FILES and total<=MAX_BYTES,'Selected folder exceeds 10,000 files or 32 GiB. Choose a smaller folder.')
   rel=q.relative_to(root).as_posix();row={'path':rel,'size':s.st_size}
   if hashes:
    try:
     p2=ghot.file_path(root,rel);h,n,_=ghot.hash_file(p2,ghot.sig(s));row['sha256']=h
    except (OSError,ValueError) as e:skip(q,'File changed or could not be read');continue
   rows.append(row)
 walk(root,0)
 return rows,skips,nonmatching
def compile_plan(home,intent,scope):
 need(isinstance(intent,str) and 0<len(intent.strip())<=500,'Enter a short intention.')
 need(scope in ('audio','all'),'Choose audio-like extensions or all files.')
 source_check();need(status(home)['state']=='prepared','Recover and test the held instrument first.')
 plan=native('infer',recovered(home),{'intent':intent})
 if plan['status']=='planned' and any(x not in ('inventory','count','hash','duplicates') for x in plan['steps']):
  plan={**plan,'status':'clarify','reason':'This first desk handles one selected folder only. Folder comparison belongs to the existing Workshop.'}
 return plan
def execute(home,intent,scope,path,plan):
 actual=compile_plan(home,intent,scope);need(actual==plan and actual['status']=='planned','Intent or source changed; preview again.')
 root=ghot.root_path(path);need(root!=pathlib.Path(root.anchor),'Choose a specific folder, not the entire drive.')
 rows,skips,nonmatching=collect(root,scope,'hash' in actual['steps'])
 counts=collections.defaultdict(list)
 for r in rows:
  if 'sha256'in r:counts[r['sha256'],r['size']].append(r['path'])
 groups=[{'sha256':k[0],'size':k[1],'paths':sorted(v)} for k,v in sorted(counts.items()) if len(v)>1] if 'duplicates'in actual['steps'] else []
 eligible=bool(rows) and len(rows)<=5000 and all(r['size']<=32*1024**2 for r in rows) and sum(r['size'] for r in rows)<=256*1024**2
 witness={'mode':'GHoT streaming','native_plan':True,'native_result_compared':False}
 if eligible:
  other=native('assemble',recovered(home),{'intent':intent,'rows':rows})
  need({(r['path'],r['size']) for r in other['inventory']}=={(r['path'],r['size']) for r in rows},'Native inventory disagrees.')
  if 'hash'in actual['steps']:need({(r['path'],r['sha256']) for r in other['manifest']}=={(r['path'],r['sha256']) for r in rows},'Native manifest disagrees.')
  if 'duplicates'in actual['steps']:need(sorted(sorted(x) for x in other['duplicates'])==sorted(g['paths'] for g in groups),'Native duplicate grouping disagrees.')
  if 'count'in actual['steps']:need(other['count']==len(rows),'Native count disagrees.')
  witness={'mode':'GHoT streamed actual bytes → exact native lexicon report → independently compared grouping','native_plan':True,'native_result_compared':True}
 elif not rows:witness['why']='No matching readable file; no native execution.'
 else:witness['why']='Native browser-sized limits exceeded; streaming GHoT route retains full scope.'
 result={'schema':'static.house.report/1','created':timestamp(),'intent':intent,'scope':scope,'folder':str(root),'plan':actual,'files':len(rows),'bytes':sum(r['size'] for r in rows),'excluded_by_extension':nonmatching,'skips':skips,'coverage':'partial' if skips else 'observed selected scope','rows':rows,'duplicate_groups':groups,'witness':witness,'source_commit':COMMIT,'source_sha256':LEX_SHA,'effects':'read-only originals; no delete, rename, move or upload'}
 result['report_sha256']=digest(canonical(result))
 need(len(canonical(result))<8*1024**2,'Report exceeds bounded private memory size. Choose a smaller folder.')
 return result
def verify_report(r):
 need(r.get('report_sha256')==digest(canonical({k:v for k,v in r.items() if k!='report_sha256'})),'Report checksum mismatch.')
 return r
class Desk:
 def __init__(self,home):
  self.home=home;self.mem=MemoryHome(home);self.previews={};self.pending={};self.lock=threading.Lock();self.scanlock=threading.Lock()
 def dispatch(self,op,a):
  if op=='status':
   history=[x for x in self.mem.rows(APP,limit=100) if x['app']==APP]
   return {'recovery':status(self.home),'history':history,'discovery':discover(),'gap_control':discover('unknown-instrument-039')['status']}
  if op=='prepare':
   with self.lock:return prepare(self.home,a.get('confirmed'))
  if op=='preview':
   intent=a.get('intent');scope=a.get('scope');path=a.get('path')
   plan=compile_plan(self.home,intent,scope)
   if plan['status']!='planned':return {'plan':plan,'token':None}
   need(isinstance(path,str),'Choose a local folder.')
   path=path.strip()
   if len(path)>=2 and path[0]==path[-1]=='"':path=path[1:-1]
   root=ghot.root_path(path);need(root!=pathlib.Path(root.anchor),'Choose a particular folder.')
   token=secrets.token_hex(20)
   with self.lock:
    self.previews.clear();self.previews[token]=(intent,scope,str(root),plan)
   # Only explicitly helpful returned reports can suggest reusing a desk.
   learned=[]
   for row in self.mem.rows(APP,limit=100):
    if row['app']!=APP:continue
    card=self.mem.read(row['id'],APP);v=card['payload']
    if v.get('verdict')=='helpful' and v['report']['scope']==scope and v['report']['plan']['steps']==plan['steps']:learned.append(row['id'])
   return {'plan':plan,'token':token,'folder':str(root),'scope':scope,'helpful_prior_reports':learned[:5],'authority':'preview only'}
  if op=='run':
   need(a.get('confirmed') is True,'Explicitly approve read-only scan of this selected folder.')
   with self.lock:
    v=self.previews.pop(a.get('token'),None);need(v,'Preview again; authorization expired or was used.')
   need(self.scanlock.acquire(False),'Another folder scan is running.')
   try:r=execute(self.home,*v)
   finally:self.scanlock.release()
   with self.lock:self.pending.clear();self.pending[r['report_sha256']]=r
   return r
  if op=='keep':
   need(a.get('confirmed') is True,'Choose to retain this private report.')
   verdict=a.get('verdict');need(verdict in ('unrated','helpful','not_helpful'),'Choose optional verdict.')
   with self.lock:r=self.pending.get(a.get('id'));need(r is not None,'Only a completed report in this session can be kept.')
   verify_report(r);key=r['report_sha256'];prior=self.mem.head(APP,key)
   return self.mem.put(app=APP,key=key,kind='read-only-file-report',title='Folder report · '+r['scope'],summary=f"{r['files']} files; {len(r['duplicate_groups'])} duplicate groups; {verdict}",payload={'report':r,'verdict':verdict},visibility='private',source={'report_sha256':key,'commit':COMMIT,'authority':'historical local observation'},expected_parent=prior['id'] if prior else None,confirmed=True)
  if op=='return':
   card=self.mem.read(a.get('id'),APP);need(card['app']==APP,'Not a House report.')
   verify_report(card['payload']['report']);return card['payload']
  raise ValueError('Unrecognized House operation.')
def dispatch(w,op,a):
 if not hasattr(w,'house039'):w.house039=Desk(w.memory.mem.home)
 return w.house039.dispatch(op,a)
