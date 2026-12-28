"""Bounded timing school. All worlds fictional; no bidding, wall clock or external actions."""
from dataclasses import dataclass,replace
from functools import lru_cache
from pathlib import Path
import importlib.util,hashlib,json,secrets,threading
ROOT=Path(__file__).resolve().parent
PINS=json.loads((ROOT/'receipts/kairos-pins.json').read_text())
for rel,pin in [('donors/motif/reason_spine.py',PINS['motif']['sha256'])]:
 if hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()!=pin:raise ValueError('Kairos native source pin changed.')
spec=importlib.util.spec_from_file_location('kairos_reason',ROOT/'donors/motif/reason_spine.py')
reason=importlib.util.module_from_spec(spec);spec.loader.exec_module(reason)
@dataclass(frozen=True)
class Task:
 id:str;title:str;duration:int;energy:int;value:int;prep:bool=False
@dataclass(frozen=True)
class Case:
 id:str;title:str;story:str;horizon:int;energy:int;cap:int;reveal:int;tasks:tuple;worlds:tuple;question:str=''
CASES={
 'window':Case('window','The right window','A small job is available immediately. A useful pickup only opens later; it needs a prepared bag.',6,3,3,0,
 (Task('floor','Tidy the work area',3,1,2),Task('pickup','Collect the reserved package',1,1,7,True)),(((0,6),(3,4)),)),
 'early':Case('early','Don’t wait too long','A handoff can be made right now; the ordinary task can happen afterward.',4,3,3,0,
 (Task('handoff','Make the early handoff',1,1,6),Task('floor','Tidy the work area',2,1,2)),(((0,1),(0,4)),)),
 'ask':Case('ask','One worthwhile question','A helper may be available for a narrow slot. A library errand is a reliable alternative. Without asking, the helper’s availability is announced at turn 2.',4,3,3,2,
 (Task('helper','Meet the helper',1,1,8,True),Task('library','Complete the library errand',2,1,5)),(((2,3),(1,3)),(None,(1,3))), 'Is the helper coming?'),
 'rest':Case('rest','Recovery opens a door','A useful task is coming up; you begin with no energy in this fictional world. Recovery is a real action, not failure.',4,0,2,0,
 (Task('floor','Tidy the work area',1,1,2),Task('garden','Tend the seedlings',1,2,6)),(((0,4),(2,4)),))
}
@dataclass(frozen=True)
class State:
 t:int;e:int;prep:int;done:int;belief:tuple;asked:bool=False;ended:bool=False
def initial(c):return State(0,c.energy,0,0,tuple(range(len(c.worlds))))
def fits(c,s,i,w):
 task=c.tasks[i];interval=c.worlds[w][i]
 return interval is not None and interval[0]<=s.t and s.t+task.duration<=min(interval[1],c.horizon) and s.e>=task.energy and (not task.prep or s.prep&(1<<i)) and not s.done&(1<<i)
@lru_cache(maxsize=128)
def ask_receipt(caseid,pace):
 c=CASES[caseid]
 if len(c.worlds)<2:return {'result':'NO_HIDDEN_QUESTION','next_probe':None}
 return reason.analyze({'question':c.question,'goal':'Resolve which authored practice world is present, only when worth the stated cost.','hypotheses':[{'id':'world-'+str(i),'predictions':{'availability':'yes' if i==0 else 'no'}} for i in range(len(c.worlds))],'tests':[{'id':'availability','cost':1.01 if pace=='none' else .8 if pace=='fewer' else .15,'risk':0}],'reports':[]})
def available(c,s,pace,policy=True):
 if s.ended or s.t>=c.horizon:return []
 actions=['finish','wait']
 if s.e<c.cap:actions.append('rest')
 if len(s.belief)>1 and not s.asked and s.t<c.reveal and (not policy or ask_receipt(c.id,pace).get('next_probe')):actions.append('ask')
 for i,task in enumerate(c.tasks):
  if s.done&(1<<i):continue
  if task.prep and not s.prep&(1<<i) and s.e>=1 and s.t+1<c.horizon and any(c.worlds[w][i] and s.t+1+task.duration<=c.worlds[w][i][1] for w in s.belief):actions.append('prepare:'+task.id)
  if all(fits(c,s,i,w) for w in s.belief):actions.append('take:'+task.id)
 return actions
def evolve(c,s,a):
 if a=='finish':return replace(s,ended=True),0
 if a=='wait':return replace(s,t=s.t+1),0
 if a=='rest':return replace(s,t=s.t+1,e=min(c.cap,s.e+1)),0
 if a=='ask':return replace(s,t=s.t+1,asked=True),0
 verb,id=a.split(':');i=next(i for i,x in enumerate(c.tasks) if x.id==id);task=c.tasks[i]
 if verb=='prepare':return replace(s,t=s.t+1,e=s.e-1,prep=s.prep|(1<<i)),0
 if verb=='take':return replace(s,t=s.t+task.duration,e=s.e-task.energy,done=s.done|(1<<i)),task.value
 raise ValueError('Unknown practice action')
def branches(c,s,a):
 ns,g=evolve(c,s,a)
 if len(s.belief)>1 and (a=='ask' or ns.t>=c.reveal):
  return [(replace(ns,belief=(w,)),g,1/len(s.belief)) for w in s.belief]
 return [(ns,g,1)]
def planner(c,pace):
 # Utility is a fictional practice score, not a measure of a person's worth.
 @lru_cache(None)
 def best(s):
  actions=available(c,s,pace)
  if not actions:return (0.0,'finish')
  def score(a):
   # tiny elapsed-step cost resolves equal scores in favor of fewer interventions
   return sum(p*(g+best(ns)[0]) for ns,g,p in branches(c,s,a))-(.10 if a=='ask' else .02 if a!='finish' else 0)
  ranked=[(round(score(a),9),a) for a in actions]
  return max(ranked,key=lambda x:(x[0],x[1]=='finish',x[1].startswith('take:'),x[1]=='rest',x[1]=='wait',x[1]))
 return best
def advice(c,s,pace):
 best=planner(c,pace);utility,a=best(s)
 return a,round(utility,2)
def label(c,a):
 if a=='finish':return 'PASS · finish this practice day'
 if a=='wait':return 'HOLD · wait one turn'
 if a=='rest':return 'RECOVER · regain one energy'
 if a=='ask':return 'ASK · '+c.question
 v,k=a.split(':');task=next(t for t in c.tasks if t.id==k)
 return ('PREPARE · ' if v=='prepare' else 'TAKE · ')+task.title
def explanation(c,s,a,pace):
 if a=='finish':return 'No further action is worth the remaining time in this practice model.'
 if a=='wait':return 'The useful opening is later. Waiting preserves energy and the option to act.'
 if a=='rest':return 'Recovery makes a later action possible; it is not wasted time.'
 if a=='ask':return 'MOTIF found a worthwhile question, and timed lookahead found that knowing the answer can improve the plan.'
 if a.startswith('prepare:'):return 'Set up the future action now so its narrow window stays usable.'
 return 'The task fits the confirmed remaining time and energy; there is no need to wait.'
class Run:
 def __init__(self,c,world,pace):self.c=c;self.world=world;self.pace=pace;self.s=initial(c);self.trace=[];self.score=0
 def step(self,a):
  if a not in available(self.c,self.s,self.pace,False):raise ValueError('That action is not available. Check the time, readiness and energy.')
  before=self.s;options=branches(self.c,before,a);ns,g,_=next(x for x in options if self.world in x[0].belief)
  self.s=ns;self.score+=g;row={'action':a,'from':before.t,'to':ns.t,'energy_before':before.e,'energy_after':ns.e,'value':g,'known_worlds':len(ns.belief),'prepared':ns.prep,'completed':ns.done}
  self.trace.append(row);return row
 def view(self):
  s=self.s;c=self.c;ended=s.ended or s.t>=c.horizon
  a,u=advice(c,s,self.pace)
  actions=available(c,s,self.pace,False)
  return {'scenario':c.id,'title':c.title,'story':c.story,'turn':s.t,'horizon':c.horizon,'energy':s.e,'capacity':c.cap,'score':self.score,'ended':ended,'possible_worlds':len(s.belief),'tasks':[{'id':t.id,'title':t.title,'duration':t.duration,'energy':t.energy,'value':t.value,'needs_preparation':t.prep,'prepared':bool(s.prep&(1<<i)),'done':bool(s.done&(1<<i)),'windows':list(dict.fromkeys(c.worlds[w][i] for w in s.belief))} for i,t in enumerate(c.tasks)],'actions':[{'id':x,'label':label(c,x)} for x in actions], 'suggestion':{'id':a,'label':label(c,a),'why':explanation(c,s,a,self.pace),'expected_remaining_value':u},'question':{'result':ask_receipt(c.id,self.pace)['result'],'mode':self.pace} if len(s.belief)>1 else None,'trace':self.trace,'witness':witness(c,self.world,self.trace) if ended else None}
# Independent fixed-world witness. Does not call evolve, planner, branches or fits.
def witness(c,w,trace):
 time=0;energy=c.energy;prepared=set();done=set();score=0;closed=False;asked=False
 for row in trace:
  a=row['action'];start=time;old=energy;gain=0
  if closed or time>=c.horizon:raise ValueError('Action after end')
  if a=='finish':closed=True
  elif a=='wait':time+=1
  elif a=='ask':
   if asked or len(c.worlds)<2 or time>=c.reveal:raise ValueError('Question was not available')
   asked=True;time+=1
  elif a=='rest':time+=1;energy=min(c.cap,energy+1)
  else:
   verb,k=a.split(':');idx=next(i for i,t in enumerate(c.tasks) if t.id==k);task=c.tasks[idx]
   if verb=='prepare':
    if not task.prep or k in prepared or energy<1:raise ValueError('Invalid preparation')
    time+=1;energy-=1;prepared.add(k)
   elif verb=='take':
    interval=c.worlds[w][idx]
    if k in done or not interval or not interval[0]<=time or time+task.duration>min(interval[1],c.horizon) or energy<task.energy or(task.prep and k not in prepared):raise ValueError('Invalid action window or readiness')
    time+=task.duration;energy-=task.energy;gain=task.value;score+=gain;done.add(k)
   else:raise ValueError('Unknown action')
  if time>c.horizon or row['from']!=start or row['to']!=time or row['energy_before']!=old or row['energy_after']!=energy or row['value']!=gain:raise ValueError('Trace disagrees with independent witness')
 return {'status':'REPLAY_PASS','value':score,'turn':time,'energy':energy,'completed':sorted(done),'world':w,'boundary':'Simulated results only; no human chore or real opportunity verified.'}
def baseline(c,w,pace,mode):
 run=Run(c,w,pace)
 while not(run.s.ended or run.s.t>=c.horizon):
  actions=available(c,run.s,pace,False)
  if mode=='busy':a=next((x for x in actions if x.startswith('take:')),None) or next((x for x in actions if x.startswith('prepare:')),None) or 'wait'
  else:a=advice(c,run.s,pace)[0]
  run.step(a)
 return {'score':run.score,'actions':[x['action'] for x in run.trace],'witness':witness(c,w,run.trace)}
def compare():
 return {c.id:[{'world':w,'kairos':baseline(c,w,'balanced','kairos'),'busy_first':baseline(c,w,'balanced','busy')} for w in range(len(c.worlds))] for c in CASES.values()}
class Lab:
 def __init__(self):self.runs={};self.lock=threading.RLock()
 def start(self,scenario,pace):
  if scenario not in CASES:raise ValueError('Unknown practice world.')
  c=CASES[scenario];token=secrets.token_urlsafe(18)
  with self.lock:
   if len(self.runs)>=32:self.runs.pop(next(iter(self.runs)))
   self.runs[token]=Run(c,secrets.randbelow(len(c.worlds)),pace)
   return {'token':token,'state':self.runs[token].view()}
 def step(self,token,action):
  with self.lock:
   if token not in self.runs:raise ValueError('Start a new practice day.')
   r=self.runs[token];row=r.step(action);return {'token':token,'state':r.view(),'last':row}
