#!/usr/bin/env python3
"""Bounded local runtime for independently admitted native instruments."""
import argparse,base64,hashlib,http.server,io,json,os,pathlib,re,secrets,sqlite3,sys,tempfile,threading,time
from contextlib import closing
from types import SimpleNamespace as NS
P=pathlib.Path;ROOT=P(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'donors/compost'))
APP_RESEARCH='research-004'
PORTS={'first-light':18770,'folder-check':18771,'research':18772}
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def checked_file(p,root):
 need(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root.resolve()),'Held file path')
 return p.read_bytes()
def verify_object():
 manifest=json.loads(checked_file(ROOT/'room-receipt.json',ROOT))
 if re.fullmatch('[a-f0-9]{64}',ROOT.name):need(sha(canonical(manifest))==ROOT.name,'Receipt pointer changed')
 for row in manifest['files']:
  b=checked_file(ROOT/row['path'],ROOT);need(len(b)==row['bytes'] and sha(b)==row['sha256'],'Installed instrument changed: '+row['path'])
 return manifest
class ResearchDesk:
 def __init__(self,home,store,workshop_db):
  self.home=P(home);self.store=P(store);self.workshop_db=P(workshop_db)
  from static_memory import MemoryHome
  self.mem=MemoryHome(home);self.tokens={};self.pending={};self.lock=threading.Lock()
 def check_selected(self,value):
  need(isinstance(value,str) and len(value)<=4096,'Choose a local JSON source')
  p=P(value).expanduser();need(p.is_absolute() and p.suffix.lower() in ('.json','.jsonl'),'Choose an absolute JSON or JSONL file; large export ZIPs belong to Workshop')
  need(p.is_file() and not any(x.is_symlink() for x in (p,*p.parents)),'Choose an ordinary unlinked file')
  st=p.stat();need(0<st.st_size<=32*1024**2,'This small-import desk holds sources above 32 MiB; use the full archive importer')
  return p, (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)
 def search(self,a):
  import compost,circulation
  q=a.get('query');need(isinstance(q,str) and 0<len(q.strip())<=300,'Enter short search terms')
  scope=a.get('scope');need(scope in ('local','workshop'),'Choose an index')
  p=self.store/'compost.sqlite3' if scope=='local' else self.workshop_db
  if not p.is_file():return {'state':'missing','items':[],'note':'No index in this scope yet; import a source or open the other index'}
  need(not p.is_symlink(),'Held linked index')
  with closing(sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True,timeout=5)) as db:
   db.row_factory=sqlite3.Row;start=time.monotonic();db.set_progress_handler(lambda:int(time.monotonic()-start>8),10000);items=[]
   for row in compost.search(db,q,limit=24):
    if row['flag']:continue
    try:ref=circulation.snapshot(db,row['occurrence'])
    except ValueError:continue
    items.append({'ref':ref,'title':row['title'],'role':row['role'],'excerpt':row['preview'],'status':'historical source excerpt; not independently verified'})
    if len(items)>=8:break
  result={'schema':'static.research.report/v1','query':q,'scope':scope,'state':'ready','items':items,'coverage':'bounded keyword search; not proof of absence'}
  result['sha256']=sha(canonical(result));self.pending.clear();self.pending[result['sha256']]=result
  return result
 def dispatch(self,op,a):
  import compost
  with self.lock:
   if op=='status':return {'local_index':(self.store/'compost.sqlite3').is_file(),'workshop_index':self.workshop_db.is_file(),'returns':[r for r in self.mem.rows(APP_RESEARCH,limit=100) if r['app']==APP_RESEARCH]}
   if op=='preview':
    p,sig=self.check_selected(a.get('path'));token=secrets.token_hex(20);self.tokens={token:(p,sig,time.monotonic())}
    return {'token':token,'filename':p.name,'bytes':sig[2],'scope':'metadata only; selected source alone'}
   if op=='import':
    need(a.get('confirmed') is True,'Explicitly approve indexing the selected file')
    r=self.tokens.pop(a.get('token'),None);need(r and time.monotonic()-r[2]<600,'Preview expired or already used')
    p,sig=self.check_selected(str(r[0]));need(sig==r[1],'Source changed since preview')
    need(not self.store.is_symlink(),'Held linked research store')
    with closing(compost.connect(self.store)) as db:return compost.ingest(db,p,progress=lambda _:None)
   if op=='search':return self.search(a)
   if op=='keep':
    need(a.get('confirmed') is True,'Explicitly retain this private result')
    r=self.pending.get(a.get('id'));need(r is not None,'Choose a completed result from this session')
    prior=self.mem.head(APP_RESEARCH,r['sha256'])
    return self.mem.put(app=APP_RESEARCH,key=r['sha256'],kind='research-report',title='Research · '+r['query'],summary=str(len(r['items']))+' source-linked results · private',payload=r,visibility='private',source={'authority':'historical archive observation'},expected_parent=prior['id'] if prior else None,confirmed=True)
   if op=='return':
    card=self.mem.read(a.get('id'),APP_RESEARCH);need(card['app']==APP_RESEARCH and card['kind']=='research-report','Not a research report')
    r=card['payload'];need(sha(canonical({k:v for k,v in r.items() if k!='sha256'}))==r['sha256'],'Report bytes changed');return r
   raise ValueError('Unknown research action')
def desk(app,home,state,workshop_db,fleet):
 if app=='first-light':
  import first_light
  return first_light.Desk(NS(memory=NS(mem=NS(home=home)),fleet=NS(path=fleet)))
 if app=='folder-check':
  import house
  return house.Desk(home)
 if app=='research':return ResearchDesk(home,state/'index',workshop_db)
 raise ValueError('Unknown instrument')
def fixture(app,base):
 source=base/'source';source.mkdir()
 if app=='first-light':
  from PIL import Image
  for i in range(4):Image.new('RGB',(160,100),(10+i*50,85,120)).save(source/f'frame-{i}.jpg')
 elif app=='folder-check':
  for n,b in [('a.wav',b'synthetic duplicate'),('b.wav',b'synthetic duplicate'),('c.wav',b'unique')]: (source/n).write_bytes(b)
 else:(source/'fictional.json').write_bytes((ROOT/'donors/compost/demo.json').read_bytes())
 return source
def exercise(app,d,source):
 c=lambda op,**a:d.dispatch(op,a)
 before={p.name:sha(p.read_bytes()) for p in source.iterdir() if p.is_file()}
 if app=='first-light':
  p=c('preview',path=str(source),count=30,source_id=None);r=c('scan',token=p['token'],confirmed=True)
  assert r['checked']==4
  rows=c('gallery',room=r['room'],page=1)['photos'];photo=rows[0]
  c('review',room=r['room'],photo=photo['id'],sha256=photo['sha256'],values={'status':'shortlist','rating':5,'category':'architecture'})
  sheet=c('sheets',room=r['room'],confirmed=True);assert sheet['frames']==4
  rec=c('handoff',room=r['room'],name='Fictional First Light',confirmed=True);assert rec['images']==1
  keep=c('keep',id=rec['manifest_sha256'],confirmed=True);returned=c('return',id=keep['id']);assert returned==rec
  result={'id':keep['id'],'digest':sha(canonical(rec)),'checks':['four actual images checked','native contact sheet','private handoff and return']}
 elif app=='folder-check':
  c('prepare',confirmed=True);p=c('preview',intent='Find duplicate audio files',scope='audio',path=str(source));assert p['token']
  r=c('run',token=p['token'],confirmed=True);assert r['files']==3 and len(r['duplicate_groups'])==1 and r['witness']['native_result_compared']
  k=c('keep',id=r['report_sha256'],confirmed=True,verdict='helpful');v=c('return',id=k['id']);assert v['report']==r
  result={'id':k['id'],'digest':sha(canonical(v)),'checks':['three actual files','one exact duplicate group independently compared','private report and helpfulness returned']}
 else:
  p=c('preview',path=str(source/'fictional.json'));r=c('import',token=p['token'],confirmed=True);assert r['status']=='complete'
  rec=c('search',scope='local',query='neglected song');assert rec['items'] and all(len(x['ref']['card'])==64 for x in rec['items'])
  k=c('keep',id=rec['sha256'],confirmed=True);assert c('return',id=k['id'])==rec
  result={'id':k['id'],'digest':sha(canonical(rec)),'checks':['native selected archive ingest','source-linked results','private report returned']}
 assert {p.name:sha(p.read_bytes()) for p in source.iterdir() if p.is_file()}==before
 return result
def selftest(app):
 with tempfile.TemporaryDirectory() as t:
  base=P(t);src=fixture(app,base);d=desk(app,base/'memory',base/'app',base/'missing.sqlite3',base/'fleet.sqlite3')
  r=exercise(app,d,src);src.rename(base/'disconnected')
  returned=desk(app,base/'memory',base/'app',base/'missing.sqlite3',base/'fleet.sqlite3').dispatch('return',{'id':r['id']})
  assert sha(canonical(returned))==r['digest']
  print(json.dumps({'app':app,'checks':r['checks']+['source bytes unchanged','reopened native result without source folder']},sort_keys=True))
def serve(app,home,state,workshop_db,fleet,key):
 d=desk(app,home,state,workshop_db,fleet);port=PORTS[app];host='127.0.0.1:'+str(port);origin='http://'+host
 name='first-light' if app=='first-light' else 'house' if app=='folder-check' else 'research'
 assets={'/':('web/'+name+'.html','text/html'),'/'+name+'.css':('web/'+name+'.css','text/css'),'/'+name+'.js':('web/'+name+'.js','text/javascript')}
 if app=='first-light':assets['/house.css']=('web/house.css','text/css')
 class Handler(http.server.BaseHTTPRequestHandler):
  timeout=120
  def log_message(self,*_):pass
  def send(self,b,code=200,typ='application/json'):
   if not isinstance(b,bytes):b=canonical(b)
   self.send_response(code);self.send_header('Content-Type',typ+'; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'");self.end_headers();self.wfile.write(b)
  def do_GET(self):
   if self.headers.get('Host')!=host or self.path not in assets:return self.send({'error':'Unavailable'},404)
   try:
    verify_object();path,typ=assets[self.path];self.send(checked_file(ROOT/path,ROOT),typ=typ)
   except (OSError,ValueError,KeyError) as e:self.send({'error':str(e)[:300]},409)
  def do_POST(self):
   if self.path!='/api' or self.headers.get('Host')!=host or self.headers.get('Origin')!=origin or not secrets.compare_digest(self.headers.get('X-Workshop-Key',''),key):return self.send({'error':'Local session required'},403)
   try:
    verify_object();n=int(self.headers.get('Content-Length','0'));need(0<n<=100000,'Bounded request required');a=json.loads(self.rfile.read(n));need(isinstance(a,dict) and isinstance(a.get('args'),dict) and isinstance(a.get('op'),str),'Invalid action')
    op=a['op'];prefix='firstlight_' if app=='first-light' else 'house_' if app=='folder-check' else 'research_'
    need(op.startswith(prefix),'Operation belongs to another instrument')
    self.send(d.dispatch(op[len(prefix):],a['args']))
   except (OSError,KeyError,ValueError,TypeError,sqlite3.Error) as e:self.send({'error':str(e)[:500]},400)
 server=http.server.ThreadingHTTPServer(('127.0.0.1',port),Handler);print('ROOM_URL='+origin+'/#'+key,flush=True);server.serve_forever()
def main():
 os.umask(0o077);p=argparse.ArgumentParser();p.add_argument('action',choices=['check','serve']);p.add_argument('app',choices=PORTS);p.add_argument('--home',type=P);p.add_argument('--state',type=P);p.add_argument('--workshop-db',type=P);p.add_argument('--fleet',type=P);a=p.parse_args()
 verify_object()
 if a.action=='check':selftest(a.app)
 else:serve(a.app,a.home,a.state,a.workshop_db,a.fleet,os.environ['ROOM_KEY'])
if __name__=='__main__':main()
