"""Genesis Quarry: fixed, inspectable synthetic planning adapter over native Matter Compiler."""
import copy,json,sys,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'native'))
from homology import fixture,recipe,c
from forage.ledger import assess, cold_verify
from question_first.robot_garden import _image_bounds

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,x):Path(p).write_bytes(canonical(x)+b'\n')
def require(x,msg):
 if not x:raise ValueError(msg)

def custody(lot):
 i=lot['id']; hazards=['UNKNOWN_CHEMICAL'] if lot['identity']!='identified' else (['UNCERTAIN_CONTAMINATION'] if lot['inspection']!='pass' else [])
 lead=dict(schema='static-os.forage-lead/v0',lead_ref='fixture:garage-'+i,item_ref='fixture:lot-'+i,description=lot['source'],category='TECH_PARTS' if i in ('clips','electronics','appliance') else 'GENERAL_MATERIAL',source_kind='DIRECT_OWNER_OFFER' if lot['permission'] else 'UNKNOWN',land_class='PRIVATE' if lot['permission'] else 'UNKNOWN',site_ref='fixture:garage',steward_ref='fixture:owner',purpose='COMMUNITY_NONCOMMERCIAL',quantity={'amount':lot['grams'],'unit':'GRAM'},hazards=hazards,observation='Synthetic fixture; no actual material has been handled',operator_claim_of_ownership=False)
 review=None
 if lot['permission']:
  review=dict(schema='static-os.forage-human-review/v0',lead_ref=lead['lead_ref'],reviewer_ref='fixture:human-reviewer',reviewed_on='2026-12-28',decision='SCOPED_PERMISSION_ASSERTED',authority_kind='SOURCE_OWNER',authority_ref='fixture:owner',basis='DIRECT_OWNER_GRANT',evidence_ref='fixture:synthetic-review-'+i,scope=dict(site_ref=lead['site_ref'],item_ref=lead['item_ref'],max_amount=lot['grams'],unit='GRAM',purpose=lead['purpose'],valid_from='2026-12-28',valid_until='2026-12-28',permission_action='ENTER_AND_REMOVE_SPECIFIED_ITEMS'),entry_and_removal_checked_by_human=True,site_and_species_rules_checked_by_human=True,hazard_review_by_human='CLEAR' if not hazards else 'SPECIALIST_REVIEW_NEEDED',evidence_authenticated_by_software=False)
 result=assess(lead,review);cold_verify(lead,review,result)
 return dict(lead=lead,review=review,assessment=result,synthetic=True)

# Fixed recipes. Distinguish whole recovered objects, final allocated masses and accounted trim.
# Each output key includes a corresponding source lot; no physical transformations of plastic/electronics.
ROUTES={
 'wood-reuse':dict(base='wood',grams=48,paper=8,trim=0,minutes=4,rank=0,thickness=8),
 'hdpe-reuse':dict(base='hdpe',grams=73,paper=8,trim=0,minutes=5,rank=1,thickness=8),
 'card-fallback':dict(base='paper',grams=20,paper=0,trim=4,minutes=7,rank=2,thickness=2)}
def model(g,route):
 require(g['schema']=='genesis-quarry.garage/v1' and g['synthetic'] is True and g['authority']=='NONE','Synthetic only')
 lots={l['id']:l for l in g['lots']}
 require(len(lots)==len(g['lots']) and 1<=len(lots)<=8,'Unique bounded lots')
 require(all(i in ['wood','hdpe','paper','clips','appliance','electronics','unknown','metal'] and type(l['grams']) is int and 0<l['grams']<=10000 for i,l in lots.items()),'Bounded stock')
 assessments={i:custody(l) for i,l in lots.items()}
 stock={'lot:'+i:l['grams'] for i,l in lots.items()}
 require(type(g['energy_minutes']) is int and 0<=g['energy_minutes']<=60,'Bounded hand work')
 stock.update({'time':g['energy_minutes'],'slot:board':1})
 gates={'eligible:'+i:('verified' if a['assessment']['status']=='HUMAN_REVIEWED_PICKUP_PROPOSAL_ONLY' else 'denied') for i,a in assessments.items()}
 def compatible(k,dim):
  x=lots.get(k,{});return x.get('dimensions_mm')==dim
 gates.update({'compatible:clips':'verified' if compatible('clips',[8,8,4]) else 'denied','compatible:wood':'verified' if compatible('wood',[120,80,8]) else 'denied','compatible:hdpe':'verified' if compatible('hdpe',[120,80,8]) else 'denied','compatible:paper':'verified' if compatible('paper',[150,100,2]) else 'denied','manual-tools':'verified' if {'ruler','pencil','blunt scissors','manual inspection'}<=set(g['tools']) else 'denied'})
 spec=ROUTES[route];b=spec['base']
 # recover loose clips without dismantling anything: native read gate and mass move.
 recipes=[recipe('recover-intact-clips',{'lot:clips':12},{'recovered:clips':12},0,['eligible:clips','compatible:clips'])]
 inp={'lot:'+b:spec['grams'],'recovered:clips':12,'slot:board':1,'time':spec['minutes']}
 if spec['paper']:inp['lot:paper']=spec['paper']
 out={'allocated:'+b:spec['grams']-spec['trim'],'allocated:clips':12,'capability:sorting-board':1}
 if spec['paper']:out['allocated:paper']=spec['paper']
 if spec['trim']:out['waste:paper']=spec['trim']
 recipes.append(recipe('assemble-'+route,inp,out,0,['eligible:'+b,'compatible:'+b,'eligible:paper','compatible:paper','manual-tools']))
 f=fixture(stock,recipes,{'board':{'capability:sorting-board':1}},0,gates)
 return f,assessments
def compile_garage(g):
 routes=[]
 for r,s in ROUTES.items():
  f,a=model(g,r);p=c.solve(f,'board',depth=3,limit=300)
  require(not p['truncated'],'Bounded search did not resolve')
  isfound=p['status']=='plan_found';require(not isfound or c.verify(f,p),'Native replay failed')
  routes.append(dict(route=r,fixture=f,receipt=p,rank=[s['trim'],s['rank'],s['minutes']],native_verified=isfound))
 viable=[x for x in routes if x['native_verified']]
 selected=min(viable,key=lambda x:x['rank'])['route'] if viable else None
 return dict(schema='genesis-quarry.plan/v1',source_sha256=sha(canonical(g)),custody=a,alternatives=routes,selected=selected,authority='NONE',physical_execution=False)

def pgm(w,h,wrong=False):
 # Independent synthetic camera stimulus. No fabricated signed fabrication request.
 W,H=w*2+20,h*2+20; w2=w*2-(12 if wrong else 0); pix=bytearray([255])*(W*H)
 for y in range(10,10+h*2):pix[y*W+10:y*W+10+w2]=bytes(w2)
 return f'P5\n{W} {H}\n255\n'.encode()+pix

def inspection(image,expected=(120,80)):
 b=_image_bounds(image);xy=[b['width_px']/2,b['height_px']/2]
 return dict(kind='synthetic pixels; native Robot Garden bounding-box primitive',sha256=sha(image),measured_mm=xy,expected_mm=list(expected),status='MATCH' if all(abs(x-y)<=0.6 for x,y in zip(xy,expected)) else 'HOLD_FAILED_INSPECTION',physical_observation=False,authority='NONE')

def main():
 g=read(R/'garage.json');p=compile_garage(g);save(R/'evidence/plan.json',p)
 image=pgm(120,80);failure=pgm(120,80,True)
 for name,im in [('match',image),('failed',failure)]:
  (R/'evidence'/f'{name}.pgm').write_bytes(im);save(R/'evidence'/f'{name}-inspection.json',inspection(im))
 print('selected:',p['selected'])
if __name__=='__main__':main()
