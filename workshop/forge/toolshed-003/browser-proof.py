#!/usr/bin/env python3
"""Fixed synthetic browser witness; Marionette is enabled only in the disposable VM proof."""
import json,hashlib,os,pathlib,socket,time,urllib.request,urllib.parse
from toolshed import atomic,ORIGIN,MANAGER
H=pathlib.Path.home(); RUN=H/'.static-home'; WITNESS=H/'.static-toolshed'/'fictional-book-proof.json'
KEY='windowseed-001.active-book.v1'
def wait(fn,n=90):
 last=None
 for _ in range(n):
  try:
   result=fn()
   if result:return result
  except (OSError,ValueError,RuntimeError,KeyError) as e:last=e
  time.sleep(1)
 raise RuntimeError('Proof wait expired: '+str(last)[:250])
def manager_url():
 for line in (RUN/'toolshed.log').read_text().splitlines():
  if line.startswith('TOOLSHED_URL='):
   v=line.partition('=')[2];u=urllib.parse.urlsplit(v)
   if u.scheme=='http' and u.netloc=='127.0.0.1:18768' and u.fragment:return v,u.fragment
 raise ValueError('Local ToolShed session not ready')
URL,token=wait(manager_url)
def api(op,**args):
 req=urllib.request.Request(MANAGER+'/api',data=json.dumps({'op':op,**args}).encode(),headers={'Content-Type':'application/json','Origin':MANAGER,'X-ToolShed-Key':token})
 with urllib.request.urlopen(req,timeout=70) as r:return json.load(r)
def digest(v):return hashlib.sha256(v.encode()).hexdigest()
class Firefox:
 def __init__(self):
  self.s=wait(lambda:socket.create_connection(('127.0.0.1',2828),timeout=2),100);self.s.settimeout(60);self.f=self.s.makefile('rb');self.n=0
  hello=self.receive()
  if hello.get('marionetteProtocol')!=3:raise RuntimeError('Unexpected Marionette protocol')
  self.call('WebDriver:NewSession',{'capabilities':{'alwaysMatch':{},'firstMatch':[{}]}})
 def receive(self):
  length=b''
  while True:
   b=self.f.read(1)
   if not b:raise RuntimeError('Browser closed')
   if b==b':':break
   if not b.isdigit() or len(length)>9:raise RuntimeError('Bad packet length')
   length+=b
  n=int(length);assert n<4_000_000
  return json.loads(self.f.read(n))
 def call(self,method,args={}):
  self.n+=1;data=json.dumps([0,self.n,method,args],separators=(',',':')).encode()
  self.s.sendall(str(len(data)).encode()+b':'+data)
  r=self.receive()
  if not isinstance(r,list) or r[0]!=1 or r[1]!=self.n:raise RuntimeError('Unexpected response')
  if r[2]:raise RuntimeError(str(r[2])[:400])
  return r[3]
 def js(self,script):
  r=self.call('WebDriver:ExecuteScript',{'script':script,'args':[],'newSandbox':True,'sandbox':'default','scriptTimeout':30000})
  return r.get('value') if isinstance(r,dict) else r
 def navigate(self,url):
  self.call('WebDriver:Navigate',{'url':url})
  wait(lambda:self.js("return document.readyState==='complete'"),30)
 def close(self):
  try:self.call('WebDriver:DeleteSession')
  except (OSError,RuntimeError):pass
  self.s.close()
def browser_state(f):
 return f.js("const b=localStorage.getItem('"+KEY+"'); if(!b)return null;const j=JSON.parse(b);return {book:b,garden:localStorage.getItem('windowseed-002.garden.'+j.id),id:j.id,materials:j.materials.length,title:j.title};")
def expect_same(a,b):
 assert a['book']==b['book'] and a['garden']==b['garden'] and a['id']==b['id']
def load(f,release,rid):
 state=api('status');assert state['active']['id']==rid and state['active']['release']==release
 f.navigate(ORIGIN+'/')
 assert f.js("return location.origin")==ORIGIN
 return wait(lambda:browser_state(f),30)
def main():
 mode='return' if WITNESS.exists() else 'seed'
 s=api('status')
 if mode=='seed' and s['active'] is not None:
  assert s['active']['release']=='003' and len(s['history'])==2
  assert [x['release'] for x in s['history']]==['002','003']
  a={'id':s['history'][0]['to']};b={'id':s['history'][1]['to']};mode='resume'
 if mode=='seed':
  assert s['active'] is None
  a=api('prepare',release='002',confirm=True);assert a['active_unchanged'] is None
  assert a['output_sha256']=='528c33ebeb935aad9b9181e708d4d7e1d641faab5e9d7c04a09c466fb923a995'
  api('activate',id=a['id'],expected=None,confirm=True)
  print('TOOLSHED_NATIVE_002_BUILT_INSTALLED',flush=True)
 f=Firefox()
 try:
  f.navigate(URL)
  wait(lambda:f.js("return document.getElementById('active').textContent.includes('Installed')"),30)
  print('TOOLSHED_MANAGER_RENDERED',flush=True)
  time.sleep(4)
  if mode=='seed':
   f.navigate(ORIGIN+'/')
   assert f.js("return localStorage.getItem('"+KEY+"')===null")
   f.js("document.getElementById('title').value='Fictional ToolShed book';document.getElementById('createForm').requestSubmit();return true")
   wait(lambda:browser_state(f),30)
   f.js("""document.querySelector('[data-add="today"]').click();document.getElementById('materialText').value='Fictional mint by the garden path';document.getElementById('materialForm').requestSubmit();return true""")
   assert wait(lambda:browser_state(f)['materials']==1,15)
   f.js("""document.getElementById('openGarden').click();document.getElementById('loadWord').click();document.getElementById('keepGame').click();document.getElementById('closeGarden').click();return true""")
   before=browser_state(f);assert before['materials']==1 and len(json.loads(before['garden'])['versions'])==1
   print('TOOLSHED_BROWSER_002_BOOK_AND_GAME_SAVED',flush=True);time.sleep(4)
   b=api('prepare',release='003',confirm=True);assert b['active_unchanged']==a['id']
   assert b['output_sha256']=='a352184099a0d7195e4a7ab8bcfae7f7a288daf0e9d700aa73d46897b176053e'
   expect_same(before,browser_state(f))
   api('activate',id=b['id'],expected=a['id'],confirm=True)
   after=load(f,'003',b['id']);expect_same(before,after)
   assert f.js("return !!document.getElementById('porchPlay')")
   print('TOOLSHED_BROWSER_003_UPDATE_PRESERVED_EXACT_BOOK_AND_GAME',flush=True);time.sleep(5)
  if mode=='resume':
   before=load(f,'003',b['id'])
   assert before['title']=='Fictional ToolShed book' and before['materials']==1
   assert 'Fictional mint by the garden path' in before['book']
   assert len(json.loads(before['garden'])['versions'])==1
   print('TOOLSHED_BROWSER_003_RESUMED_AFTER_PROBE_HOLD',flush=True)
  if mode in ('seed','resume'):
   f.js("""document.getElementById('porchMoment').click();document.getElementById('moment-note').click();document.getElementById('materialText').value='Another fictional encounter after the update';document.getElementById('materialForm').requestSubmit();return true""")
   wait(lambda:browser_state(f)['materials']==2,15);new=browser_state(f)
   assert new['id']==before['id'] and new['garden']==before['garden']
   api('rollback',id=a['id'],expected=b['id'],confirm=True);expect_same(new,load(f,'002',a['id']))
   print('TOOLSHED_BROWSER_ROLLBACK_PRESERVED_NEWER_BOOK',flush=True)
   api('activate',id=b['id'],expected=a['id'],confirm=True);expect_same(new,load(f,'003',b['id']))
   print('TOOLSHED_BROWSER_REACTIVATED_WITHOUT_DATA_RESET',flush=True)
   atomic(WITNESS, json.dumps({'id':new['id'],'book_sha256':digest(new['book']),'garden_sha256':digest(new['garden']),'materials':2,'v2':a['id'],'v3':b['id']}).encode())
   time.sleep(5)
  else:
   w=json.loads(WITNESS.read_text());new=load(f,'003',w['v3'])
   assert new['id']==w['id'] and digest(new['book'])==w['book_sha256'] and digest(new['garden'])==w['garden_sha256'] and new['materials']==w['materials']
   print('TOOLSHED_COLD_BROWSER_BOOK_AND_GAME_EXACT',flush=True)
   assert len(api('status')['history'])==4
   print('TOOLSHED_COLD_REGISTRY_HISTORY_EXACT',flush=True);time.sleep(5)
  print('TOOLSHED_BROWSER_PROOF_PASS',mode,flush=True)
 finally:f.close()
if __name__=='__main__':main()
