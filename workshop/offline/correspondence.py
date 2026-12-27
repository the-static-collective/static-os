"""037 GOATnote correspondence. Version-addressed local letters, advisory routing only."""
import datetime as dt,hashlib,json,os,re,sqlite3,time,uuid,importlib.util
from pathlib import Path
from contextlib import closing
import living_desk as living
from heartbeat import fingerprint,canonical,utc
from static_memory import is_link,MemoryHome
ROOT=Path(__file__).resolve().parent
DONOR=ROOT/'donors/goatnote-037'
SCHEMA='static-workshop.correspondence/v1'
def req(v,m):
 if not v:raise ValueError(m)
def verify():
 manifest=(DONOR/'pins.json').read_bytes();req(hashlib.sha256(manifest).hexdigest()=='d835f70fb33c0a6c69ff8401780f987e65f9633bf95728eb2fe225b949476221','GOATnote manifest changed.')
 for x in json.loads(manifest)['files']:
  p=(DONOR/x['path']).resolve();req(p.is_relative_to(DONOR.resolve()),'Unsafe GOATnote source.')
  raw=p.read_bytes();req(len(raw)==x['size'] and hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==x['sha'],'GOATnote source changed.')
 motif=ROOT/'donors/motif/reason_spine.py';req(hashlib.sha256(motif.read_bytes()).hexdigest()=='408572e492beae578910eac077042ccee093ec1e64572d2efa0f98ec5a726a4c','MOTIF pin changed.')
def native(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
verify();motif=native('correspondence_motif',ROOT/'donors/motif/reason_spine.py');atlas=native('correspondence_atlas',ROOT/'atlas/library.py')
def bounded(x,n,required=False):
 req(isinstance(x,str) and len(x)<=n and not any(ord(c)<32 and c not in '\r\n\t' for c in x) and (not required or x.strip()),'Enter bounded plain text.')
 return x
def ident():return uuid.uuid4().hex
def stamp(t):return dt.datetime.fromtimestamp(t,dt.timezone.utc).isoformat()
DDL="""CREATE TABLE IF NOT EXISTS letters(seq INTEGER PRIMARY KEY,id TEXT UNIQUE NOT NULL,thread TEXT NOT NULL,previous TEXT,body TEXT NOT NULL,sha TEXT NOT NULL,at INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS letters_thread ON letters(thread,seq);
CREATE TABLE IF NOT EXISTS mail_settings(rev INTEGER PRIMARY KEY,enabled INTEGER NOT NULL,sha TEXT NOT NULL);"""
def normalize_phrase(x):return ' '.join(re.findall(r'\w+',x.casefold()))
class Book:
 def __init__(self,home):self.home=home
 def connect(self):
  folder=living.home_path(self.home)
  for p in [folder,*folder.parents]:
   if p.exists():req(not is_link(p.lstat()),'Unsafe correspondence folder.')
  folder.mkdir(mode=0o700,parents=True,exist_ok=True);p=folder/'correspondence.sqlite3'
  if p.exists():req(p.is_file() and not is_link(p.lstat()),'Unsafe correspondence database.')
  db=sqlite3.connect(p,timeout=8);db.row_factory=sqlite3.Row;db.executescript(DDL);return db
 def read(self,db):
  rows=[];parent=None;seq=0;seen={}
  for r in db.execute('SELECT * FROM letters ORDER BY seq'):
   b=json.loads(r['body']);req(r['seq']==seq+1 and r['previous']==parent and fingerprint({'seq':r['seq'],'id':r['id'],'thread':r['thread'],'previous':parent,'body':b,'at':r['at']})==r['sha'],'Correspondence history changed; hold.')
   req(b['kind']=='root' and r['id']==r['thread'] and b['parent'] is None or b['kind']!='root' and b['parent'] in seen and seen[b['parent']]['thread']==r['thread'],'Broken correspondence relationship.')
   if b['kind']=='root':req(fingerprint(b['source'])==b['source_sha256'],'Source snapshot changed.')
   else:req(b.get('parent_sha256')==seen[b['parent']]['sha256'],'Reply source fingerprint changed.')
   out={'seq':r['seq'],'id':r['id'],'thread':r['thread'],'sha256':r['sha'],'at':r['at'],**b};rows.append(out);seen[r['id']]=out;parent=r['sha'];seq=r['seq']
  return rows
 def add(self,db,rows,thread,b,now,identifier=None):
  req(len(rows)<3000,'Notebook capacity reached; preserve and review.')
  identifier=identifier or ident();thread=thread or identifier;prev=rows[-1]['sha256'] if rows else None;seq=len(rows)+1
  sha=fingerprint({'seq':seq,'id':identifier,'thread':thread,'previous':prev,'body':b,'at':now})
  db.execute('INSERT INTO letters VALUES(?,?,?,?,?,?,?)',(seq,identifier,thread,prev,canonical(b),sha,now))
  return {'seq':seq,'id':identifier,'thread':thread,'sha256':sha,'at':now,**b}
 def root(self,a,now=None):
  req(a.get('confirmed') is True,'Explicitly keep the note.')
  now=utc(now);text=bounded(a.get('text',''),5000,True);title=bounded(a.get('title',''),160,True)
  ask=a.get('ask',False);req(type(ask) is bool,'Choose private or send to machine.')
  due=a.get('not_before',now);req(type(due) is int and 0<=due<=now+366*86400,'Choose a valid return time.')
  pace=a.get('pace','balanced');req(pace in ('balanced','fewer','none'),'Choose question tolerance.')
  src=a.get('source')
  if src is None:src={'noteId':ident(),'versionId':ident(),'title':title,'text':text,'createdAt':stamp(now)}
  else:
   req(isinstance(src,dict) and set(src)=={'noteId','versionId','title','text','createdAt'},'Select a saved GOATnote version.')
   for k,n in [('noteId',256),('versionId',256),('title',160),('text',5000),('createdAt',100)]:bounded(src[k],n,True)
   req(src['text']==text and src['title']==title,'Imported source changed; select the original exact version.')
   dt.datetime.fromisoformat(src['createdAt'].replace('Z','+00:00'))
  b={'kind':'root','actor':'human','parent':None,'title':title,'text':text,'source':src,'source_sha256':fingerprint(src),'ask':ask,'not_before':due,'pace':pace}
  with closing(self.connect()) as db:
   db.execute('BEGIN IMMEDIATE');rows=self.read(db)
   matches=[r for r in rows if r['kind']=='root' and (r['source']['noteId'],r['source']['versionId'])==(src['noteId'],src['versionId'])]
   for r in matches:req(r['source_sha256']==b['source_sha256'],'Same source version ID has different text; hold.')
   if matches:return matches[0]
   out=self.add(db,rows,None,b,now);db.commit();return out
 def reply(self,a,now=None):
  req(a.get('confirmed') is True,'Explicitly keep the reply.');now=utc(now)
  text=bounded(a.get('text',''),5000,True);ask=a.get('ask',False);req(type(ask) is bool,'Choose whether to ask for a machine reply.')
  due=a.get('not_before',now);req(type(due) is int and 0<=due<=now+366*86400,'Choose a valid return time.')
  pace=a.get('pace','balanced');req(pace in ('balanced','fewer','none'),'Choose question tolerance.')
  with closing(self.connect()) as db:
   db.execute('BEGIN IMMEDIATE');rows=self.read(db);r=next((r for r in rows if r['id']==a.get('parent')),None);req(r and r['sha256']==a.get('parent_sha256'),'Reply source changed or missing.')
   out=self.add(db,rows,r['thread'],{'kind':'reply','actor':'human','parent':r['id'],'parent_sha256':r['sha256'],'text':text,'ask':ask,'not_before':due,'pace':pace},now);db.commit();return out
 def teach(self,a,now=None):
  req(a.get('confirmed') is True,'Confirm a search/routing lesson, not permission to execute.')
  phrase=bounded(a.get('phrase',''),120,True);route=a.get('route');req(route in living.ROUTES and normalize_phrase(phrase),'Choose a valid routing connection.')
  with closing(self.connect()) as db:
   db.execute('BEGIN IMMEDIATE');rows=self.read(db);r=next((r for r in rows if r['id']==a.get('parent')),None);req(r and r['actor']=='machine' and r['sha256']==a.get('parent_sha256'),'Select a machine reply for explicit correction.')
   b={'kind':'teaching','actor':'human','parent':r['id'],'parent_sha256':r['sha256'],'text':'When I say '+phrase+', suggest '+living.ROUTES[route][0]+'.','phrase':phrase,'normalized':normalize_phrase(phrase),'route':route,'ask':False}
   out=self.add(db,rows,r['thread'],b,utc(now));db.commit();return out
 def withdraw(self,a,now=None):
  req(a.get('confirmed') is True,'Confirm withholding this unsent request.')
  with closing(self.connect()) as db:
   db.execute('BEGIN IMMEDIATE');rows=self.read(db);r=next((r for r in rows if r['id']==a.get('parent')),None);req(r and r['actor']=='human' and r.get('ask') and r['sha256']==a.get('parent_sha256'),'Select exact pending human request.')
   req(not any(x['parent']==r['id'] and x['kind'] in ('withdraw','machine-reply') for x in rows),'Already answered or withheld.')
   out=self.add(db,rows,r['thread'],{'kind':'withdraw','actor':'human','parent':r['id'],'parent_sha256':r['sha256'],'text':'Do not route this request.','ask':False},utc(now));db.commit();return out
 def settings(self,db):
  r=db.execute('SELECT * FROM mail_settings ORDER BY rev DESC LIMIT 1').fetchone()
  if not r:return {'revision':0,'enabled':False}
  data={'revision':r['rev'],'enabled':bool(r['enabled'])};req(fingerprint(data)==r['sha'],'Mail setting changed.');return data
 def config(self,a):
  req(a.get('confirmed') is True and type(a.get('enabled')) is bool,'Confirm local notice correspondence preference.')
  with closing(self.connect()) as db:
   db.execute('BEGIN IMMEDIATE');old=self.settings(db);req(a.get('expected')==old['revision'],'Settings changed. Refresh.')
   data={'revision':old['revision']+1,'enabled':a['enabled']};db.execute('INSERT INTO mail_settings VALUES(?,?,?)',(data['revision'],int(data['enabled']),fingerprint(data)));db.commit();return data
 def list(self):
  with closing(self.connect()) as db:
   rows=self.read(db)
   return {'events':rows,'pending':[r['id'] for r in self.pending(rows,utc())],'routes':{k:{'label':v[0],'path':v[1]} for k,v in living.ROUTES.items()},'settings':self.settings(db)}
 def pending(self,rows,now):
  closed={r['parent'] for r in rows if r['kind'] in ('machine-reply','withdraw')}
  return [r for r in rows if r['actor']=='human' and r.get('ask') and r['not_before']<=now and r['id'] not in closed]
 def route_note(self,r,rows):
  root=next(x for x in rows if x['id']==r['thread']);q=(root['title']+' '+r['text'])[:500]
  nr=living.worker(self.home,'route',{'goal':q});recall=living.worker(self.home,'recall',{'query':q})
  phrase=normalize_phrase(q);rules={}
  for x in rows:
   if x['kind']=='teaching':rules[x['normalized']]=x
  taught=[x for p,x in rules.items() if ' '+p+' ' in ' '+phrase+' '];learned=list(dict.fromkeys(x['route'] for x in taught))
  hints=[(k,[t for t in terms if re.search(r'(?<!\w)'+re.escape(t)+r'(?!\w)',q.casefold())]) for k,terms in living.HINTS.items()]
  hints=sorted([(k,h) for k,h in hints if h],key=lambda x:(-len(x[1]),x[0]))
  candidates=learned+[(k) for k,h in hints if k not in learned]
  candidates=candidates[:3] or ['other']
  if learned and len(learned)==1:candidates=learned+[k for k in candidates if k not in learned]
  hypotheses=[{'id':k,'predictions':{'choose_'+x:'yes' if x==k else 'no' for x in candidates}} for k in candidates]
  pace=r.get('pace','balanced');cost={'balanced':.15,'fewer':.9,'none':2}[pace]
  tests=[{'id':'choose_'+k,'cost':cost,'risk':.05} for k in candidates]
  receipt=motif.analyze({'question':'Which instrument would best serve this note?','goal':'Propose one reversible next step; no execution','hypotheses':hypotheses,'tests':tests,'reports':[]})
  question=None
  if len(learned)==1:recommend=learned[0]
  elif receipt['next_probe']:
   recommend=candidates[0];question='Did you mean to use '+living.ROUTES[receipt['next_probe']['id'][7:]][0]+' for this?'
  else:recommend=candidates[0]
  lead=[{k:c[k] for k in ('id','title','repo','commit_sha','path','blob')} for c in atlas.find(q)[:3]]
  text='I read your note. '
  if recommend=='other':text+='I did not find a clear instrument match. We can leave the note open or choose a route together.'
  else:text+='A possible next move is '+living.ROUTES[recommend][0]+'. Open it and decide what outcome you want before running anything.'
  if taught:text+=' I used your explicitly taught routing connection.'
  if lead:text+=' I found '+str(len(lead))+' local Atlas source lead(s), not verified solutions.'
  if recall['records']:text+=' There is relevant active work already in your Living Desk.'
  if question:text+=' '+question
  else:text+=' No question is worth interrupting you for right now.'
  return {'text':text,'recommend':recommend,'candidates':candidates,'question':question,'native_route':nr,'motif':receipt,'atlas':lead,'task_refs':[{'id':x['id'],'title':x['title'],'sha256':x['digest']} for x in recall['records']],'lesson_titles':[x['title'] for x in recall.get('reviewed_lessons',[])],'learned_rules':[x['id'] for x in taught],'authority':'proposal only; no action'}
 def pulse(self,now=None,max_notes=3,notices=()):
  now=utc(now);done=[];req(type(max_notes) is int and 1<=max_notes<=3,'Bounded correspondence batch.')
  with closing(self.connect()) as db:
   # serialize exact reply claim; native operations below are only local read-only discovery.
   db.execute('BEGIN IMMEDIATE');rows=self.read(db)
   for r in self.pending(rows,now)[:max_notes]:
    p=self.route_note(r,rows)
    b={'kind':'machine-reply','actor':'machine','parent':r['id'],'parent_sha256':r['sha256'],'text':p.pop('text'),'proposal':p,'ask':False}
    event=self.add(db,rows,r['thread'],b,now);rows.append(event);done.append(event['id'])
   if self.settings(db)['enabled']:
    seen={x.get('notice_id') for x in rows if x['kind']=='root'}
    for n in notices:
     if len(done)>=max_notes:break
     if n.get('ack') is not None or n['id'] in seen:continue
     title='Heartbeat: '+n['body']['title'];text=n['body']['detail']+' Open Living Desk to review the actual source. This is a local observation, not a command.'
     if n['body'].get('date'):text+=' Check-in date you entered: '+n['body']['date']+'.'
     src={'noteId':ident(),'versionId':ident(),'title':title,'text':text,'createdAt':stamp(now)}
     b={'kind':'root','actor':'machine','parent':None,'title':title,'text':text,'source':src,'source_sha256':fingerprint(src),'notice_id':n['id'],'notice_source':n['body']['source_digest'],'ask':False,'not_before':now,'pace':'none'}
     event=self.add(db,rows,None,b,now);rows.append(event);done.append(event['id']);seen.add(n['id'])
   db.commit()
  return {'count':len(done),'reply_ids':done,'execution':'NONE','external_requests':0}
 def export(self,thread):
  with closing(self.connect()) as db:rows=self.read(db)
  root=next((r for r in rows if r['id']==thread and r['kind']=='root'),None);req(root,'Choose a note.')
  s=root['source'];version={'id':s['versionId'],'text':s['text'],'title':s['title'],'createdAt':s['createdAt']}
  entries=[]
  for e in rows:
   if e['thread']==thread and e['kind']!='root':
    entries.append({'id':e['id'],'kind':'question' if e['kind']=='machine-reply' and e['proposal']['question'] else 'reflection','text':('Machine · held suggestion: ' if e['actor']=='machine' else 'Human: ')+e['text'],'createdAt':stamp(e['at']),'actorRef':e['actor'],'sourceEventSha256':e['sha256']})
  # Native source/version IDs preserved; this is a separate backup copy, not an overwrite.
  return {'schema':1,'notes':[{'id':s['noteId'],'title':s['title'],'createdAt':s['createdAt'],'updatedAt':stamp(root['at']),'draft':s['text'],'versions':[version],'margins':[],'returnThreads':[{'id':thread,'sourceVersionId':s['versionId'],'createdAt':stamp(root['at']),'entries':entries}] if entries else []}]}
 def task(self,a):
  req(a.get('confirmed') is True,'Explicitly authorize creating a task.')
  with closing(self.connect()) as db:rows=self.read(db)
  r=next((r for r in rows if r['id']==a['id']),None);req(r and r['sha256']==a.get('sha256') and r['kind']=='machine-reply','Select exact machine proposal.')
  title=bounded(a['title'],120,True);goal=bounded(a['goal'],500,True);nxt=bounded(a['next'],420,True);route=a['route'];req(route in living.ROUTES,'Choose exact instrument.')
  # User-controlled concrete action. No execution; return source ID in task result text.
  marker='Correspondence source '+r['sha256']+' (proposal only; no instrument run)'
  with closing(self.connect()) as db:
   db.execute('BEGIN IMMEDIATE');rows=self.read(db)
   existing=next((e for e in rows if e['kind']=='task-handoff' and e['parent']==r['id']),None)
   snap=living.worker(self.home,'list',{})
   if existing:
    t=next((t for t in snap['tasks'] if t['id']==existing['task_id']),None);req(t,'Previous handoff exists; inspect Living Desk rather than duplicate it.');return t
   t=next((t for t in snap['tasks'] if t['work']['result']==marker),None)
   if t is None:t=living.worker(self.home,'save',{'title':title,'goal':goal,'next':nxt,'route':route,'state':'active','result':marker,'confirmed':True})
   self.add(db,rows,r['thread'],{'kind':'task-handoff','actor':'human','parent':r['id'],'parent_sha256':r['sha256'],'text':'Kept a task in Living Desk; no instrument executed.','task_id':t['id'],'ask':False},utc());db.commit();return t
 def remember(self,a):
  req(a.get('confirmed') is True,'Explicitly keep this private source note.')
  with closing(self.connect()) as db:rows=self.read(db)
  r=next((r for r in rows if r['id']==a['id']),None);req(r and r['sha256']==a.get('sha256') and r['actor']=='human','Only a reviewed human note can become memory.')
  mem=MemoryHome(self.home);key='note-'+r['id'];prior=mem.head('correspondence',key)
  return mem.put(app='correspondence',key=key,kind=SCHEMA,title='Correspondence note',summary='Private human note; no execution authority.',payload={'text':r['text'],'event':r['id'],'sha256':r['sha256']},source={'origin':'GOATnote correspondence','event_sha256':r['sha256']},visibility='private',expected_parent=prior['id'] if prior else None,confirmed=True)
def dispatch(w,op,a):
 book=Book(w.memory.mem.home)
 if op=='list':return book.list()
 if op=='config':return book.config(a)
 if op=='root':return book.root(a)
 if op=='reply':return book.reply(a)
 if op=='teach':return book.teach(a)
 if op=='withdraw':return book.withdraw(a)
 if op=='export':return book.export(a['thread'])
 if op=='task':return book.task(a)
 if op=='remember':return book.remember(a)
 raise ValueError('No browser-triggered machine work. Heartbeat processes explicitly sent notes.')
