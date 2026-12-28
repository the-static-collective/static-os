"""Two-way School 001. Confirmed examples become small local reusable lessons, not model training."""
import base64,hashlib, importlib.util,json,os,re,secrets,threading,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('carp_line_tool',ROOT/'donors/carpcrater/line_tool.py');native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)
SCHEMA='static.two-way-school/v1'
STYLES={'example-first':'Start with a concrete example.','one-step':'Explain one step at a time.','less-technical':'Use plain words; put technical details behind a door.'}
def canonical(d):return json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def normalized(goal):return ' '.join(goal.casefold().split())
def text(s,n=2048,blank=True):
 if not isinstance(s,str) or len(s.encode('utf8'))>n or (not blank and not s.strip()):raise ValueError('Please use a short, valid text example.')
 return s
def verify(tool,holdout):
 native.validate(tool)
 if not isinstance(holdout,dict) or set(holdout)!={'input','expected'}:raise ValueError('One fresh input and expected output are required.')
 x,y=text(holdout['input']),text(holdout['expected'])
 if x in [a for a,b in tool['tests']]:raise ValueError('Use new input, not one of the teaching examples.')
 actual=native.transform(x,tool['steps'])
 return {'actual':actual,'expected':y,'passed':actual==y,'teaching_passed':2,'independent_input':True,'engine':'pinned CarpCrater Python runtime','execution':'bounded text only'}
def make_python(tool,holdout):
 receipt=verify(tool,holdout)
 if not receipt['passed']:raise ValueError('Pass the fresh check before packaging.')
 src=(ROOT/'donors/carpcrater/line_tool.py').read_text()
 assert src.count('__TOOL__')==1
 encoded=base64.b64encode(canonical(tool).encode()).decode('ascii')
 return {'source':src.replace('__TOOL__',encoded),'receipt':receipt}
class School:
 def __init__(self,path):self.path=Path(path).expanduser().resolve();self.lock=threading.RLock()
 def read(self):
  if not self.path.exists():return {'schema':SCHEMA,'lessons':[],'feedback':[]}
  if self.path.is_symlink() or self.path.stat().st_size>8*1024*1024:raise ValueError('Lesson notebook is too large or linked; preserve it and choose another store.')
  d=json.loads(self.path.read_text(encoding='utf8'))
  if d.get('schema')!=SCHEMA or not isinstance(d.get('lessons'),list) or not isinstance(d.get('feedback'),list):raise ValueError('Lesson notebook not recognized; no changes made.')
  return d
 def write(self,d):
  self.path.parent.mkdir(parents=True,exist_ok=True);raw=(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode()
  if len(raw)>8*1024*1024:raise ValueError('Lesson notebook limit reached. Export before adding more.')
  tmp=self.path.with_name(self.path.name+'.'+secrets.token_hex(6)+'.tmp')
  fd=os.open(tmp,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
  try:
   with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
   os.replace(tmp,self.path)
  finally:
   if tmp.exists():tmp.unlink()
 def state(self,goal=''):
  goal=text(goal,500)
  with self.lock:d=self.read()
  current={}
  for r in d['lessons']:
   key=normalized(r['goal'])
   # Every reused lesson is rechecked against its stored evidence. A corrupted/old record never becomes runnable.
   if r.get('status')=='confirmed' and verify(r['tool'],r['holdout'])['passed']:current[key]=r
  latest=current.get(normalized(goal))
  shelf=[];names=set()
  for r in reversed(list(current.values())):
   t=r['tool']
   if t['name'] not in names:shelf.append(t);names.add(t['name'])
   if len(shelf)==8:break
  preference=next((r['style'] for r in reversed(d['feedback']) if r.get('style') in STYLES),'example-first')
  return {'lesson':latest,'shelf':shelf,'history_count':len(d['lessons']),'feedback_count':len(d['feedback']),'preference':preference,'style_text':STYLES[preference],'matching':'exact confirmed wording only; no speculative semantic learning'}
 def save(self,goal,tool,holdout,confirmed,revision=False,provenance=None):
  goal=text(goal,500,False)
  if confirmed is not True:raise ValueError('Confirm the lesson before keeping it.')
  receipt=verify(tool,holdout)
  if not receipt['passed']:raise ValueError('The fresh check disagrees. Revise the rule or the expected result first.')
  body={'goal':goal,'tool':tool,'holdout':holdout,'receipt':receipt,'status':'confirmed'}
  key=hashlib.sha256(canonical(body).encode()).hexdigest()
  with self.lock:
   d=self.read()
   old=next((r for r in reversed(d['lessons']) if normalized(r['goal'])==normalized(goal)),None)
   if old and old['id']==key:return {'status':'already kept','id':key}
   if old and revision is not True:raise ValueError('This wording already has a lesson. Confirm a revision; the previous lesson remains in history.')
   if len(d['lessons'])>=500:raise ValueError('Lesson limit reached; export your history before expanding.')
   record=dict(body,id=key,previous=old['id'] if old else None,kept_at=int(time.time()))
   if provenance is not None:record['transfer']=provenance
   d['lessons'].append(record)
   self.write(d)
  return {'status':'kept','id':key,'receipt':receipt,'replaces':old['id'] if old else None}
 def feedback(self,style,helpful,confirmed):
  if confirmed is not True or style not in STYLES or helpful not in ('clicked','too much','not yet'):raise ValueError('Select and confirm a teaching preference.')
  with self.lock:
   d=self.read()
   if len(d['feedback'])>=1000:raise ValueError('Feedback limit reached.')
   d['feedback'].append({'style':style,'helpful':helpful,'at':int(time.time())});self.write(d)
  return {'status':'saved','style':STYLES[style]}
 def dialogue_state(self,goal=''):
  goal=text(goal,500)
  with self.lock:
   d=self.read(); p=d.get('dialogue_pace','balanced')
   rec=next((r for r in reversed(d.get('dialogue_routes',[])) if normalized(r['goal'])==normalized(goal)),None)
   return {'pace':p if p in ('balanced','fewer','none') else 'balanced','route':rec,'route_count':len(d.get('dialogue_routes',[])),'collection_count':len(d.get('collection_meanings',[]))}
 def dialogue_feedback(self,confirmed,pace=None,goal=None,route=None):
  if confirmed is not True:raise ValueError('Confirm what to remember.')
  with self.lock:
   d=self.read()
   if pace is not None:
    if pace not in ('balanced','fewer','none') or goal is not None or route is not None:raise ValueError('Invalid question preference.')
    d['dialogue_pace']=pace
   else:
    goal=text(goal,500,False)
    if route not in ('search','school','definition'):raise ValueError('Choose a known workshop route.')
    history=d.setdefault('dialogue_routes',[])
    if len(history)>=1000:raise ValueError('Route history limit; export before adding.')
    latest=next((r for r in reversed(history) if normalized(r['goal'])==normalized(goal)),None)
    if not latest or latest['route']!=route:history.append({'goal':goal,'route':route,'at':int(time.time())})
   self.write(d)
  return self.dialogue_state(goal or '')
 def collection_memory(self,goal,choice=None,confirmed=False):
  goal=text(goal,320,False)
  with self.lock:
   d=self.read();history=d.get('collection_meanings',[])
   if choice is not None:
    if confirmed is not True or choice not in ('verify-backup','review-changes'):raise ValueError('Confirm one supported meaning.')
    if len(history)>=1000:raise ValueError('Collection meaning history limit.')
    latest=next((x for x in reversed(history) if normalized(x['goal'])==normalized(goal)),None)
    if not latest or latest['choice']!=choice:
     history.append({'goal':goal,'choice':choice,'at':int(time.time())});d['collection_meanings']=history;self.write(d)
   return {'meaning':next((x for x in reversed(history) if normalized(x['goal'])==normalized(goal)),None),'versions':len(history)}
 def export(self):
  with self.lock:return self.read()
