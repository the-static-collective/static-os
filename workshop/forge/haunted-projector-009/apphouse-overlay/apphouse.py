#!/usr/bin/env python3
"""Apphouse 006: one local catalog, bounded app-specific management, no remote installer."""
import argparse,contextlib,hashlib,http.server,json,os,pathlib,re,secrets,shutil,subprocess,sys,tempfile,threading,urllib.request,urllib.error,webbrowser,zipfile,base64
P=pathlib.Path;HERE=P(__file__).resolve().parent;MANAGER='http://127.0.0.1:18766';HEX=re.compile(r'[a-f0-9]{64}\Z')
def need(b,msg):
 if not b:raise ValueError(msg)
def canonical(d):return json.dumps(d,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def sha(data):return hashlib.sha256(data).hexdigest()
def filehash(p,max_bytes=512*1024**2):
 need(p.is_file() and not p.is_symlink() and p.stat().st_size<=max_bytes,'Choose a regular bounded local file.')
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def regular(p,b):
 need(p.is_file() and p.resolve().is_relative_to(b.resolve()) and not any(q.is_symlink() for q in (p,*[x for x in p.parents if x.is_relative_to(b)])),'Unsafe package path');need(p.stat().st_size<=2*1024**2,'Package file too large');return p.read_bytes()
def atomic(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 fd,n=tempfile.mkstemp(dir=p.parent,prefix='.write-')
 try:
  with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
  os.replace(n,p)
 finally:
  if os.path.exists(n):os.unlink(n)
def source_path(raw):
 need(isinstance(raw,str) and len(raw)<4096,'Choose a local file path.')
 p=P(raw).expanduser();need(p.is_absolute() and not str(p).startswith(('//','\\\\','/dev/','/proc/','/sys/')),'Choose an absolute local path, not a device/network path.')
 for q in (p,*p.parents):
  need(not q.is_symlink(),'Linked path held. Choose the real file.')
 return p
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None
LOCAL=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect)
def tower_ready(active):
 """Adapt actual HUMKIN open-tower.ps1 registry selection without launching/starting a station."""
 if not active.is_dir():return None
 for f in sorted(active.glob('*.json'),key=lambda p:(p.stem!='station-one',p.name))[:32]:
  try:
   v=json.loads(regular(f,active));port=v.get('port');token=v.get('token')
   if type(port)!=int or not 1<=port<=65535 or not isinstance(token,str) or not 1<=len(token)<=4096:continue
   url=f'http://127.0.0.1:{port}/'
   with LOCAL.open(urllib.request.Request(url+'state?summary=1',headers={'X-Station-Control':token}),timeout=2) as r:
    need(r.status==200,'not ready');data=r.read(65537);need(len(data)<=65536,'summary too large');json.loads(data)
   return {'url':url,'station':f.stem,'status':'running'}
  except (OSError,ValueError,TypeError,KeyError):continue
 return None
def image_foundry_url():
 log=P(os.environ.get('STATIC_IMAGE_FOUNDRY_LOG',str(P.home()/'.static-home/image-foundry.log')))
 try:
  need(log.is_file() and not log.is_symlink() and log.stat().st_size<1000000,'Image desk unavailable')
  matches=re.findall(r'^IMAGE_FOUNDRY_URL=http://127\.0\.0\.1:18774/#([A-Za-z0-9_-]{20,100})$',log.read_text(),re.M)
  need(matches,'Image desk session missing')
  req=urllib.request.Request('http://127.0.0.1:18774/api',data=b'{"op":"ping"}',headers={'Content-Type':'application/json','Origin':'http://127.0.0.1:18774','X-Image-Key':matches[-1]})
  with LOCAL.open(req,timeout=2) as r:need(json.load(r).get('service')=='image-foundry-007','Wrong image service')
  return 'http://127.0.0.1:18774/#'+matches[-1]
 except (OSError,ValueError,KeyError):return None
def recording_room_url():
 log=P(os.environ.get('STATIC_RECORDING_ROOM_LOG',str(P.home()/'.static-home/recording-room.log')))
 try:
  need(log.is_file() and not log.is_symlink() and log.stat().st_size<1000000,'Recording desk unavailable')
  matches=re.findall(r'^RECORDING_ROOM_URL=http://127\.0\.0\.1:18775/#([A-Za-z0-9_-]{20,100})$',log.read_text(),re.M)
  need(matches,'Recording desk session missing')
  req=urllib.request.Request('http://127.0.0.1:18775/api',data=b'{"op":"ping"}',headers={'Content-Type':'application/json','Origin':'http://127.0.0.1:18775','X-Recording-Key':matches[-1]})
  with LOCAL.open(req,timeout=2) as r:need(json.load(r).get('service')=='recording-room-008','Wrong recording service')
  return 'http://127.0.0.1:18775/#'+matches[-1]
 except (OSError,ValueError,KeyError):return None
def projector_url():
 log=P(os.environ.get('STATIC_PROJECTOR_LOG',str(P.home()/'.static-home/projector.log')))
 try:
  need(log.is_file() and not log.is_symlink() and log.stat().st_size<1000000,'Projector desk unavailable')
  matches=re.findall(r'^PROJECTOR_URL=http://127\.0\.0\.1:18776/#([A-Za-z0-9_-]{20,100})$',log.read_text(),re.M)
  need(matches,'Projector desk session missing')
  req=urllib.request.Request('http://127.0.0.1:18776/api',data=b'{"op":"ping"}',headers={'Content-Type':'application/json','Origin':'http://127.0.0.1:18776','X-Projector-Key':matches[-1]})
  with LOCAL.open(req,timeout=2) as r:need(json.load(r).get('service')=='haunted-projector-009','Wrong projector service')
  return 'http://127.0.0.1:18776/#'+matches[-1]
 except (OSError,ValueError,KeyError):return None
class ToolShed:
 def __init__(self,log):self.log=log
 def call(self,op,**args):
  need(self.log.is_file() and not self.log.is_symlink(),'Native ToolShed service unavailable.')
  need(self.log.stat().st_size<1000000,'ToolShed log exceeds limit.')
  matches=re.findall(r'^TOOLSHED_URL=http://127\.0\.0\.1:18768/#([A-Za-z0-9_-]{20,100})$',self.log.read_text(),re.M)
  need(matches,'ToolShed session unavailable.')
  req=urllib.request.Request('http://127.0.0.1:18768/api',data=canonical({'op':op,**args}),headers={'Content-Type':'application/json','Origin':'http://127.0.0.1:18768','X-ToolShed-Key':matches[-1]})
  try:
   with LOCAL.open(req,timeout=110) as r:return json.load(r)
  except urllib.error.HTTPError as e:
   try:msg=json.load(e).get('error','ToolShed held')
   except Exception:msg='ToolShed held'
   raise ValueError(msg)
class Apphouse:
 def __init__(self,home,platform=None,toolshed_log=None,tower_active=None):
  self.home=P(home).absolute();self.home.mkdir(mode=0o700,parents=True,exist_ok=True);need(not self.home.is_symlink(),'Unsafe local shelf.')
  self.catalog=json.loads((HERE/'catalog.json').read_text());self.apps={x['id']:x for x in self.catalog['apps']};self.registry=self.home/'shelf.json';self.objects=self.home/'objects';self.objects.mkdir(exist_ok=True);need(not self.objects.is_symlink(),'Unsafe object shelf.')
  self.lock=threading.RLock();self.platform=platform or ('windows' if os.name=='nt' else 'static-os' if P('/static-home-marker').exists() else 'desktop')
  self.shed=ToolShed(P(toolshed_log or P.home()/'.static-home/toolshed.log')) if self.platform=='static-os' else None
  self.tower_active=P(tower_active) if tower_active else P(os.environ.get('LOCALAPPDATA',str(P.home()/'.local/share')))/'HUMKIN/Tower/active'
 def read(self):
  if not self.registry.exists():return {'schema':'static.apphouse.local/v1','active':{},'history':[],'launchers':{},'work':[]}
  r=json.loads(regular(self.registry,self.home));need(r.get('schema')=='static.apphouse.local/v1' and isinstance(r.get('active'),dict) and isinstance(r.get('history'),list) and isinstance(r.get('launchers'),dict) and isinstance(r.get('work'),list) and len(r['history'])<=1000,'Invalid shelf registry')
  return r
 def put(self,r):atomic(self.registry,canonical(r))
 def spec(self,app,release):
  need(app in self.catalog['managed'] and release in self.catalog['managed'][app],'No pinned release for this app')
  return self.catalog['managed'][app][release]
 def record(self,app,release):
  s=self.spec(app,release);return {'schema':'static.apphouse.install/v1','app':app,'release':release,'files':s['files'],'native_receipt':s.get('native_receipt')}
 def check(self,app,rid):
  need(isinstance(rid,str) and HEX.fullmatch(rid),'Exact checked install ID needed.')
  q=self.objects/rid;need(q.is_dir() and not q.is_symlink(),'Checked object missing.')
  raw=regular(q/'receipt.json',q);r=json.loads(raw);need(sha(canonical(r))==rid and r==self.record(app,r['release']),'Object receipt differs from catalog.')
  need({x.name for x in q.iterdir()}==set(r['files'])|{'receipt.json'},'Unexpected installed files.')
  for n,h in r['files'].items():need(sha(regular(q/n,q))==h,'Installed bytes changed; held.')
  return r
 def prepare(self,app,release,confirmed,rebuild=False,source=None):
  need(confirmed is True,'Explicit build/installation confirmation required.')
  with self.lock:
   s=self.spec(app,release);r=self.record(app,release);rid=sha(canonical(r));src=HERE/'portable'/s['folder']
   if rebuild:
    need(app=='windowseed','Only Windowseed has a native source build adapter here.')
    root=P(source).absolute() if source else HERE/'windowseed-source'
    lock=json.loads((HERE/'windowseed-native-catalog.json').read_text());rel=lock['apps']['windowseed']['releases'][release]
    node=shutil.which('node');need(node and subprocess.check_output([node,'--version'],text=True,timeout=10).strip()=='v24.24.0','Pinned Node v24.24.0 is needed for rebuild; use checked install instead.')
    with tempfile.TemporaryDirectory() as t:
     t=P(t)
     for row in rel['inputs']:
      raw=regular(root/row['source'],root);need(sha(raw)==row['sha256'],'Native source differs.')
      dst=t/row['path'];dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw)
     env={'PATH':os.environ.get('PATH',''),'HOME':str(t),'USERPROFILE':str(t),'LANG':'C'}
     if os.name=='nt':
      for k in ('SYSTEMROOT','WINDIR','COMSPEC','TEMP','TMP'):
       if k in os.environ:env[k]=os.environ[k]
     subprocess.run([node,'build.mjs'],cwd=t,env=env,check=True,timeout=60,capture_output=True)
     data={'index.html':regular(t/'WINDOWSEED.html',t)}
   else:data={n:regular(src/n,src) for n in s['files']}
   need(set(data)==set(s['files']) and all(sha(b)==s['files'][n] for n,b in data.items()),'Pinned output differs.')
   if not (self.objects/rid).exists():
    tmp=P(tempfile.mkdtemp(prefix='.candidate-',dir=self.objects))
    try:
     for n,b in data.items():(tmp/n).write_bytes(b)
     (tmp/'receipt.json').write_bytes(canonical(r));tmp.rename(self.objects/rid)
    finally:
     if tmp.exists():shutil.rmtree(tmp)
   self.check(app,rid);return {'id':rid,'release':release,'active_unchanged':self.read()['active'].get(app),'state':'checked','method':'native rebuild' if rebuild else 'checked install'}
 def activate(self,app,rid,expected,confirmed,rollback=False):
  need(confirmed is True,'Explicit activation required.')
  with self.lock:
   r=self.read();need(r['active'].get(app)==expected,'Active changed; review again.')
   rec=self.check(app,rid);need(expected!=rid,'Already active.')
   if rollback:need(any(e['to']==rid and e['app']==app for e in r['history']),'Not previously activated.')
   need(len(r['history'])<1000,'Keep history; limit reached.')
   r['history'].append({'app':app,'from':expected,'to':rid,'release':rec['release'],'op':'rollback' if rollback else 'activate'});r['active'][app]=rid;self.put(r);return {'release':rec['release'],'id':rid}
 def artifact(self,app,path):
  with self.lock:
   rid=self.read()['active'].get(app);need(rid,'App is not installed and activated yet.')
   r=self.check(app,rid);name='index.html' if path=='/' else path[1:];need(name in r['files'],'Unknown app asset')
   return regular(self.objects/rid/name,self.objects/rid)
 def register(self,app,raw,confirmed):
  need(app in self.apps and self.apps[app]['platform'].get('windows') in ('local-launcher','tower'),'No local launcher adapter for this app.')
  need(confirmed is True,'Confirm this exact local launcher.')
  p=source_path(raw);suffix=p.suffix.lower();need(suffix in ('.exe','.bat','.cmd','.html','.htm'),'Select an existing EXE, BAT, CMD or standalone HTML. No arbitrary arguments.')
  h=filehash(p);r=self.read();r['launchers'][app]={'path':str(p),'sha256':h};self.put(r);return {'name':p.name,'sha256':h,'scope':'launcher bytes only; not a full dependency or installer verification'}
 def open_registered(self,app,confirmed):
  need(confirmed is True,'Confirm opening the registered local launcher.')
  v=self.read()['launchers'].get(app);need(v,'No registered launcher.');p=source_path(v['path']);need(filehash(p)==v['sha256'],'Launcher changed; review and register again.')
  if p.suffix.lower() in ('.html','.htm'):webbrowser.open(p.as_uri());return {'opened':p.name}
  need(os.name=='nt','Windows launcher cannot run on this OS.')
  # Local explicit association; no shell strings, auto-discovery or supplied arguments.
  os.startfile(str(p));return {'opened':p.name}
 def save_work(self,app,name,encoded,confirmed):
  need(confirmed is True and app in self.apps,'Confirm selected exported work.')
  need(isinstance(name,str) and 0<len(name)<=128 and P(name).name==name and not re.search(r'[\\/:\x00-\x1f]',name),'Unsafe export filename')
  need(isinstance(encoded,str) and len(encoded)<=24*1024**2,'Use a smaller native export (up to 16 MiB).')
  data=base64.b64decode(encoded,validate=True);need(0<len(data)<=16*1024**2,'Export exceeds limit or is empty.')
  digest=sha(data);dest=self.home/'work'/app/(digest+'-'+name);dest.parent.mkdir(parents=True,exist_ok=True)
  if dest.exists():need(filehash(dest)==digest,'Saved work bytes changed')
  else:
   with dest.open('xb') as f:f.write(data)
  r=self.read();entry={'app':app,'name':name,'sha256':digest,'bytes':len(data)}
  if entry not in r['work']:need(len(r['work'])<300,'Work index full.');r['work'].append(entry);self.put(r)
  return entry
 def work_file(self,app,digest,name):
  need(app in self.apps and isinstance(digest,str) and HEX.fullmatch(digest) and isinstance(name,str) and P(name).name==name and not re.search(r'[\\/:\x00-\x1f]',name),'Invalid work reference.')
  entry=next((x for x in self.read()['work'] if x['app']==app and x['sha256']==digest and x['name']==name),None);need(entry,'No selected saved work.')
  p=self.home/'work'/app/(digest+'-'+name);need(filehash(p,16*1024**2)==digest,'Saved work changed.')
  return base64.b64encode(p.read_bytes()).decode()
 def status(self):
  r=self.read();states={};native={};rooms={};held=None
  if self.shed:
   try:native=self.shed.call('status');rooms=self.shed.call('rooms_status')['rooms']
   except (ValueError,OSError,KeyError) as e:held=str(e)
  for app,d in self.apps.items():
   kind=d['platform'].get('windows' if self.platform=='desktop' else self.platform,'desktop-only');s={'kind':kind,'state':'available','active':None,'builds':[],'work':[x for x in r['work'] if x['app']==app]}
   if self.shed and kind=='toolshed':
    s.update(active=native.get('active'),builds=native.get('builds',[]),releases=list(native.get('releases',{})),state='held' if held else 'ready' if native.get('active',{}) and native['active'].get('state')=='ready' else 'available')
   elif self.shed and kind=='room':
    x=rooms.get(app,{});s.update(active=x.get('active'),builds=x.get('builds',[]),state=x.get('state','held' if held else 'available'),releases=['001'])
   elif kind=='portable':
    s['releases']=list(self.catalog['managed'][app]);rid=r['active'].get(app)
    if rid:
     try:rec=self.check(app,rid);s.update(state='ready',active={'id':rid,'release':rec['release']})
     except (ValueError,OSError,KeyError):s['state']='held'
    for q in self.objects.iterdir():
     if HEX.fullmatch(q.name):
      try:v=self.check(app,q.name);s['builds'].append({'id':q.name,'release':v['release'],'state':'checked'})
      except (OSError,ValueError,KeyError):pass
   elif kind=='local-launcher' or kind=='tower':
    v=r['launchers'].get(app)
    if v:
     try:s['state']='ready' if filehash(source_path(v['path']))==v['sha256'] else 'held';s['launcher']=P(v['path']).name
     except (ValueError,OSError,KeyError):s['state']='held'
    else:s['state']='unregistered'
   elif kind in ('desktop-only','mobile-only','source-only'):s['state']='held'
   elif kind=='image-foundry':s['state']='ready' if image_foundry_url() else 'held'
   elif kind=='recording-room':s['state']='ready' if recording_room_url() else 'held'
   elif kind=='projector':s['state']='ready' if projector_url() else 'held'
   elif kind=='home':s['state']='ready' if self.shed and not held else 'held'
   states[app]=s
  return {'platform':self.platform,'apps':states,'native_held':held}
 def dispatch(self,a):
  with self.lock:
   op=a.get('op');app=a.get('app')
   if op=='ping':return {'platform':self.platform}
   if op=='status':return self.status()
   need(app in self.apps,'Unknown app')
   kind=self.apps[app]['platform'].get('windows' if self.platform=='desktop' else self.platform)
   if op in ('prepare','activate','rollback') and self.shed and kind in ('toolshed','room'):
    need(a.get('confirm') is True,'Explicit native action required.')
    if kind=='toolshed':
     if op=='prepare':return self.shed.call('prepare',release=a['release'],confirm=True)
     return self.shed.call(op,id=a['id'],expected=a.get('expected'),confirm=True)
    if op=='prepare':return self.shed.call('room_prepare',app=app,confirm=True)
    need(op=='activate','Room rollback not available in this native release.')
    return self.shed.call('room_activate',app=app,id=a['id'],expected=a.get('expected'),confirm=True)
   if op=='prepare':need(kind=='portable','Only pinned compatible packages can install.');return self.prepare(app,a['release'],a.get('confirm'),a.get('rebuild') is True)
   if op in ('activate','rollback'):need(kind=='portable','Not a portable package.');return self.activate(app,a['id'],a.get('expected'),a.get('confirm'),op=='rollback')
   if op=='register':need(kind in ('local-launcher','tower'),'No compatible local launcher on this device.');return self.register(app,a['path'],a.get('confirm'))
   if op=='save-work':return self.save_work(app,a['name'],a['base64'],a.get('confirm'))
   if op=='get-work':return {'base64':self.work_file(app,a['sha256'],a['name']),'name':a['name']}
   if op=='open':
    if self.shed and kind=='toolshed':need(self.shed.call('status')['active']['state']=='ready','Native Windowseed held');return {'url':'http://127.0.0.1:18767/'}
    if self.shed and kind=='room':
     x=self.shed.call('rooms_status')['rooms'][app];need(x['state']=='ready','Native room held');return {'url':x['launch_url']}
    if kind=='image-foundry':
     url=image_foundry_url();need(url,'Image Foundry desk held');return {'url':url}
    if kind=='recording-room':
     url=recording_room_url();need(url,'Recording Room held');return {'url':url}
    if kind=='projector':
     url=projector_url();need(url,'Projector desk held');return {'url':url}
    if kind=='home':return {'url':'http://127.0.0.1:18765/'}
    if kind=='portable':
     self.check(app,self.read()['active'].get(app));return {'url':f"http://127.0.0.1:{self.spec(app,self.check(app,self.read()['active'][app])['release'])['port']}/"}
    if kind=='tower':
     x=tower_ready(self.tower_active)
     if x:return x
     need(app in self.read()['launchers'],'No running Tower found. Start your existing station manually or register its launcher.');return self.open_registered(app,a.get('confirm'))
    if kind=='local-launcher':return self.open_registered(app,a.get('confirm'))
    if kind=='web':return {'url':self.apps[app]['web']}
   raise ValueError('This action is not supported on this device.')
def serve(desk,open_browser=True):
 key=secrets.token_urlsafe(32)
 class Base(http.server.BaseHTTPRequestHandler):
  def log_message(self,*_):pass
  def send(self,data,status=200,typ='application/json',csp="default-src 'none'"):
   if not isinstance(data,bytes):data=canonical(data)
   self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('Content-Security-Policy',csp);self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.end_headers();self.wfile.write(data)
 class Manager(Base):
  def do_GET(self):
   if self.headers.get('Host')!='127.0.0.1:18766' or self.path!='/':return self.send({'error':'Unavailable'},404)
   self.send((HERE/'index.html').read_bytes(),typ='text/html; charset=utf-8',csp="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src data: blob:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
  def do_POST(self):
   if self.path!='/api' or self.headers.get('Host')!='127.0.0.1:18766' or self.headers.get('Origin')!=MANAGER or not secrets.compare_digest(self.headers.get('X-Apphouse-Key',''),key):return self.send({'error':'Local session required'},403)
   try:
    n=int(self.headers.get('Content-Length','0'));need(0<n<=25*1024**2,'Request too large.');self.send(desk.dispatch(json.loads(self.rfile.read(n))))
   except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:self.send({'error':str(e)[:450]},400)
 def handler(app,port):
  class App(Base):
   def do_GET(self):
    if self.headers.get('Host')!=f'127.0.0.1:{port}':return self.send({'error':'Unavailable'},404)
    try:
     ext=P(self.path).suffix;typ={'':'text/html; charset=utf-8','.html':'text/html; charset=utf-8','.svg':'image/svg+xml','.webmanifest':'application/manifest+json','.js':'text/javascript'}.get(ext,'application/octet-stream')
     self.send(desk.artifact(app,self.path),typ=typ,csp="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data: blob:; manifest-src 'self'; media-src data: blob:; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
    except (ValueError,OSError,KeyError):self.send(b'App held or not installed.',409,'text/plain')
  return App
 servers=[]
 try:
  for app,port in [('windowseed',18767),('goatnote',18773)]:
   if app=='windowseed' and desk.shed:continue
   s=http.server.ThreadingHTTPServer(('127.0.0.1',port),handler(app,port));servers.append(s);threading.Thread(target=s.serve_forever,daemon=True).start()
  mgr=http.server.ThreadingHTTPServer(('127.0.0.1',18766),Manager)
  url=MANAGER+'/#'+key;print('APPHOUSE_URL='+url,flush=True)
  if open_browser:webbrowser.open(url)
  mgr.serve_forever()
 finally:
  for s in servers:s.shutdown();s.server_close()
def main():
 p=argparse.ArgumentParser();p.add_argument('--home',type=P,default=P.home()/'.static-apphouse');p.add_argument('--toolshed-log',type=P);p.add_argument('--no-browser',action='store_true');a=p.parse_args();serve(Apphouse(a.home,platform='static-os' if a.toolshed_log else None,toolshed_log=a.toolshed_log),not a.no_browser)
if __name__=='__main__':main()
