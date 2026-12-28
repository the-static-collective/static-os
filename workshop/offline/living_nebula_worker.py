"""Isolated adapter to exact Nebula organs. Private local database; no model or network invocation."""
import sys, pathlib, json, re, datetime, hashlib, os
ROOT=pathlib.Path(__file__).resolve().parent
DONOR=ROOT/'donors/nebula-035'
def req(v,m):
 if not v:raise ValueError(m)
def verify():
 manifest=(DONOR/'pins.json').read_bytes()
 req(hashlib.sha256(manifest).hexdigest()=='98efa19e7dbbac4e7d62a6aaa776610e611b086fe8df5271d78d97fe46adc9cd','Nebula manifest changed.')
 data=json.loads(manifest)
 for k,sub in [('main','main'),('proposal','proposal-delta')]:
  for f in data[k]['files']:
   p=(DONOR/sub/f['path']).resolve();req(p.is_relative_to((DONOR/sub).resolve()),'Invalid donor path')
   b=p.read_bytes();req(len(b)==f['size'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==f['sha'],'Nebula source pin failed: '+f['path'])
 return data
verify();sys.path.insert(0,str(DONOR/'main'))
from nebula import Store
from fractal import Memory,digest
import nerve,night,textbook
SESSION='living-desk';WORLD='workshop'
ROUTES={'general':'Workshop desk','archive':'GHoT archive field','media':'GHoT home shelf','research':'Atlas / Compost','site':'Site Forge','law':'Law Navigator','legal-study':'Legal Study','plan':'PlanZ','school':'Two-way Coding School','evidence':'Evidence Desk','memory':'Memory Home','other':'Discuss / choose manually'}
def plain(x,n,required=False):
 req(isinstance(x,str) and len(x)<=n and (not required or x.strip()),'Enter bounded work text.')
 return x.strip()
def verify_memory(db):
 last={}
 for r in db.execute('SELECT * FROM memory_revisions WHERE session=? ORDER BY record_id,revision',(SESSION,)):
  b=json.loads(r['body']);old=last.get(r['record_id'],(0,None))
  req(r['revision']==old[0]+1 and b['previous_digest']==old[1] and digest({'session':SESSION,'id':r['record_id'],'revision':r['revision'],'body':b})==r['digest'],'Work history integrity changed; reopen intact backup.')
  last[r['record_id']]=(r['revision'],r['digest'])
 return len(last)
def task(r):
 b=json.loads(r['text']);req(b.get('schema')=='static-workshop.living-task/v1','Not a Living Desk task')
 return {**r,'work':b}
def normalized(a):
 x={k:plain(a.get(k,''),n,k in ('goal','next')) for k,n in [('goal',500),('next',420),('result',350),('check_date',10),('route',40),('state',30)]}
 req(x['route'] in ROUTES and x['state'] in ('active','waiting','done','paused'),'Choose work route and status.')
 if x['check_date']:datetime.date.fromisoformat(x['check_date'])
 req(x['state']!='done' or x['result'],'Record what actually happened before marking done.')
 return {'schema':'static-workshop.living-task/v1',**x}
def handle(db,home,op,a):
 mem=Memory(db);verify_memory(db);nerve.init(db);night.init(db);textbook.init(db)
 if op=='route':return nerve.route(plain(a.get('goal',''),500,True))
 if op=='list':
  f=nerve.focus(db,SESSION)
  tasks=[task(r) for r in mem.current(SESSION) if r['kind']=='task']
  now=datetime.date.today().isoformat()
  return {'tasks':tasks,'focus':f,'due':[r['id'] for r in tasks if r['work']['check_date'] and r['work']['check_date']<=now and r['work']['state']!='done'],'queue':night.harvest(db,SESSION,WORLD),'lessons':textbook.list_lessons(db,SESSION),'admission':'none','execution':'none'}
 if op=='recall':
  p=mem.pack(SESSION,plain(a.get('query',''),500,True))
  lessons,sources=textbook.model_context(db,SESSION,a['query']);return {**p,'records':[task(r) for r in p['records'] if r['kind']=='task'],'reviewed_lessons':lessons,'lesson_sources':sources}
 if op=='history':
  return {'records':[task(r) for r in mem.history(SESSION,a['id'])]}
 if op=='save':
  req(a.get('confirmed') is True,'Confirm keeping the task.')
  b=normalized(a);title=plain(a.get('title',''),120,True)
  r=mem.revise(SESSION,{'kind':'task','state':'closed' if b['state']=='done' else 'reported','title':title,'text':json.dumps(b,ensure_ascii=False,separators=(',',':')),'links':a.get('links',[]),'id':a.get('id'),'expected':a.get('expected',0)})
  return task(r)
 if op=='focus':
  req(a.get('confirmed') is True,'Choose work explicitly.')
  r=mem.latest(SESSION,a['id']);req(r and r['state']!='closed','Select active task.')
  return nerve.set_focus(db,SESSION,{'world':r['id'],'goal':task(r)['work']['goal']})
 if op=='prepare_lesson':
  req(a.get('confirmed') is True,'Confirm creating a held lesson job.')
  r=mem.latest(SESSION,a['id']);req(r and r['revision']==a.get('expected') and r['state']!='closed','Select exact active revision.')
  req(task(r)['work']['result'],'Record a result first; no lesson without an observation.')
  return night.prepare(db,SESSION,WORLD,{'kind':'lesson','ref':r['id'],'priority':3})
 if op=='approve_lesson':
  r=night.job(db,SESSION,WORLD,a['id']);req(r['job']['kind']=='lesson','Desk only approves lesson jobs.')
  return night.approve(db,SESSION,WORLD,{'id':a['id'],'sha256':a['sha256'],'approve':a.get('confirmed')})
 if op=='cancel_lesson':
  req(a.get('confirmed') is True,'Confirm cancelling held or approved job.')
  return night.cancel(db,SESSION,WORLD,a['id'])
 if op=='review_lesson':
  req(a.get('confirmed') is True,'Explicit review required.')
  return textbook.review(db,SESSION,a['id'],a['decision'],a)
 if op=='run_local':
  req(a.get('confirmed') is True,'Explicit local foreground confirmation required.')
  req(all(j['job']['kind']=='lesson' for j in night.jobs(db,SESSION,WORLD)),'Mixed queue refused.')
  return night.run_queue(db,SESSION,WORLD,home,minutes=1,max_jobs=3,max_inference=0,allow_unknown_power=a.get('allow_unknown_power') is True)
 if op=='recover':
  return night.recover(db,SESSION,WORLD,a.get('confirmed'))
 raise ValueError('Unknown Living Desk operation.')
def main():
 os.umask(0o077)
 home=pathlib.Path(sys.argv[1]);req(home.is_absolute(),'Choose absolute local home.')
 for p in [home,*home.parents]:
  if p.exists():req(not p.is_symlink() and not getattr(p.lstat(),'st_file_attributes',0)&1024,'Unsafe linked home.')
 home.mkdir(parents=True,exist_ok=True,mode=0o700);dbfile=home/'state.sqlite3'
 req(not dbfile.exists() or (dbfile.is_file() and not dbfile.is_symlink()),'Unsafe database path.')
 store=Store(home)
 try:
  data=json.load(sys.stdin);print(json.dumps(handle(store.db,home,data['op'],data.get('args',{})),ensure_ascii=False))
 finally:store.close()
if __name__=='__main__':
 try:main()
 except Exception as e:print(json.dumps({'error':str(e)[:400]}));sys.exit(1)
