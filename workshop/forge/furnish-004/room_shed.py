#!/usr/bin/env python3
"""ToolShed 004: checked Python application packages, independent active pointers."""
import contextlib,fcntl,hashlib,json,os,pathlib,re,secrets,shutil,subprocess,sys,tempfile,time,urllib.request
from toolshed import atomic,canonical,need,sha
P=pathlib.Path;HERE=P(__file__).resolve().parent
STAGED=P('/opt/static-os/source/workshop/offline');HEX=re.compile(r'[0-9a-f]{64}\Z')
class Rooms:
 def __init__(self,home,source=STAGED,memory=None,workshop_db=None,fleet=None,node=P("/usr/local/bin/node")):
  self.home=P(home).absolute();self.source=P(source).resolve();self.node=P(node).resolve();self.objects=self.home/'room-objects';self.registry=self.home/'rooms.json'
  self.memory=P(memory or P.home()/'Static-Memory')
  self.workshop_db=P(workshop_db or P.home()/'.static-home/archive.sqlite3/compost.sqlite3');self.fleet=P(fleet or P.home()/'.static-home/fleet.db')
  self.catalog=json.loads((HERE/'room-catalog.json').read_text());self.apps=self.catalog['apps'];self.processes={}
  self.home.mkdir(mode=0o700,parents=True,exist_ok=True);self.objects.mkdir(mode=0o700,exist_ok=True)
  need(not self.home.is_symlink() and not self.objects.is_symlink(),'Held linked object store')
 @contextlib.contextmanager
 def locked(self):
  fd=os.open(self.home/'rooms.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
  try:fcntl.flock(fd,fcntl.LOCK_EX);yield
  finally:os.close(fd)
 def read(self):
  if not self.registry.exists():return {'schema':'static.toolshed.room-registry/v1','active':{},'history':[]}
  need(not self.registry.is_symlink(),'Held linked registry')
  r=json.loads(self.registry.read_text());need(r.get('schema')=='static.toolshed.room-registry/v1' and isinstance(r.get('active'),dict) and isinstance(r.get('history'),list) and len(r['history'])<=1000,'Registry schema held')
  need(all(k in self.apps and isinstance(v,str) and HEX.fullmatch(v) for k,v in r['active'].items()),'Invalid active pointer')
  return r
 def source_file(self,path):
  p=self.source/path;need(p.resolve().is_relative_to(self.source) and p.is_file() and not any(x.is_symlink() for x in [p,*[q for q in p.parents if q.is_relative_to(self.source)]]),'Unsafe or missing source')
  need(p.stat().st_size<=4*1024**2,'Source size held');return p.read_bytes()
 def expected(self,app):
  need(isinstance(app,str) and app in self.apps,'Undeclared instrument')
  rows=[dict(x) for x in self.apps[app]['inputs']]
  extras={'room_runtime.py':HERE/'room_runtime.py'}
  if app=='research':extras.update({'web/research.'+e:HERE/('research.'+e) for e in ('html','css','js')})
  for path,p in extras.items():
   b=p.read_bytes();rows.append({'path':path,'bytes':len(b),'sha256':sha(b)})
  return sorted(rows,key=lambda x:x['path']),extras
 def check(self,rid,app):
  need(isinstance(rid,str) and HEX.fullmatch(rid),'Exact checked object required')
  obj=self.objects/rid;need(obj.is_dir() and not obj.is_symlink(),'Object missing')
  p=obj/'room-receipt.json';need(p.is_file() and not p.is_symlink(),'Receipt missing')
  r=json.loads(p.read_text());need(sha(canonical(r))==rid and r.get('schema')=='static.toolshed.room-build/v1' and r.get('app')==app,'Receipt identity mismatch')
  expected,_=self.expected(app);need(r.get('files')==expected and r.get('source_commit')==self.catalog['source_commit'] and r.get('runtime_sha256')==self.catalog['local_runtime_sha256'] and r.get('proof',{}).get('app')==app,'Receipt outside declared package')
  files={q.relative_to(obj).as_posix() for q in obj.rglob('*') if q.is_file() or q.is_symlink()}
  need(files=={x['path'] for x in expected}|{'room-receipt.json'},'Unexpected installed files')
  for row in expected:
   f=obj/row['path'];need(f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(obj.resolve()) and f.stat().st_size==row['bytes'] and sha(f.read_bytes())==row['sha256'],'Installed file changed: '+row['path'])
  return r
 def prepare(self,app,confirm):
  need(confirm is True,'Choose to check this instrument first')
  rows,extras=self.expected(app)
  if app=='folder-check':need(subprocess.check_output([str(self.node),'--version'],text=True,timeout=10).strip()=='v24.24.0','Expected pinned Node runtime')
  with self.locked():
   with tempfile.TemporaryDirectory(prefix='room-build-',dir=self.home) as t:
    root=P(t);receipt={'schema':'static.toolshed.room-build/v1','app':app,'release':self.apps[app]['release'],'source_commit':self.catalog['source_commit'],'runtime_sha256':self.catalog['local_runtime_sha256'],'files':rows}
    for row in rows:
     path=row['path'];b=extras[path].read_bytes() if path in extras else self.source_file(path)
     need(len(b)==row['bytes'] and sha(b)==row['sha256'],'Source changed: '+path)
     out=root/path;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(b)
    atomic(root/'room-receipt.json',canonical(receipt))
    cp=subprocess.run([sys.executable,'-I','-B',str(root/'room_runtime.py'),'check',app],cwd=root,env={'HOME':str(root),'PATH':str(self.node.parent)+':/usr/local/bin:/usr/bin:/bin','LANG':'C'},capture_output=True,text=True,timeout=100)
    need(cp.returncode==0,'Native synthetic check held: '+cp.stderr[-1000:])
    receipt['proof']=json.loads(cp.stdout.strip().splitlines()[-1]);need(receipt['proof']['app']==app,'Wrong native proof')
    rid=sha(canonical(receipt));atomic(root/'room-receipt.json',canonical(receipt))
    if (self.objects/rid).exists():self.check(rid,app)
    else:
     obj=P(tempfile.mkdtemp(prefix='.object-',dir=self.objects))
     try:
      shutil.copytree(root,obj,dirs_exist_ok=True);os.rename(obj,self.objects/rid)
      fd=os.open(self.objects,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
     finally:
      if obj.exists():shutil.rmtree(obj)
    self.check(rid,app)
    return {'id':rid,'app':app,'state':'checked','proof':receipt['proof'],'active_unchanged':self.read()['active'].get(app),'bytes':sum(x['bytes'] for x in rows)}
 def start(self,app,rid):
  existing=self.processes.get(app)
  if existing and existing['id']==rid and existing['proc'].poll() is None:
   self.check(rid,app);return existing['url']
  self.check(rid,app)
  if existing:self.stop(app)
  obj=self.objects/rid;key=secrets.token_urlsafe(32);port=self.apps[app]['port'];state=self.home/('state-'+app);state.mkdir(mode=0o700,exist_ok=True)
  need(not state.is_symlink(),'Held linked app state')
  log=(self.home/(app+'.log')).open('wb')
  cmd=[sys.executable,'-I','-B',str(obj/'room_runtime.py'),'serve',app,'--home',str(self.memory),'--state',str(state),'--workshop-db',str(self.workshop_db),'--fleet',str(self.fleet)]
  proc=subprocess.Popen(cmd,cwd=obj,env={'HOME':str(P.home()),'PATH':str(self.node.parent)+':/usr/local/bin:/usr/bin:/bin','LANG':'C','ROOM_KEY':key},stdout=log,stderr=subprocess.STDOUT)
  log.close();url=f'http://127.0.0.1:{port}/#{key}'
  try:
   for _ in range(50):
    need(proc.poll() is None,'Instrument process did not start')
    try:
     with urllib.request.urlopen(f'http://127.0.0.1:{port}/',timeout=.3) as r:
      if r.status==200 and 'ROOM_URL='+url in (self.home/(app+'.log')).read_text():break
    except OSError:pass
    time.sleep(.2)
   else:raise ValueError('Instrument launch held')
  except BaseException:
   proc.terminate();proc.wait(timeout=10);raise
  self.processes[app]={'id':rid,'proc':proc,'url':url}
  return url
 def stop(self,app):
  r=self.processes.pop(app,None)
  if r and r['proc'].poll() is None:
   r['proc'].terminate()
   try:r['proc'].wait(timeout=5)
   except subprocess.TimeoutExpired:r['proc'].kill();r['proc'].wait()
 def activate(self,app,rid,expected,confirm):
  need(confirm is True,'Explicit admission required')
  with self.locked():
   r=self.read();need(r['active'].get(app)==expected,'Room changed; review again')
   need(rid!=expected,'Already active');self.check(rid,app)
   # Start/verify the bounded listener before moving its independent pointer.
   url=self.start(app,rid);r['active'][app]=rid;r['history'].append({'op':'activate','app':app,'from':expected,'to':rid})
   atomic(self.registry,canonical(r));return {'app':app,'active':rid,'launch_url':url}
 def state(self):
  with self.locked():
   r=self.read();rooms={}
   for app,spec in self.apps.items():
    entry={'name':spec['name'],'state':'recoverable','builds':[],'active':None}
    for obj in sorted(self.objects.iterdir()):
     if not HEX.fullmatch(obj.name):continue
     try:
      rec=json.loads((obj/'room-receipt.json').read_text())
      if rec.get('app')==app:
       checked=self.check(obj.name,app);entry['builds'].append({'id':obj.name,'proof':checked['proof']})
     except (OSError,ValueError,KeyError):continue
    if app in r['active']:
     entry['active']=r['active'][app]
     try:entry['launch_url']=self.start(app,r['active'][app]);entry['state']='ready'
     except (OSError,ValueError,subprocess.SubprocessError) as e:entry['state']='held';entry['reason']=str(e);self.stop(app)
    rooms[app]=entry
   return {'rooms':rooms,'history':r['history']}
 def close(self):
  for app in list(self.processes):self.stop(app)
