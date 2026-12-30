"""Cold return: use actually retained simulated tooling to process a distinct new lot."""
from growth import *
from audit_growth import audit
from register_capability import validate_registry
def next_batch(previous,arr,withdraw=False,calibration_ok=True):
 require(arr['schema']=='genesis-quarry.arrivals/v1' and arr['synthetic'] is True and arr['authority']=='NONE','Synthetic only')
 require(len(arr['parts'])<=3 and len({x['id'] for x in arr['parts']})==len(arr['parts']) and all(x['id'] in 'JKL' for x in arr['parts']),'Independent bounded second batch')
 require(type(arr['manual_minutes']) is int and 0<=arr['manual_minutes']<=30,'Time bound')
 registry=validate_registry(previous,read(R/'evidence/registry.json'))
 w=audit(previous)['checks']['full']['grown']
 f0=previous['full']['fixture'];p0=previous['full']['grown']
 require(factory.verify(f0,p0) and w['final_stock_g']==p0['stock_g'],'Parent simulation not verified')
 stock=p0['stock_g'].copy();held=p0['quarantine_g'].copy()
 require(stock.get('reference-gauge')==2 and stock.get('sorting-board')==68,'Tool state not available at restart')
 if withdraw:held['reference-gauge']=stock.pop('reference-gauge')
 arrivals=[measure_arrival(x,R/'fixtures/frames') for x in arr['parts']]
 good=[o['id'] for o in arrivals if o['status']=='MATCHED_FOR_SYNTHETIC_CRAFT']
 for o in arrivals:
  k='tab:'+o['id'];require(k not in stock and k not in held,'Arrival previously allocated')
  (stock if o['id'] in good else held)[k]=1
 calfile=R/'fixtures/frames'/('calibration.pgm' if calibration_ok else 'calibration-bad.pgm')
 cal=match_measure(calfile);gates={'calibration':'verified' if cal else 'denied'}
 recipes=pair_recipes(good,'new-kit')
 for item in recipes:gates[item['id']]='verified'
 f=dict(synthetic=True,budget_cents=0,stock_g=stock,quarantine_g=held,cell_minutes={'hand':arr['manual_minutes']},demand_g={'new-kit':2},tool_targets_g={},recipes=recipes,gates=gates)
 p=factory.search(f,depth=3,limit=1000,allow_growth=False)
 require(factory.verify(f,p) and not p['truncated'],'Native continuation replay did not verify')
 require(p['stock_g']['matched-kit']==4 and p['stock_g']['sorting-board']==68,'Prior products not preserved')
 return {'ancestor_sha256':digest(previous),'operation_registry_sha256':digest(registry),'arrival_sha256':digest(arr),'fixture':f,'plan':p,'arrival_evidence':arrivals,'calibration':{'sha256':sha(calfile),'match':cal},'withdrawn':withdraw,'physical_execution':False,'authority':'NONE'}
def main():
 old=read(R/'evidence/growth.json');a=read(R/'fixtures/second-arrivals.json')
 save(R/'evidence/continuation.json',{'schema':'genesis-quarry.continuation/v1','retained':next_batch(old,a),'withdrawn':next_batch(old,a,withdraw=True),'bad_calibration':next_batch(old,a,calibration_ok=False)})
 print('cold batch:',read(R/'evidence/continuation.json')['retained']['plan']['plan'])
if __name__=='__main__':main()
