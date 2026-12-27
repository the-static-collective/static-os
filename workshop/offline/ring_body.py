"""028: native RING subset selection + ordered Workshop route checking + native CANNON/GRAFT.
Selections are design hypotheses, never autonomous authority. No Docker triad execution.
"""
from pathlib import Path
import hashlib,json,sys,subprocess,shutil
import repertoire as r
import laboratory as lab
from static_memory import MemoryHome,req
ROOT=Path(__file__).resolve().parent; DONOR=ROOT/'donors/crossing-028'
COMMIT_BY_PATH={'donors/compost/documents.py':'b150dc81fca61ba2fd1c10ddd33b9670e0e2e396','donors/carpcrater/line_tool.py':'13e1418ffd9af8c51828b51046922348f43bd23f','atlas/source/weave-broadside.py':'6c5c442caa85622beedc2fc08a4f0dab3cdfa911'}
SCOPE={'mission':'open','localOnly':True,'fictionalOnly':True,'authorized':True,'revoked':False,'receiver':'HOLD'}
APP='whole-body';KEY='compositions';KIND='static-workshop.compositions/v1'
def verify_pins():
 for p in json.loads((DONOR/'pins.json').read_text()):
  f=DONOR/p['path'];req(f.is_file() and not f.is_symlink(),'Missing pinned source: '+p['path']);raw=f.read_bytes();req(len(raw)==p['bytes'] and hashlib.sha256(raw).hexdigest()==p['sha256'],'Source pin mismatch: '+p['path'])
  if 'git_blob' in p:req(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==p['git_blob'],'Git blob mismatch.')
def native_ring():
 verify_pins()
 # Native module imports triad from its sibling directory; no triad probe/run invoked.
 d=DONOR/'motif/experiments/cartridge-ring-003';sys.path.insert(0,str(d))
 try:
  import hypergraph
  req(Path(hypergraph.__file__).resolve()==(d/'hypergraph.py').resolve(),'Unexpected native RING module.')
  return hypergraph
 finally:sys.path.remove(str(d))
def cannon(action,**kwargs):
 verify_pins();exe=shutil.which('node');req(exe,'Node 24+ required.')
 raw=json.dumps({'action':action,**kwargs},ensure_ascii=False,allow_nan=False).encode();req(len(raw)<=1024*1024,'CANNON input too large.')
 p=subprocess.run([exe,'--experimental-strip-types',str(ROOT/'constellation-028.mjs')],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60,check=False)
 req(p.returncode==0,'Native CANNON held: '+p.stderr.decode('utf8','replace')[-500:]);req(len(p.stdout)<=2*1024*1024,'Native output bound.');return json.loads(p.stdout)
def gate(scope):
 v=cannon('gate',authorization=scope);req(v['status']=='ADMIT_LOCAL_SIMULATION_ONLY' and v['run'] is True,'CANNON refused or held local simulation.');return v
def route_select(living,plan,budget=30,max_methods=7,excluded=()):
 living.verify_plan(plan);h=native_ring();available,_=living.available();req(type(budget)is int and 1<=budget<=100,'Use bounded declared method budget.')
 # Ordered route candidates already type/training checked by Lab.plan; explicitly replay training.
 eligible=[];union=set();omitted=[]
 for q in plan['candidates']:
  if q['id'] in excluded:omitted.append(q['id']);continue
  ids=set(q['route'])
  if not ids<=available or len(union|ids)>h.MAX_METHODS:
   omitted.append(q['id']);continue
  for row in plan['task']['train']:
   out=living.execute(q['route'],plan['task']['input_kind'],row['input'],available)
   req(out['kind']==plan['task'].get('output_kind','text') and out['value']==row['expected'],'Candidate training replay refused.')
  union|=ids;eligible.append(q)
 req(eligible,'No currently executable bounded route candidates.')
 methods=[]
 for id in sorted(union):
  row=living.catalog[id];commit=row['source']['commit'] if id in living.received else COMMIT_BY_PATH.get(row['source_path'])
  req(commit,'Missing exact source-commit binding for method.')
  methods.append(h.Method(id,commit,int(row['cost_hint']),True))
 # A route is a joint design hypothesis, not measured success. Preserve ordering outside hypergraph.
 edges=[];seen=set()
 for q in eligible:
  ids=tuple(sorted(set(q['route'])))
  if ids not in seen:
   seen.add(ids);edges.append(h.Hyperedge('route-'+lab.digest(list(ids))[:32],ids,('candidate-composition',)))
 graph=h.Hypergraph(tuple(methods),tuple(edges));task=h.Task('bounded-workshop-route',(('candidate-composition',100),),budget,max_methods)
 result=graph.solve(task);req(result['all_goals_covered'],'Native RING found no complete route within declared budget.')
 chosen=set(result['selected']['selected'])
 kept=[q for q in eligible if set(q['route'])<=chosen]
 req(kept,'Native set does not contain a full ordered candidate.')
 body={k:v for k,v in plan.items() if k!='id'};body['candidates']=kept;selected=dict(body,id=lab.digest(body));living.verify_plan(selected)
 return {'schema':'static-workshop.ring-plan/v1','source_plan_id':plan['id'],'source_plan':plan,'declared_budget':budget,'max_methods':max_methods,'graph':graph.audit(),'ring':result,'selected_plan':selected,'omitted_candidates':omitted,'excluded_after_observation':list(excluded),'candidate_count_before':len(plan['candidates']),'candidate_count_after':len(kept),'meaning':'Declared method-set utility; ordered routes remain independently checked. Costs count distinct method availability, not CPU/time or repeated calls.'}
def compose(living,ring,probes,expected,confirm,scope=SCOPE):
 req(confirm is True,'Confirm local synthetic experiment.');gate(scope);fresh=route_select(living,ring['source_plan'],ring['declared_budget'],ring['max_methods'],tuple(ring['excluded_after_observation']));req(fresh==ring,'Native selection changed or was altered. Replan.');plan=ring['selected_plan'];living.verify_plan(plan)
 # Challenge native reason spine chooses which unlabelled example is informative; expected supplied by independent caller.
 challenge=living.challenge(plan,probes);req(type(expected)is list and len(expected)==len(probes),'Independent expected output per probe required.')
 receipt,artifact=living.evaluate(plan,challenge,expected[challenge['selected_index']],True);lab.verify_receipt(receipt)
 sheet=None
 if receipt['verdict']=='SUPPORTS_BOUNDED_EXAMPLE':
  sheet=cannon('review-sheet',receipt=receipt,ring=ring['ring'],authorization=scope)
  req(lab.bytes_sha(sheet['html'].encode())==sheet['html_sha256'],'GRAFT artifact digest mismatch.')
 return {'ring_plan':ring,'challenge':challenge,'receipt':receipt,'artifact':artifact,'review_sheet':sheet,'independent_expected':expected[challenge['selected_index']]}
def state(home):
 h=home.head(APP,KEY)
 if not h:return None,[]
 p=home.read(h['id'],APP);req(p['kind']==KIND and p['visibility']=='private','Bad composition memory.')
 rows=p['payload']['rows'];req(type(rows)is list and len(rows)<=24 and p['payload']['sha256']==lab.digest(rows),'Composition journal invalid.')
 for row in rows:req(row['id']==lab.digest({k:v for k,v in row.items() if k!='id'}),'Composition card checksum mismatch.')
 return h['id'],rows
def promote(home,living,result,examples,parent,confirm):
 req(confirm is True,'Explicit local composition admission required.');old,rows=state(home);req(old==parent and len(rows)<24,'Composition revision stale or capacity reached.')
 plan=result['ring_plan']['selected_plan'];receipt=result['receipt'];challenge=result['challenge'];living.verify_plan(plan);lab.verify_receipt(receipt)
 req(receipt['plan_id']==plan['id'] and receipt['challenge_id']==challenge['id'] and receipt['verdict']=='SUPPORTS_BOUNDED_EXAMPLE','Proof does not bind plan and challenge.')
 req(challenge['id']==lab.digest({k:v for k,v in challenge.items() if k!='id'}),'Challenge digest mismatch.')
 selected=next((x for x in receipt['checks'] if x['candidate']==receipt['selected'] and x['result']=='SUPPORTS'),None)
 candidate=next((q for q in plan['candidates'] if q['id']==receipt['selected']),None);req(selected and candidate and selected['route']==candidate['route'],'Receipt route not in plan.')
 route=candidate['route'];req(all(not x.startswith('composed-') for x in route),'First generation only; no nested composite admission.')
 a,_=living.available();req(set(route)<=a,'Parent capability withdrawn.')
 kind=plan['task']['input_kind'];target=plan['task'].get('output_kind','text')
 for p in plan['task']['train']:
  out=living.execute(route,kind,p['input'],a);req(out['kind']==target and out['value']==p['expected'],'Training replay failed.')
 ix=challenge['selected_index'];probe=challenge['inputs'][ix]['input'];out=living.execute(route,kind,probe,a);req(out['kind']==target and out['value']==result['independent_expected'] and lab.bytes_sha(out['value'].encode())==receipt['expected_sha256']==selected['output_sha256'],'Original independent example replay failed.')
 forbidden={probe,*[p['input'] for p in plan['task']['train']]};examples=r.examples(examples)
 req(not any(p['input'] in forbidden for p in examples),'New composition review must use new independent inputs.')
 for p in examples:
  out=living.execute(route,kind,p['input'],a);req(out['kind']==target and out['value']==p['expected'],'New composition receiver review refused.')
 contracts=[living.catalog[x]['contract_sha256'] for x in route];alias='composed-'+lab.digest({'route':route,'contracts':contracts,'input':kind,'output':target})[:24]
 req(not any(x['alias']==alias for x in rows),'Composition already admitted.')
 data={'alias':alias,'route':route,'contracts':contracts,'input':kind,'output':target,'expanded_count':sum(len(living.expansion.get(x,[x])) for x in route),'source_plan':plan['id'],'experiment_receipt':receipt['id'],'independent_examples':examples,'authority':'RECEIVER_LOCAL_ONLY','created':lab.utc()}
 row=dict(data,id=lab.digest(data));updated=rows+[row];saved=home.put(app=APP,key=KEY,kind=KIND,title='Reviewed compositions',summary=f'{len(updated)} bounded local composite instrument(s)',payload={'rows':updated,'sha256':lab.digest(updated)},source={'edition':'028','authority':'RECEIVER_LOCAL_ONLY'},visibility='private',expected_parent=old,confirmed=True)
 return saved,row
class ComposedLab(r.LivingLab):
 def __init__(self,home,bindings):
  super().__init__(home,bindings);self.comp_head,rows=state(home);self.compound={x['alias']:x for x in rows};self.comp_ready=set()
  for alias,x in self.compound.items():
   row={'id':alias,'input':x['input'],'output':x['output'],'owner':'whole-body-reviewed-composition','source_path':'private-memory:'+x['id'],'source_sha256':x['id'],'symbol':'ordered composition','description':'Independently reviewed bounded composition','cost_hint':x['expanded_count'],'effects':'PURE_BOUNDED_TEXT','capability':'runtime.'+alias,'parents':x['route'],'contracts':x['contracts'],'composition_id':x['id']}
   row['contract_sha256']=lab.digest(row);self.catalog[alias]=row
 def current(self):
  h=self.home.head(APP,KEY);req((h and h['id'])==self.comp_head,'Composition catalog changed; reopen and replan.')
 def discover(self):
  self.current();report=super().discover();available={x['id'] for x in report['offers'] if x['available']};self.comp_ready=set();holds=[]
  for row in report['offers']:
   if row['id'] not in self.compound:continue
   x=self.compound[row['id']];valid=all(id in available and id not in self.compound and self.catalog[id]['contract_sha256']==contract for id,contract in zip(x['route'],x['contracts'])) and len(x['route'])==len(x['contracts']) and row['available']
   if valid:
    # Reverify the two receiver checks in current exact parent catalog before availability.
    try:
     for ex in x['independent_examples']:
      k,v=x['input'],ex['input']
      for id in x['route']:k,v=super().step(k,v,id,available)
      req(k==x['output'] and v==ex['expected'],'Composite review no longer replays.')
     self.comp_ready.add(row['id'])
    except (ValueError,OSError,KeyError):valid=False
   if not valid:row['available']=False;holds.append({'alias':row['id'],'reason':'Parent unavailable, changed or failed independent review.'})
  report['composition_holds']=holds;report['composition_memory_head']=self.comp_head;return report
 def step(self,kind,value,id,available):
  if id not in self.compound:return super().step(kind,value,id,available)
  req(id in self.comp_ready and id in available,'Composite not available.');x=self.compound[id];req(kind==x['input'],'Composite port mismatch.')
  for op in x['route']:kind,value=super().step(kind,value,op,available)
  req(kind==x['output'],'Composite output mismatch.');return kind,value
 def execute(self,route,kind,value,available,trace=False):
  self.current();req(sum(self.compound[x]['expanded_count'] if x in self.compound else len(self.expansion.get(x,[x])) for x in route)<=49,'Expanded composition budget exceeded.')
  out=super().execute(route,kind,value,available,trace)
  if trace:
   for step in out['steps']:
    if step['id'] in self.compound:
     row=self.compound[step['id']];step.update(composition_id=row['id'],ordered_parents=row['route'],parent_contracts=row['contracts'],expanded_count=row['expanded_count'])
  return out

def main():
 import argparse
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--home',type=Path);p.add_argument('--bindings',type=Path);s=p.add_subparsers(dest='cmd',required=True)
 a=s.add_parser('constellation');a.add_argument('--out',required=True);a.add_argument('--confirm-fictional',action='store_true')
 a=s.add_parser('select');a.add_argument('plan');a.add_argument('--budget',type=int,default=30);a.add_argument('--exclude',action='append',default=[]);a.add_argument('--out',required=True)
 a=s.add_parser('experiment');a.add_argument('ring');a.add_argument('probes');a.add_argument('expected');a.add_argument('--out',required=True);a.add_argument('--confirm-fictional',action='store_true')
 a=s.add_parser('promote');a.add_argument('experiment');a.add_argument('examples');a.add_argument('--parent');a.add_argument('--out',required=True);a.add_argument('--confirm',action='store_true')
 a=s.add_parser('history')
 a=s.add_parser('discover')
 a=s.add_parser('plan');a.add_argument('task');a.add_argument('--out',required=True)
 a=s.add_parser('check');a.add_argument('route');a.add_argument('input_kind',choices=['text','html']);a.add_argument('input');a.add_argument('expected');a.add_argument('--out',required=True);a.add_argument('--confirm',action='store_true')
 a=p.parse_args();home=MemoryHome(a.home)
 if a.cmd=='constellation':
  req(a.confirm_fictional,'Confirm fictional zero-contact local exercise.');out=cannon('native-constellation')
 elif a.cmd=='history':
  head,rows=state(home);out={'head':head,'compositions':rows}
 else:
  req(a.bindings is not None,'Provide exact local repertoire --bindings.')
  b=r.binds(r.strict_json(lab.checked_file(a.bindings,65536)));living=r.LivingLab(home,b) if a.cmd in ('select','experiment','promote') else ComposedLab(home,b)
  if a.cmd=='select':out=route_select(living,lab.read_json(a.plan),a.budget,excluded=a.exclude)
  elif a.cmd=='experiment':out=compose(living,lab.read_json(a.ring),lab.read_json(a.probes),lab.read_json(a.expected),a.confirm_fictional)
  elif a.cmd=='promote':
   saved,row=promote(home,living,lab.read_json(a.experiment),lab.read_json(a.examples),a.parent,a.confirm);out={'memory':saved,'composition':row}
  elif a.cmd=='discover':out=living.discover()
  elif a.cmd=='plan':out=living.plan(lab.read_json(a.task))
  else:
   req(a.confirm,'Confirm bounded local replay.');available,_=living.available();out=living.execute(lab.read_json(a.route),a.input_kind,lab.checked_file(a.input,lab.MAX_BYTES).decode(),available,trace=True);req(out['value']==lab.checked_file(a.expected,lab.MAX_BYTES).decode(),'Independent expected output disagrees; nothing kept.')
 if getattr(a,'out',None):lab.write_json(a.out,out)
 print(json.dumps(out,indent=2,ensure_ascii=False))
if __name__=='__main__':
 try:main()
 except (ValueError,OSError,subprocess.SubprocessError,KeyError,TypeError) as e:print('HOLD:',e,file=sys.stderr);sys.exit(1)
