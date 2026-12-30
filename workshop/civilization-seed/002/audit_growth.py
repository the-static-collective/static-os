"""Independent witness. Does not import the native planner or growth adapter."""
import hashlib,json,zipfile
from collections import Counter
from pathlib import Path
from itertools import combinations
R=Path(__file__).resolve().parent
def read(p):return json.loads(Path(p).read_text())
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
def digest(v):return hashlib.sha256(canonical(v)).hexdigest()
def require(v,why):
 if not v:raise ValueError(why)
def measure(path):
 data=path.read_bytes();magic,dim,maximum,pixels=data.split(b'\n',3)
 w,h=map(int,dim.split());require(magic==b'P5' and maximum==b'255' and 1<=w<=512 and 1<=h<=512 and len(pixels)==w*h,'Invalid PGM')
 points={(i%w,i//w) for i,v in enumerate(pixels) if v==0}
 require(points and set(pixels)<=set((0,255)),'Invalid stimulus')
 xs,ys=zip(*points);width=max(xs)-min(xs)+1;height=max(ys)-min(ys)+1
 require(len(points)==width*height,'Not a rectangular synthetic specimen')
 return [width/4,height/4],hashlib.sha256(data).hexdigest()
def check_arrivals(arr,observed,frames):
 rows={x['id']:x for x in arr['parts']}; obs={x['id']:x for x in observed}
 require(set(rows)==set(obs),'Observation roster changed')
 eligible=[]
 for k,r in rows.items():
  actual,h=measure(frames/(k+'.pgm'));o=obs[k]
  require(o['xy_mm']==actual and o['frame_sha256']==h and o['physical_observation'] is False,'Measurement or scope mismatch')
  allowed=r['material']=='clean wood' and r['identity']=='identified' and r['permission'] is True and r['condition']=='pass' and actual==[30,20]
  require((o['status']=='MATCHED_FOR_SYNTHETIC_CRAFT')==allowed,'Invalid eligibility')
  if allowed:eligible.append(k)
 return eligible
def replay(f,p):
 require(p['fixture_sha256']==digest(f) and p['authority']=='none' and p['physical_execution']=='not_performed' and not p['truncated'],'Plan identity/scope')
 stock=Counter(f['stock_g']);quarantine=Counter(f['quarantine_g'])
 # trace original lot mass vectors; any combined artifact retains an exact mapping
 trace={k:Counter({k:v}) for k,v in stock.items() if v}
 initial=Counter({k:v for k,v in stock.items() if v});t=f['cell_minutes']['hand']; lookup={r['id']:r for r in f['recipes']}; steps=[]
 for name in p['plan']:
  require(name in lookup,'Unrecognized recipe');r=lookup[name]
  require(all(f['gates'].get(g)=='verified' for g in r['gates']),'Gate not met')
  require(p['allow_growth'] or not r.get('creates_tool'),'Fixed workshop grew')
  tool=r.get('tool_stock'); require(not tool or stock[tool]>=r['tool_min_g'],'Tool absent')
  require(not tool or tool not in r['inputs_g'],'Tool consumed')
  require(all(k not in quarantine and stock[k]>=v for k,v in r['inputs_g'].items()),'Held or double-allocated stock')
  require(len(r['outputs_g'])==1 and sum(r['inputs_g'].values())==sum(r['outputs_g'].values()),'Unbalanced recipe')
  # Native recipe inputs in this specimen are either whole lots or the homogeneous parent paper lot.
  materials=Counter()
  for k,v in r['inputs_g'].items():
   record=trace[k]
   require(len(record)==1 or sum(record.values())==v,'Ambiguous split of composite object')
   take=record.copy() if sum(record.values())==v else Counter({next(iter(record)):v})
   record.subtract(take);materials.update(take);stock[k]-=v
  out,mass=next(iter(r['outputs_g'].items()));stock[out]+=mass;trace.setdefault(out,Counter()).update(materials)
  t-=r['minutes'];require(t>=0,'Insufficient time')
  accum=Counter()
  for record in trace.values():accum.update(record)
  require(+accum==initial and all(v>=0 for v in stock.values()),'Lot conservation')
  steps.append({'step':name,'used_tool':tool,'tool_mass_after':stock[tool] if tool else None,'output':out,'constituent_lots':dict(+materials),'remaining_minutes':t})
 require(dict(+stock)==p['stock_g'] and t==p['cell_remaining_minutes']['hand'] and p['quarantine_g']==f['quarantine_g'],'Native state mismatch')
 require(p['unmet_demand_g']=={k:n-stock[k] for k,n in f['demand_g'].items() if stock[k]<n},'Unmet demand mismatch')
 return {'event_trace':steps,'lot_provenance':{k:dict(+v) for k,v in trace.items() if +v},'final_stock_g':dict(+stock),'untouched_held_g':dict(quarantine),'total_grams':sum(stock.values())+sum(quarantine.values()),'elapsed_minutes':f['cell_minutes']['hand']-t}
def check_case(arr,result,stage='full',board=True,cal=True):
 f=result['fixture'];e=result['evidence']; require(e['authority']=='NONE' and e['physical_observation'] is False and e['parent_image_match']==board,'Parent scope')
 good=check_arrivals(arr,e['arrivals'],R/'fixtures/frames')
 actual,h=measure(R/'fixtures/frames'/('calibration.pgm' if cal else 'calibration-bad.pgm'))
 require(e['calibration']=={'sha256':h,'xy_mm':actual,'match':actual==[30,20]},'Calibration evidence changed')
 # derive exact resource and recipe contract from source, not supplied planner choices
 with zipfile.ZipFile(R/'ancestry/Genesis-Quarry-001.zip') as z:
  prior=json.loads(z.read('garage.json'))
 old={i['id']:i['grams'] for i in prior['lots']}
 available={f'lot:{k}':old[k] for k in ('wood','hdpe','paper','clips')}
 hold={f'lot:{k}':old[k] for k in ('appliance','electronics','unknown','metal')}
 for row in arr['parts']:(available if row['id'] in good else hold)['tab:'+row['id']]=1
 gauge=arr['gauge-card'];g_ok=gauge['material']=='clean paper' and gauge['identity']=='identified' and gauge['permission'] is True and gauge['condition']=='pass'
 (available if g_ok else hold)['gauge-card']=gauge['grams']
 require(f['stock_g']==available and f['quarantine_g']==hold,'Initial allocation mismatch')
 expected={'recover-intact-clips':({'lot:clips':12},{'recovered:clips':12},1,None,False),'assemble-board':({'lot:wood':48,'recovered:clips':12,'lot:paper':8},{'sorting-board':68},3,None,True)}
 if stage in ('gauge','full'):expected['mark-reference-gauge']=({'gauge-card':2},{'reference-gauge':2},3,'sorting-board',True)
 if stage=='full':
  for a,b in combinations(good,2):expected[f'pair-{a}-{b}']=({'tab:'+a:1,'tab:'+b:1},{'matched-kit':2},3,'reference-gauge',False)
 actual_rec={r['id']:(r['inputs_g'],r['outputs_g'],r['minutes'],r.get('tool_stock'),r.get('creates_tool',False)) for r in f['recipes']}
 require(actual_rec==expected,'Recipe semantics changed')
 for r in f['recipes']:
  name=r['id']
  if name in ('recover-intact-clips','assemble-board'):require(r['gates']==['parent-witness'] and not r.get('tool_stock'),'Parent gate changed')
  elif name=='mark-reference-gauge':require(r['gates']==['parent-witness','gauge-card','calibration'] and r['tool_min_g']==68,'Gauge prerequisite changed')
  else:require(r['gates']==[name,'calibration'] and r['tool_min_g']==2,'Pair prerequisite changed')
  require(r['cell']=='hand' and r['cost_cents']==0,'Resource contract changed')
 expected_gate={'parent-witness':'verified' if board else 'denied','gauge-card':'verified' if g_ok else 'denied','calibration':'verified' if cal else 'denied'}
 if stage=='full':expected_gate.update({f'pair-{a}-{b}':'verified' for a,b in combinations(good,2)})
 require(f['gates']==expected_gate and f['cell_minutes']=={'hand':arr['manual_minutes']} and f['demand_g']=={'matched-kit':4},'Declared constraints changed')
 # Independent bounded optimality for this small family: each kit needs two distinct tabs and 3 minutes.
 # The board and gauge require 7 minutes. Once created, their stock remains allocated to the reusable station.
 kit_count=min(2,len(good)//2,max(0,(arr['manual_minutes']-7)//3)) if stage=='full' and board and cal and g_ok and gauge['grams']>=2 and arr['manual_minutes']>=7 else 0
 fixed=replay(f,result['fixed']);grown=replay(f,result['grown'])
 require(fixed['final_stock_g'].get('matched-kit',0)==0,'Fixed control unexpectedly achieved goal')
 require(grown['final_stock_g'].get('matched-kit',0)==2*kit_count,'Independent reachability mismatch')
 if kit_count:require(grown['final_stock_g'].get('sorting-board')==68 and grown['final_stock_g'].get('reference-gauge')==2,'Tool not preserved')
 return {'fixed':fixed,'grown':grown,'independent_expected_pairs':kit_count,'physical_execution':False}
def audit(packet):
 arr=read(R/'fixtures/arrivals.json');require(packet['schema']=='genesis-quarry.growth/v1' and packet['source_sha256']==digest(arr) and packet['authority']=='NONE','Packet source')
 checks={'full':check_case(arr,packet['full'])}
 for stage in ('board','gauge'):checks[stage]=check_case(arr,packet['stages'][stage],stage=stage)
 checks['failed_board']=check_case(arr,packet['controls']['failed_board'],board=False)
 checks['failed_calibration']=check_case(arr,packet['controls']['failed_calibration'],cal=False)
 arr['manual_minutes']=7;checks['time_shortfall']=check_case(arr,packet['controls']['time_shortfall'])
 arr=read(R/'fixtures/arrivals.json');arr['parts']=[v for v in arr['parts'] if v['id'] not in ('C','D','E')];checks['scarce_stock']=check_case(arr,packet['controls']['scarce_stock'])
 return {'schema':'genesis-quarry.independent-witness/v1','input_sha256':digest(packet),'checks':checks,'authority':'NONE','physical_execution':False}
if __name__=='__main__':
 report=audit(read(R/'evidence/growth.json'));(R/'evidence/independent-witness.json').write_bytes(canonical(report)+b'\n')
 print({k:v['independent_expected_pairs'] for k,v in report['checks'].items()})
