#!/usr/bin/env python3
"""Local Image Foundry door: explicit queue, one bounded worker, and generated material return."""
import argparse,base64,contextlib,http.server,json,os,pathlib,re,secrets,subprocess,sys,tempfile,threading,urllib.parse,webbrowser
from image_foundry import Store,ROOT,canonical,need,validate,read_json,witness,HEX,sha,regular
from cli import native_submit
P=pathlib.Path;ORIGIN='http://127.0.0.1:18774'
def serve(store,open_browser=True,memory=None):
 key=secrets.token_urlsafe(32);mutex=threading.RLock()
 class Handler(http.server.BaseHTTPRequestHandler):
  timeout=180
  def log_message(self,*_):pass
  def respond(self,data,code=200,typ='application/json'):
   if not isinstance(data,bytes):data=canonical(data)
   self.send_response(code);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src data: blob:; base-uri 'none'; frame-ancestors 'none'; form-action 'none'");self.end_headers();self.wfile.write(data)
  def do_GET(self):
   if self.headers.get('Host')!='127.0.0.1:18774' or self.path!='/':return self.respond({'error':'Unavailable'},404)
   self.respond((ROOT/'index.html').read_bytes(),typ='text/html; charset=utf-8')
  def do_POST(self):
   if self.path!='/api' or self.headers.get('Host')!='127.0.0.1:18774' or self.headers.get('Origin')!=ORIGIN or not secrets.compare_digest(self.headers.get('X-Image-Key',''),key):return self.respond({'error':'Local session required'},403)
   try:
    n=int(self.headers.get('Content-Length','0'));need(0<n<=30*1024**2,'Request exceeds bound')
    a=json.loads(self.rfile.read(n));need(isinstance(a,dict),'Typed request required')
    with mutex:out=dispatch(a)
    self.respond(out)
   except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:self.respond({'error':str(e)[:450]},400)
 def dispatch(a):
  op=a.get('op');jid=a.get('id')
  if op=='ping':return {'service':'image-foundry-007'}
  if op=='status':
   s=store.status();returns=[]
   for d in sorted(store.returns.iterdir()):
    if d.is_dir() and HEX.fullmatch(d.name):
     try:
      rec=read_json(d/'result.json');need(sha(canonical(rec))==d.name,'Return digest changed')
      returns.append({'id':d.name,'width':rec['witness']['width'],'height':rec['witness']['height'],'sha256':rec['witness']['sha256'],'kept':(store.generated/d.name/'material.json').is_file()})
     except (ValueError,OSError,KeyError):pass
   s['returns']=returns[:100];s['active_engine']=store.engine_registry()['active'];return s
  if op=='submit':return native_submit(store,a['parameters'],a.get('confirm'))
  if op=='engine-prepare':return store.prepare_engine(a['path'],a.get('confirm'))
  if op=='engine-activate':return store.activate_engine(a['id'],a.get('expected'),a.get('confirm'))
  if op=='model-enroll':return store.enroll_model(a['path'],a.get('confirm'))
  if op=='run':
   need(a.get('confirm') is True and store.job(jid)['state']=='QUEUED','Choose a queued job explicitly')
   log=store.jobdir(jid)/'supervisor.log'
   with log.open('ab') as f:subprocess.Popen([sys.executable,'-B',str(ROOT/'cli.py'),'--home',str(store.home),'--lock',str(store.lock_path),'run',jid,'--confirm'],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
   return {'id':jid,'start_requested':True,'note':'Worker owns execution lease; refresh to observe actual state'}
  if op=='cancel':need(a.get('confirm') is True,'Confirm cancellation');return store.cancel(jid)
  if op=='reconcile':return store.reconcile(jid,a.get('confirm'))
  if op=='preview':
   r,p=store.result(jid);return {'base64':base64.b64encode(p.read_bytes()).decode(),'witness':r['witness'],'kind':'generated, not original photography'}
  if op=='return-preview':
   need(isinstance(jid,str) and HEX.fullmatch(jid),'Invalid return')
   r=read_json(store.returns/jid/'result.json');need(sha(canonical(r))==jid,'Return receipt changed')
   p=store.returns/jid/'output.png';need(witness(p,r['parameters']['width'],r['parameters']['height'])==r['witness'],'Return image changed')
   return {'base64':base64.b64encode(p.read_bytes()).decode(),'witness':r['witness'],'kind':'generated, not original photography'}
  if op=='export':
   with tempfile.TemporaryDirectory() as t:
    p=P(t)/'image-work.zip';store.export(jid,p,a.get('confirm'));return {'name':'image-foundry-work.zip','base64':base64.b64encode(p.read_bytes()).decode()}
  if op=='restore':
   need(a.get('confirm') is True,'Choose work copy');raw=base64.b64decode(a['base64'],validate=True);need(len(raw)<=20*1024**2,'Work copy too large')
   with tempfile.TemporaryDirectory() as t:
    p=P(t)/'work.zip';p.write_bytes(raw);return store.restore(p,True)
  if op=='receive':return store.receive_generated(jid,a.get('confirm'),memory)
  if op=='receive-job':
   need(a.get('confirm') is True,'Keep this generated material explicitly');rec,_=store.result(jid);rid=sha(canonical(rec))
   if not (store.returns/rid).exists():
    with tempfile.TemporaryDirectory() as t:
     p=P(t)/'work.zip';store.export(jid,p,True);store.restore(p,True)
   return store.receive_generated(rid,True,memory)
  raise ValueError('Unknown image action')
 server=http.server.ThreadingHTTPServer(('127.0.0.1',18774),Handler)
 print('IMAGE_FOUNDRY_URL='+ORIGIN+'/#'+key,flush=True)
 if open_browser:webbrowser.open(ORIGIN+'/#'+key)
 server.serve_forever()
def main():
 p=argparse.ArgumentParser();p.add_argument('--home',type=P,default=P.home()/'.static-image-foundry');p.add_argument('--lock',type=P);p.add_argument('--memory-home',type=P);p.add_argument('--no-browser',action='store_true');a=p.parse_args()
 if a.memory_home:sys.path.insert(0,os.environ.get('STATIC_MEMORY_SOURCE','/opt/static-os/source/workshop/offline'))
 serve(Store(a.home,a.lock),not a.no_browser,a.memory_home)
if __name__=='__main__':main()
