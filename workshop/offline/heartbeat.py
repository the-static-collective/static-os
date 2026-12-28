"""036 Local Heartbeat — explicit, persistent rhythm around exact native Nebula actions."""
import argparse,datetime as dt,hashlib,json,os,pathlib,sqlite3,time
from contextlib import closing
from living_desk import home_path,worker
from static_memory import is_link
SCHEMA='static-workshop.heartbeat/v1'
INTERVALS=(15,30,60,240,1440)
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def fingerprint(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def req(v,m):
 if not v:raise ValueError(m)
def utc(now=None):return int(time.time()) if now is None else int(now)
def iso(t):return dt.datetime.fromtimestamp(t,dt.timezone.utc).isoformat() if t is not None else None
DDL="""
CREATE TABLE IF NOT EXISTS heartbeat_policy(rev INTEGER PRIMARY KEY,parent TEXT,body TEXT NOT NULL,sha TEXT NOT NULL,at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS heartbeat_cursor(id INTEGER PRIMARY KEY CHECK(id=1),rev INTEGER NOT NULL,next_due INTEGER);
CREATE TABLE IF NOT EXISTS heartbeat_ticks(id INTEGER PRIMARY KEY,rev INTEGER NOT NULL,slot INTEGER NOT NULL,started INTEGER NOT NULL,status TEXT NOT NULL,finished INTEGER,receipt TEXT,digest TEXT,UNIQUE(rev,slot));
CREATE UNIQUE INDEX IF NOT EXISTS heartbeat_one_active ON heartbeat_ticks(status) WHERE status='running';
CREATE TABLE IF NOT EXISTS heartbeat_inbox(id TEXT PRIMARY KEY,body TEXT NOT NULL,digest TEXT NOT NULL,at INTEGER NOT NULL,ack INTEGER,resolved INTEGER);
"""
class Clock:
 def __init__(self,home=None):self.home=home
 def connect(self):
  folder=home_path(self.home)
  for p in [folder,*folder.parents]:
   if p.exists():req(not is_link(p.lstat()),'Unsafe linked heartbeat home.')
  folder.mkdir(mode=0o700,parents=True,exist_ok=True);p=folder/'heartbeat.sqlite3'
  if p.exists():req(p.is_file() and not is_link(p.lstat()),'Unsafe heartbeat database.')
  db=sqlite3.connect(p,timeout=8);db.row_factory=sqlite3.Row;db.executescript(DDL);return db
 def current(self,db):
  prev=None;oldrev=0;out=None
  for r in db.execute('SELECT * FROM heartbeat_policy ORDER BY rev'):
   b=json.loads(r['body']);req(r['rev']==oldrev+1 and r['parent']==prev and fingerprint({'rev':r['rev'],'parent':prev,'body':b,'at':r['at']})==r['sha'],'Heartbeat authorization history changed.')
   req(set(b)=={'enabled','interval_minutes','harvest','harvest_until','allow_unknown_power'} and type(b['enabled']) is bool and type(b['interval_minutes']) is int and b['interval_minutes'] in INTERVALS and type(b['harvest']) is bool and type(b['allow_unknown_power']) is bool,'Unexpected heartbeat policy.')
   if b['harvest']:req(type(b['harvest_until']) is int and r['at']<b['harvest_until']<=r['at']+86400,'Invalid harvest grant.')
   else:req(b['harvest_until'] is None and b['allow_unknown_power'] is False,'Invalid paused harvest grant.')
   out={'revision':r['rev'],'sha256':r['sha'],'body':b,'at':r['at']};prev=r['sha'];oldrev=r['rev']
  cur=db.execute('SELECT * FROM heartbeat_cursor WHERE id=1').fetchone()
  req((out is None and cur is None) or (out and cur and cur['rev']==out['revision']),'Heartbeat cursor disagrees with policy.')
  if out:
   req((out['body']['enabled'] and type(cur['next_due']) is int and cur['next_due']>=out['at']) or (not out['body']['enabled'] and cur['next_due'] is None),'Unexpected heartbeat schedule cursor.')
   out['next_due']=cur['next_due']
  return out
 def configure(self,a,now=None):
  now=utc(now);req(a.get('confirmed') is True,'Confirm this local rhythm.')
  enabled,minutes,harvest,unknown=(a.get(k) for k in ('enabled','interval_minutes','harvest','allow_unknown_power'))
  req(type(enabled) is bool and type(minutes) is int and minutes in INTERVALS and type(harvest) is bool and type(unknown) is bool,'Choose a supported rhythm.')
  req(enabled or not harvest,'Pause must also disable lesson harvesting.')
  req(harvest or not unknown,'Unknown-power override only belongs to the checked harvest grant.')
  body={'enabled':enabled,'interval_minutes':minutes,'harvest':harvest,'harvest_until':now+86400 if harvest else None,'allow_unknown_power':unknown}
  with closing(self.connect()) as db:
   db.execute('BEGIN IMMEDIATE');p=self.current(db);req(a.get('expected_revision',0)==(p['revision'] if p else 0),'Rhythm changed. Refresh first.')
   rev=(p['revision'] if p else 0)+1;parent=p['sha256'] if p else None
   h=fingerprint({'rev':rev,'parent':parent,'body':body,'at':now})
   db.execute('INSERT INTO heartbeat_policy VALUES(?,?,?,?,?)',(rev,parent,canonical(body),h,now))
   # Re-saving a schedule is an explicit fresh authorization and first due check.
   db.execute('INSERT INTO heartbeat_cursor VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET rev=excluded.rev,next_due=excluded.next_due',(rev,now if enabled else None));db.commit()
   return self.current(db)
 def read_tick(self,r):
  d=json.loads(r['receipt']) if r['receipt'] else None
  if d is not None:req(fingerprint(d)==r['digest'],'Tick receipt changed.')
  return {**dict(r),'receipt':d}
 def notices(self,db):
  out=[]
  for r in db.execute('SELECT * FROM heartbeat_inbox WHERE resolved IS NULL ORDER BY at DESC,id LIMIT 300'):
   b=json.loads(r['body']);req(fingerprint(b)==r['digest'],'Review notice changed.')
   out.append({'id':r['id'],'body':b,'at':r['at'],'ack':r['ack'],'resolved':r['resolved']})
  return out
 def status(self):
  with closing(self.connect()) as db:
   p=self.current(db);tail=[self.read_tick(r) for r in db.execute('SELECT * FROM heartbeat_ticks ORDER BY id DESC LIMIT 30')]
   interrupted=db.execute("SELECT id,status FROM heartbeat_ticks WHERE status IN ('running','held') ORDER BY id DESC LIMIT 1").fetchone()
   return {'policy':p,'notices':self.notices(db),'ticks':tail,'interrupted_or_active':dict(interrupted) if interrupted else None,'now':utc(),'boundary':'Local review notices only. No email, upload, file changes outside local memory or automatic approval.'}
 def acknowledge(self,identifier,confirmed,now=None):
  req(confirmed is True and isinstance(identifier,str),'Confirm marking this review notice seen.')
  with closing(self.connect()) as db,db:
   row=db.execute('SELECT * FROM heartbeat_inbox WHERE id=? AND resolved IS NULL',(identifier,)).fetchone();req(row and fingerprint(json.loads(row['body']))==row['digest'],'Notice missing or changed.')
   db.execute('UPDATE heartbeat_inbox SET ack=COALESCE(ack,?) WHERE id=?',(utc(now),identifier))
  return self.status()
 def claim(self,now):
  with closing(self.connect()) as db:
   db.execute('BEGIN IMMEDIATE');p=self.current(db)
   if not p or not p['body']['enabled']:return {'result':'paused'}
   if db.execute("SELECT 1 FROM heartbeat_ticks WHERE status IN ('running','held')").fetchone():return {'result':'held: inspect active/interrupted tick'}
   if now<p['next_due']:return {'result':'not due','next_due':p['next_due']}
   slot=p['next_due'];interval=p['body']['interval_minutes']*60;missed=(now-slot)//interval
   c=db.execute("INSERT INTO heartbeat_ticks(rev,slot,started,status) VALUES(?,?,?,'running')",(p['revision'],slot,now));id=c.lastrowid
   db.execute('UPDATE heartbeat_cursor SET next_due=? WHERE id=1',(now+interval,));db.commit()
   return {'result':'claimed','id':id,'revision':p['revision'],'slot':slot,'started':now,'missed_intervals':missed,'policy':p}
 def reconcile_notices(self,snapshot,now):
  wanted={}
  due=set(snapshot['due'])
  for t in snapshot['tasks']:
   if t['id'] not in due:continue
   w=t['work'];identifier=fingerprint({'task':t['id'],'date':w['check_date']})
   wanted[identifier]={'kind':'check-in','ref':t['id'],'date':w['check_date'],'title':t['title'],'detail':'Check-in date reached. Review the current work item.','source_revision':t['revision'],'source_digest':t['digest']}
  for j in snapshot['queue']['jobs']:
   if j['status'] not in ('held','failed','interrupted','expired'):continue
   jt=j['status'];identifier=fingerprint({'job':j['id'],'status':jt})
   wanted[identifier]={'kind':'lesson-'+jt,'ref':j['id'],'title':'Local lesson job: '+jt,'detail':{'held':'Awaiting your explicit approval.','failed':'Inspect before making a new approval; no automatic retry.','interrupted':'Inspect the interrupted worker before retrying.','expired':'Approval expired; do not run.'}[jt],'source_digest':j['sha256']}
  for l in snapshot['lessons']:
   if l['status']=='held':
    identifier=fingerprint({'lesson':l['id'],'status':'held'})
    wanted[identifier]={'kind':'lesson-review','ref':l['id'],'title':'Held learning candidate','detail':'Review method, example and limits; nothing is admitted automatically.','source_digest':l['sha256']}
  with closing(self.connect()) as db:
   db.execute('BEGIN IMMEDIATE');new=0
   for r in db.execute('SELECT id,body,digest FROM heartbeat_inbox WHERE resolved IS NULL').fetchall():
    req(fingerprint(json.loads(r['body']))==r['digest'],'Review notice changed.')
    if r['id'] not in wanted:db.execute('UPDATE heartbeat_inbox SET resolved=? WHERE id=?',(now,r['id']))
   for id,b in wanted.items():
    new+=db.execute('INSERT OR IGNORE INTO heartbeat_inbox VALUES(?,?,?,?,NULL,NULL)',(id,canonical(b),fingerprint(b),now)).rowcount
   # Reopen a condition only if it was cleared then becomes relevant again, preserve original acknowledgement.
   for id in wanted:db.execute('UPDATE heartbeat_inbox SET resolved=NULL WHERE id=? AND resolved IS NOT NULL',(id,))
   db.commit()
  return new
 def finish(self,claim,status,receipt,now):
  with closing(self.connect()) as db,db:
   n=db.execute("UPDATE heartbeat_ticks SET status=?,finished=?,receipt=?,digest=? WHERE id=? AND status='running'",(status,now,canonical(receipt),fingerprint(receipt),claim['id'])).rowcount;req(n==1,'Tick completion conflict.')
  return receipt
 def tick(self,now=None,*,native=worker):
  real_clock=now is None;now=utc(now);claim=self.claim(now)
  if claim['result']!='claimed':return claim
  r={'schema':SCHEMA,'tick':claim['id'],'scheduled_for':claim['slot'],'observed_at':now,'collapsed_intervals':claim['missed_intervals'],'policy_sha256':claim['policy']['sha256'],'new_notices':0,'harvest':{'state':'not requested','attempts':0},'external_effects':'none'}
  try:
   snapshot=native(self.home,'list',{});r['new_notices']=self.reconcile_notices(snapshot,now)
   r['due_count']=len(snapshot['due']);p=claim['policy']['body']
   approved=[j for j in snapshot['queue']['jobs'] if j['status']=='approved' and j['job']['kind']=='lesson']
   if p['harvest']:
    if now>=p['harvest_until']:r['harvest']={'state':'grant expired','attempts':0}
    elif any(j['active'] for j in snapshot['queue']['runs']):r['harvest']={'state':'native worker active or interrupted; inspect','attempts':0}
    elif not approved:r['harvest']={'state':'no approved lesson jobs','attempts':0}
    else:
     with closing(self.connect()) as db:current=self.current(db)
     if not current or current['sha256']!=claim['policy']['sha256'] or (utc() if real_clock else now)>=p['harvest_until']:r['harvest']={'state':'policy changed; hold','attempts':0}
     else:
      # No generic execution: actual Nebula worker refuses mixed queue, limits jobs and inference.
      native_r=native(self.home,'run_local',{'confirmed':True,'allow_unknown_power':p['allow_unknown_power']})
      r['harvest']={'state':'native bounded run','attempts':native_r['attempts'],'inferences':native_r['inferences'],'run':native_r['run'],'reason':native_r['reason']}
      req(native_r['inferences']==0 and native_r['attempts']<=3,'Unexpected native worker budget.')
      r['new_notices']+=self.reconcile_notices(native(self.home,'list',{}),now)
   # Explicitly sent correspondence notes (no other notes) get bounded local advisory replies.
   from correspondence import Book
   with closing(self.connect()) as db:current=self.current(db)
   if current and current['sha256']==claim['policy']['sha256']:
    r['correspondence']=Book(self.home).pulse(now,max_notes=3,notices=self.status()['notices'])
   else:r['correspondence']={'count':0,'state':'policy changed; hold'}
   return self.finish(claim,'done',r,utc() if real_clock else now)
  except Exception as e:
   # No auto retry of a tick whose effects are uncertain.
   r['error']=str(e)[:350];return self.finish(claim,'held',r,utc() if real_clock else now)
 def recover(self,confirmed):
  req(confirmed is True,'Confirm the earlier heartbeat process and all native workers are stopped.')
  snap=worker(self.home,'list',{});req(not any(x['active'] for x in snap['queue']['runs']),'Native worker still active/interrupted. Use its own explicit recovery first.')
  with closing(self.connect()) as db,db:
   rows=db.execute("SELECT * FROM heartbeat_ticks WHERE status IN ('running','held')").fetchall();req(rows,'No active or held heartbeat tick.')
   for r in rows:
    prior=json.loads(r['receipt']) if r['receipt'] else None
    receipt={'schema':SCHEMA,'tick':r['id'],'outcome':'operator reconciled; prior effects may have completed; no rerun','prior_receipt':prior}
    db.execute("UPDATE heartbeat_ticks SET status='reconciled',finished=?,receipt=?,digest=? WHERE id=?",(utc(),canonical(receipt),fingerprint(receipt),r['id']))
  return self.status()
def dispatch(w,op,a):
 c=Clock(w.memory.mem.home)
 if op=='status':return c.status()
 if op=='configure':return c.configure(a)
 if op=='ack':return c.acknowledge(a.get('id'),a.get('confirmed'))
 raise ValueError('Heartbeat execution and recovery require the explicit local launcher.')
def main():
 os.umask(0o077);p=argparse.ArgumentParser();p.add_argument('--memory-home',type=pathlib.Path);p.add_argument('--once',action='store_true');p.add_argument('--recover',action='store_true');p.add_argument('--confirm',action='store_true');a=p.parse_args();c=Clock(a.memory_home)
 if not a.confirm and input('Confirm local heartbeat '+('recovery (all workers stopped)' if a.recover else 'watcher (no network; approved local lessons only)')+'? [y/N] ').strip().casefold()!='y':return
 if a.recover:print(json.dumps(c.recover(True),indent=2));return
 print('Local heartbeat; leave this window open. Ctrl+C stops it. Awake computer only.',flush=True)
 last=None
 try:
  while True:
   r=c.tick();standing=r.get('result','completed tick')
   if standing!=last or 'tick' in r or a.once:print(json.dumps(r,ensure_ascii=False),flush=True)
   last=standing
   if a.once:return
   time.sleep(15)
 except KeyboardInterrupt:print('Watcher stopped. Saved schedule remains; no wake while powered off.')
if __name__=='__main__':main()
