"""Civilization Seed 003: typed, local, bounded planning, not physical execution."""
import argparse, hashlib, json, pathlib, sys, subprocess, tempfile, math
from contextlib import contextmanager
R=pathlib.Path(__file__).resolve().parent
def require(ok,reason):
    if not ok: raise ValueError(reason)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify_sources():
    pins=json.loads((R/'DONORS.json').read_text())
    require(all(sha(R/k)==v for k,v in pins.items()),'HOLD changed or missing source')
verify_sources()
sys.path[:0]=[str(R/'native/hand'),str(R/'native/appleseed'),str(R/'native/guild')]
import hand as H
import cultivate as A

def integer(x,lo,hi):return type(x) is int and lo<=x<=hi
def validate(f):
    require(type(f)==dict and set(f)=={'schema','mode','item','need','lots','capacity','checked_load'},'HOLD field shape')
    require(f['schema']=='village.field/v1' and f['mode'] in ('practice','personal'),'HOLD field schema')
    require(type(f['item']) is str and 0<len(f['item'].strip())<=80,'HOLD item label')
    require(integer(f['need'],1,256) and integer(f['capacity'],1,16),'HOLD quantity/capacity, enter whole numbers')
    require(f['checked_load'] is True,'HOLD choose a load you can safely handle')
    require(type(f['lots']) is list and len(f['lots'])<=12,'HOLD lot bound')
    ids=set()
    for l in f['lots']:
        require(type(l)==dict and set(l)=={'id','quantity','identity','permission','condition'},'HOLD lot shape')
        require(type(l['id']) is str and 0<len(l['id'])<=32 and l['id'] not in ids,'HOLD duplicate lot')
        ids.add(l['id'])
        require(integer(l['quantity'],0,256) and l['identity'] in ('checked','unknown') and l['permission'] in ('allowed','unknown','denied') and l['condition'] in ('usable','unknown','failed'),'HOLD lot values')
    return f

def eligible(c):
    f=validate(c['field'])
    rows=[]
    for l in f['lots']:
        reasons=[k for k,v in [('identity','checked'),('permission','allowed'),('condition','usable')] if l[k]!=v]
        rows.append({'id':l['id'],'quantity':l['quantity'],'eligible':not reasons,'holds':reasons})
    return rows

def allocate(c):
    f=c['field'];remaining=f['need'];rows=[]
    for l in c['eligible']:
        n=min(remaining,l['quantity']) if l['eligible'] else 0
        remaining-=n
        rows.append({**l,'allocated':n,'unallocated':l['quantity']-n})
    return {'need':f['need'],'allocated':f['need']-remaining,'shortfall':remaining,'lots':rows,'conserved':all(x['allocated']+x['unallocated']==x['quantity'] for x in rows)}

def batch(c):
    x=c['allocation']['allocated'];cap=c['field']['capacity']
    if 'admitted' in c:
        a=c['admitted'];w=A.World(a['state'])
        try:
            w.verify();p,q,_=w.local_response(a['response'])
            recipe=p['recipe']
            require(recipe==({'family':'affine','a':1,'b':0} if cap==1 else {'family':'ceil-div','divisor':cap}),'HOLD recipient tool does not match actual capacity')
            trips=w.run(a['response'],x,True)['output']
        finally:w.db.close()
        origin='recipient-admitted Appleseed recipe'
    else:
        recipe={'family':'affine','a':1,'b':0} if cap==1 else {'family':'ceil-div','divisor':cap}
        trips=A.compute(recipe,x);origin='known local Appleseed arithmetic'
    batches=[cap]*(x//cap)+([x%cap] if x%cap else [])
    require(trips==len(batches) and sum(batches)==x,'HOLD independent packing check')
    return {'trips':trips,'batches':batches,'capacity':cap,'tool':recipe,'origin':origin}
def result(c):
    f=c['field'];a=c['allocation'];b=c['batch']
    return {'schema':'village.plan-result/v1','mode':f['mode'],'item':f['item'],'requested':a['need'],'planned':a['allocated'],'shortfall':a['shortfall'],'trips':b['trips'],'batches':b['batches'],'lots':a['lots'],'capacity':b['capacity'],'conserved':a['conserved'],'status':'PROPOSAL_ONLY' if not a['shortfall'] else 'PARTIAL_PROPOSAL' if a['allocated'] else 'HOLD_NO_ELIGIBLE_STOCK','actual_moved':None,'actual_helpfulness':None,'authority':'NONE'}

# Reuse the exact Composing Hand search/validator/executor at its existing operator
# boundary. These wrappers are newly authored. No imported recipe defines code.
def operators(received=False):
    return {'village.inventory':(('field',),'eligible',1,eligible),
            'village.allocate':(('field','eligible'),'allocation',1,allocate),
            'village.batch':(('field','allocation')+(('admitted',) if received else ()),'batch',1,batch),
            'village.return':(('field','allocation','batch'),'result',1,result)}
@contextmanager
def repertoire(received=False):
    old=H.OPS;H.OPS=operators(received)
    try:yield
    finally:H.OPS=old
def compose(f,admitted=None,frozen=None):
    verify_sources();validate(f)
    c={'field':f}
    if admitted is not None:c['admitted']=admitted
    with repertoire(admitted is not None):
        route=frozen if frozen is not None else H.plan(c.keys(),['result'])
        return route,H.execute(route,c,True)
def validate_spec(spec):
    require(type(spec)==dict and set(spec)=={'schema','tool','route','scope','contains_private_stock','authority','recipient_admission_required'},'HOLD spec shape')
    require(spec['schema']=='village.reusable/v1' and spec['scope']=='bounded arithmetic and typed input' and spec['contains_private_stock'] is False and spec['authority']=='NONE' and spec['recipient_admission_required'] is True,'HOLD spec contract')
    A.recipe(spec['tool'])
    with repertoire(True):
        H.check_plan(spec['route'])
        require(spec['route']['inputs']==['admitted','field'] and spec['route']['goals']==['result'],'HOLD wrong compound interface')
    return spec
def extend_from_admitted(world,response,request,spec,confirm=False):
    """Construct a native response from retained admitted recipe, not candidate search.
    Only local explicit consent; recipient retains withheld challenge and admission."""
    require(confirm is True,'HOLD donor consent')
    validate_spec(spec);world.verify()
    prior,_,_=world.local_response(response)
    row=world.db.execute("select verdict from decisions where id=?",(response,)).fetchone()
    require(row and row[0]=='accept' and prior['recipe']==spec['tool'],'HOLD source tool not admitted')
    req=world.get(request);A.request_payload(req)
    require(req['origin']!=world.id and A.match(spec['tool'],req['examples']),'HOLD inherited recipe does not fit examples')
    new=A.pack({'schema':A.SCHEMA,'kind':'response','origin':world.id,'request_id':request,'recipient':req['origin'],'recipe':spec['tool']})
    with world.db:
        if world.put(new):world.log('inherited-response-created',{'id':new['id'],'request_id':request,'prior_response':response})
    return new['id']

def direct(f):
    c={'field':validate(f)}
    c['eligible']=eligible(c);c['allocation']=allocate(c);c['batch']=batch(c)
    return result(c)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('field',type=pathlib.Path);p.add_argument('--out',type=pathlib.Path);p.add_argument('--frozen',type=pathlib.Path)
    p.add_argument('--state',type=pathlib.Path);p.add_argument('--response')
    a=p.parse_args()
    require(a.field.stat().st_size<65536,'HOLD input too large')
    f=A.parse_json(a.field.read_text(encoding='utf-8'))
    require(bool(a.state)==bool(a.response),'HOLD both recipient state and response required')
    adm={'state':str(a.state),'response':a.response} if a.state else None
    plan,ret=compose(f,adm,H.read(a.frozen) if a.frozen else None)
    out={'route':plan,'return':ret}
    if a.out:
        with a.out.open('x',encoding='utf-8') as file:json.dump(out,file,indent=2,ensure_ascii=False)
    else:print(json.dumps(out,indent=2,ensure_ascii=False))
if __name__=='__main__':
    try:main()
    except (ValueError,OSError,KeyError,TypeError) as e:raise SystemExit('HOLD: '+str(e))
