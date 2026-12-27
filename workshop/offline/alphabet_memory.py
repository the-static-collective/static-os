#!/usr/bin/env python3
"""ALPHABET HOME 021: explicit private learning revisions in Static Memory Home.
No model training service, automatic sharing, source execution or semantic promotion.
"""
import argparse
from collections import Counter
from copy import deepcopy
from contextlib import closing
import hashlib,json
from pathlib import Path
import alphabet as a
from static_memory import MemoryHome,req

APP='alphabet'; KIND='static-workshop.alphabet-memory/v1'; KEY='living-language'
MAX_MERGES=128

def load(m,key=KEY,identifier=None):
    head=m.head(APP,key)
    identifier=identifier or (head and head['id'])
    if not identifier:return None
    row=m.read(identifier,APP)
    req(row['app']==APP and row['key']==key and row['kind']==KIND and row['visibility']=='private','Wrong native memory stream.')
    p=row['payload']; model=p['model']
    req(a.digest(model)==p['model_sha256'] and model.get('schema')==a.SCHEMA and model.get('authority')=='NONE','Wrong model identity or authority.')
    return row

def keep(m,model,expected_parent,confirmed,key=KEY):
    req(confirmed is True,'Explicit confirmation required.')
    req(model.get('schema')==a.SCHEMA and model.get('authority')=='NONE','Not an ALPHABET model.')
    c=model['construction'];req(len(c['merges'])<=MAX_MERGES and len(model['grounding'])<=a.MAX_FORMS,'Model budget exceeded.')
    return m.put(app=APP,key=key,kind=KIND,title='ALPHABET living language',summary=f"{len(c['alphabet'])} characters, {len(c['merges'])} constructions, {len(model['grounding'])} grounding examples. Private; hypotheses only.",payload={'model':model,'model_sha256':a.digest(model)},visibility='private',source={'engine':'ALPHABET 020 / HOME 021','model_sha256':a.digest(model),'claim':'construction observations and explicit grounding; no execution authority'},expected_parent=expected_parent,confirmed=True)

def extend(prior,texts,examples=None,steps=16,provenance=None):
    """Freeze earlier merge grammar, learn bounded additional merges on the new cut.
    Frequencies are local to this cut, not a cumulative or unbiased estimate.
    """
    req(type(steps) is int and 0<=steps<=MAX_MERGES,'Invalid merge budget.')
    prior_model=prior['payload']['model'] if prior else None
    c0=prior_model['construction'] if prior_model else {'alphabet':[],'merges':[]}
    merges=deepcopy(c0['merges']);chars=set(c0['alphabet']); corpus=Counter();used=0;records=0;truncated=False
    for raw in texts:
        t=a.normalized(raw)
        if used+len(t)>a.MAX_CHARS:t=t[:a.MAX_CHARS-used];truncated=True
        if t:
            used+=len(t);records+=1
            for w in a.runs(t):
                chars.update(w); seq=tuple(w)
                for r in merges:seq=a.replace_pair(seq,(r['left'],r['right']))
                corpus[seq]+=1
        if used>=a.MAX_CHARS:truncated=True;break
    before=sum(len(k)*n for k,n in corpus.items());new=[]
    for _ in range(min(steps,MAX_MERGES-len(merges))):
        pairs=Counter();forms={r['form'] for r in merges}
        for seq,n in corpus.items():
            for pair in zip(seq,seq[1:]):
                if len(pair[0])+len(pair[1])<=32 and ''.join(pair) not in forms:pairs[pair]+=n
        if not pairs:break
        pair,count=min(pairs.items(),key=lambda kv:(-kv[1],kv[0]))
        if count<2:break
        nxt=Counter()
        for seq,n in corpus.items():nxt[a.replace_pair(seq,pair)]+=n
        gain=sum(len(k)*n for k,n in corpus.items())-sum(len(k)*n for k,n in nxt.items())
        if gain<1:break
        row={'left':pair[0],'right':pair[1],'form':''.join(pair),'adjacent_count':count,'token_savings':gain};merges.append(row);new.append(row);corpus=nxt
    grounds=deepcopy(prior_model['grounding']) if prior_model else []
    seen={r['example_sha256'] for r in grounds}
    for r in a.learn_grounding(examples or []):
        if r['example_sha256'] not in seen:grounds.append(r);seen.add(r['example_sha256'])
    req(len(grounds)<=a.MAX_FORMS,'Grounding budget exhausted; open a separate stream.')
    return {'schema':a.SCHEMA,'authority':'NONE','privacy':'LOCAL_PRIVATE_DERIVED_DATA','construction':{'alphabet':sorted(chars),'merges':merges,'records':records,'characters_read':used,'character_budget_reached':truncated,'training_tokens_before':before,'training_tokens_after':sum(len(k)*n for k,n in corpus.items()),'meaning_claim':'NONE_FROM_FREQUENCY','new_merges':len(new),'metrics_scope':'CURRENT_CUT_AFTER_PRIOR_MERGES'},'grounding':grounds,'provenance':{'previous_memory_card':prior['id'] if prior else None,'previous_model_sha256':a.digest(prior_model) if prior_model else None,'cut':provenance or {},'grounding_policy':'explicit examples only; contradictions retained'}}

def grow(m,texts,examples=None,steps=16,provenance=None,expected_parent=None,confirmed=False,key=KEY):
    req(confirmed is True,'Explicit confirmation required.')
    prior=load(m,key);req((prior['id'] if prior else None)==expected_parent,'Memory changed; inspect head before retry.')
    model=extend(prior,texts,examples,steps,provenance)
    return keep(m,model,expected_parent,True,key)

def archive_page(store,per_pool=200,after_conversation=0,after_git=0):
    import callosum
    req(type(per_pool) is int and 1<=per_pool<=2000,'Sample 1-2000 cards per pool.')
    req(all(type(x) is int and x>=0 for x in (after_conversation,after_git)),'Use nonnegative card cursors.')
    texts=[];pools=[]
    with closing(callosum.db_read(store)) as db:
        db.execute('BEGIN')
        for kind,condition,after in [('conversation',"s.type IN ('zip','json','blackstar','notes')",after_conversation),('git',"s.type='git'",after_git)]:
            sql=f"""SELECT c.id,c.hash,substr(c.body,1,1000) AS body FROM card c WHERE c.id>? AND c.flag=0 AND EXISTS (SELECT 1 FROM hit h JOIN thread t ON t.id=h.t JOIN source s ON s.id=t.s WHERE h.card=c.id AND s.complete=1 AND {condition}) ORDER BY c.id LIMIT ?"""
            rows=[];remaining=a.MAX_CHARS//2;cursor=after;more=False
            for r in db.execute(sql,(after,per_pool+1)):
                if len(rows)>=per_pool or remaining<=0:more=True;break
                raw=r['body'] or ''
                if len(raw)>remaining:more=True;break
                cursor=r['id'];remaining-=len(raw);texts.append(raw)
                rows.append({'card_id':cursor,'card_hash':r['hash'],'sample_sha256':hashlib.sha256(raw.encode()).hexdigest(),'characters':len(raw)})
            pools.append({'pool':kind,'after_card':after,'next_after_card':cursor,'has_more_at_cut':more,'cards':rows})
    return texts,{'method':'EXPLICIT_BOUNDED_CARD_PAGE','store':str(Path(store).expanduser().resolve()),'pools':pools,'full_archive':False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--home',type=Path);p.add_argument('--key',default=KEY);s=p.add_subparsers(dest='cmd',required=True)
    s.add_parser('head');s.add_parser('cut')
    q=s.add_parser('keep');q.add_argument('model',type=Path);q.add_argument('--parent');q.add_argument('--confirm',action='store_true')
    q=s.add_parser('grow');g=q.add_mutually_exclusive_group(required=True);g.add_argument('--text',type=Path);g.add_argument('--store',type=Path);q.add_argument('--examples',type=Path);q.add_argument('--steps',type=int,default=16);q.add_argument('--per-pool',type=int,default=200);q.add_argument('--after-conversation',type=int,default=0);q.add_argument('--after-git',type=int,default=0);q.add_argument('--parent');q.add_argument('--confirm',action='store_true')
    for cmd in ['read','ask']:
        q=s.add_parser(cmd);q.add_argument('text');q.add_argument('--id');q.add_argument('--store',type=Path)
    v=p.parse_args();m=MemoryHome(v.home)
    if v.cmd=='head':out=m.head(APP,v.key)
    elif v.cmd=='cut':
        row=load(m,v.key);out={'id':row['id'],'provenance':row['payload']['model']['provenance']} if row else None
    elif v.cmd=='keep':
        req(v.confirm,'Explicit confirmation required.');req(v.model.stat().st_size<=8*1024*1024,'Model too large.');model=json.loads(v.model.read_text(encoding='utf8'));out=keep(m,model,v.parent,v.confirm,v.key)
    elif v.cmd=='grow':
        req(v.confirm,'Explicit confirmation required.')
        if v.store:texts,prov=archive_page(v.store,v.per_pool,v.after_conversation,v.after_git)
        else:
            with v.text.open(encoding='utf8') as f:t=f.read(a.MAX_CHARS+1)
            texts=[t];prov={'kind':'LOCAL_TEXT_PREFIX','sample_sha256':hashlib.sha256(t[:a.MAX_CHARS].encode()).hexdigest(),'truncated':len(t)>a.MAX_CHARS}
        ex=[]
        if v.examples:
            req(v.examples.stat().st_size<=4*1024*1024,'Examples too large.');ex=json.loads(v.examples.read_text(encoding='utf8'))
        out=grow(m,texts,ex,v.steps,prov,v.parent,v.confirm,v.key)
    else:
        row=load(m,v.key,v.id);req(row is not None,'No remembered model yet.');model=row['payload']['model']
        if v.cmd=='ask':
            import callosum
            out=a.ask(v.text,model,v.store or callosum.DEFAULT)
        else:out=a.interpret(v.text,model)
        out['memory_card']=row['id'];out['model_sha256']=row['payload']['model_sha256']
    print(json.dumps(out,ensure_ascii=True,indent=2))
if __name__=='__main__':main()
