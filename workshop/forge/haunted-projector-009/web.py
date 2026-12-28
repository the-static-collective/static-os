"""Ordinary local screening room, no remote models or automatic publication."""
import argparse,base64,hmac,json,secrets,threading,tempfile,webbrowser,subprocess
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path as P
from projector import *
def serve(proj,port,no_browser,memory):
 proj.mkdir(mode=0o700,parents=True,exist_ok=True);(proj/'versions').mkdir(exist_ok=True)
 key=secrets.token_urlsafe(24);base=f'http://127.0.0.1:{port}';mutex=threading.RLock()
 def dispatch(a):
  op=a.get('op')
  if op=='ping':return {'service':'haunted-projector-009'}
  if op=='status':
   rows=screening_rows(proj);reviews=[read_json(x) for x in sorted((proj/'verdicts').glob('*.json'))];return {'screenings':[{k:r[k] for k in ('generation','feature','witness','parent','film_sha256')} for r in rows],'reviews':reviews,'materials':(proj/'source-manifest.json').is_file(),'projection':memory_projection(proj)['projection'] if rows else None}
  if op=='restore':
   need(a.get('confirm') is True,'Confirm import');s=a['base64'];need(isinstance(s,str) and len(s)<MAX*2,'Bounded copy')
   with tempfile.TemporaryDirectory() as t:
    p=P(t)/'work.zip';p.write_bytes(base64.b64decode(s,validate=True))
    with zipfile.ZipFile(p) as z:schema=json.loads(z.read('manifest.json'))['schema']
    if schema==SCREEN:return {'restored':restore_screenings(p,proj,True)}
    if schema=='static.projector.materials/v1':return restore_materials(p,proj,True)
    raise ValueError('Unknown work copy')
  if op=='watch':
   g=a['generation'];need(type(g) is int and 0<=g<=4,'Choose a screening');r=next(x for x in screening_rows(proj) if x['generation']==g);return {'base64':base64.b64encode((proj/'versions'/f'gen-{g:03}.mp4').read_bytes()).decode(),'witness':r['witness']}
  if op=='export':
   g=a['generation'];need(a.get('confirm') is True and type(g) is int and 0<=g<=4,'Confirm save')
   with tempfile.TemporaryDirectory() as t:
    q=P(t)/'screening.zip';screening_pack(proj,q,[g]);return {'name':f'projector-screening-{g:03}.zip','base64':base64.b64encode(q.read_bytes()).decode()}
  if op=='review':return verdict(proj,a['generation'],a['disposition'],a['rating'],a['wouldReToast'],a.get('confirm'))
  if op=='keep-memory':
   need(memory is not None,'Choose a Static Memory Home at launch');return keep_memory(proj,memory,a.get('confirm'))
  raise ValueError('Unknown screening action')
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*a):pass
  def do_GET(self):
   if self.path!='/' or self.headers.get('Host')!=f'127.0.0.1:{port}':self.send_error(404);return
   data=(ROOT/'index.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; media-src blob:");self.end_headers();self.wfile.write(data)
  def do_POST(self):
   if self.path!='/api' or self.headers.get('Host')!=f'127.0.0.1:{port}' or self.headers.get('Origin')!=base or not hmac.compare_digest(self.headers.get('X-Projector-Key',''),key):self.send_error(403);return
   code=200
   try:
    n=int(self.headers.get('Content-Length',0));need(0<n<=MAX*2,'Bounded request');a=json.loads(self.rfile.read(n));need(isinstance(a,dict),'Typed request')
    with mutex:r=dispatch(a)
   except (ValueError,OSError,KeyError,TypeError,StopIteration,RuntimeError,zipfile.BadZipFile,subprocess.SubprocessError) as e:code=400;r={'error':str(e)[:400]}
   raw=json.dumps(r).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(raw)
 server=ThreadingHTTPServer(('127.0.0.1',port),Handler);url=base+'/#'+key;print('PROJECTOR_URL='+url,flush=True)
 if not no_browser:webbrowser.open(url)
 server.serve_forever()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--project',type=P,default=P.home()/'.haunted-projector');p.add_argument('--port',type=int,default=18776);p.add_argument('--no-browser',action='store_true');p.add_argument('--memory-home',type=P);a=p.parse_args();serve(a.project.resolve(),a.port,a.no_browser,a.memory_home)
