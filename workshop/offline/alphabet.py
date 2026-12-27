#!/usr/bin/env python3
"""ALPHABET-020: character construction and separately witnessed grounding.
Standard library only. No weights, inherited dictionary, network, or source execution.
"""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import hashlib
import json
from pathlib import Path
import random
import re
import unicodedata

SCHEMA='static-workshop.alphabet/v1'
MAX_CHARS=500_000
MAX_FORMS=4096
MAX_TEXT=256
MAX_STATES=4096
MAX_MEANING=32

def canonical(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)

def digest(x):
    return hashlib.sha256(canonical(x).encode('utf-8')).hexdigest()

def normalized(text):
    if not isinstance(text,str):raise ValueError('Text must be a string')
    return unicodedata.normalize('NFC',text).casefold()

def runs(text):
    # Whitespace is an observed boundary, not an inherited word dictionary.
    return re.findall(r'\S+',normalized(text))

def replace_pair(seq,pair):
    out=[];i=0
    while i<len(seq):
        if i+1<len(seq) and (seq[i],seq[i+1])==pair:
            out.append(seq[i]+seq[i+1]);i+=2
        else:out.append(seq[i]);i+=1
    return tuple(out)

def learn_construction(texts,steps=32,limit=MAX_CHARS):
    if type(steps) is not int or not 0<=steps<=128 or type(limit) is not int or not 1<=limit<=MAX_CHARS:raise ValueError('Invalid construction budget')
    corpus=Counter();chars=Counter();used=0;records=0;truncated=False
    for text in texts:
        t=normalized(text)
        if used+len(t)>limit:
            t=t[:limit-used];truncated=True
        if t:
            used+=len(t);records+=1
            for w in runs(t):corpus[tuple(w)]+=1;chars.update(w)
        if used>=limit:truncated=True;break
    before=sum(len(k)*n for k,n in corpus.items());merges=[]
    for _ in range(steps):
        pairs=Counter()
        for seq,n in corpus.items():
            for pair in zip(seq,seq[1:]):
                if len(pair[0])+len(pair[1])<=32:pairs[pair]+=n
        if not pairs:break
        pair,count=min(pairs.items(),key=lambda kv:(-kv[1],kv[0]))
        if count<2:break
        after=Counter()
        for seq,n in corpus.items():after[replace_pair(seq,pair)]+=n
        gain=sum(len(k)*n for k,n in corpus.items())-sum(len(k)*n for k,n in after.items())
        if gain<1:break
        merges.append({'left':pair[0],'right':pair[1],'form':''.join(pair),'adjacent_count':count,'token_savings':gain})
        corpus=after
    return {'alphabet':sorted(chars),'merges':merges,'records':records,'characters_read':used,'character_budget_reached':truncated,'training_tokens_before':before,'training_tokens_after':sum(len(k)*n for k,n in corpus.items()),'meaning_claim':'NONE_FROM_FREQUENCY'}

def encode(text,construction):
    result=[]
    for run in runs(text):
        seq=tuple(run)
        for m in construction['merges']:seq=replace_pair(seq,(m['left'],m['right']))
        result.extend(seq)
    return result

def surface(text):
    # Spaces remain in the raw receipt, but are not required for composition.
    s=''.join(runs(text))
    if not s or len(s)>MAX_TEXT:raise ValueError('Grounding form must have 1-256 nonspace characters')
    return s

def learn_grounding(examples):
    if not isinstance(examples,list) or len(examples)>MAX_FORMS:raise ValueError('Grounding example budget exceeded')
    rows=[];seen=set()
    for e in examples:
        if not isinstance(e,dict) or set(e)!={'text','meaning','evidence'}:raise ValueError('Expected text, meaning, evidence')
        m=e['meaning'];source=e['evidence'];form=surface(e['text'])
        if not isinstance(m,list) or not 1<=len(m)<=MAX_MEANING or any(not isinstance(x,str) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,63}',x) for x in m):raise ValueError('Invalid symbolic meaning sequence')
        if not isinstance(source,str) or not 1<=len(source)<=512:raise ValueError('Explicit evidence locator required')
        row={'form':form,'meaning':m,'evidence':source,'example_sha256':digest(e),'status':'USER_SUPPLIED_GROUNDING_NOT_INDEPENDENTLY_VERIFIED'}
        if row['example_sha256'] not in seen:rows.append(row);seen.add(row['example_sha256'])
    return rows

def build(texts,examples=None,steps=32,limit=MAX_CHARS,provenance=None):
    return {'schema':SCHEMA,'construction':learn_construction(texts,steps,limit),'grounding':learn_grounding(examples or []),'provenance':provenance or {},'authority':'NONE','privacy':'LOCAL_PRIVATE_DERIVED_DATA'}

def interpret(text,model):
    if model.get('schema')!=SCHEMA:raise ValueError('Wrong model schema')
    s=surface(text);index=defaultdict(list)
    if len(model['grounding'])>MAX_FORMS:raise ValueError('Grounding budget exceeded')
    for r in model['grounding']:
        if not r['form'] or len(r['form'])>MAX_TEXT or len(r['meaning'])>MAX_MEANING:raise ValueError('Invalid model grounding')
        index[r['form'][0]].append(r)
    # All complete parses are considered within explicit budget. Never choose
    # an interpretation merely because its spelling is frequent.
    states=[(0,(),())];complete=defaultdict(list);visited=0;budget=False
    while states:
        pos,meaning,trace=states.pop();visited+=1
        if visited>MAX_STATES:budget=True;break
        if pos==len(s):
            if len(complete[meaning])<3:complete[meaning].append(trace)
            continue
        for r in index[s[pos]]:
            if s.startswith(r['form'],pos) and len(meaning)+len(r['meaning'])<=MAX_MEANING:
                if len(states)+visited>=MAX_STATES:budget=True;break
                states.append((pos+len(r['form']),meaning+tuple(r['meaning']),trace+({'form':r['form'],'example_sha256':r['example_sha256'],'evidence':r['evidence']},)))
        if budget:break
    status='HOLD_BUDGET' if budget else 'HOLD_UNGROUNDED' if not complete else 'HOLD_AMBIGUOUS' if len(complete)>1 else 'GROUNDED_CANDIDATE'
    return {'status':status,'raw_input':text,'constructed_units':encode(text,model['construction']),'alternatives':[{'meaning':list(m),'derivations':traces} for m,traces in sorted(complete.items())[:16]],'distinct_meanings':len(complete),'visited_states':visited,'authority':'NONE','execution':'NONE'}

def private_write(path,obj):
    # Explicit user-selected path, create-only; never overwrite a model.
    import os
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w',encoding='utf8') as f:f.write(canonical(obj)+'\n')

def archive_sample(store,per_pool=200):
    import callosum
    if type(per_pool) is not int or not 1<=per_pool<=2000:raise ValueError('Sample 1-2000 cards per pool')
    texts=[];rows=[];used=0
    with closing(callosum.db_read(store)) as db:
        for kind,condition in [('conversation',"s.type IN ('zip','json','blackstar','notes')"),('git',"s.type='git'")]:
            # Per-pool quotas; deterministically use earliest indexed unique cards.
            # This is not a chronological world cut or representative random sample.
            sql=f'''SELECT c.id,c.hash,substr(c.body,1,1000) AS body FROM card c
              WHERE c.flag=0 AND EXISTS (SELECT 1 FROM hit h JOIN thread t ON t.id=h.t JOIN source s ON s.id=t.s
               WHERE h.card=c.id AND s.complete=1 AND {condition}) ORDER BY c.id LIMIT ?'''
            pool=[];remaining=MAX_CHARS//2
            for r in db.execute(sql,(per_pool,)):
                text=r['body'][:remaining]
                if not text:break
                pool.append({'card_id':r['id'],'card_hash':r['hash'],'sample_sha256':hashlib.sha256(text.encode()).hexdigest(),'characters':len(text)})
                texts.append(text);remaining-=len(text);used+=len(text)
                if remaining<=0:break
            rows.append({'pool':kind,'cards':pool,'characters':sum(r['characters'] for r in pool)})
    return texts,{'method':'DETERMINISTIC_BOUNDED_CARD_SAMPLE','per_pool_limit':per_pool,'characters':used,'pools':rows,'full_archive':False}

def ask(text,model,store):
    import callosum
    reading=interpret(text,model)
    # Original input always searched; only a single grounded reading may add
    # a second, explicitly labeled retrieval query. Never dispatch a capability.
    original=callosum.inquiry(text,store)
    expanded=None
    if reading['status']=='GROUNDED_CANDIDATE':
        query=' '.join(reading['alternatives'][0]['meaning'])
        expanded=callosum.inquiry(query,store)
    return {'schema':'static-workshop.alphabet/callosum-v1','reading':reading,'original_inquiry':original,'grounded_query_inquiry':expanded,'authority':'NONE','external_effects':0}

def demo(seed=20):
    rng=random.Random(seed)
    labels=('reverse','append-z','uppercase')
    forms=[]
    while len(forms)<3:
        w=''.join(rng.choice('abcdefghijklmnopqrstuvwxyz') for _ in range(5))
        if w not in forms:forms.append(w)
    examples=[{'text':f,'meaning':[label],'evidence':'synthetic:teacher:'+str(i)} for i,(f,label) in enumerate(zip(forms,labels))]
    train=[f for f in forms for _ in range(6)]+[' '.join(forms[:2]),' '.join(forms[1:])]
    model=build(train,examples,steps=24,provenance={'kind':'SYNTHETIC_CONTROLLED_DEMO','seed':seed})
    # Never train on these three-operation strings. Exact-phrase dictionary
    # baseline has no match. Execute only this fixture's predeclared inert ops.
    operations={'reverse':lambda x:x[::-1],'append-z':lambda x:x+'z','uppercase':str.upper}
    from itertools import permutations
    trials=[]
    for seq in permutations(range(3)):
        raw=''.join(forms[i] for i in seq);expected=[labels[i] for i in seq];r=interpret(raw,model)
        actual=r['alternatives'][0]['meaning'] if r['status']=='GROUNDED_CANDIDATE' else []
        value='ab';reference='ab'
        for a in actual:value=operations[a](value)
        for a in expected:reference=operations[a](reference)
        trials.append({'input':raw,'expected':expected,'actual':actual,'artifact':value,'reference':reference,'pass':actual==expected and value==reference,'exact_phrase_baseline':False})
    negative=interpret('000unknown',model)
    conflicting=build(train,examples+[{'text':forms[0],'meaning':['different'],'evidence':'synthetic:conflict'}],steps=24)
    conflict=interpret(forms[0],conflicting)
    ungrounded=build(train,[],steps=24)
    no_ground=interpret(forms[0],ungrounded)
    return {'schema':'static-workshop.alphabet/demo-v1','seed':seed,'forms':forms,'construction':model['construction'],'trials':trials,'negative':negative['status'],'conflicting':conflict['status'],'frequency_only':no_ground['status'],'distinct_artifacts':len({x['artifact'] for x in trials}),'passed':len({x['artifact'] for x in trials})>1 and all(x['pass'] for x in trials) and negative['status']=='HOLD_UNGROUNDED' and conflict['status']=='HOLD_AMBIGUOUS' and no_ground['status']=='HOLD_UNGROUNDED','scope':'Synthetic nonce-word composition; not natural language competence.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='cmd',required=True)
    q=sp.add_parser('demo');q.add_argument('--seed',type=int,default=20)
    q=sp.add_parser('learn');q.add_argument('--store',type=Path);q.add_argument('--text',type=Path);q.add_argument('--examples',type=Path);q.add_argument('--out',type=Path,required=True);q.add_argument('--per-pool',type=int,default=200);q.add_argument('--steps',type=int,default=32)
    for cmd in ('read','ask'):
        q=sp.add_parser(cmd);q.add_argument('model',type=Path);q.add_argument('text');q.add_argument('--store',type=Path);q.add_argument('--out',type=Path)
    a=p.parse_args()
    if a.cmd=='demo':r=demo(a.seed);print(json.dumps(r,ensure_ascii=False,indent=2));return 0 if r['passed'] else 1
    if a.cmd=='learn':
        if (a.store is None)==(a.text is None):p.error('Select exactly one of --store or --text')
        if a.store is not None:texts,prov=archive_sample(a.store,a.per_pool)
        else:
            with a.text.open(encoding='utf8') as f:t=f.read(MAX_CHARS+1)
            texts=[t];prov={'kind':'LOCAL_TEXT_PREFIX','sample_sha256':hashlib.sha256(t[:MAX_CHARS].encode()).hexdigest(),'truncated':len(t)>MAX_CHARS}
        ex=json.loads(a.examples.read_text(encoding='utf8')) if a.examples else []
        r=build(texts,ex,a.steps,provenance=prov);private_write(a.out,r);print('Created private model:',a.out);return 0
    model=json.loads(a.model.read_text(encoding='utf8'))
    if a.cmd=='ask':
        import callosum
        r=ask(a.text,model,a.store or callosum.DEFAULT)
    else:r=interpret(a.text,model)
    if a.out:private_write(a.out,r);print('Created private packet:',a.out)
    else:print(json.dumps(r,ensure_ascii=False,indent=2))
    return 0
if __name__=='__main__':raise SystemExit(main())
