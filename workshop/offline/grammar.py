#!/usr/bin/env python3
"""GRAMMAR GENESIS 022. Finite, evidence-bound morphological rule induction.
No pretrained weights, dictionary, arbitrary execution or semantic authority.
"""
import argparse
from collections import defaultdict, Counter
from copy import deepcopy
import json, random, re
from pathlib import Path
import alphabet as a
import alphabet_memory as am
from static_memory import MemoryHome, req

APP='alphabet'; KEY='grammar-genesis'; KIND='static-workshop.grammar-memory/v1'
SCHEMA='static-workshop.grammar/v1'; MAX_EXAMPLES=768; MAX_RULES=512; MAX_EVENTS=256
POLICIES=[(n,k,s) for n in (2,3) for k in (4,8) for s in ('prefix','suffix','both')]

def clean(examples):
    req(isinstance(examples,list) and len(examples)<=MAX_EXAMPLES,'Example budget exceeded.')
    return a.learn_grounding(examples)

def indexed(rows):
    out=defaultdict(list)
    for r in rows:out[r['form']].append(r)
    return out

def unique(rows):
    return {tuple(r['meaning']) for r in rows}

def rule_id(side,affix,order,delta):
    return a.digest([side,affix,order,list(delta)])

def induce(rows):
    """Derive typed string/meaning transformations from differences, not names.
    Each distinct base contributes once; all witnessed incompatible pairs veto.
    """
    by=indexed(rows); rules={}; pairs=[]
    for form,derived in sorted(by.items()):
        for n in range(1,min(8,len(form)-1)+1):
            for side,affix,base in [('prefix',form[:n],form[n:]),('suffix',form[-n:],form[:-n])]:
                if base not in by:continue
                b=unique(by[base]); d=unique(derived)
                pairs.append((side,affix,base,b,d,by[base]+derived))
                if len(b)!=1 or len(d)!=1:continue
                bm=next(iter(b));dm=next(iter(d))
                if len(dm)<=len(bm):continue
                for order,delta in [('before',dm[:-len(bm)] if dm[-len(bm):]==bm else ()),('after',dm[len(bm):] if dm[:len(bm)]==bm else ())]:
                    if not delta:continue
                    rid=rule_id(side,affix,order,delta)
                    if rid not in rules:
                        req(len(rules)<MAX_RULES,'Candidate rule budget exceeded; use a smaller cut.')
                        rules[rid]={'id':rid,'side':side,'affix':affix,'order':order,'delta':list(delta),'support':{},'counterexamples':{}}
    for side,affix,base,b,d,ev in pairs:
        for r in rules.values():
            if (r['side'],r['affix'])!=(side,affix):continue
            ids=sorted({x['example_sha256'] for x in ev})
            # Ambiguous paired examples remain contrary evidence, not votes.
            predictions={tuple(r['delta'])+m if r['order']=='before' else m+tuple(r['delta']) for m in b}
            key='support' if len(b)==len(d)==1 and predictions==d else 'counterexamples'
            r[key][base]=ids
    return sorted(rules.values(),key=lambda r:r['id'])

def consequence_projection(model):
    """Human-reported consequence counts, separate from structural support.
    A refusal blocks the implicated rule; positive counts are exposed for inquiry, never grant truth.
    """
    weights=defaultdict(lambda:{'supported':0,'refused':0,'weight':0})
    for event in model.get('feedback',[]):
        r=weights[event['rule_id']];r[event['verdict']]+=1
        r['weight']+=1 if event['verdict']=='supported' else -1
    return dict(weights)

def contextual_hints(text,model):
    words=set(re.findall(r'[^\W_]+',a.normalized(text),flags=re.UNICODE));hits=[]
    for i,ob in enumerate(model.get('observations',[])):
        for frame in ob['frames']:
            alternatives=[x['form'] for x in frame['alternatives']]
            if words.intersection(alternatives) or {frame['left'],frame['right']}<=words:
                hits.append({'observation_index':i,'frame':frame,'scope_sha256':a.digest(ob['scope']),'status':'INQUIRY_HINT_ONLY'})
    return hits[:8]

def prediction(text,model,policy=None):
    form=a.surface(text);by=indexed(model['examples']);answers=defaultdict(list);policy=policy or model['policy']
    weights=consequence_projection(model)
    direct=by.get(form,[])
    for row in direct:answers[tuple(row['meaning'])].append({'kind':'direct','evidence':row['example_sha256']})
    # Keep base ambiguity; never select an answer by frequency.
    for r in model['rules']:
        if len(r['support'])<policy[0] or len(r['affix'])>policy[1] or policy[2] not in ('both',r['side']) or r['counterexamples']:continue
        if any(e['rule_id']==r['id'] and e['verdict']=='refused' for e in model.get('feedback',[])):continue
        affix=r['affix'];base=None
        if r['side']=='prefix' and form.startswith(affix):base=form[len(affix):]
        if r['side']=='suffix' and form.endswith(affix):base=form[:-len(affix)]
        if not base or base not in by:continue
        for row in by[base]:
            meaning=r['delta']+row['meaning'] if r['order']=='before' else row['meaning']+r['delta']
            if len(meaning)<=a.MAX_MEANING:answers[tuple(meaning)].append({'kind':'induced','rule_id':r['id'],'base':base,'base_evidence':row['example_sha256'],'support_stems':len(r['support']),'consequence':weights.get(r['id'],{'supported':0,'refused':0,'weight':0})})
    state='HOLD_UNGROUNDED' if not answers else 'HOLD_AMBIGUOUS' if len(answers)!=1 else 'CANDIDATE'
    priority=sorted({d['rule_id'] for ds in answers.values() for d in ds if d['kind']=='induced'},key=lambda rid:(-weights.get(rid,{}).get('weight',0),rid))
    return {'form':form,'status':state,'inquiry_priority':priority,'alternatives':[{'meaning':list(m),'derivations':d} for m,d in sorted(answers.items())][:32],'distinct_meanings':len(answers),'contextual_hints':contextual_hints(text,model),'authority':'NONE','execution':'NONE'}

def metrics(model,rows,policy=None):
    correct=wrong=hold=0
    for row in rows:
        p=prediction(row['form'],model,policy)
        if p['status']!='CANDIDATE':hold+=1
        elif p['alternatives'][0]['meaning']==row['meaning']:correct+=1
        else:wrong+=1
    return {'n':len(rows),'correct':correct,'wrong':wrong,'held':hold}

def fit(examples,dev=None,alphabet_card=None,prior=None):
    rows=clean(examples); devrows=clean(dev or [])
    req(not(set(indexed(rows))&set(indexed(devrows))),'Development forms must be unseen in training.')
    req(all(len(v)==1 for v in map(unique,indexed(devrows).values())),'Ambiguous development targets are not single-label tests.')
    model={'schema':SCHEMA,'authority':'NONE','examples':rows,'rules':induce(rows),'policy':[2,8,'both'],'feedback':[], 'alphabet_card':alphabet_card,'selection':{'method':'fixed conservative policy; no development supplied','scores':[]},'observations':[]}
    if prior:
        model['feedback']=deepcopy(prior['feedback']);model['observations']=deepcopy(prior['observations'])
        if not devrows:
            model['policy']=deepcopy(prior['policy']);model['selection']=deepcopy(prior['selection']);model['selection']['method']='previous policy retained; not revalidated on new training cut'
    if devrows:
        scores=[{'policy':list(p),'metrics':metrics(model,devrows,p)} for p in POLICIES]
        # Never favor an incorrect decisive reading over abstention. Then coverage; then broader support, smaller affixes.
        winner=max(scores,key=lambda x:(-x['metrics']['wrong'],x['metrics']['correct'],x['policy'][0],-x['policy'][1],x['policy'][2]=='both'))
        model['policy']=winner['policy'];model['selection']={'method':'bounded finite policy selection; dev is not test','dev_sha256':a.digest(devrows),'dev_forms':sorted(indexed(devrows)),'scores':scores}
    return model

def observe(texts,prov):
    """Distributional frame candidates, not semantics. Same context, varying middle.
    Count distinct records to avoid a repeated word manufacturing support.
    """
    slots=defaultdict(lambda:defaultdict(set)); total=0;records=0;truncated=False
    for i,raw in enumerate(texts):
        t=a.normalized(raw)
        if total+len(t)>a.MAX_CHARS:t=t[:a.MAX_CHARS-total];truncated=True
        total+=len(t);records+=1
        words=re.findall(r'[^\W_]+',t,flags=re.UNICODE)
        for left,mid,right in zip(words,words[1:],words[2:]):
            if max(map(len,(left,mid,right)))>32:continue
            k=(left,right)
            if k not in slots and len(slots)>=20000:truncated=True;continue
            if mid not in slots[k] and len(slots[k])>=64:truncated=True;continue
            slots[k][mid].add(i)
        if total>=a.MAX_CHARS:truncated=True;break
    candidates=[]
    for (left,right),mids in slots.items():
        if len(mids)<2:continue
        ids=set().union(*mids.values())
        if len(ids)<2:continue
        candidates.append({'left':left,'right':right,'alternatives':[{'form':m,'record_indexes':sorted(ids)[:8],'distinct_records':len(ids)} for m,ids in sorted(mids.items(),key=lambda kv:(-len(kv[1]),kv[0]))[:12]],'distinct_records':len(ids),'status':'STRUCTURAL_ANALOGY_ONLY'})
    candidates.sort(key=lambda r:(-r['distinct_records'],r['left'],r['right']))
    return {'scope':prov,'records':records,'characters':total,'budget_reached':truncated,'frames':candidates[:64],'total_candidate_frames':len(candidates),'meaning':'NONE_FROM_DISTRIBUTION'}

def load(m,identifier=None):
    head=m.head(APP,KEY);identifier=identifier or (head and head['id'])
    if not identifier:return None
    row=m.read(identifier,APP); p=row['payload']
    req(row['key']==KEY and row['kind']==KIND and row['visibility']=='private' and p['model']['schema']==SCHEMA and p['model']['authority']=='NONE' and a.digest(p['model'])==p['model_sha256'],'Wrong grammar stream or model hash.')
    return row

def keep(m,model,parent,confirm):
    req(confirm is True,'Explicit confirmation required.')
    current=load(m);req((current['id'] if current else None)==parent,'Stale grammar parent.')
    return m.put(app=APP,key=KEY,kind=KIND,title='GRAMMAR GENESIS',summary=f"{len(model['examples'])} grounding examples, {len(model['rules'])} candidate rules; private, no authority.",payload={'model':model,'model_sha256':a.digest(model)},visibility='private',source={'engine':'GRAMMAR 022','alphabet_card':model['alphabet_card'],'model_sha256':a.digest(model)},expected_parent=parent,confirmed=True)

def read_examples(path):
    if path is None:return []
    req(path.stat().st_size<=2*1024*1024,'Example file too large.')
    return json.loads(path.read_text(encoding='utf8'))

def feedback(model,text,verdict,evidence,rule):
    req(verdict in ('supported','refused') and isinstance(evidence,str) and 1<=len(evidence)<=512,'Explicit bounded consequence evidence required.')
    p=prediction(text,model)
    req(p['status']=='CANDIDATE','Only a unique current candidate can receive a consequence verdict.')
    req(rule in {r.get('rule_id') for r in p['alternatives'][0]['derivations']},'Rule did not contribute to the current prediction.')
    event={'rule_id':rule,'form':p['form'],'meaning':p['alternatives'][0]['meaning'],'verdict':verdict,'evidence':evidence,'prediction_sha256':a.digest(p),'status':'HUMAN_REPORTED_NOT_INDEPENDENTLY_VERIFIED'}
    req(not any(e['evidence']==evidence for e in model['feedback']),'Evidence already used; do not multiply votes.')
    req(len(model['feedback'])<MAX_EVENTS,'Feedback budget exhausted.')
    new=deepcopy(model);new['feedback'].append(event);return new

def benchmark(seed=22):
    rng=random.Random(seed); names=set()
    def nonce(n):
        while True:
            s=''.join(rng.choice('abcdefghijklmnopqrstuvwxyz') for _ in range(n))
            if s not in names:names.add(s);return s
    stems=[nonce(7) for _ in range(12)];prefix=nonce(3);suffix=nonce(3)
    def row(t,m,e):return {'text':t,'meaning':m,'evidence':'synthetic:'+str(seed)+':'+e}
    base=[row(s,['object'+str(i)],'base'+str(i)) for i,s in enumerate(stems)]
    # Vary semantic order independently of spelling position across worlds.
    pre_before=bool(seed&1); suf_before=bool(seed&2)
    def derived(i):
        obj='object'+str(i)
        return [row(prefix+stems[i],['negate',obj] if pre_before else [obj,'negate'],'prefix'+str(i)),row(stems[i]+suffix,['repeat',obj] if suf_before else [obj,'repeat'],'suffix'+str(i))]
    train=base+[x for i in range(5) for x in derived(i)];dev=[x for i in range(5,8) for x in derived(i)];test=[x for i in range(8,12) for x in derived(i)]
    m=fit(train,dev);r=metrics(m,clean(test)); unknown=prediction('000unknown',m)['status']
    # Independently defined, inert fixture artifacts: observed operation order matters.
    artifacts=[]
    for i in range(8,12):
        for j,row0 in enumerate(derived(i)):
            pred=prediction(row0['text'],m);actual='xy'
            if pred['status']=='CANDIDATE':
                for op in pred['alternatives'][0]['meaning']:
                    actual=actual[::-1] if op=='negate' else actual*2 if op=='repeat' else actual+'#'+op[6:]
            else:actual=None
            expected=('yx#'+str(i) if pre_before else ('xy#'+str(i))[::-1]) if j==0 else ('xyxy#'+str(i) if suf_before else ('xy#'+str(i))*2)
            artifacts.append({'input':row0['text'],'actual':actual,'expected':expected,'pass':actual==expected})
    # A contradictory paired training observation must disable that rule, not be outvoted.
    bad=fit(train+[row(prefix+stems[0],['contrary'],'contradiction')]);conflict=prediction(prefix+stems[10],bad)['status']
    # With no paired examples, the same base vocabulary cannot decode new derivations.
    no_pairs=metrics(fit(base),clean(test));direct_only=metrics({**m,'rules':[]},clean(test))
    return {'seed':seed,'train_forms':len(train),'development_forms':len(dev),'held_out_derived_forms':len(test),'policy':m['policy'],'test':r,'artifacts':artifacts,'artifact_passes':sum(x['pass'] for x in artifacts),'no_pairs_control':no_pairs,'direct_lookup_control':direct_only,'unknown':unknown,'contradictory_rule':conflict,'passed':all(x['pass'] for x in artifacts) and r['correct']==len(test) and r['wrong']==0 and unknown=='HOLD_UNGROUNDED' and conflict=='HOLD_UNGROUNDED' and no_pairs['correct']==direct_only['correct']==0,'scope':'Synthetic one-step affix transfer with explicit grounded stems; not unrestricted natural-language grammar.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--home',type=Path);s=p.add_subparsers(dest='cmd',required=True)
    q=s.add_parser('demo');q.add_argument('--seeds',type=int,default=20)
    s.add_parser('head')
    q=s.add_parser('evaluate');q.add_argument('examples',type=Path);q.add_argument('--id')
    q=s.add_parser('fit');q.add_argument('--examples',type=Path);q.add_argument('--dev',type=Path);q.add_argument('--alphabet-key',default=am.KEY);q.add_argument('--parent');q.add_argument('--confirm',action='store_true')
    q=s.add_parser('observe');q.add_argument('--store',type=Path,required=True);q.add_argument('--per-pool',type=int,default=200);q.add_argument('--after-conversation',type=int,default=0);q.add_argument('--after-git',type=int,default=0);q.add_argument('--parent');q.add_argument('--confirm',action='store_true')
    for cmd in ('read','ask'):
        q=s.add_parser(cmd);q.add_argument('text');q.add_argument('--id');q.add_argument('--store',type=Path)
    q=s.add_parser('feedback');q.add_argument('text');q.add_argument('--verdict',choices=['supported','refused'],required=True);q.add_argument('--evidence',required=True);q.add_argument('--rule',required=True);q.add_argument('--parent',required=True);q.add_argument('--confirm',action='store_true')
    v=p.parse_args()
    if v.cmd=='demo':
        req(1<=v.seeds<=100,'Choose 1-100 seeds.');rows=[benchmark(i+22) for i in range(v.seeds)];out={'trials':rows,'passed':all(r['passed'] for r in rows),'correct':sum(r['test']['correct'] for r in rows),'total':sum(r['test']['n'] for r in rows)};print(json.dumps(out,indent=2));return 0 if out['passed'] else 1
    m=MemoryHome(v.home);old=load(m)
    if v.cmd=='head':out=m.head(APP,KEY)
    elif v.cmd=='evaluate':
        row=load(m,v.id);req(row is not None,'No grammar yet.');model=row['payload']['model'];test=clean(read_examples(v.examples));req(bool(test),'Supply held-out examples.');req(not(set(indexed(model['examples']))&set(indexed(test))),'Evaluation forms must be unseen in training.');req(a.digest(test)!=model['selection'].get('dev_sha256'),'Do not use the development set as a test.');req(not(set(indexed(test))&set(model['selection'].get('dev_forms',[]))),'Evaluation forms must be unseen in development.');req(all(len(unique(x))==1 for x in indexed(test).values()),'Ambiguous evaluation targets.');out={'memory_card':row['id'],'test_sha256':a.digest(test),'metrics':metrics(model,test),'direct_lookup_control':metrics({**model,'rules':[]},test),'authority':'NONE'}
    elif v.cmd=='fit':
        req(v.confirm,'Explicit confirmation required.');al=am.load(m,v.alphabet_key);prior=old['payload']['model'] if old else None
        # Retain old grounding receipts exactly; rehydrate only new, explicit rows.
        rows=deepcopy(prior['examples']) if prior else [];seen={r['example_sha256'] for r in rows}
        for r in ((al['payload']['model']['grounding'] if al else [])+clean(read_examples(v.examples))):
            if r['example_sha256'] not in seen:rows.append(r);seen.add(r['example_sha256'])
        req(len(rows)<=MAX_EXAMPLES,'Example budget exceeded.')
        # Internal fitting uses normalized native records, preserving IDs.
        dev=clean(read_examples(v.dev));req(not(set(indexed(rows))&set(indexed(dev))),'Development forms must be unseen in training.')
        req(all(len(unique(x))==1 for x in indexed(dev).values()),'Ambiguous development targets.')
        model=fit([],alphabet_card=al['id'] if al else None,prior=prior);model['examples']=rows;model['rules']=induce(rows)
        if dev:
            scores=[{'policy':list(p),'metrics':metrics(model,dev,p)} for p in POLICIES];winner=max(scores,key=lambda x:(-x['metrics']['wrong'],x['metrics']['correct'],x['policy'][0],-x['policy'][1],x['policy'][2]=='both'));model['policy']=winner['policy'];model['selection']={'method':'development only','dev_sha256':a.digest(dev),'dev_forms':sorted(indexed(dev)),'scores':scores}
        out=keep(m,model,v.parent,v.confirm)
    elif v.cmd=='observe':
        req(v.confirm,'Explicit confirmation required.');texts,prov=am.archive_page(v.store,v.per_pool,v.after_conversation,v.after_git);model=deepcopy(old['payload']['model']) if old else fit([]);obs=observe(texts,prov)
        req(len(model['observations'])<24,'Observation budget exhausted; keep a backup and start a reviewed new edition.')
        req(not any(a.digest(x['scope'])==a.digest(obs['scope']) for x in model['observations']),'Archive cut already observed.');model['observations'].append(obs);out=keep(m,model,v.parent,v.confirm)
    elif v.cmd=='feedback':
        req(old is not None and v.confirm,'Current model and confirmation required.');out=keep(m,feedback(old['payload']['model'],v.text,v.verdict,v.evidence,v.rule),v.parent,v.confirm)
    else:
        row=load(m,v.id);req(row is not None,'No grammar yet.');out=prediction(v.text,row['payload']['model']);out['memory_card']=row['id']
        if v.cmd=='ask':
            import callosum
            store=v.store or callosum.DEFAULT;out={'reading':out,'original_inquiry':callosum.inquiry(v.text,store),'candidate_inquiry':callosum.inquiry(' '.join(out['alternatives'][0]['meaning']),store) if out['status']=='CANDIDATE' else None,'authority':'NONE'}
    print(json.dumps(out,ensure_ascii=True,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
