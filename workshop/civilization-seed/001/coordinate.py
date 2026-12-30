"""Explicit native queue admission, local simulation, then private Memory Home card."""
import os,sys,json,tempfile
from pathlib import Path
from quarry import *
from witness import check
def coordinate(home):
 home=Path(home).resolve();home.mkdir()
 native=R/'native/workshop/forge/foundry-005'
 sys.path.insert(0,str(native/'native/capillary'));from capillary import select_capability
 d=read(native/'discovery.json');route=select_capability('foundry.local-worker',d['radar'],d['declarations'])
 require(route['status']=='HELD_EXACT_SOURCE_CANDIDATE' and route['execution']=='NONE','Held native worker candidate only')
 os.environ.update(GHOT_HOME=str(home/'ghot'),GHOT_ADAPTER_MANIFESTS=str(R/'adapter-manifest.json'),GENESIS_JOB_HOME=str(home/'jobs'))
 sys.path.insert(0,str(native/'native/ghot'));from reference_node import execute
 g=read(R/'garage.json');packet=dict(schema='genesis-quarry.submission/v1',fixture_sha256=sha(canonical(g)),confirmed=True)
 _,r=execute('genesis.garage.plan.submit',packet,constraints={'queue_only':True,'execution':False,'publication':False,'hardware':False})
 require(r['status']=='ok',str(r.get('error')));q=r['output']['result'];path=home/'jobs'/q['id']/'state.json';require(read(path)==q and q['state']=='QUEUED','Not queued')
 # Explicitly run bounded local simulation after admission; no machine execution.
 require(q['fixture_sha256']==sha(canonical(g)),'Input changed')
 q['state']='RUNNING';save(path,q)
 try:
  plan=compile_garage(g);proof=check(g,plan);require(plan['selected']=='wood-reuse','Unexpected fixture result')
  q.update(state='SUCCEEDED_SIMULATION',plan_sha256=sha(canonical(plan)));save(path,q)
 except BaseException:
  q['state']='HOLD';save(path,q);raise
 sys.path.insert(0,str(R/'native/workshop/offline'));from static_memory import MemoryHome
 mem=MemoryHome(home/'memory');m=mem.put(app='genesis-quarry',key='first-board',kind='capability-candidate',title='Parts sorting board',summary='Synthetic verified plan; physical validation still held.',payload={'plan_sha256':q['plan_sha256'],'witness':proof,'physical':False},source={'fixture_sha256':packet['fixture_sha256']},confirmed=True)
 reopened=MemoryHome(home/'memory');require(reopened.read(m['id'],'genesis-quarry')['payload']['plan_sha256']==q['plan_sha256'],'Cold memory read failed')
 return {'capillary':route,'ghot_receipt':r['receipt_id'],'job':q,'memory_id':m['id'],'memory_verified':reopened.verify(),'publication':False,'native_worker_historical_pin':True}
if __name__=='__main__':
 with tempfile.TemporaryDirectory() as t:
  z=coordinate(Path(t)/'run')
  save(R/'evidence/coordination.json',z)
  print(z['job']['state'],z['memory_verified'])
