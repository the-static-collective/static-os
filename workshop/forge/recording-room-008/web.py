"""Loopback-only recording room; explicit local actions, no downloads."""
import argparse,base64,hmac,json,os,secrets,subprocess,sys,tempfile,threading,webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path as P
from recording import *
def serve(room,port,no_browser):
 key=secrets.token_urlsafe(24);base=f'http://127.0.0.1:{port}';mutex=threading.RLock()
 def encode(b):return base64.b64encode(b).decode()
 def decode(s):need(isinstance(s,str) and len(s)<128*1024**2,'Payload too big');return base64.b64decode(s,validate=True)
 def dispatch(a):
  op=a.get('op');sid=a.get('id')
  if op=='ping':return {'service':'recording-room-008'}
  if op=='status':
   tasks=[];sessions=[]
   for d in sorted(room.jobs.iterdir()):
    if ID.fullmatch(d.name):
     try:tasks.append(room.job(d.name))
     except (ValueError,OSError,KeyError):pass
   for d in sorted(room.sessions.iterdir()):
    if HEX.fullmatch(d.name):
     try:m=read_json(d/'session.json');sessions.append({'id':d.name,'title':m['title'],'revision':m['revision'],'tracks':m['tracks']})
     except (ValueError,OSError,KeyError):pass
   return {'custody':'REGISTERED' if (room.home/'local-custody.json').is_file() else 'HOLD','jobs':tasks[-100:],'sessions':sessions[-100:]}
  if op=='enroll':room.enroll(P(a['bin']),P(a['models']),a.get('confirm'));return {'enrolled':True}
  if op=='submit':return room.native_submit(a['parameters'],a.get('confirm'))
  if op=='run':
   need(a.get('confirm') is True and room.job(sid)['state']=='QUEUED','Confirm run')
   with (room.jobdir(sid)/'supervisor.log').open('ab') as f:subprocess.Popen([sys.executable,'-B',str(ROOT/'cli.py'),'--home',str(room.home),'run',sid,'--confirm'],stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
   return {'start_requested':True}
  if op=='reconcile':return room.reconcile(sid,a.get('confirm'))
  if op=='cancel':need(a.get('confirm') is True,'Confirm');return room.cancel(sid)
  if op=='dream-preview':
   j=room.job(sid);need(j['state']=='SUCCEEDED','Not rendered');b=(room.jobdir(sid)/'dream.wav').read_bytes();need(wav_info(b)[0]==j['audio'],'Audio mismatch');return {'base64':encode(b),'witness':j['audio']}
  if op=='restore':
   need(a.get('confirm') is True,'Confirm')
   with tempfile.TemporaryDirectory() as t:
    p=P(t)/'work.zip';p.write_bytes(decode(a['base64']));return restore_session(p,room,True)
  if op=='session':
   m,f,r=load_session(room,sid);scores={k:json.loads(v) for k,v in f.items() if k.endswith('-score.json')};return {'meta':m,'witness':r,'scores':scores}
  if op=='listen':
   m,f,r=load_session(room,sid);name=a.get('asset','mix.wav');need(name=='mix.wav' or name in m['assets'] and name.endswith('.wav'),'Selected audio')
   return {'base64':encode(f[name]),'witness':wav_info(f[name])[0]}
  if op=='export':
   need(a.get('confirm') is True,'Confirm')
   m,f,r=load_session(room,sid)
   with tempfile.TemporaryDirectory() as t:
    p=P(t)/'session.zip';export_session(m,f,p);return {'name':'recording-work-copy.zip','base64':encode(p.read_bytes())}
  if op=='arrange':return arrange_session(room,sid,a['tracks'],a.get('confirm'))
  if op=='create':
   need(a.get('confirm') is True,'Confirm new session');assets={};tracks=[];prov={'human_listening':'NOT_YET','publication':False}
   if a.get('score'):
    score=a['score'];assets['play-score.json']=canonical(score);assets['play.wav']=synth_score(score);tracks.append({'id':'play','kind':'PLAY_SYMBOLIC','asset':'play.wav','offset_frames':0,'gain_milli':300,'muted':False});prov['play']='symbolic score supplied locally; not a recorded act'
   if a.get('wav'):
    b=decode(a['wav']);wav_info(b);assets['recording.wav']=b;tracks.append({'id':'recording','kind':'PLAY_RECORDING','asset':'recording.wav','offset_frames':0,'gain_milli':300,'muted':False});prov['recording']='user selected WAV; authorship not independently established'
   if a.get('dream'):
    d=room.jobdir(a['dream']);j=room.job(a['dream']);need(j['state']=='SUCCEEDED','Dream held');b=(d/'dream.wav').read_bytes();need(wav_info(b)[0]==j['audio'],'Dream audio differs');assets['dream.wav']=b
    for x,y in [('state.json','dream-receipt.json'),('request0.json','dream-plan.json'),('request.json','dream-request.json'),('admission.json','dream-admission.json')]:assets[y]=(d/x).read_bytes()
    tracks.append({'id':'dream','kind':'DREAM_NATIVE','asset':'dream.wav','offset_frames':0,'gain_milli':400,'muted':False});prov['dream']='checked native ACE-Step local output'
   need(tracks,'Choose at least one contribution');m,f,r=new_session(a['title'],tracks,assets,prov);return save_local(room,m,f)
  if op=='edit-score':
   need(a.get('confirm') is True,'Confirm revision')
   m,f,r=load_session(room,sid);name=a['asset'];need(any(t['asset']==name and t['kind']=='PLAY_SYMBOLIC' for t in m['tracks']),'Choose symbolic track');sn=name.replace('.wav','-score.json');score=a['score']
   f.pop('mix.wav');f[sn]=canonical(score);f[name]=synth_score(score)
   # Old native score-derived receipts stay attached only to ancestor; not claims about edited child.
   for n in ['metacarp-receipt.json','phonography-receipt.json','static-live-packet.json','play.mid','answer.mid','band-receipt.json']:f.pop(n,None)
   prov={**m['provenance'],'edit':'Local score revision, native receipts remain in ancestor only','human_listening':'NOT_YET'}
   m,f,r=new_session(m['title'],m['tracks'],f,prov,sid,m['revision']+1);return save_local(room,m,f)
  raise ValueError('Unknown action')
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*args):pass
  def do_GET(self):
   if self.headers.get('Host')!=f'127.0.0.1:{port}' or self.path!='/':self.send_error(404);return
   data=(ROOT/'index.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; media-src blob:; object-src 'none'");self.end_headers();self.wfile.write(data)
  def do_POST(self):
   if self.path!='/api' or self.headers.get('Host')!=f'127.0.0.1:{port}' or self.headers.get('Origin')!=base or not hmac.compare_digest(self.headers.get('X-Recording-Key',''),key):self.send_error(403);return
   try:
    n=int(self.headers.get('Content-Length',0));need(0<n<=128*1024**2,'Bounded request')
    data=json.loads(self.rfile.read(n));need(isinstance(data,dict),'Typed request')
    with mutex:r=dispatch(data)
    code=200
   except (ValueError,OSError,KeyError,TypeError,RuntimeError,wave.Error,zipfile.BadZipFile,subprocess.SubprocessError) as e:r={'error':str(e)[:400]};code=400
   raw=json.dumps(r).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(raw)
 server=ThreadingHTTPServer(('127.0.0.1',port),Handler);url=base+'/#'+key;print('RECORDING_ROOM_URL='+url,flush=True)
 if not no_browser:webbrowser.open(url)
 server.serve_forever()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--home',type=P,default=P.home()/'.static-recording-room');p.add_argument('--port',type=int,default=18775);p.add_argument('--no-browser',action='store_true');a=p.parse_args();serve(Room(a.home),a.port,a.no_browser)
