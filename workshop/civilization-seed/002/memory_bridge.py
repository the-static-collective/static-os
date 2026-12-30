"""Native Static Memory Home retains the digital admission and its proof across processes."""
from growth import *
from register_capability import validate_registry
from audit_growth import audit
from audit_continuation import check_return
sys.path.insert(0,str(P/'native/workshop/offline'))
from static_memory import MemoryHome
def write(root):
 p=read(R/'evidence/growth.json');r=validate_registry(p,read(R/'evidence/registry.json'));m=MemoryHome(root)
 data={'registry_sha256':digest(r),'prior_receipt_sha256':digest(p),'witness_sha256':digest(audit(p)),'level':'DIGITAL_ONLY','physical_admission':False}
 card=m.put(app='genesis-quarry',key='match-pair-v1',kind='digital-capability',title='Matched craft-layout tab pairs',summary='Checked simulated gauge use; actual manufacture and permission remain unestablished.',payload=data,source={'parent_seed':PARENT_SHA},confirmed=True)
 print(json.dumps({'memory_id':card['id'],'verification':m.verify()}))
def reopen(root):
 p=read(R/'evidence/growth.json');r=validate_registry(p,read(R/'evidence/registry.json'));m=MemoryHome(root)
 head=m.head('genesis-quarry','match-pair-v1');require(head,'No retained admission')
 card=m.read(head['id'],'genesis-quarry');require(card['payload']['registry_sha256']==digest(r) and card['payload']['prior_receipt_sha256']==digest(p),'Memory not bound to current evidence')
 c=read(R/'evidence/continuation.json');a=read(R/'fixtures/second-arrivals.json');w=check_return(p,a,c['retained'])
 print(json.dumps({'memory_id':head['id'],'verified':m.verify(),'cold_new_pairs':w['new_pairs'],'physical_execution':False}))
if __name__=='__main__':
 mode,root=sys.argv[1:];require(mode in ('keep','return'),'Mode')
 (write if mode=='keep' else reopen)(Path(root).resolve())
