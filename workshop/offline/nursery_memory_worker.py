"""Native Nebula Fractal Memory storage for six isolated seed-world histories."""
import sys,json,pathlib,os
ROOT=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
import living_nebula_worker as native
from fractal import Memory,digest
from nebula import Store
def req(v,m):
 if not v:raise ValueError(m)
def run(home,op,checkpoint,result=None):
 store=Store(home);mem=Memory(store.db);out=[]
 try:
  for group in ('isolated','shared'):
   for seed in checkpoint[group]:
    session=group+'-'+seed['id'];state={'schema':'nursery.seed-state/v1','group':group,'seed':seed['id'],'purpose':seed['purpose'],'weights':seed['weights'],'checkpoint_sha256':checkpoint['checkpoint_sha256'],'history_cuts':[h['field_sha256'] for h in seed['history']]}
    text=json.dumps(state,ensure_ascii=False,sort_keys=True,separators=(',',':'));title='Synthetic seed '+seed['id']
    records=mem.current(session);req(len(records)<=1,'Unexpected seed records.')
    if not records:
     req(op=='keep','Seed state absent at cold return.')
     r=mem.revise(session,{'kind':'observation','state':'reported','title':title,'text':text},internal_witness={'type':'operator','source':'synthetic local rehearsal; not human experience'})
    else:r=records[0]
    history=mem.history(session,r['id']);req(history[-1]['text']==text and history[-1]['revision']==1,'Seed memory disagrees with checkpoint.')
    previous=None
    for h in reversed(history):
     body={k:v for k,v in h.items() if k not in ('id','revision','digest','at')};req(body['previous_digest']==previous and digest({'session':session,'id':r['id'],'revision':h['revision'],'body':body})==h['digest'],'Seed memory revision changed.')
     previous=h['digest']
    if op=='return':
     returned={**state,'heldout':[{k:v for k,v in x.items() if k in ('probe',group)} for x in result['comparisons'] if x['seed']==seed['id']],'result_sha256':result['result_sha256']}
     new=json.dumps(returned,sort_keys=True,ensure_ascii=False,separators=(',',':'))
     if r['revision']==1:r=mem.revise(session,{'id':r['id'],'expected':1,'kind':'observation','state':'reported','title':title,'text':new},internal_witness={'type':'operator','source':'synthetic cold replay, not human experience'})
     else:req(r['revision']==2 and r['text']==new,'Unexpected return history.')
    out.append({'session':session,'id':r['id'],'revision':r['revision'],'digest':r['digest'],'initial_digest':history[-1]['digest']})
  req(len({x['id'] for x in out})==6,'Seed memory identity collision.')
  return {'records':out,'authority':'none'}
 finally:store.close()
if __name__=='__main__':
 try:
  os.umask(0o077);a=json.load(sys.stdin);print(json.dumps(run(pathlib.Path(sys.argv[1]),a['op'],a['checkpoint'],a.get('result'))))
 except Exception as e:print(json.dumps({'error':str(e)[:500]}));sys.exit(1)
