#!/usr/bin/env python3
"""ToolShed 003: consented, pinned native builds. Not a general package executor."""
import argparse,contextlib,fcntl,hashlib,html,http.server,json,os,pathlib,re,secrets,shutil,subprocess,tempfile,threading
P=pathlib.Path
BASE=P(__file__).resolve().parent
SOURCE=P('/opt/static-os/source/workshop/windowseed')
NODE=P('/usr/local/bin/node')
APP='windowseed'
ORIGIN='http://127.0.0.1:18767'
MANAGER='http://127.0.0.1:18768'
HEX=re.compile(r'[0-9a-f]{64}\Z')
MAX=2_000_000
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def need(test,msg):
 if not test:raise ValueError(msg)
def atomic(p,data):
 fd,name=tempfile.mkstemp(dir=p.parent,prefix='.'+p.name+'.')
 try:
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.replace(name,p)
  dirfd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(dirfd)
  finally:os.close(dirfd)
 finally:
  if os.path.exists(name):os.unlink(name)
def regular(p,base):
 q=p.resolve();need(q.is_relative_to(base.resolve()) and p.is_file() and not p.is_symlink(),'Held unsafe or missing pinned file')
 for par in p.parents:
  if par==base:break
  need(not par.is_symlink(),'Held linked path')
 need(p.stat().st_size<=MAX,'Held oversized file')
 return p.read_bytes()
class Shed:
 def __init__(self,home,source=SOURCE,node=NODE):
  self.home=P(home).absolute();self.source=P(source).absolute();self.node=P(node).absolute()
  need(not self.home.is_symlink(),'Choose an unlinked ToolShed home')
  self.home.mkdir(mode=0o700,parents=True,exist_ok=True)
  self.objects=self.home/'objects';self.objects.mkdir(mode=0o700,exist_ok=True);need(not self.objects.is_symlink(),'Held linked object store')
  self.catalog=json.loads((BASE/'catalog.json').read_text());self.releases=self.catalog['apps'][APP]['releases']
  self.lockpath=self.home/'lock';self.registry=self.home/'registry.json'
 @contextlib.contextmanager
 def locked(self):
  fd=os.open(self.lockpath,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
  try:fcntl.flock(fd,fcntl.LOCK_EX);yield
  finally:os.close(fd)
 def read(self):
  if not self.registry.exists():return {'schema':'static.toolshed.registry/v1','active':None,'history':[]}
  r=json.loads(regular(self.registry,self.home));need(r.get('schema')=='static.toolshed.registry/v1' and isinstance(r.get('history'),list) and len(r['history'])<=1000,'Held registry schema')
  need(r.get('active') is None or isinstance(r['active'],str) and HEX.fullmatch(r['active']),'Held invalid active pointer')
  return r
 def check(self,rid):
  need(isinstance(rid,str) and HEX.fullmatch(rid),'Expected exact build ID')
  obj=self.objects/rid;need(obj.is_dir() and not obj.is_symlink(),'Built object missing')
  r=json.loads(regular(obj/'receipt.json',self.objects));need(r.get('schema')=='static.toolshed.build/v1','Unknown receipt')
  need(sha(canonical(r))==rid,'Build receipt changed')
  need(r.get('app')==APP and r.get('release') in self.releases,'Build not declared')
  rel=self.releases[r['release']]
  need(r.get('output_sha256')==rel['output_sha256'] and r.get('inputs')==rel['inputs'] and r.get('source_commit')==self.catalog['source_commit'] and r.get('runtime')==self.catalog['runtime'],'Receipt does not match pinned release')
  b=regular(obj/'index.html',self.objects);need(sha(b)==r['output_sha256'],'Installed bytes changed: held')
  return r,b
 def state(self):
  with self.locked():
   r=self.read();active=None
   if r['active']:
    try:
     received,_=self.check(r['active']);active={'id':r['active'],'release':received['release'],'state':'ready'}
    except ValueError as e:active={'id':r['active'],'state':'held','reason':str(e)}
   candidates=[]
   for path in sorted(self.objects.iterdir()):
    if HEX.fullmatch(path.name):
     try:
      rec,_=self.check(path.name);candidates.append({'id':path.name,'release':rec['release'],'state':'checked'})
     except (ValueError,OSError):candidates.append({'id':path.name,'state':'held'})
   return {'app':APP,'origin':ORIGIN,'active':active,'releases':{k:v['label'] for k,v in self.releases.items()},'builds':candidates,'history':r['history']}
 def prepare(self,release):
  need(release in self.releases,'No such pinned release')
  rel=self.releases[release]
  with self.locked():
   version=subprocess.check_output([str(self.node),'--version'],timeout=10,text=True).strip()
   runtime='node '+version;need(runtime==self.catalog['runtime'],'Node runtime does not match recipe lock')
   receipt={'schema':'static.toolshed.build/v1','app':APP,'release':release,'source_commit':self.catalog['source_commit'],'runtime':runtime,'inputs':rel['inputs'],'output_sha256':rel['output_sha256']}
   rid=sha(canonical(receipt));obj=self.objects/rid
   # Reverify all exact native inputs even when an earlier build exists.
   with tempfile.TemporaryDirectory(prefix='build-',dir=self.home) as temp:
    t=P(temp)
    for item in rel['inputs']:
     b=regular(self.source/item['source'],self.source);need(sha(b)==item['sha256'],'Source differs: '+item['source'])
     dest=t/item['path'];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
    cp=subprocess.run([str(self.node),'build.mjs'],cwd=t,env={'PATH':'/usr/local/bin:/usr/bin:/bin','HOME':str(t),'LANG':'C'},capture_output=True,timeout=60)
    need(cp.returncode==0,'Native build failed: '+cp.stderr.decode(errors='replace')[:500])
    b=regular(t/'WINDOWSEED.html',t);need(sha(b)==rel['output_sha256'],'Build differs from witnessed original')
    if obj.exists():self.check(rid)
    else:
     staging=P(tempfile.mkdtemp(prefix='.object-',dir=self.objects))
     try:
      atomic(staging/'index.html',b);atomic(staging/'receipt.json',canonical(receipt));os.rename(staging,obj)
      fd=os.open(self.objects,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
     finally:
      if staging.exists():shutil.rmtree(staging)
   return {'id':rid,'release':release,'output_sha256':rel['output_sha256'],'state':'checked','active_unchanged':self.read()['active']}
 def activate(self,rid,expected,confirm,rollback=False):
  need(confirm is True,'Explicit activation confirmation required')
  with self.locked():
   r=self.read();need(r['active']==expected,'Active version changed. Review again')
   rec,_=self.check(rid)
   if rollback:need(any(x['to']==rid for x in r['history']),'Not a formerly activated build')
   need(rid!=expected,'Already active')
   need(len(r['history'])<1000,'History limit; preserve history and stop')
   r['history'].append({'op':'rollback' if rollback else 'activate','from':expected,'to':rid,'release':rec['release']});r['active']=rid
   atomic(self.registry,canonical(r));return {'active':rid,'release':rec['release'],'previous':expected}
 def artifact(self):
  with self.locked():
   r=self.read();need(r['active'],'No app active. Open ToolShed first')
   return self.check(r['active'])[1]
def serve(shed):
 key=secrets.token_urlsafe(32)
 class Common(http.server.BaseHTTPRequestHandler):
  timeout=90
  def log_message(self,*_):pass
  def send(self,b,code=200,typ='text/html',csp="default-src 'none'"):
   if isinstance(b,dict):b=canonical(b);typ='application/json'
   self.send_response(code);self.send_header('Content-Type',typ+'; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store')
   self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',csp);self.send_header('Referrer-Policy','no-referrer');self.end_headers();self.wfile.write(b)
 class App(Common):
  def do_GET(self):
   if self.headers.get('Host')!='127.0.0.1:18767' or self.path!='/':return self.send(b'Unavailable',404)
   try:self.send(shed.artifact(),csp="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
   except (ValueError,OSError):self.send(b'App unavailable. Return to ToolShed and review its installation.',409)
 class Manager(Common):
  def do_GET(self):
   if self.headers.get('Host')!='127.0.0.1:18768' or self.path not in ('/','/manager.js'):return self.send(b'Unavailable',404)
   file='manager.html' if self.path=='/' else 'manager.js';self.send((BASE/file).read_bytes(),typ='text/html' if file.endswith('html') else 'text/javascript',csp="default-src 'none'; style-src 'unsafe-inline'; script-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
  def do_POST(self):
   if self.path!='/api' or self.headers.get('Host')!='127.0.0.1:18768' or self.headers.get('Origin')!=MANAGER or not secrets.compare_digest(self.headers.get('X-ToolShed-Key',''),key):return self.send({'error':'Local ToolShed session required'},403)
   try:
    n=int(self.headers.get('Content-Length','0'));need(0<n<=16000,'Invalid request size');a=json.loads(self.rfile.read(n));op=a.get('op')
    if op=='status':out=shed.state()
    elif op=='prepare':need(a.get('confirm') is True,'Choose to run this pinned build');out=shed.prepare(a['release'])
    elif op in ('activate','rollback'):out=shed.activate(a['id'],a.get('expected'),a.get('confirm'),op=='rollback')
    else:raise ValueError('Unknown request')
    self.send(out)
   except (KeyError,ValueError,OSError,subprocess.SubprocessError) as e:self.send({'error':str(e)[:300]},400)
 app=http.server.ThreadingHTTPServer(('127.0.0.1',18767),App);mgr=http.server.ThreadingHTTPServer(('127.0.0.1',18768),Manager)
 t=threading.Thread(target=app.serve_forever,daemon=True);t.start()
 print('TOOLSHED_URL='+MANAGER+'/#'+key,flush=True)
 try:mgr.serve_forever()
 finally:app.shutdown();app.server_close();mgr.server_close()
def main():
 os.umask(0o077);p=argparse.ArgumentParser();p.add_argument('--home',type=P,default=P.home()/'.static-toolshed');p.add_argument('--source',type=P,default=SOURCE);p.add_argument('--node',type=P,default=NODE);s=p.add_subparsers(dest='action',required=True)
 s.add_parser('status');s.add_parser('serve');b=s.add_parser('prepare');b.add_argument('release');b=s.add_parser('activate');b.add_argument('id');b.add_argument('--expected');b.add_argument('--confirm',action='store_true')
 a=p.parse_args();shed=Shed(a.home,a.source,a.node)
 if a.action=='serve':serve(shed)
 else:print(json.dumps(shed.state() if a.action=='status' else shed.prepare(a.release) if a.action=='prepare' else shed.activate(a.id,a.expected,a.confirm),indent=2))
if __name__=='__main__':main()
