"""Independent deterministic witness: no Matter Compiler, no planner imports."""
import json, hashlib
from collections import Counter
from pathlib import Path
R=Path(__file__).resolve().parent
def read(p):return json.loads(Path(p).read_text())
def require(x):
 if not x:raise ValueError('Witness refused')
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def measure_mass(stock):
 d=Counter()
 for key,n in stock.items():
  prefix,_,lot=key.partition(':')
  if prefix in ('lot','recovered','allocated','waste'):d[lot]+=n
 return d
def check(g,report):
 require(report['source_sha256']==digest(g) and report['authority']=='NONE' and report['physical_execution'] is False)
 lots={l['id']:l for l in g['lots']}; initial=Counter({k:v['grams'] for k,v in lots.items()})
 result={}
 for alt in report['alternatives']:
  f,p=alt['fixture'],alt['receipt']; s=Counter(f['stock'])
  require(p['fixture_sha256']==digest(f) and p['authority']=='none' and p['physical_execution']=='not_performed')
  require(measure_mass(s)==initial and s['slot:board']==1 and s['time']==g['energy_minutes'])
  # Independently derive the permission/condition constraints from input, not planner gate labels.
  for k,l in lots.items():
   allowed=l['permission'] is True and l['identity']=='identified' and l['inspection']=='pass'
   require(f['gates']['eligible:'+k]==('verified' if allowed else 'denied'))
  if p['status']!='plan_found':
   # Enumerate all paths to depth three for this finite two-action grammar.
   def search(state,depth):
    if state['capability:sorting-board']>=1:return True
    if depth==0:return False
    for rec in f['recipes']:
     if all(f['gates'].get(k)=='verified' for k in rec['gates']) and all(state[k]>=v for k,v in rec['consume'].items()):
      n=state.copy();n.subtract(rec['consume']);n.update(rec['produce'])
      if search(n,depth-1):return True
    return False
   require(not search(s,3)); result[alt['route']]={'status':'HOLD'};continue
  require(len(p['plan'])==2 and p['plan'][0]=='recover-intact-clips' and p['plan'][1]=='assemble-'+alt['route'])
  for name in p['plan']:
   rec=next(x for x in f['recipes'] if x['id']==name)
   require(all(f['gates'].get(k)=='verified' for k in rec['gates']))
   require(all(s[k]>=v for k,v in rec['consume'].items()))
   s.subtract(rec['consume']);s.update(rec['produce'])
   require(min(s.values())>=0 and measure_mass(s)==initial)
  require(dict(+s)==p['remaining_stock'] and s['capability:sorting-board']==1 and s['slot:board']==0)
  require(all(s['lot:'+k]==v['grams'] for k,v in lots.items() if k in ('appliance','electronics','unknown','metal')))
  require(s['allocated:clips']==12 and s['recovered:clips']==0)
  acc=sum(v for k,v in s.items() if k.startswith('allocated:')); w=sum(v for k,v in s.items() if k.startswith('waste:')); leftover=sum(v for k,v in s.items() if k.startswith('lot:'))
  require(acc+w+leftover==sum(initial.values()))
  result[alt['route']]={'status':'INDEPENDENT_SYMBOLIC_REPLAY_PASS','input_grams':sum(initial.values()),'allocated_reusable_grams':acc,'waste_grams':w,'untouched_grams':leftover,'minutes':g['energy_minutes']-s['time']}
 ranked=[x for x in report['alternatives'] if result[x['route']]['status']!='HOLD']
 expected=min(ranked,key=lambda x:x['rank'])['route'] if ranked else None
 require(expected==report['selected'])
 return result
if __name__=='__main__':
 result=check(read(R/'garage.json'),read(R/'evidence/plan.json'))
 (R/'evidence/witness.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2))
