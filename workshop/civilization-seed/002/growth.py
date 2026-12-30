"""Genesis Quarry 002: compose the exact parent with the original native Ouroboros factory.
Everything here is a bounded synthetic workshop. No physical operation is available."""
from pathlib import Path,PurePosixPath
import json,hashlib,sys,zipfile,tempfile,itertools,copy
R=Path(__file__).resolve().parent
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,x):Path(p).write_bytes(canonical(x)+b'\n')
def require(x,msg):
 if not x:raise ValueError(msg)
PARENT_SHA='a2f57312bed4ff13811d8073530ab0a720e3a6484e78a28bf881f2f5468e786e'
FACTORY_SHA='6647b6b54653003ad3271fcb87d60f6bfef0dd8b4ddb66f58f5e545298403464'
require(sha(R/'native/factory.py')==FACTORY_SHA,'Native original changed')
sys.path.insert(0,str(R/'native'))
import factory
def restore_parent(path,dest):
 require(sha(path)==PARENT_SHA,'001 parent archive changed')
 with zipfile.ZipFile(path) as z:
  entries=z.infolist(); names=[i.filename for i in entries]
  require(len(names)==len(set(names)) and len(names)<250 and sum(x.file_size for x in entries)<8_000_000,'Parent archive bounds')
  require(all(not i.is_dir() and not PurePosixPath(i.filename).is_absolute() and '..' not in PurePosixPath(i.filename).parts and (i.external_attr>>16)&0o170000!=0o120000 for i in entries),'Unsafe parent member')
  m=json.loads(z.read('MANIFEST.json'));require(set(m)==set(names)-{'MANIFEST.json'},'Parent manifest path mismatch')
  require(all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in m.items()),'Parent member changed')
  z.extractall(dest)
 return m
_TEMP=tempfile.TemporaryDirectory(prefix='genesis001-')
P=Path(_TEMP.name)
restore_parent(R/'ancestry/Genesis-Quarry-001.zip',P)
sys.path.insert(0,str(P))
from quarry import compile_garage,custody,inspection,_image_bounds
from witness import check as parent_check
G=read(P/'garage.json')
parent=compile_garage(G)
require(parent==read(P/'evidence/plan.json'),'Parent native plan drift')
old_witness=parent_check(G,parent)
require(old_witness==read(P/'evidence/witness.json'),'Parent independent witness drift')
require(parent['selected']=='wood-reuse','Expected exact prior specimen')
def native_measure(path):
 image=path.read_bytes();p=_image_bounds(image)
 return [p['width_px']/4,p['height_px']/4]
def match_measure(path):return native_measure(path)==[30,20]
def board_good(good=True):
 name='match' if good else 'failed'
 im=(P/'evidence'/f'{name}.pgm').read_bytes()
 observed=inspection(im);require(observed==read(P/'evidence'/f'{name}-inspection.json'),'Parent inspection source mismatch')
 return observed['status']=='MATCH'
def measure_arrival(row,frames):
 i=row['id'];require(i in 'ABCDEFGHIJKL' and len(i)==1 and row['grams']==1 and type(row['grams']) is int,'Fixed bounded arrival specimen')
 im=frames/(i+'.pgm'); xy=native_measure(im)
 observed={'id':i,'material_record':row['material'],'xy_mm':xy,'frame_sha256':sha(im),'source':'synthetic image, synthetic material claim'}
 lot={'id':'tab-'+i,'material':row['material'],'grams':row['grams'],'identity':row['identity'],'permission':row['permission'],'inspection':row['condition'],'source':'fictional already-separated blunt craft tab'}
 hold=custody(lot);reasons=[]
 if hold['assessment']['status']!='HUMAN_REVIEWED_PICKUP_PROPOSAL_ONLY':reasons.extend(hold['assessment']['reason_codes'])
 if row['material']!='clean wood':reasons.append('MATERIAL_NOT_MATCHED')
 if xy!=[30,20]:reasons.append('DIMENSIONS_NOT_MATCHED')
 observed.update(custody=hold,status='HOLD' if reasons else 'MATCHED_FOR_SYNTHETIC_CRAFT',reasons=sorted(set(reasons)),physical_observation=False)
 return observed

def recipe(name,ins,outs,minutes,gates,tool=None,tool_min=0,growth=False):
 v=dict(id=name,inputs_g=ins,outputs_g=outs,cell='hand',minutes=minutes,cost_cents=0,gates=gates)
 if tool:v.update(tool_stock=tool,tool_min_g=tool_min)
 if growth:v['creates_tool']=True
 return v

PAIR_CONTRACT={'schema':'genesis-quarry.operation/v1','id':'craft.match-pair.v1','input':'two distinct eligible 1g wooden tabs','output':'2g matched noncritical craft-lot packet','geometry_mm':[30,20],'requires_tool':'reference-gauge','tool_min_g':2,'minutes':3,'authority':'NONE','evidence_level':'SYNTHETIC_GEOMETRY_AND_SOURCE_REPLAY'}
def pair_recipes(good,target):
 require(target in ('matched-kit','new-kit') and len(good)==len(set(good)) and len(good)<=9,'Bounded pair expansion')
 return [recipe(f'pair-{a}-{b}',{'tab:'+a:1,'tab:'+b:1},{target:2},3,[f'pair-{a}-{b}','calibration'],'reference-gauge',2) for a,b in itertools.combinations(sorted(good),2)]
def build_model(arr,frames=R/'fixtures/frames',board_ok=True,calibration_ok=True,stage='full'):
 require(arr['schema']=='genesis-quarry.arrivals/v1' and arr['synthetic'] is True and arr['authority']=='NONE','Synthetic specimen only')
 require(type(arr['manual_minutes']) is int and 0<=arr['manual_minutes']<=60,'Time bound')
 require(len(arr['parts'])<=9 and len({x['id'] for x in arr['parts']})==len(arr['parts']),'Unique bounded part roster')
 require(stage in ('board','gauge','full'),'Finite stage')
 original=parent['custody']; stock={};held={}
 for l in G['lots']:
  k=l['id'];where=stock if original[k]['assessment']['status']=='HUMAN_REVIEWED_PICKUP_PROPOSAL_ONLY' else held
  where['lot:'+k]=l['grams']
 obs=[measure_arrival(x,frames) for x in arr['parts']]
 good=[o['id'] for o in obs if o['status']=='MATCHED_FOR_SYNTHETIC_CRAFT']
 for o in obs:(stock if o['id'] in good else held)['tab:'+o['id']]=1
 gauge=arr['gauge-card'];require(type(gauge['grams']) is int and 0<=gauge['grams']<=2,'Gauge-card stock bound')
 gauge_good=gauge['material']=='clean paper' and gauge['identity']=='identified' and gauge['permission'] is True and gauge['condition']=='pass'
 (stock if gauge_good else held)['gauge-card']=gauge['grams']
 # Exact parent allocation, from actual verified recipe and returned stock, not an invented receipt.
 selected=next(v for v in parent['alternatives'] if v['route']==parent['selected'])
 parent_plan=selected['receipt']['plan']; require(parent_plan==['recover-intact-clips','assemble-wood-reuse'],'Parent recipe differs')
 parent_rec={r['id']:r for r in selected['fixture']['recipes']}
 rec=parent_rec[parent_plan[1]]; allocated={k:v for k,v in rec['produce'].items() if k.startswith('allocated:')}
 source_inputs={k:v for k,v in rec['consume'].items() if k.startswith(('lot:','recovered:'))}
 mass=sum(allocated.values());require(mass==68 and sum(source_inputs.values())==68,'Parent material allocation')
 calfile=frames/('calibration.pgm' if calibration_ok else 'calibration-bad.pgm')
 calibr=match_measure(calfile)
 gated={'parent-witness':'verified' if board_good(board_ok) else 'denied','gauge-card':'verified' if gauge_good else 'denied','calibration':'verified' if calibr else 'denied'}
 recipes=[recipe('recover-intact-clips',{'lot:clips':12},{'recovered:clips':12},1,['parent-witness']),
          recipe('assemble-board',source_inputs,{'sorting-board':mass},3,['parent-witness'],growth=True)]
 # A distinct newly recovered instrument: manually drawn reference gauge. No new stock token appears without source mass.
 if stage in ('gauge','full'):
  recipes.append(recipe('mark-reference-gauge',{'gauge-card':2},{'reference-gauge':2},3,['parent-witness','gauge-card','calibration'],'sorting-board',mass,True))
 # This is a bounded derived family of feasible combinations, not arbitrary new code synthesis.
 if stage=='full':
  for pair in pair_recipes(good,'matched-kit'):
   gated[pair['id']]='verified';recipes.append(pair)
 f=dict(synthetic=True,budget_cents=0,stock_g=stock,quarantine_g=held,cell_minutes={'hand':arr['manual_minutes']},demand_g={'matched-kit':4},tool_targets_g={'sorting-board':mass,'reference-gauge':2},recipes=recipes,gates=gated)
 evidence={'parent_archive_sha256':PARENT_SHA,'parent_plan_sha256':digest(parent),'parent_witness_sha256':digest(old_witness),'parent_selected':parent['selected'],'parent_image_match':board_good(board_ok),'calibration':{'sha256':sha(calfile),'xy_mm':native_measure(calfile),'match':calibr},'arrivals':obs,'eligible':good,'authority':'NONE','physical_observation':False}
 return f,evidence

def run_case(arr,**kw):
 f,e=build_model(arr,**kw);fixed=factory.search(f,allow_growth=False,depth=7,limit=30000);grown=factory.search(f,allow_growth=True,depth=7,limit=30000)
 require(not fixed['truncated'] and not grown['truncated'],'Unresolved bound')
 require(factory.verify(f,fixed) and factory.verify(f,grown),'Native independent replay failed')
 return {'fixture':f,'evidence':e,'fixed':fixed,'grown':grown,'physical_execution':False}
def main():
 a=read(R/'fixtures/arrivals.json')
 full=run_case(a); staged={s:run_case(a,stage=s) for s in ('board','gauge')}
 controls={'failed_board':run_case(a,board_ok=False),'failed_calibration':run_case(a,calibration_ok=False)}
 b=copy.deepcopy(a);b['manual_minutes']=7;controls['time_shortfall']=run_case(b)
 q=copy.deepcopy(a);q['parts']=[v for v in q['parts'] if v['id'] not in ('C','D','E')];controls['scarce_stock']=run_case(q)
 save(R/'evidence/growth.json',{'schema':'genesis-quarry.growth/v1','source_sha256':digest(a),'full':full,'stages':staged,'controls':controls,'authority':'NONE','physical_execution':False})
 print('fixed',full['fixed']['unmet_demand_g'],'grown',full['grown']['plan'],full['grown']['unmet_demand_g'])
if __name__=='__main__':main()
