#!/usr/bin/env python3
"""One disposable VM proof: native files, photos and archive, plus preserved Windowseed."""
import os,pathlib,hashlib,json,urllib.request,urllib.parse,time,importlib.util
from toolshed import atomic
P=pathlib.Path;H=P.home();RUN=H/'.static-home';SHED=H/'.static-toolshed';PROOF=SHED/'furnish-proof.json';SRC=SHED/'room-proof-fixtures';MOVED=SHED/'room-proof-disconnected'
spec=importlib.util.spec_from_file_location('previous_browser_proof','/opt/static-toolshed/browser-proof.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
api=old.api;wait=old.wait
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
def room_api(url,app,op,args={}):
 u=urllib.parse.urlsplit(url);host='http://'+u.netloc
 prefix={'first-light':'firstlight_','folder-check':'house_','research':'research_'}[app]
 r=urllib.request.Request(host+'/api',data=json.dumps({'op':prefix+op,'args':args}).encode(),headers={'Content-Type':'application/json','Origin':host,'X-Workshop-Key':u.fragment})
 with urllib.request.urlopen(r,timeout=100) as resp:return json.load(resp)
def get_rooms():return api('rooms_status')['rooms']
def fixture(app,root):
 from PIL import Image
 p=root/app;p.mkdir(parents=True)
 if app=='first-light':
  for i in range(4):Image.new('RGB',(240,160),(i*55+10,80,110)).save(p/f'fictional-frame-{i}.jpg')
 elif app=='folder-check':
  for n,b in [('a.wav',b'fictional exact duplicate'),('b.wav',b'fictional exact duplicate'),('c.wav',b'unique')]: (p/n).write_bytes(b)
 else:
  original=P('/opt/static-os/source/workshop/offline/donors/compost/demo.json')
  (p/'fictional.json').write_bytes(original.read_bytes())
 return p
def exercise(app,url,source):
 c=lambda op,**a:room_api(url,app,op,a)
 before={p.name:sha(p.read_bytes()) for p in source.iterdir() if p.is_file()}
 if app=='first-light':
  p=c('preview',path=str(source),count=30,source_id=None);r=c('scan',token=p['token'],confirmed=True);assert r['checked']==4
  photo=c('gallery',room=r['room'],page=1)['photos'][0]
  c('review',room=r['room'],photo=photo['id'],sha256=photo['sha256'],values={'status':'shortlist','rating':5,'category':'architecture'})
  sheets=c('sheets',room=r['room'],confirmed=True);assert sheets['frames']==4
  rec=c('handoff',room=r['room'],name='Fictional ToolShed collection',confirmed=True);assert rec['images']==1
  k=c('keep',id=rec['manifest_sha256'],confirmed=True);assert c('return',id=k['id'])==rec
  result={'id':k['id'],'digest':digest(rec),'room':r['room']}
 elif app=='folder-check':
  c('prepare',confirmed=True);p=c('preview',intent='Find duplicate audio files',scope='audio',path=str(source));r=c('run',token=p['token'],confirmed=True)
  assert r['files']==3 and len(r['duplicate_groups'])==1 and r['witness']['native_result_compared']
  k=c('keep',id=r['report_sha256'],confirmed=True,verdict='helpful');v=c('return',id=k['id']);assert v['report']==r
  result={'id':k['id'],'digest':digest(v)}
 else:
  p=c('preview',path=str(source/'fictional.json'));r=c('import',token=p['token'],confirmed=True);assert r['status']=='complete'
  rec=c('search',scope='local',query='neglected song');assert rec['items'] and all(len(x['ref']['card'])==64 for x in rec['items'])
  k=c('keep',id=rec['sha256'],confirmed=True);assert c('return',id=k['id'])==rec
  result={'id':k['id'],'digest':digest(rec),'refs':[x['ref']['card'] for x in rec['items']]}
 assert before=={p.name:sha(p.read_bytes()) for p in source.iterdir() if p.is_file()}
 return result
def assert_book(f):
 w=json.loads(old.WITNESS.read_text());r=old.load(f,'003',w['v3'])
 assert r['id']==w['id'] and old.digest(r['book'])==w['book_sha256'] and old.digest(r['garden'])==w['garden_sha256'] and r['materials']==2
 assert len(api('status')['history'])==4
 print('FURNISH_WINDOWSEED_003_BOOK_AND_REGISTRY_EXACT',flush=True)
def render_rooms(f,rooms,proof):
 # Open the actual graphical manager and each active isolated native route.
 f.navigate(old.URL)
 wait(lambda:f.js("return document.getElementById('rooms').innerText.includes('Admitted')"),30)
 f.js("document.getElementById('rooms').scrollIntoView({block:'start'});return true")
 time.sleep(4);print('FURNISH_GUI_MANAGER_RENDERED',flush=True);time.sleep(4)
 for app,needle in [('first-light','First Light'),('folder-check','The House'),('research','Research Library')]:
  f.navigate(rooms[app]['launch_url'])
  assert needle in f.js('return document.title')
  if app=='first-light':
   wait(lambda:f.js("return document.body.innerText.includes('Fictional ToolShed collection')"),20)
   f.js("document.querySelector('#rooms button').click();return true")
   wait(lambda:f.js("return document.querySelectorAll('#grid .photo').length===4"),30)
   f.js("document.getElementById('grid').scrollIntoView({block:'start'});return true")
  elif app=='folder-check':
   wait(lambda:f.js("return document.body.innerText.includes('Folder report')"),20)
   f.js("document.querySelector('#history button').click();return true")
   wait(lambda:f.js("return !document.getElementById('results').hidden && document.getElementById('headline').textContent.includes('3 matching files')"),20)
   f.js("document.getElementById('results').scrollIntoView({block:'start'});return true")
  else:
   wait(lambda:f.js("return document.body.innerText.includes('Research · neglected song')"),20)
   f.js("document.querySelector('#history button').click();return true")
   wait(lambda:f.js("return document.getElementById('results').innerText.length>30"),20)
   f.js("document.getElementById('results').scrollIntoView({block:'start'});return true")
  time.sleep(4);print('FURNISH_GUI_'+app.upper().replace('-','_')+'_RENDERED',flush=True);time.sleep(4)
def main():
 prior=PROOF.exists();rooms=get_rooms()
 if not prior:
  assert all(r['state']=='recoverable' for r in rooms.values()) and not SRC.exists()
  receipts={}
  for app in ('first-light','folder-check','research'):
   prev=get_rooms();candidate=api('room_prepare',app=app,confirm=True)
   assert candidate['active_unchanged'] is None
   mid=get_rooms();assert mid[app]['active'] is None and all(mid[k]['active']==prev[k]['active'] for k in prev)
   r=api('room_activate',app=app,id=candidate['id'],expected=None,confirm=True)
   post=get_rooms();assert post[app]['state']=='ready' and all(post[k]['active']==prev[k]['active'] for k in prev if k!=app)
   receipts[app]={'build':candidate['id'],'bytes':candidate['bytes'],'proof':candidate['proof']}
   print('FURNISH_ADMITTED_'+app.upper().replace('-','_'),flush=True)
  rooms=get_rooms();SRC.mkdir()
  for app in receipts:
   receipts[app]['return']=exercise(app,rooms[app]['launch_url'],fixture(app,SRC))
   print('FURNISH_NATIVE_'+app.upper().replace('-','_')+'_WORK_KEPT',flush=True)
  atomic(PROOF,json.dumps(receipts).encode());SRC.rename(MOVED)
 else:
  receipts=json.loads(PROOF.read_text());assert MOVED.is_dir() and not SRC.exists()
  assert len(api('rooms_status')['history'])==3
  for app,r in receipts.items():
   assert rooms[app]['active']==r['build'] and rooms[app]['state']=='ready'
   out=room_api(rooms[app]['launch_url'],app,'return',{'id':r['return']['id']})
   assert digest(out)==r['return']['digest']
   if app=='research':
    fresh=room_api(rooms[app]['launch_url'],app,'search',{'scope':'local','query':'neglected song'})
    assert [x['ref']['card'] for x in fresh['items']]==r['return']['refs']
   print('FURNISH_COLD_'+app.upper().replace('-','_')+'_EXACT',flush=True)
 f=old.Firefox()
 try:
  assert_book(f)
  if prior:
   f.navigate((RUN/'index.html').as_uri())
   ports=f.js("return Array.from(document.querySelectorAll('a[href]')).map(a=>new URL(a.href).port)")
   assert all(str(n) in ports for n in (18767,18770,18771,18772)), 'Direct HOME doors missing'
   print('FURNISH_COLD_HOME_DIRECT_DOORS',flush=True)
   assert f.js("return document.querySelector('.return strong').textContent.trim()")=='4'
   print('FURNISH_COLD_HOME_FOUR_KEPT_RESULTS',flush=True);time.sleep(4)
  render_rooms(f,rooms,receipts)
  print('FURNISH_BROWSER_PROOF_PASS', 'cold' if prior else 'first',flush=True)
 finally:f.close()
if __name__=='__main__':main()
