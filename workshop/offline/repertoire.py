#!/usr/bin/env python3
"""026: source-bound reception of finite declarative instruments from local Git.
Only previously reviewed 025 pure operations execute. Git content is data.
No fetch, checkout, arbitrary imports, shell recipes, or automatic admission.
"""
from __future__ import annotations
import argparse, hashlib, json, re, time, subprocess
from pathlib import Path
from collections import defaultdict
import laboratory as lab
import callosum as c
import semantic
import cartridge
from static_memory import MemoryHome, req

SCHEMA='static-workshop.repertoire/v1'
MANIFEST='static-workshop.instrument-manifest/v1'
PATH='.static/instruments.json'
APP='repertoire'; KEY='catalog'; KIND='static-workshop.repertoire-memory/v1'
MAX_MANIFEST=65536; MAX_REFS=50000; MAX_PAGE=64; MAX_ADMITTED=64; MAX_ROUTE=7
REPOSITORY=re.compile(r'(?:(?:github\.com|gitlab\.com|local)/)?[a-z0-9_.-]+(?:/[a-z0-9_.-]+){1,7}\Z')
NAME=re.compile(r'[a-z][a-z0-9-]{0,63}\Z')
HEX=re.compile(r'[a-f0-9]{64}\Z')
OID=semantic.OID
LEAD=re.compile(r'(?:instrument|capabilit|cartridge|contract|manifest|recipe|organ-registry)',re.I)

def digest(x):return lab.digest(x)
def rawsha(x):return lab.bytes_sha(x)
def sealed(x):return dict(x,id=digest(x))
def checkseal(x,kind):
    req(type(x) is dict and x.get('schema')==SCHEMA and x.get('type')==kind and x.get('id')==digest({k:v for k,v in x.items() if k!='id'}),'Invalid '+kind+' digest or schema.')
    return x

def strict_json(raw):
    def pairs(items):
        out={}
        for k,v in items:
            req(k not in out,'Duplicate JSON key.');out[k]=v
        return out
    def bad(x):raise ValueError('Non-finite JSON number.')
    return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=bad)

def binds(raw):
    req(type(raw) is dict,'Use a repository-to-local-mirror mapping.')
    out={}
    req(len(raw)<=200,'Binding budget exceeded.')
    for name,path in raw.items():
        req(type(name) is str and type(path) is str,'Repository and mirror must be strings.')
        repo=name.casefold();req(REPOSITORY.fullmatch(repo) and all(x not in ('.','..') for x in repo.split('/')) and repo not in out,'Invalid or duplicate repository binding.')
        p=Path(path).expanduser();req(p.is_absolute() and p.is_dir() and not p.is_symlink(),'Choose an explicit absolute local mirror directory.');out[repo]=str(p.resolve())
    return out

def git_for(repo,bindings):
    req(type(repo) is str and REPOSITORY.fullmatch(repo) and repo==repo.casefold(),'Use normalized bound repository identity.')
    req(repo in bindings,'No explicit local binding for repository.');c.verify_donors()
    return c.localgit.LocalGit(Path(bindings[repo]))

def check_oid(oid,kind,raw):
    req(type(oid) is str and OID.fullmatch(oid),'Full Git object ID required.')
    algo=hashlib.sha1 if len(oid)==40 else hashlib.sha256
    req(algo(kind.encode()+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==oid,'Git object identity mismatch.')

def tree_rows(raw):
    for row in raw.split(b'\0'):
        if not row:continue
        meta,name=row.split(b'\t',1);mode,kind,oid,size=meta.split()
        try:name=name.decode('utf-8')
        except UnicodeDecodeError:continue
        yield {'mode':mode.decode(),'kind':kind.decode(),'oid':oid.decode(),'size':int(size) if size!=b'-' else None,'path':name}

def accepted_path(path):
    req(type(path) is str and 1<=len(path)<=500 and all(x not in ('','.','..') for x in path.split('/')) and re.fullmatch(r'[A-Za-z0-9_. /-]+',path) and (path==PATH or path.endswith('.carp.json')),'Only the manifest convention or a relative .carp.json source is receivable.')
    return path

def verified_tree_entry(git,commit_bytes,commit,path):
    # Verify the actual tree chain, not just a name returned by Git's ls-tree.
    # An exact content hash alone would not prove that blob was at this path.
    header=commit_bytes.split(b'\n\n',1)[0].splitlines();roots=[x[5:].decode('ascii') for x in header if x.startswith(b'tree ')]
    req(len(roots)==1 and OID.fullmatch(roots[0]),'Commit tree unavailable.')
    oid=roots[0];width=len(commit)//2;parts=path.encode().split(b'/')
    for i,part in enumerate(parts):
        raw=git.object(oid,'tree');check_oid(oid,'tree',raw);off=0;matches=[]
        while off<len(raw):
            end=raw.index(b'\0',off);mode,name=raw[off:end].split(b' ',1);start=end+1;req(start+width<=len(raw),'Truncated Git tree.')
            if name==part:matches.append((mode,raw[start:start+width].hex()))
            off=start+width
        if not matches:return None
        req(len(matches)==1,'Ambiguous tree path.');mode,oid=matches[0]
        if i<len(parts)-1:req(mode==b'40000','Not a regular tree path.')
        else:req(mode in (b'100644',b'100755'),'Not a regular manifest blob.')
    return oid

def get_manifest(repo,commit,bindings,path=PATH):
    accepted_path(path)
    req(type(commit) is str and OID.fullmatch(commit),'Full Git commit ID required.')
    with git_for(repo,bindings) as git:
        commit_bytes=git.object(commit,'commit');check_oid(commit,'commit',commit_bytes)
        rows=list(tree_rows(git.read('ls-tree','-r','-l','-z','--full-tree',commit,'--',path)))
        verified=verified_tree_entry(git,commit_bytes,commit,path)
        if not rows:req(verified is None,'Tree lookup disagreement.');return None
        req(len(rows)==1 and rows[0]['path']==path,'Manifest path ambiguous.')
        row=rows[0];req(row['oid']==verified,'Tree/blob mismatch.');req(row['kind']=='blob' and row['mode'] in ('100644','100755') and row['size']<=MAX_MANIFEST,'Manifest must be a bounded regular blob, not link/submodule.')
        raw=git.object(row['oid'],'blob');check_oid(row['oid'],'blob',raw)
        req(len(raw)==row['size'] and len(raw)<=MAX_MANIFEST,'Manifest size mismatch.')
    return {'repo':repo,'commit':commit,'commit_sha256':rawsha(commit_bytes),'path':path,'blob':row['oid'],'manifest_sha256':rawsha(raw)},strict_json(raw)

def validate_manifest(m,base):
    req(type(m) is dict and set(m)=={'schema','instruments'} and m['schema']==MANIFEST,'Unknown manifest schema.')
    rows=m['instruments'];req(type(rows) is list and 1<=len(rows)<=16,'Manifest instrument count out of range.')
    seen=set()
    for r in rows:
        req(type(r) is dict and set(r)=={'name','description','input','output','route'},'Unexpected instrument fields; no commands/code permitted.')
        req(type(r['name']) is str and NAME.fullmatch(r['name']) and r['name'] not in seen,'Invalid or duplicate instrument name.');seen.add(r['name'])
        req(type(r['description']) is str and 1<=len(r['description'])<=240,'Bounded description required.')
        req(r['input'] in ('text','html') and r['output'] in ('text','html'),'Unsupported typed port.')
        route=r['route'];req(type(route) is list and 1<=len(route)<=MAX_ROUTE,'Finite reviewed route required.')
        port=r['input']
        for op in route:
            req(type(op) is str and op in base.catalog,'Unreviewed primitive: '+str(op))
            p=base.catalog[op];req(p['input']==port,'Primitive port mismatch: '+op);port=p['output']
        req(port==r['output'],'Declared output port mismatch.')
    return rows

def make_offer(source,row,base,donor_tests=(),adapter=MANIFEST):
    contracts=[base.catalog[x]['contract_sha256'] for x in row['route']]
    alias='received-'+digest({'repo':source['repo'],'blob':source['blob'],'name':row['name'],'contracts':contracts})[:24]
    return sealed({'schema':SCHEMA,'type':'offer','source':source,'instrument':row,'primitive_contracts':contracts,'alias':alias,'adapter':adapter,'donor_test_input_sha256s':sorted(donor_tests),'effects':'PURE_BOUNDED_TEXT','authority':'NONE','status':'SOURCE_VERIFIED_CANDIDATE_NOT_ADMITTED'})

def inspect(repo,commit,bindings,base=None,path=PATH):
    base=base or lab.Lab();found=get_manifest(repo,commit,bindings,path)
    if found is None:return []
    source,manifest=found
    if path==PATH:return [make_offer(source,row,base) for row in validate_manifest(manifest,base)]
    # Reuse the actual Apprentice Forge receiver, not an invented interpretation
    # of its cartridge. Its own sender tests are not receiver-owned evidence.
    packet=cartridge.replay(manifest);tool=packet['tool']
    name='carp-'+digest(tool)[:16]
    r={'name':name,'description':packet['goal'][:240],'input':'text','output':'text','route':['line-'+op for op in tool['steps']]}
    validate_manifest({'schema':MANIFEST,'instruments':[r]},base)
    donor_inputs=[x[0] for x in tool['tests']]+[packet['independent_check']['input']]
    return [make_offer(source,r,base,[rawsha(x.encode()) for x in donor_inputs],cartridge.SCHEMA)]

def verify_offer(offer,bindings,base):
    checkseal(offer,'offer');src=offer['source'];offers=inspect(src['repo'],src['commit'],bindings,base,src['path'])
    req(any(o==offer for o in offers),'Offer no longer resolves to exact source and primitive contracts.');return offer

def page(repo,bindings,after='',ref_digest=None,limit=32,leads=False):
    req(type(after) is str and type(limit) is int and 1<=limit<=MAX_PAGE,'Invalid bounded scan page.')
    base=lab.Lab();offers=[];holds=[];lead_rows=[];seen={};start=time.monotonic()
    git=git_for(repo,bindings);heads=git.heads();req(len(heads)<=MAX_REFS,'Ref budget exceeded.')
    # Cursor is valid only within the same frozen ref projection. No silent skips on drift.
    frozen=digest(heads);req(not after or ref_digest==frozen,'Ref set changed or cursor is unbound. Restart scan.')
    refs=sorted(r for r in heads if r>after);examined=[]
    for ref in refs[:limit]:
        if time.monotonic()-start>20:break
        oid=heads[ref];examined.append(ref)
        if oid in seen:
            seen[oid]['refs'].append(ref);continue
        rec={'commit':oid,'refs':[ref],'offer_ids':[]};seen[oid]=rec
        try:
            items=inspect(repo,oid,bindings,base);offers.extend(items);rec['offer_ids']=[o['id'] for o in items]
            if not items:rec['status']='NO_RECEIVABLE_MANIFEST'
            else:rec['status']='CANDIDATE_OFFERS'
            if leads:
                # Existing filenames are only review leads, not typed contracts.
                entries=tree_rows(git.read('ls-tree','-r','-l','-z','--full-tree',oid))
                all_entries=list(entries)
                native=[x for x in all_entries if x['kind']=='blob' and x['mode'] in ('100644','100755') and x['path'].endswith('.carp.json')]
                for f in native[:8]:
                    try:
                        items=inspect(repo,oid,bindings,base,f['path']);offers.extend(items);rec['offer_ids'].extend(o['id'] for o in items)
                    except (ValueError,OSError,UnicodeError,TimeoutError,KeyError,TypeError,RecursionError,subprocess.SubprocessError) as e:holds.append({'ref':ref,'commit':oid,'path':f['path'],'reason':str(e)[:180]})
                if rec['offer_ids']:rec['status']='CANDIDATE_OFFERS'
                rec['native_cartridge_count']=len(native);rec['native_cartridges_truncated']=len(native)>8
                matches=[x for x in all_entries if x['kind']=='blob' and x['mode'] in ('100644','100755') and x['path']!=PATH and LEAD.search(x['path']) and x['path'].lower().endswith(('.json','.toml','.yaml','.yml','.md'))]
                lead_rows.append({'commit':oid,'paths':matches[:40],'count':len(matches),'truncated':len(matches)>40,'status':'FILENAME_LEADS_ONLY'})
        except (ValueError,OSError,UnicodeError,TimeoutError,KeyError,TypeError,RecursionError,subprocess.SubprocessError) as e:
            rec['status']='HOLD';holds.append({'ref':ref,'commit':oid,'reason':str(e)[:180]})
    return {'schema':SCHEMA,'type':'discovery-page','repo':repo,'ref_digest':frozen,'total_refs':len(heads),'examined_refs':len(examined),'next_after':examined[-1] if examined else after,'more':len(refs)>len(examined),'commits':list(seen.values()),'offers':offers,'holds':holds,'legacy_leads':lead_rows,'authority':'NONE','scope':'Local heads/remotes; exact manifest convention and optional native Apprentice cartridge scan; historical commits may be inspected explicitly. No archive code executed.'}

def examples(rows):
    req(type(rows) is list and 2<=len(rows)<=4,'Provide 2-4 independent receiver-owned examples.')
    for x in rows:
        req(type(x) is dict and set(x)=={'input','expected'},'Example shape.');lab.text(x['input']);lab.text(x['expected'])
    req(len({x['input'] for x in rows})==len(rows),'Examples must be distinct.')
    req(any(x['input']!=x['expected'] for x in rows),'Nontrivial receiver example required.')
    return rows

def review(offer,rows,bindings,base=None):
    base=base or lab.Lab();verify_offer(offer,bindings,base);rows=examples(rows);req(not any(rawsha(x['input'].encode()) in offer['donor_test_input_sha256s'] for x in rows),'Receiver examples must not reuse donor examples.');available,power=base.available();r=offer['instrument'];checks=[]
    req(set(r['route'])<=available,'GHoT withdrew a required primitive.')
    for x in rows:
        q=base.execute(r['route'],r['input'],x['input'],available,trace=True)
        checks.append({'input_sha256':rawsha(x['input'].encode()),'expected_sha256':rawsha(x['expected'].encode()),'actual_sha256':rawsha(q['value'].encode()),'result':'SUPPORTS' if q['kind']==r['output'] and q['value']==x['expected'] else 'REFUSES','steps':q['steps']})
    return sealed({'schema':SCHEMA,'type':'review','offer_id':offer['id'],'examples':rows,'checks':checks,'verdict':'SUPPORTS_RECEIVER_EXAMPLES' if all(x['result']=='SUPPORTS' for x in checks) else 'REFUSES_RECEIVER_EXAMPLES','authority':'NONE','effect_scope':'Only reviewed 025 pure operations; no donor code execution; no OS sandbox claim.'})

def state(home):
    h=home.head(APP,KEY)
    if not h:return None,[]
    card=home.read(h['id'],APP);p=card['payload'];req(card['kind']==KIND and card['visibility']=='private' and p['sha256']==digest(p['events']),'Invalid repertoire memory.')
    for e in p['events']:
        checkseal(e,'admission-event' if e.get('type')=='admission-event' else 'withdrawal-event')
        if e['type']=='admission-event':checkseal(e['offer'],'offer');checkseal(e['review'],'review')
    return h['id'],p['events']

def active(events):
    out={}
    for e in events:
        if e['type']=='admission-event':out[e['offer']['alias']]=e
        else:out.pop(e['alias'],None)
    return out

def append(home,parent,events,event):
    req(len(events)<MAX_ADMITTED*4,'Repertoire journal bound reached; preserve the stream.')
    all_events=events+[event]
    return home.put(app=APP,key=KEY,kind=KIND,title='LIVING REPERTOIRE',summary=f'{len(active(all_events))} receiver-approved declarative instruments; local policy only.',payload={'events':all_events,'sha256':digest(all_events)},source={'engine':'026','authority':'receiver-local selection only; no donor adoption, runtime rights or export'},visibility='private',expected_parent=parent,confirmed=True)

def admit(home,offer,receiver_review,bindings,parent,confirm,transport=None):
    req(confirm is True,'Explicit receiver approval required.');checkseal(receiver_review,'review')
    old,events=state(home);req(old==parent,'Stale receiver revision.')
    actual=review(offer,receiver_review['examples'],bindings)
    req(actual==receiver_review and actual['verdict']=='SUPPORTS_RECEIVER_EXAMPLES','Receiver example verification refused.')
    req(offer['alias'] not in active(events) and len(active(events))<MAX_ADMITTED,'Already active or catalog limit reached.')
    if transport is not None:
        req(type(transport) is dict,'Invalid transport proof.')
        if transport.get('schema')=='static-workshop.native-custody/v1':
            import whole_body as wb
            wb.verify_stored(transport,offer)
        else:
            import repertoire_transport as rt
            rt.verify_stored(transport,offer)
    e=sealed({'schema':SCHEMA,'type':'admission-event','offer':offer,'review':actual,'previous_memory':old,'recorded_at':lab.utc(),'decision':'ADMIT_LOCAL_DECLARATIVE_ALIAS','authority':'RECEIVER_LOCAL_ONLY','promotion':'NONE','transport':transport})
    return append(home,old,events,e)

def withdraw(home,alias,parent,reason,confirm):
    req(confirm is True and type(reason) is str and 1<=len(reason)<=240,'Explicit withdrawal and bounded reason required.')
    old,events=state(home);req(old==parent,'Stale receiver revision.');req(alias in active(events),'Unknown active alias.')
    e=sealed({'schema':SCHEMA,'type':'withdrawal-event','alias':alias,'admission_id':active(events)[alias]['id'],'previous_memory':old,'recorded_at':lab.utc(),'reason':reason,'decision':'WITHDRAW_LOCAL_ALIAS','authority':'RECEIVER_LOCAL_ONLY'})
    return append(home,old,events,e)

class LivingLab(lab.Lab):
    def __init__(self,home,bindings):
        super().__init__();self.home=home;self.bindings=bindings;self.memory_head,events=state(home);self.received=active(events);self.base=lab.Lab();self.ready=set();self.expansion={}
        for alias,e in sorted(self.received.items()):
            o=e['offer'];r=o['instrument'];row={'id':alias,'input':r['input'],'output':r['output'],'owner':o['source']['repo'],'source_path':o['source']['path'],'source_sha256':o['source']['manifest_sha256'],'symbol':r['name'],'description':r['description'],'cost_hint':len(r['route']),'effects':'PURE_BOUNDED_TEXT','capability':'runtime.'+alias,'offer_id':o['id'],'admission_id':e['id'],'source':o['source'],'primitive_contracts':o['primitive_contracts'],'expanded_route':r['route']}
            row['contract_sha256']=digest(row);self.catalog[alias]=row;self.expansion[alias]=r['route']
    def discover(self):
        # Snapshot may not outlive a receiver policy change. Re-open exact donor objects
        # at each planning/challenge/evaluation boundary; no moving-head substitution.
        h=self.home.head(APP,KEY);req((h and h['id'])==self.memory_head,'Receiver catalog changed; reopen and replan.')
        report=super().discover();avail={o['id'] for o in report['offers'] if o['available']};self.ready=set();holds=[]
        for row in report['offers']:
            alias=row['id']
            if alias not in self.received:continue
            try:
                o=self.received[alias]['offer'];verify_offer(o,self.bindings,self.base)
                if self.received[alias].get('transport') is not None:
                    t=self.received[alias]['transport']
                    if t.get('schema')=='static-workshop.native-custody/v1':
                        import whole_body as wb
                        wb.verify_stored(t,o)
                    else:
                        import repertoire_transport as rt
                        rt.verify_stored(t,o)
                req(set(self.expansion[alias])<=avail and row['available'],'GHoT withdrew required capability.')
                self.ready.add(alias)
            except (ValueError,OSError,UnicodeError,TimeoutError,KeyError,TypeError,RecursionError,subprocess.SubprocessError) as e:
                row['available']=False;holds.append({'alias':alias,'reason':str(e)[:180]})
        report.update(repertoire_head=self.memory_head,received_holds=holds,scope='025 native primitives plus explicitly receiver-approved, source-reverified finite aliases; no archive code execution.')
        return report
    def step(self,kind,value,id,available):
        if id not in self.expansion:return super().step(kind,value,id,available)
        req(id in available and id in self.ready,'Received instrument not available: '+id)
        row=self.catalog[id];req(kind==row['input'],'Received port mismatch.');route=self.expansion[id]
        req(set(route)<=available,'Underlying capability withdrawn.')
        for op in route:kind,value=super().step(kind,value,op,available)
        req(kind==row['output'],'Received output port mismatch.');return kind,value
    def execute(self,route,kind,value,available,trace=False):
        h=self.home.head(APP,KEY);req((h and h['id'])==self.memory_head,'Receiver catalog changed; reopen and replan.')
        req(type(route) is list and sum(len(self.expansion.get(op,[op])) for op in route)<=49,'Expanded execution budget exceeded.')
        result=super().execute(route,kind,value,available,trace)
        if trace:
            for step in result['steps']:
                if step['id'] in self.expansion:
                    row=self.catalog[step['id']];step.update(expanded_route=row['expanded_route'],primitive_contracts=row['primitive_contracts'],offer_id=row['offer_id'],admission_id=row['admission_id'],source=row['source'])
        return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--home',type=Path);p.add_argument('--bindings',type=Path,required=True);sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('scan');a.add_argument('repo');a.add_argument('--after',default='');a.add_argument('--ref-digest');a.add_argument('--limit',type=int,default=32);a.add_argument('--leads',action='store_true');a.add_argument('--out')
    a=sub.add_parser('inspect');a.add_argument('repo');a.add_argument('commit');a.add_argument('--name');a.add_argument('--path',default=PATH);a.add_argument('--out')
    a=sub.add_parser('review');a.add_argument('offer');a.add_argument('examples');a.add_argument('--out',required=True)
    a=sub.add_parser('admit');a.add_argument('offer');a.add_argument('review');a.add_argument('--parent');a.add_argument('--confirm',action='store_true')
    a=sub.add_parser('withdraw');a.add_argument('alias');a.add_argument('--parent',required=True);a.add_argument('--reason',required=True);a.add_argument('--confirm',action='store_true')
    sub.add_parser('history');sub.add_parser('discover');a=sub.add_parser('ask');a.add_argument('expression');a.add_argument('--store',default=str(c.DEFAULT))
    a=sub.add_parser('plan');a.add_argument('task');a.add_argument('--out',required=True)
    a=sub.add_parser('challenge');a.add_argument('plan');a.add_argument('inputs');a.add_argument('--out',required=True)
    a=sub.add_parser('run');a.add_argument('plan');a.add_argument('challenge');a.add_argument('expected');a.add_argument('--receipt',required=True);a.add_argument('--artifact');a.add_argument('--confirm',action='store_true');a.add_argument('--keep',action='store_true')
    a=p.parse_args();bindings=binds(strict_json(lab.checked_file(a.bindings,65536)));home=MemoryHome(a.home)
    if a.cmd=='scan':result=page(a.repo.casefold(),bindings,a.after,a.ref_digest,a.limit,a.leads)
    elif a.cmd=='inspect':
        found=inspect(a.repo.casefold(),a.commit,bindings,path=a.path)
        if a.name:
            matches=[o for o in found if o['instrument']['name']==a.name];req(len(matches)==1,'No matching named instrument.');result=matches[0]
        else:result={'offers':found,'authority':'NONE'}
    elif a.cmd=='review':result=review(lab.read_json(a.offer),lab.read_json(a.examples),bindings)
    elif a.cmd=='admit':result=admit(home,lab.read_json(a.offer),lab.read_json(a.review),bindings,a.parent,a.confirm)
    elif a.cmd=='withdraw':result=withdraw(home,a.alias,a.parent,a.reason,a.confirm)
    elif a.cmd=='history':head,events=state(home);result={'head':head,'events':events,'active':list(active(events))}
    else:
        living=LivingLab(home,bindings)
        if a.cmd=='discover':result=living.discover()
        elif a.cmd=='ask':
            words=set(c.terms(a.expression));report=living.discover();leads=[o for o in report['offers'] if o['id'] in living.received and words.intersection(c.terms(o.get('description','')))]
            result={'inquiry':lab.investigate_expression(a.expression,a.store,home),'received_leads':leads[:16],'authority':'NONE','status':'CANDIDATE_LEADS_NOT_EXECUTION'}
        elif a.cmd=='plan':result=living.plan(lab.read_json(a.task))
        elif a.cmd=='challenge':result=living.challenge(lab.read_json(a.plan),lab.read_json(a.inputs))
        else:
            parent,_=lab.memory(home) if a.keep else (None,[])
            result,out=living.evaluate(lab.read_json(a.plan),lab.read_json(a.challenge),lab.checked_file(a.expected,lab.MAX_BYTES).decode(),a.confirm)
            lab.write_json(a.receipt,result)
            if out is not None and a.artifact:lab.write_new(a.artifact,out.encode())
            if a.keep:result={'receipt':result,'memory':lab.keep(home,result,parent,True)}
    if getattr(a,'out',None):lab.write_json(a.out,result)
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))

if __name__=='__main__':main()
