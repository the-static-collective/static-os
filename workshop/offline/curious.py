#!/usr/bin/env python3
"""CURIOUS MACHINE 024: finite active inquiry over private archive evidence.
No learned operation becomes a command. Only local indexed Git-object observations run.
"""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, shutil, sys, time
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import semantic as s
import callosum as c
from static_memory import MemoryHome, req

APP='alphabet'; KEY='curious-machine'; KIND='static-workshop.curious-memory/v1'
SCHEMA='static-workshop.curious/v1'; MAX_RUNS=32; MAX_ROUNDS=8; MAX_PAGES=4
ROOT=Path(__file__).resolve().parent
FG_SHA='07b5bed216dce2700a5a18491e22dfd9f6dbcdf49cb6c5eadbd5aebf7a8b6a11'

def utc():return datetime.now(timezone.utc).isoformat()
def digest(x):return c.digest(x)
def native_fg():
    path=ROOT/'donors/free-graph/fg.py'
    req(hashlib.sha256(path.read_bytes()).hexdigest()==FG_SHA,'Free Graph validator bytes changed.')
    spec=importlib.util.spec_from_file_location('curious_fg_validator',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def empty():return {'schema':SCHEMA,'authority':'NONE','runs':[]}
def load(home,identifier=None):
    head=home.head(APP,KEY);identifier=identifier or (head and head['id'])
    if not identifier:return None
    row=home.read(identifier,APP);p=row['payload'];m=p['model']
    req(row['key']==KEY and row['kind']==KIND and row['visibility']=='private' and m['schema']==SCHEMA and m['authority']=='NONE' and p['sha256']==digest(m),'Wrong inquiry memory or digest.')
    return row

def keep(home,model,parent,confirm):
    req(confirm is True,'Explicit confirmation required.')
    row=load(home);req((row and row['id'])==parent,'Stale inquiry memory parent.')
    req(len(model['runs'])<=MAX_RUNS,'Inquiry history full; preserve this stream before making a successor.')
    return home.put(app=APP,key=KEY,kind=KIND,title='THE CURIOUS MACHINE',summary=f"{len(model['runs'])} finite inquiry episodes; no semantic or execution authority.",payload={'model':model,'sha256':digest(model)},source={'engine':'CURIOUS MACHINE 024','claim':'historical hypothesis tests, not intent or causation'},visibility='private',expected_parent=parent,confirmed=True)

def history_links(model):
    for run in model['runs']:
        for trial in run['trials']:
            for result in trial['results']:
                yield result['link']

def identifiers(links):
    return {x['user']['conversation'] for x in links},{x['commit'] for x in links}

def link_fresh(link,seen_conv,seen_commits):
    return link['user']['conversation'] not in seen_conv and link['commit'] not in seen_commits

def pool(db,word,seen_conv,seen_commits,pages=MAX_PAGES):
    """Find citation metadata only; never open a Git object during selection."""
    out=[];cursor=0;coverage=[];seen=set()
    for _ in range(pages):
        links,holds,page=s.locate(db,word,cursor,limit=25);coverage.append(dict(page,holds=len(holds)))
        for l in links:
            k=(l['user']['conversation'],l['repo'],l['commit'])
            if k not in seen and link_fresh(l,seen_conv,seen_commits):out.append(l);seen.add(k)
        if not page['more'] or page['next_after']==cursor:break
        cursor=page['next_after']
    return out,coverage

def absent_in_bounded_message(db,link,word):
    u=link['user']
    if u.get('tokens_truncated') or word in u.get('tokens',[]):return False
    row=db.execute('SELECT body FROM card WHERE hash=? AND length(body)<=32000 LIMIT 1',(u['card_hash'],)).fetchone()
    if row is None:return False
    body=row[0] or ''
    return hashlib.sha256(body.encode()).hexdigest()==u['message_sha256'] and word not in {w.casefold() for w in s.TERM.findall(body)}

def alternatives(word,model):
    reading=s.predict(word,model)
    return [x for x in reading['candidates'] if not x['human_refused']][:8]

def expression_order(model,history,word=None):
    if word is not None:return [s.form(word)]
    leads=s.discover(model)['leads'];attempts=Counter(t['expression'] for r in history['runs'] for t in r['trials'] if t['results'])
    return [x['expression'] for x in sorted(leads,key=lambda x:(attempts[x['expression']],-x['contrast'],-x['candidate']['commits'],x['expression']))][:16]

def choose_signature(word,candidates,available):
    """Native MOTIF ranks probe *types*, not the truth of a semantic claim."""
    tests=[{'id':x['signature'],'cost':0.1,'risk':0} for x in candidates if x['signature'] in available]
    if not tests:return None,None
    ids=[t['id'] for t in tests]
    hypotheses=[{'id':'no-specific-association','predictions':{k:'no' for k in ids}}]
    hypotheses += [{'id':'path-'+k,'predictions':{j:'yes' if j==k else 'no' for j in ids}} for k in ids]
    plan=c.reason_spine.analyze({'question':'Which path association should be pressured for '+word+'?','goal':'Choose a bounded prospective observation','hypotheses':hypotheses,'tests':tests,'reports':[]})
    chosen=plan['next_probe']
    return (next(x for x in candidates if x['signature']==chosen['id']) if chosen else None),plan

def make_case(word,signature,groups,reports=()):
    # Four mutually distinct *pair outcomes*, not four definitions of a word.
    all_h={'specific-pair':('yes','no'),'background-pair':('yes','yes'),'inverse-pair':('no','yes'),'neither-pair':('no','no')}
    return {'question':f"Does the frozen path association survive a new occurrence of {word} and a same-repository background comparison?",'goal':'Distinguish bounded target/control outcomes; never infer intent','hypotheses':[{'id':k,'predictions':{g:v[0 if g=='target' else 1] for g in groups}} for k,v in all_h.items()],'tests':[{'id':g,'cost':0.10 if g=='target' else 0.15,'risk':0} for g in groups],'reports':list(reports)}

def graph_packet(trial,training_card):
    fg=native_fg();sources=[];nodes=[];links=[]
    def add(bucket,kind,record):
        record['id']=fg.record_id(kind,record);bucket.append(record);return record['id']
    def source(cls,authority,system,coord,revision,sha,at,pointer,acquisition):
        return add(sources,'source',{'source_class':cls,'locator':{'system':system,'coordinate':coord,'revision':revision,'resolution':'exact-record-digest'},'observed_at':at,'acquisition':acquisition,'digest':'sha256:'+sha,'resolvable_pointer':pointer,'redaction':'Private pointer; no original message text included.','access':'private','export':'prohibited','authority':authority})
    at=trial['observed_at'];plan=trial['frozen'];p_hash=digest(plan)
    train=source('direct-observation','source-local','Static Memory Home','alphabet/semantic-genesis',training_card['id'],training_card['payload']['sha256'],at,'memory:'+training_card['id'],'Read and verified local semantic snapshot.')
    pre=source('direct-observation','source-local','Curious Machine','frozen plan',p_hash,p_hash,at,'private-plan:'+p_hash,'Candidate and citation metadata selected before Git observation.')
    q=add(nodes,'node',{'kind':'question','label':'Can this archive association survive a new occurrence?','status':'proposed','source_ids':[train,pre]})
    claim=add(nodes,'node',{'kind':'claim','label':'Frozen target contains the selected path; background comparison does not','status':'proposed','source_ids':[train,pre],'claim_class':'operational','witness_requirement':'machine'})
    def link(a,b,v,qual,status,ids,**extra):return add(links,'link',{'from':a,'to':b,'verb':v,'qualifier':qual,'status':status,'source_ids':ids,'authority':'none',**extra})
    link(q,claim,'connects','proposes-bounded-prediction','proposed',[train,pre])
    if trial['results']:
        test=add(nodes,'node',{'kind':'test','label':'Read-only independent Git change observation','status':'tested','source_ids':[pre]})
        link(test,claim,'tests','pressures-frozen-path-prediction','tested',[pre])
        for item in trial['results']:
            rid=item['id'];r=source('specimen-receipt','source-local','Curious Machine','probe receipt',rid,digest({k:v for k,v in item.items() if k!='id'}),at,'private-probe:'+rid,'Actual local Git observation; no source execution.')
            node=add(nodes,'node',{'kind':'receipt','label':item['group']+' probe: '+item['outcome'],'status':'tested','source_ids':[r]})
            link(node,test,'descends-from','produced-by','observed',[r,pre])
            # A single successful half cannot support a conjunction. Any negative half can refuse it.
            if item['bearing']=='refuses':link(node,claim,'bears-on','counterexample-to-bounded-prediction','refused',[r],bearing='refuses')
        pair_digest=digest(trial['results']);pr=source('specimen-receipt','source-local','Curious Machine','pair outcome',pair_digest,pair_digest,at,'private-pair:'+pair_digest,'Derived from the two bounded probe receipts, or explicit missing half.')
        result=add(nodes,'node',{'kind':'receipt','label':'Pair verdict: '+trial['verdict'],'status':'tested','source_ids':[pr]})
        link(result,test,'descends-from','pair-assessment','observed',[pr,pre])
        bearing={'PAIR_SUPPORTS':'supports','PAIR_REFUSES':'refuses','PAIR_UNRESOLVED':'unresolved'}[trial['verdict']]
        link(result,claim,'bears-on','pair-only-not-semantic-meaning',{'supports':'supported','refuses':'refused','unresolved':'unresolved'}[bearing],[pr],bearing=bearing)
    packet={'schema':'free-graph.packet/v0','purpose':'Preserve bounded archive hypothesis pressure without truth promotion','modes':['re-enter','prove'] if trial['results'] else ['re-enter'],'scope':{'task':'Archive association inquiry','worlds':['Static Memory Home','MOTIF','Compost'],'as_of':at,'resolution':'frozen training snapshot and bounded local citation observations'},'task_world_cut':{'status':'sufficient' if trial['results'] else 'unresolved','selected_ids':[train,pre],'owner_head_source_ids':[],'omitted':[{'door':'runtime behavior and owner admission','reason':'Only Git change observation authorized here.'}],'rationale':'Training and selected citation identities frozen before reading commit changes.' if trial['results'] else 'No independently selectable probe.'},'sources':sources,'nodes':nodes,'links':links,'residual_fog':['Historical citation is not causation; control matching is by repository, not all confounders.','No claim of actual language meaning or runtime behavior.'],'non_imports':['No owner authority, permission, or verified intention.'],'extensions':{'private':True,'plan_sha256':p_hash}}
    packet['packet_id']=fg.packet_id(packet);errors=fg.validate_packet(packet);req(not errors,'Free Graph validation: '+'; '.join(errors));return packet

def trial(db,word,training,history,bindings,seen_conv,seen_commits,control_pool,control_coverage):
    model=training['payload']['model'];candidate_list=alternatives(word,model)
    if not candidate_list:return None,'NO_REPEATED_HYPOTHESIS'
    targets,target_coverage=pool(db,word,seen_conv,seen_commits)
    pairs={}
    for candidate in candidate_list:
        t=next((l for l in targets if l['repo']==candidate['repo'] and l['repo'] in bindings and link_fresh(l,seen_conv,seen_commits)),None)
        if not t:continue
        # Control is a distinct conversation AND commit in the same explicitly bound mirror.
        b=next((l for l in control_pool if l['repo']==t['repo'] and l['commit']!=t['commit'] and l['user']['conversation']!=t['user']['conversation'] and link_fresh(l,seen_conv,seen_commits) and absent_in_bounded_message(db,l,word)),None)
        pairs[candidate['signature']]={'target':t,**({'control':b} if b else {})}
    selected,rank=choose_signature(word,candidate_list,pairs)
    if not selected:return None,'NO_FRESH_BOUND_CITATION'
    groups=pairs[selected['signature']];frozen={'schema':'curious.frozen-plan/v1','training_card':training['id'],'training_model_sha256':training['payload']['sha256'],'expression':word,'candidate':selected,'candidate_selection':rank,'selected_citations':groups,'target_pages':target_coverage,'control_pages':control_coverage,'cut_status':'SUFFICIENT_FOR_BOUNDED_GIT_OBSERVATION','selection':'BEFORE_GIT_CHANGE_READ','authority':'NONE'}
    frozen_hash=digest(frozen);results=[];reports=[];plans=[];start=time.monotonic()
    remaining=dict(groups)
    while remaining:
        # Replan after each independently obtained result. Unknown results are not treated as no.
        case=make_case(word,selected['signature'],groups,reports);plan=c.reason_spine.analyze(case)
        plans.append(plan);probe=plan['next_probe'];group=probe['id'] if probe else None
        if group not in remaining:break
        l=remaining.pop(group);seen_conv.add(l['user']['conversation']);seen_commits.add(l['commit'])
        began=time.monotonic();obs=s.observe_commit(l['repo'],l['commit'],bindings,db);elapsed=round(time.monotonic()-began,6)
        outcome='unknown'
        if obs['status']=='VERIFIED_LOCAL_COMMIT_CHANGE':
            outcome='yes' if any(digest([l['repo'],x['action'],x['path']])==selected['signature'] for x in obs['changes']) else 'no'
        expected='yes' if group=='target' else 'no';bearing='unresolved' if outcome=='unknown' else 'supports' if outcome==expected else 'refuses'
        result={'group':group,'link':l,'observation':obs,'outcome':outcome,'expected':expected,'bearing':bearing,'frozen_sha256':frozen_hash,'planner_sha256':digest(plan),'elapsed_seconds':elapsed,'authority':'NONE','source_execution':'NONE'};result['id']=digest(result);results.append(result)
        reports.append({'source_root':l['repo']+':'+l['commit'],'test':group,'outcome':outcome,'status':'reviewed' if outcome!='unknown' else 'reported',**({'review_receipt':result['id']} if outcome!='unknown' else {})})
        if outcome=='unknown':break # new cut is required rather than treating absence as negative
    verdict='PAIR_REFUSES' if any(r['bearing']=='refuses' for r in results) else 'PAIR_SUPPORTS' if len(results)==2 and all(r['bearing']=='supports' for r in results) else 'PAIR_UNRESOLVED'
    t={'expression':word,'observed_at':utc(),'frozen':frozen,'frozen_sha256':frozen_hash,'plans':plans,'results':results,'verdict':verdict,'final_reasoning':c.reason_spine.analyze(make_case(word,selected['signature'],groups,reports)),'elapsed_seconds':round(time.monotonic()-start,6),'authority':'NONE','semantic_claim':'NONE_FROM_ASSOCIATION','source_execution':'NONE'}
    t['graph']=graph_packet(t,training);t['id']=digest(t);return t,None

def investigate(store,training,history,bindings,word=None,rounds=1):
    c.verify_donors();native_fg();req(type(rounds) is int and 1<=rounds<=MAX_ROUNDS,'Choose 1-8 rounds.');bindings=s.binding_map(bindings)
    req(training and training['payload']['model']['schema']==s.SCHEMA,'Need a semantic memory snapshot first.')
    model=training['payload']['model'];req(training['payload']['sha256']==digest(model),'Training digest mismatch.')
    oldlinks=[e['link'] for e in model['events']]+list(history_links(history));seen_conv,seen_commits=identifiers(oldlinks)
    words=expression_order(model,history,word);trials=[];holds=[];start=time.monotonic()
    if word is not None:words=words*rounds
    known={x['expression'] for x in s.discover(model)['leads']}
    with closing(c.db_read(store)) as db:
        db.execute('BEGIN');control,coverage=pool(db,None,seen_conv,seen_commits)
        control.sort(key=lambda l:(len(known.intersection(l['user'].get('tokens',[]))),l['user']['occurrence']))
        for w in words:
            if len(trials)>=rounds:break
            t,why=trial(db,w,training,history,bindings,seen_conv,seen_commits,control,coverage)
            if t:trials.append(t)
            else:
                holds.append({'expression':w,'reason':why})
                if word is not None:break
    result={'schema':'curious.episode/v1','training_card':training['id'],'training_sha256':training['payload']['sha256'],'store':str(Path(store).expanduser().resolve()),'observed_at':utc(),'requested_word':word,'round_budget':rounds,'trials':trials,'holds':holds,'status':'TESTED_BOUNDED' if trials else 'HOLD_NO_INDEPENDENT_TEST','resources':{'git_available':bool(shutil.which('git')),'local_git_observations':sum(len(t['results']) for t in trials),'elapsed_seconds':round(time.monotonic()-start,6),'energy_joules':None},'next_question':'Which new independent occurrence or witnessed runtime consequence would distinguish these readings?','authority':'NONE','source_execution':'NONE','external_effects':0,'privacy':'LOCAL_PRIVATE_DO_NOT_PUBLISH'}
    result['id']=digest(result);return result

def append(model,run):
    req(run['authority']=='NONE' and run['id']==digest({k:v for k,v in run.items() if k!='id'}),'Episode hash mismatch.')
    result=json.loads(json.dumps(model));req(len(result['runs'])<MAX_RUNS,'Inquiry history full.');result['runs'].append(run);return result

def learn(home,episode_id,semantic_parent,confirm):
    """Explicitly ingest verified observations, including counterexamples, NOT meanings."""
    req(confirm is True,'Explicit confirmation required.');current=s.load(home);req(current and current['id']==semantic_parent,'Inspect current semantic head; stale parent.')
    history=load(home);req(history is not None,'No saved inquiry episode.');runs=[r for r in history['payload']['model']['runs'] if r['id']==episode_id];req(len(runs)==1,'Unknown episode.')
    run=runs[0];req(run['training_card']==semantic_parent,'Episode was tested against a different training revision; re-enter, do not silently rebase.')
    events=[]
    for t in run['trials']:
        for r in t['results']:
            if r['observation']['status']!='VERIFIED_LOCAL_COMMIT_CHANGE':continue
            e={'link':r['link'],'observation':r['observation'],'relation':'REPLY_CITES_COMMIT_NOT_CAUSATION'};e['id']=digest(e);events.append(e)
    req(events,'No verified observations to retain.')
    cut={'authority':'NONE','expression':None,'page':{'kind':'ACTIVE_HELDOUT_INQUIRY','episode':episode_id},'store':run['store'],'events':events,'holds':[]}
    return s.keep(home,s.extend(current['payload']['model'],cut),semantic_parent,True)

def review(word,training,history):
    """Project active tests separately from historical frequency. Never silently teach grammar."""
    word=s.form(word);model=training['payload']['model'];base=s.predict(word,model);rows=[]
    for candidate in base['candidates']:
        related=[t for r in history['runs'] for t in r['trials'] if t['expression']==word and t['frozen']['candidate']['signature']==candidate['signature']]
        counts=Counter(t['verdict'] for t in related)
        status='HOLD_COUNTEREXAMPLE_TO_SPECIFICITY' if counts['PAIR_REFUSES'] else 'BOUNDED_TEST_SUPPORT_NOT_MEANING' if counts['PAIR_SUPPORTS'] else 'UNTESTED_OR_UNRESOLVED'
        questions=[]
        if any(x['group']=='target' and x['bearing']=='refuses' for t in related for x in t['results']):questions.append('What contextual feature distinguishes the occurrence whose linked change did not match?')
        if any(x['group']=='control' and x['bearing']=='refuses' for t in related for x in t['results']):questions.append('Does this path change generally occur in the repository, even without the expression?')
        if not questions:questions.append('Can another independent occurrence or verified runtime outcome distinguish this hypothesis?')
        rows.append({'signature':candidate['signature'],'repo':candidate['repo'],'path':candidate['path'],'status':status,'pair_counts':dict(counts),'trial_ids':[t['id'] for t in related],'next_questions':questions,'human_refused':candidate['human_refused']})
    return {'expression':word,'historical_reading':base,'tested_projection':rows,'authority':'NONE','meaning':'NONE_FROM_PATH_ASSOCIATION','note':'An older active test retains its historical bearing even after later model changes; only matching signatures are projected.'}

def ask(text,store,home):
    import alphabet as a
    import alphabet_memory as am
    import grammar as g
    req(isinstance(text,str) and 1<=len(text.strip())<=2000,'Enter a bounded expression.')
    sem=s.load(home);cur=load(home);history=cur['payload']['model'] if cur else empty();alpha=am.load(home);gram=g.load(home)
    words=list(dict.fromkeys(w.casefold() for w in s.TERM.findall(text) if 2<=len(w)<=64))[:12]
    readings=[]
    for w in words:
        row={'word':w,'semantic':review(w,sem,history) if sem else None}
        if gram:row['grammar']=g.prediction(w,gram['payload']['model'])
        if alpha:
            row['alphabet']=a.interpret(w,alpha['payload']['model'])
            row['alphabet_card']=alpha['id']
        readings.append(row)
    return {'schema':'curious.fragment-inquiry/v1','original':c.inquiry(text,store),'word_readings':readings,'memory_heads':{'alphabet':alpha and alpha['id'],'grammar':gram and gram['id'],'semantic':sem and sem['id'],'curious':cur and cur['id']},'authority':'NONE','execution':'READ_ONLY','next':'Choose a discriminating question; investigate an independently selectable occurrence. No automatic interpretation or command.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--home',type=Path);p.add_argument('--store',type=Path,default=c.DEFAULT);subs=p.add_subparsers(dest='cmd',required=True)
    subs.add_parser('head');q=subs.add_parser('review');q.add_argument('word');q=subs.add_parser('ask');q.add_argument('text');q=subs.add_parser('read');q.add_argument('--id');q=subs.add_parser('graph');q.add_argument('episode');q.add_argument('--trial',type=int,default=0)
    q=subs.add_parser('investigate');q.add_argument('--word');q.add_argument('--bindings',type=Path,required=True);q.add_argument('--rounds',type=int,default=1);q.add_argument('--parent');q.add_argument('--confirm',action='store_true')
    q=subs.add_parser('learn');q.add_argument('episode');q.add_argument('--semantic-parent',required=True);q.add_argument('--confirm',action='store_true')
    v=p.parse_args();h=MemoryHome(v.home)
    if v.cmd=='head':out=h.head(APP,KEY)
    elif v.cmd=='read':out=load(h,v.id)
    elif v.cmd=='review':
        training=s.load(h);req(training is not None,'No semantic training snapshot.');row=load(h);out=review(v.word,training,row['payload']['model'] if row else empty())
    elif v.cmd=='ask':out=ask(v.text,v.store,h)
    elif v.cmd=='graph':
        row=load(h);req(row is not None,'No inquiry memory.');runs=[r for r in row['payload']['model']['runs'] if r['id']==v.episode];req(len(runs)==1 and 0<=v.trial<len(runs[0]['trials']),'Unknown episode/trial.');out=runs[0]['trials'][v.trial]['graph'];req(not native_fg().validate_packet(out),'Graph validation failed.')
    elif v.cmd=='learn':out=learn(h,v.episode,v.semantic_parent,v.confirm)
    else:
        req(v.bindings.stat().st_size<=65536,'Binding file too large.');row=load(h);training=s.load(h);req(training is not None,'Run semantic.py survey/scan and keep a training cut first.');history=row['payload']['model'] if row else empty()
        if v.confirm:req((row and row['id'])==v.parent,'Inspect current inquiry head before keeping.')
        run=investigate(v.store,training,history,json.loads(v.bindings.read_text()),v.word,v.rounds);out=run
        if v.confirm:out={'episode':run,'kept':keep(h,append(history,run),v.parent,True)}
    print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
