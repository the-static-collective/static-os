#!/usr/bin/env python3
"""025: finite native instrument composition, independent checks, private receipts.
No archive code execution, shell, model, network, automatic adoption, or OS sandbox claim.
The closed, reviewed grammar is intentionally much smaller than the archive.
"""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, sys, time, difflib, os
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime, timezone
from static_memory import MemoryHome, req
import callosum as c
import curious

ROOT=Path(__file__).resolve().parent
SCHEMA='static-workshop.laboratory/v1'; APP='alphabet'; KEY='experimental-organism'
KIND='static-workshop.laboratory-memory/v1'
PINS={
 'donors/compost/documents.py':('084fb50041d6999931a8d544a56a4ff833f5488f582471935284ea4dca6c1dcd','static-workbench'),
 'donors/carpcrater/line_tool.py':('a9e0bef5280cf152c5f3ca8f6ac55641702620c1e756a3d19bb531c8acbac0dd','static-os'),
 'atlas/source/weave-broadside.py':('5cd43ca8aa9ebece42746203a61e56ff5115974496ec02b6df5b80ae1ba1abfc','static-os'),
 'donors/ghot-025/power_field.py':('36a70249041153c2073070882ea0f94ac4a26b48c52dec1018f677308c53cfb4','GHoT'),
 'donors/motif/reason_spine.py':('408572e492beae578910eac077042ccee093ec1e64572d2efa0f98ec5a726a4c','MOTIF'),
 'donors/free-graph/fg.py':('07b5bed216dce2700a5a18491e22dfd9f6dbcdf49cb6c5eadbd5aebf7a8b6a11','Free Graph validator')}
MAX_BYTES=8192; MAX_DEPTH=7; MAX_EVAL=6000; BEAM=48; MAX_CANDIDATES=12; MAX_HISTORY=32
OPERATIONS=('trim','nonblank','basename','stem','lower','upper','unique','sort','reverse','audio','underscores')

def utc():return datetime.now(timezone.utc).isoformat()
def digest(x):return c.digest(x)
def bytes_sha(x):return hashlib.sha256(x).hexdigest()
def checked_file(path,limit=2*1024*1024):
    p=Path(path);req(p.is_file() and not p.is_symlink() and p.stat().st_size<=limit,'Use a bounded regular local file.')
    raw=p.read_bytes();req(len(raw)<=limit,'File exceeded bound.');return raw
def read_json(path):return json.loads(checked_file(path))
def text(v):
    req(type(v) is str and len(v.encode('utf-8'))<=MAX_BYTES and '\0' not in v,'Expected bounded UTF-8 text.');return v

def write_new(path,raw):
    # An artifact must not overwrite input or existing work, even if a path races.
    p=Path(path);req(not p.exists() and not p.is_symlink(),'Choose a new artifact path.')
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(raw)

def write_json(path,data):write_new(path,(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode())

def module(rel,name):
    path=ROOT/rel;raw=path.read_bytes();req(bytes_sha(raw)==PINS[rel][0],'Source pin mismatch: '+rel)
    # Execute the exact checked bytes, not a cached .pyc or a second path lookup.
    from types import ModuleType
    mod=ModuleType(name);mod.__file__=str(path);sys.modules[name]=mod
    try:exec(compile(raw,str(path),'exec'),mod.__dict__)
    except BaseException:sys.modules.pop(name,None);raise
    return mod

class Lab:
    def __init__(self):
        for rel,(pin,_) in PINS.items():req(bytes_sha((ROOT/rel).read_bytes())==pin,'Source pin mismatch: '+rel)
        c.verify_donors()
        self.docs=module('donors/compost/documents.py','lab_native_documents')
        self.carp=module('donors/carpcrater/line_tool.py','lab_native_carp')
        self.ghot=module('donors/ghot-025/power_field.py','lab_native_power')
        self.weave=module('atlas/source/weave-broadside.py','lab_native_weave')
        self.motif=module('donors/motif/reason_spine.py','lab_native_motif')
        self.catalog={}
        self._offer('html-visible','html','text','static-workbench','donors/compost/documents.py','decode',1)
        for op in OPERATIONS:self._offer('line-'+op,'text','text','static-os','donors/carpcrater/line_tool.py','transform',1)
        self._offer('broadside-lines','text','text','static-os','atlas/source/weave-broadside.py','read + expand',2)
        self._offer('broadside-html','text','html','static-os','atlas/source/weave-broadside.py','read + expand + render_html',2)
    def _offer(self,id,source,target,owner,rel,symbol,cost):
        row={'id':id,'input':source,'output':target,'owner':owner,'source_path':rel,'source_sha256':PINS[rel][0], 'symbol':symbol,'cost_hint':cost,'effects':'PURE_BOUNDED_TEXT','capability':'runtime.'+id}
        row['contract_sha256']=digest(row);self.catalog[id]=row
    def discover(self):
        power=self.ghot.probe_power()
        offered=self.ghot.apply_power_policy([dict(o,available=True) for o in self.catalog.values()],power)
        return {'schema':SCHEMA,'power':power,'offers':offered,'catalog_sha256':digest(self.catalog),'authority':'NONE','scope':'Bundled reviewed instruments only; archive search leads are not offers.'}
    def available(self):
        report=self.discover();return {o['id'] for o in report['offers'] if o['available']},report
    def step(self,kind,value,id,available):
        req(id in self.catalog and id in available,'Unknown or withdrawn instrument: '+str(id));row=self.catalog[id]
        req(row['input']==kind,'Typed interface mismatch: '+id);text(value)
        if id=='html-visible':
            k,out=self.docs.decode('input.html',value.encode());req(k=='text','Unexpected source type.')
        elif id in ('broadside-lines','broadside-html'):
            b=self.weave.expand(self.weave.read(value));out='\n'.join(b.lines) if id=='broadside-lines' else self.weave.render_html(b)
        else:out=self.carp.transform(value,[id.removeprefix('line-')])
        return row['output'],text(out)
    def execute(self,route,kind,value,available,trace=False):
        req(type(route) is list and 1<=len(route)<=MAX_DEPTH,'Invalid finite route.');steps=[];start=time.perf_counter()
        for id in route:
            req(type(id) is str,'Invalid instrument id.');before=kind,value;kind,value=self.step(kind,value,id,available)
            if trace:
                row=self.catalog[id];steps.append({'id':id,'owner':row['owner'],'contract_sha256':row['contract_sha256'],'input_type':before[0],'output_type':kind,'input_sha256':bytes_sha(before[1].encode()),'output_sha256':bytes_sha(value.encode()),'effects':'PURE_BOUNDED_TEXT'})
        return {'kind':kind,'value':value,'steps':steps,'elapsed_seconds':round(time.perf_counter()-start,6)}
    def task(self,task):
        req(type(task) is dict and set(task) in ({'goal','input_kind','train'},{'goal','input_kind','output_kind','train'}),'Use goal, input_kind, optional output_kind, and train only.')
        text(task['goal']);req(bool(task['goal'].strip()),'Goal is required.');req(task['input_kind'] in ('text','html') and task.get('output_kind','text') in ('text','html'),'Unsupported typed port.')
        pairs=task['train'];req(type(pairs) is list and 2<=len(pairs)<=4,'Supply 2-4 teaching examples.')
        for r in pairs:
            req(type(r) is dict and set(r)=={'input','expected'},'Training example shape.');text(r['input']);text(r['expected'])
        req(len({r['input'] for r in pairs})==len(pairs),'Distinct teaching inputs required.')
        req(any(r['input']!=r['expected'] for r in pairs),'At least one nontrivial training example required.')
        return task
    def plan(self,task):
        task=self.task(task);available,discovery=self.available();start=time.perf_counter();deadline=time.monotonic()+12
        initial=tuple(r['input'] for r in task['train']);expected=tuple(r['expected'] for r in task['train']);kind=task['input_kind'];goal_port=task.get('output_kind','text')
        def similarity(values):
            # Finite heuristic only: exact output first, then matching line multiset/order.
            return sum(2*(a==b)+difflib.SequenceMatcher(None,a[:1500],b[:1500],autojunk=True).ratio() for a,b in zip(values,expected))
        states=[([],kind,initial)];matches={};count=0;stop='DEPTH_LIMIT';depth=0
        for depth in range(1,MAX_DEPTH+1):
            new=[];per_state=Counter()
            for route,port,values in states:
                for id,row in self.catalog.items():
                    if id not in available or row['input']!=port or (route and id==route[-1]):continue
                    if count>=MAX_EVAL or time.monotonic()>deadline:stop='SEARCH_BUDGET';break
                    count+=1
                    try: outputs=[self.step(port,x,id,available) for x in values]
                    except (ValueError,UnicodeError):continue
                    np=outputs[0][0];nv=tuple(x[1] for x in outputs);nr=route+[id]
                    # Do not spend beam on a no-op, except when the port changes.
                    if np==port and nv==values:continue
                    if np==goal_port and nv==expected:
                        rid=digest({'route':nr,'contracts':[self.catalog[x]['contract_sha256'] for x in nr]})
                        matches[rid]={'id':rid,'route':nr,'owners':sorted({self.catalog[x]['owner'] for x in nr}),'training':'EXACT_MATCH','cost':len(nr)}
                    key=(np,nv)
                    if per_state[key]>=3:continue
                    per_state[key]+=1;new.append((nr,np,nv))
                if stop=='SEARCH_BUDGET':break
            if stop=='SEARCH_BUDGET':break
            new.sort(key=lambda x:(-similarity(x[2]),len(x[0]),x[0]));states=new[:BEAM]
            if not states:stop='FINITE_FRONTIER_EXHAUSTED';break
            # Once at least one solution exists, probe one further depth for different rules.
            if matches and depth>=min(v['cost'] for v in matches.values())+1:
                stop='ONE_EXTRA_DEPTH_AFTER_MATCH';break
        candidates=sorted(matches.values(),key=lambda x:(x['cost'],x['route']))[:MAX_CANDIDATES]
        body={'schema':SCHEMA,'type':'frozen-plan','task':task,'task_sha256':digest(task),'catalog_sha256':digest(self.catalog),'candidates':candidates,'search':{'evaluated':count,'depth':depth,'beam':BEAM,'stop':stop,'elapsed_seconds':round(time.perf_counter()-start,6),'complete':False},'discovery':discovery,'status':'CANDIDATES_ONLY' if candidates else 'HOLD_NO_ROUTE_IN_BOUNDED_SEARCH','authority':'NONE'}
        return dict(body,id=digest(body))
    def verify_plan(self,plan):
        req(type(plan) is dict and plan.get('schema')==SCHEMA and plan.get('type')=='frozen-plan','Invalid plan.')
        req(plan.get('id')==digest({k:v for k,v in plan.items() if k!='id'}),'Plan digest mismatch.')
        req(plan['catalog_sha256']==digest(self.catalog),'Catalog changed. Replan.')
        self.task(plan['task']);req(plan['task_sha256']==digest(plan['task']),'Task digest mismatch.')
        req(type(plan['candidates']) is list and 1<=len(plan['candidates'])<=MAX_CANDIDATES,'No bounded candidates.')
        for r in plan['candidates']:
            route=r['route'];req(type(route) is list and 1<=len(route)<=MAX_DEPTH and all(type(id) is str and id in self.catalog for id in route),'Invalid route.')
            req(r['id']==digest({'route':route,'contracts':[self.catalog[id]['contract_sha256'] for id in route]}),'Route digest mismatch.')
            req(r['owners']==sorted({self.catalog[id]['owner'] for id in route}) and r['cost']==len(route),'Route metadata mismatch.')
        req(len({r['id'] for r in plan['candidates']})==len(plan['candidates']),'Duplicate candidate.')
    def challenge(self,plan,inputs):
        self.verify_plan(plan);req(type(inputs) is list and 1<=len(inputs)<=4 and len(set(inputs))==len(inputs),'Provide 1-4 distinct unlabelled inputs.')
        req(not any(x in {r['input'] for r in plan['task']['train']} for x in inputs),'Held-out input duplicates training.')
        available,discovery=self.available();rows=[];tests=[];hypotheses=[];predictions={}
        for j,x in enumerate(inputs):
            text(x);out={}
            for r in plan['candidates']:
                result=self.execute(r['route'],plan['task']['input_kind'],x,available)
                req(result['kind']==plan['task'].get('output_kind','text'),'Unexpected output port.');out[r['id']]=result['value']
            rows.append({'input':x,'input_sha256':bytes_sha(x.encode()),'predictions':out})
            groups=sorted(set(out.values()))
            for k,g in enumerate(groups):
                if len(tests)>=32:break
                id=f'probe-{j}-{k}';tests.append({'id':id,'cost':0.1,'risk':0});predictions[id]=(j,g)
        for r in plan['candidates']:
            hypotheses.append({'id':r['id'],'predictions':{tid:'yes' if rows[j]['predictions'][r['id']]==v else 'no' for tid,(j,v) in predictions.items()}})
        ranking=self.motif.analyze({'question':'Which output question distinguishes the proposed local recipes?','goal':plan['task']['goal'],'hypotheses':hypotheses,'tests':tests,'reports':[]})
        selected=ranking['next_probe'];which,pred=predictions[selected['id']] if selected else (0,None)
        body={'schema':SCHEMA,'type':'frozen-challenge','plan_id':plan['id'],'inputs':rows,'selected_index':which,'selected_output_question':pred,'motif':ranking,'discovery':discovery,'authority':'NONE','meaning':'PREDICTIONS_ONLY_NOT_HUMAN_EXPECTATION'}
        return dict(body,id=digest(body))
    def evaluate(self,plan,challenge,expected,confirm):
        req(confirm is True,'Explicit approval of bounded local experiment required.');self.verify_plan(plan);text(expected)
        req(type(challenge) is dict and challenge.get('schema')==SCHEMA and challenge.get('type')=='frozen-challenge' and challenge.get('plan_id')==plan['id'],'Challenge does not bind plan.')
        req(challenge.get('id')==digest({k:v for k,v in challenge.items() if k!='id'}),'Challenge digest mismatch.')
        # Recompute candidate predictions from exact plan/input, not from untrusted output fields.
        rows=challenge['inputs'];req(type(rows) is list and 1<=len(rows)<=4,'Challenge input limit.')
        ix=challenge['selected_index'];req(type(ix) is int and 0<=ix<len(rows),'Invalid selected input.')
        x=text(rows[ix]['input']);req(x not in {p['input'] for p in plan['task']['train']} and rows[ix]['input_sha256']==bytes_sha(x.encode()),'Invalid independent input.')
        available,discovery=self.available();checks=[];start=time.perf_counter()
        for r in plan['candidates']:
            # Training is replayed as well: frozen data alone cannot authorize an arbitrary route.
            for pair in plan['task']['train']:
                q=self.execute(r['route'],plan['task']['input_kind'],pair['input'],available)
                req(q['kind']==plan['task'].get('output_kind','text') and q['value']==pair['expected'],'Candidate training replay refused.')
            q=self.execute(r['route'],plan['task']['input_kind'],x,available,trace=True)
            req(q['value']==rows[ix]['predictions'][r['id']],'Frozen prediction disagrees with actual replay.')
            checks.append({'candidate':r['id'],'route':r['route'],'owners':r['owners'],'output':q['value'],'output_sha256':bytes_sha(q['value'].encode()),'steps':q['steps'],'elapsed_seconds':q['elapsed_seconds'],'result':'SUPPORTS' if q['kind']==plan['task'].get('output_kind','text') and q['value']==expected else 'REFUSES'})
        winners=[v for v in checks if v['result']=='SUPPORTS'];selected=min(winners,key=lambda v:(len(v['route']),v['route'])) if winners else None
        body={'schema':SCHEMA,'type':'experiment-receipt','plan_id':plan['id'],'challenge_id':challenge['id'],'task_sha256':plan['task_sha256'],'catalog_sha256':digest(self.catalog),'goal':plan['task']['goal'],'observed_at':utc(),'input_sha256':bytes_sha(x.encode()),'expected_sha256':bytes_sha(expected.encode()),'checks':checks,'selected':selected['candidate'] if selected else None,'verdict':'SUPPORTS_BOUNDED_EXAMPLE' if selected else 'REFUSES_ALL_CANDIDATES','ambiguity':len(winners),'resource_observation':discovery,'elapsed_seconds':round(time.perf_counter()-start,6),'authority':'NONE','external_effects':0,'execution_scope':'Pinned pure functions in local Python process; not an OS sandbox.'}
        body['training_input_sha256s']=[bytes_sha(p['input'].encode()) for p in plan['task']['train']];body['input_kind']=plan['task']['input_kind'];body['output_kind']=plan['task'].get('output_kind','text')
        body['graph']=graph_packet(body);receipt=dict(body,id=digest(body));return receipt, selected['output'] if selected else None

def graph_packet(body):
    fg=curious.native_fg();sources=[];nodes=[];links=[];at=body['observed_at'];core=digest(body)
    def add(bucket,kind,record):
        record['id']=fg.record_id(kind,record);bucket.append(record);return record['id']
    def source(cls,coord,sha,description):
        return add(sources,'source',{'source_class':cls,'locator':{'system':'Experimental Organism 025','coordinate':coord,'revision':sha,'resolution':'exact-record-digest'},'observed_at':at,'acquisition':description,'digest':'sha256:'+sha,'resolvable_pointer':'private-laboratory:'+sha,'redaction':'Private pointer; no original user text or artifact content in graph.','access':'private','export':'prohibited','authority':'source-local'})
    plan=source('direct-observation','frozen plan',body['plan_id'],'Exact reviewed finite plan identity.')
    probe=source('direct-observation','frozen challenge',body['challenge_id'],'Frozen challenge identity; first run predictions predate expected output, replay binds a new explicit input and expectation.')
    result=source('specimen-receipt','local execution core',core,'Actual local pure-function executions and exact expected-output comparisons; not independent external attestation.')
    question=add(nodes,'node',{'kind':'question','label':'Can the selected finite native composition transfer to a fresh example?','status':'proposed','source_ids':[plan,probe]})
    test=add(nodes,'node',{'kind':'test','label':'Execute reviewed bounded routes and compare exact outputs','status':'tested','source_ids':[probe,result]})
    def link(a,b,verb,qual,status,ids,**extra):
        return add(links,'link',{'from':a,'to':b,'verb':verb,'qualifier':qual,'status':status,'source_ids':ids,'authority':'none',**extra})
    link(question,test,'connects','proposes-local-experiment','proposed',[plan,probe])
    for i,check in enumerate(body['checks']):
        claim=add(nodes,'node',{'kind':'claim','label':'Route '+check['candidate'][:12]+' matches fresh example','claim_class':'operational','witness_requirement':'machine','status':'proposed','source_ids':[plan]})
        node=add(nodes,'node',{'kind':'receipt','label':'Candidate '+str(i+1)+': '+check['result'],'status':'tested','source_ids':[result]})
        link(test,claim,'tests','exact-output-comparison','tested',[probe,result]);link(node,test,'descends-from','produced-by','observed',[result,probe])
        bearing='supports' if check['result']=='SUPPORTS' else 'refuses';link(node,claim,'bears-on','this-example-only','supported' if bearing=='supports' else 'refused',[result],bearing=bearing)
    packet={'schema':'free-graph.packet/v0','purpose':'Preserve local native composition experiments without truth or capability promotion','modes':['re-enter','prove'],'scope':{'task':'Finite native composition','worlds':['Static OS','Static Workbench','MOTIF','GHoT','Static Memory Home'],'as_of':at,'resolution':'exact plan, challenge and local execution digests'},'task_world_cut':{'status':'sufficient','selected_ids':[plan,probe],'owner_head_source_ids':[],'omitted':[{'door':'unreviewed source, signed reLATTE, owner admission','reason':'Not within this local experiment contract.'}],'rationale':'Plan and independent input frozen; expected output provided separately.'},'sources':sources,'nodes':nodes,'links':links,'residual_fog':['Bounded finite search is incomplete; exact example match is not general correctness.','No runtime isolation or external witness claimed.'],'non_imports':['No owner authority, permission, or automated semantic grounding.'],'extensions':{'private':True,'receipt_core_sha256':core}}
    packet['packet_id']=fg.packet_id(packet);errors=fg.validate_packet(packet);req(not errors,'Free Graph validation: '+'; '.join(errors));return packet

def verify_receipt(receipt):
    req(type(receipt) is dict and receipt.get('schema')==SCHEMA and receipt.get('type')=='experiment-receipt' and receipt.get('id')==digest({k:v for k,v in receipt.items() if k!='id'}),'Receipt digest mismatch.')
    req(receipt['graph']['extensions']['receipt_core_sha256']==digest({k:v for k,v in receipt.items() if k not in ('id','graph')}) and not curious.native_fg().validate_packet(receipt['graph']),'Invalid receipt graph binding.')
    return receipt

def memory(home):
    head=home.head(APP,KEY)
    if not head:return None,[]
    card=home.read(head['id'],APP);payload=card['payload'];req(card['kind']==KIND and card['visibility']=='private' and payload['sha256']==digest(payload['runs']),'Laboratory memory digest mismatch.');return head['id'],payload['runs']

def keep(home,receipt,parent,confirm):
    req(confirm is True,'Explicit confirmation required to remember experiment.')
    verify_receipt(receipt)
    old,runs=memory(home);req(old==parent,'Stale memory revision.')
    if any(r['id']==receipt['id'] for r in runs):return {'result':'already kept','id':old}
    # A rerun of the same route on the same example is not independent evidence.
    seen={(r['goal'],r['input_sha256'],x['candidate']) for r in runs for x in r['checks']}
    req(not any((receipt['goal'],receipt['input_sha256'],x['candidate']) in seen for x in receipt['checks']),'Previously retained observation; choose a new independent input.')
    req(len(runs)<MAX_HISTORY,'Preserve this stream before starting a successor.')
    runs=runs+[receipt]
    return home.put(app=APP,key=KEY,kind=KIND,title='EXPERIMENTAL ORGANISM',summary=f'{len(runs)} bounded native composition experiments; no adoption or execution authority.',payload={'runs':runs,'sha256':digest(runs)},source={'engine':'025','authority':'none','classification':'local experiment receipt; digest not external attestation'},visibility='private',expected_parent=old,confirmed=True)

def recall(home,goal=None):
    _,runs=memory(home);out={}
    for r in runs:
        verify_receipt(r)
        if goal is not None and r['goal']!=goal:continue
        for q in r['checks']:
            key=(r['goal'],q['candidate']);v=out.setdefault(key,{'goal':r['goal'],'candidate':q['candidate'],'route':q['route'],'supports':0,'refuses':0,'receipts':[]})
            v[q['result'].lower()]+=1;v['receipts'].append(r['id'])
    for v in out.values():v['status']='HOLD_CONTRADICTED' if v['refuses'] and v['supports'] else 'REFUSED_LOCAL_EXAMPLE' if v['refuses'] else 'SUPPORTED_LOCAL_EXAMPLE_ONLY'
    return sorted(out.values(),key=lambda v:(v['goal'],v['refuses']>0,-v['supports'],v['candidate']))

def replay(lab,home,receipt_id,candidate_id,x,expected,confirm):
    req(confirm is True,'Approve the new independent experiment.');text(x);text(expected)
    _,runs=memory(home);matches=[r for r in runs if r['id']==receipt_id];req(len(matches)==1,'Unknown retained receipt.');old=verify_receipt(matches[0]);req(old['catalog_sha256']==digest(lab.catalog),'Instrument catalog changed.')
    selected=[r for r in old['checks'] if r['candidate']==candidate_id and r['result']=='SUPPORTS'];req(len(selected)==1,'Choose a previously supported candidate.');selected=selected[0]
    fresh=bytes_sha(x.encode());req(fresh not in set(old['training_input_sha256s']+[old['input_sha256']]),'Use a new independent input.')
    for r in runs:
        if r['goal']==old['goal'] and any(q['candidate']==candidate_id for q in r['checks']):
            req(fresh!=r['input_sha256'],'Do not reuse an observed input as new evidence.')
    route=selected['route'];req(candidate_id==digest({'route':route,'contracts':[lab.catalog[id]['contract_sha256'] for id in route]}),'Route identity mismatch.')
    available,discovery=lab.available();q=lab.execute(route,old['input_kind'],x,available,trace=True);ok=q['kind']==old.get('output_kind','text') and q['value']==expected
    challenge={'previous_receipt':receipt_id,'candidate':candidate_id,'input_sha256':fresh,'expected_sha256':bytes_sha(expected.encode())}
    check={'candidate':candidate_id,'route':route,'owners':selected['owners'],'output':q['value'],'output_sha256':bytes_sha(q['value'].encode()),'steps':q['steps'],'elapsed_seconds':q['elapsed_seconds'],'result':'SUPPORTS' if ok else 'REFUSES'}
    body={'schema':SCHEMA,'type':'experiment-receipt','plan_id':old['plan_id'],'challenge_id':digest(challenge),'task_sha256':old['task_sha256'],'catalog_sha256':digest(lab.catalog),'goal':old['goal'],'observed_at':utc(),'input_sha256':fresh,'expected_sha256':challenge['expected_sha256'],'checks':[check],'selected':candidate_id if ok else None,'verdict':'SUPPORTS_BOUNDED_EXAMPLE' if ok else 'REFUSES_ALL_CANDIDATES','ambiguity':int(ok),'resource_observation':discovery,'elapsed_seconds':q['elapsed_seconds'],'authority':'NONE','external_effects':0,'execution_scope':'Pinned pure functions in local Python process; not an OS sandbox.','training_input_sha256s':old['training_input_sha256s'],'input_kind':old['input_kind'],'output_kind':old.get('output_kind','text'),'previous_receipt':receipt_id,'replay_challenge':challenge}
    body['graph']=graph_packet(body);return dict(body,id=digest(body)),q['value'] if ok else None

def investigate_expression(expression,store,home):
    # Interpretation is useful evidence, never a command or effect grant.
    terms=set(c.terms(expression));leads=[r for r in recall(home) if terms.intersection(c.terms(r['goal']))][:12]
    return {'inquiry':curious.ask(expression,store,home),'remembered_recipe_leads':leads,'laboratory_status':'HOLD_NEED_TYPED_EXAMPLES_AND_APPROVAL','authority':'NONE'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--home',type=Path);sub=p.add_subparsers(dest='cmd',required=True)
    sub.add_parser('discover');a=sub.add_parser('plan');a.add_argument('task');a.add_argument('--out',required=True)
    a=sub.add_parser('challenge');a.add_argument('plan');a.add_argument('inputs');a.add_argument('--out',required=True)
    a=sub.add_parser('run');a.add_argument('plan');a.add_argument('challenge');a.add_argument('expected');a.add_argument('--receipt',required=True);a.add_argument('--artifact');a.add_argument('--confirm',action='store_true');a.add_argument('--keep',action='store_true')
    sub.add_parser('history');a=sub.add_parser('recall');a.add_argument('--goal');a=sub.add_parser('replay');a.add_argument('receipt_id');a.add_argument('candidate_id');a.add_argument('input');a.add_argument('expected');a.add_argument('--receipt',required=True);a.add_argument('--artifact');a.add_argument('--confirm',action='store_true');a.add_argument('--keep',action='store_true');a=sub.add_parser('ask');a.add_argument('expression');a.add_argument('--store',default=str(c.DEFAULT))
    a=p.parse_args();home=MemoryHome(a.home);lab=Lab()
    if a.cmd=='discover':result=lab.discover()
    elif a.cmd=='plan':result=lab.plan(read_json(a.task));write_json(a.out,result)
    elif a.cmd=='challenge':result=lab.challenge(read_json(a.plan),read_json(a.inputs));write_json(a.out,result)
    elif a.cmd=='run':
        req(a.confirm,'Use --confirm after inspecting the plan and chosen input.')
        parent,_=memory(home) if a.keep else (None,[])
        result,out=lab.evaluate(read_json(a.plan),read_json(a.challenge),checked_file(a.expected,MAX_BYTES).decode('utf-8'),a.confirm)
        write_json(a.receipt,result)
        if out is not None and a.artifact:write_new(a.artifact,out.encode())
        if a.keep:result={'receipt':result,'memory':keep(home,result,parent,True)}
    elif a.cmd=='replay':
        req(a.confirm,'Use --confirm for the new example.');parent,_=memory(home) if a.keep else (None,[])
        result,out=replay(lab,home,a.receipt_id,a.candidate_id,checked_file(a.input,MAX_BYTES).decode(),checked_file(a.expected,MAX_BYTES).decode(),a.confirm)
        write_json(a.receipt,result)
        if out is not None and a.artifact:write_new(a.artifact,out.encode())
        if a.keep:result={'receipt':result,'memory':keep(home,result,parent,True)}
    elif a.cmd=='history':parent,runs=memory(home);result={'head':parent,'runs':runs}
    elif a.cmd=='recall':result=recall(home,a.goal)
    else:result=investigate_expression(a.expression,a.store,home)
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
if __name__=='__main__':main()
