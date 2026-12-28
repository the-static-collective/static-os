#!/usr/bin/env python3
"""SEMANTIC GENESIS 023: bounded expression-to-observed-source-change inquiry.
No learned operation has execution authority; archive text is data, not instruction.
"""
import argparse, hashlib, json, re
from collections import defaultdict
from contextlib import closing
from pathlib import Path
import callosum
from static_memory import MemoryHome, req
from callosum import digest

APP='alphabet'; KEY='semantic-genesis'; KIND='static-workshop.semantic-memory/v1'
SCHEMA='static-workshop.semantic/v1'; MAX_ROWS=100; MAX_EVENTS=512
TERM=re.compile(r'[^\W_]+',re.UNICODE)
REPO=re.compile(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z')
OID=re.compile(r'(?:[0-9a-f]{40}|[0-9a-f]{64})\Z')
URL=re.compile(r'https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/commit/([0-9a-f]{64}|[0-9a-f]{40})(?![0-9a-zA-Z])',re.I)

def form(t):
    req(isinstance(t,str) and 1<=len(t)<=64 and TERM.fullmatch(t),'Choose one bounded expression without whitespace.')
    return t.casefold()

def binding_map(raw):
    out={}
    for repo,path in raw.items():
        req(REPO.fullmatch(repo) and all(x not in ('.','..') for x in repo.split('/')),'Invalid repository identity.')
        p=Path(path).expanduser();req(p.is_absolute() and p.is_dir() and not p.is_symlink(),'Choose a direct absolute local mirror.')
        out[repo.casefold()]=str(p.resolve())
    req(len(out)<=200,'Binding budget exceeded.')
    return out

def locate(db,word,after=0,limit=50):
    """Only whole user-message cards, not embedded code fragments or assistant text.
    Preserve source/thread/node and exact parent edges; no cross-branch reply stitching.
    """
    word=form(word) if word is not None else None;req(type(after) is int and after>=0 and type(limit) is int and 1<=limit<=MAX_ROWS,'Invalid page.')
    if word is None:
        rows=db.execute('''SELECT h.rowid occurrence,t.id thread,t.cid conversation,s.hash source_hash,n.node,n.branch,n.stamp,c.hash card_hash,substr(c.body,1,32000) body
        FROM hit h JOIN card c ON c.id=h.card JOIN node n ON n.t=h.t AND n.node=h.node JOIN thread t ON t.id=h.t JOIN source s ON s.id=t.s
        WHERE h.rowid>? AND n.role='user' AND c.kind='message' AND c.flag=0 AND s.complete=1 AND s.type IN ('zip','json')
        AND EXISTS (SELECT 1 FROM node a JOIN card ac ON ac.id=a.msg WHERE a.t=n.t AND a.parent=n.node AND a.role='assistant' AND ac.flag=0 AND instr(lower(ac.body),'https://github.com/')>0 AND instr(lower(ac.body),'/commit/')>0)
        ORDER BY h.rowid LIMIT ?''',(after,limit+1)).fetchall()
    else:
        rows=db.execute('''SELECT h.rowid occurrence,t.id thread,t.cid conversation,s.hash source_hash,n.node,n.branch,n.stamp,c.hash card_hash,substr(c.body,1,32000) body
    FROM words JOIN card c ON c.id=words.rowid JOIN hit h ON h.card=c.id JOIN node n ON n.t=h.t AND n.node=h.node JOIN thread t ON t.id=h.t JOIN source s ON s.id=t.s
    WHERE words MATCH ? AND h.rowid>? AND n.role='user' AND c.kind='message' AND c.flag=0 AND s.complete=1 AND s.type IN ('zip','json')
    ORDER BY h.rowid LIMIT ?''',('"'+word+'"',after,limit+1)).fetchall()
    links=[];holds=[];cursor=after
    for row in rows[:limit]:
        r=dict(row);cursor=r['occurrence'];body=r.pop('body') or ''
        tokens=sorted({w.casefold() for w in TERM.findall(body) if 2<=len(w)<=64})
        if word is not None and word not in {w.casefold() for w in TERM.findall(body)}:continue
        r['expression']=word;r['tokens']=tokens[:128];r['tokens_truncated']=len(tokens)>128;r['message_sha256']=hashlib.sha256(body.encode()).hexdigest();r['body_scope']='FIRST_32000_CHARACTERS'
        # Only direct assistant replies. Tool/assistant chains are deliberately not inferred.
        replies=db.execute('''SELECT n.node,n.parent,n.branch,n.stamp,c.hash card_hash,substr(c.body,1,64000) body
        FROM node n JOIN card c ON c.id=n.msg WHERE n.t=? AND n.parent=? AND n.role='assistant' AND c.flag=0 AND c.kind='message' ORDER BY n.node LIMIT 17''',(r['thread'],r['node'])).fetchall()
        if len(replies)>16:holds.append({'user':r,'reason':'REPLY_BUDGET'});continue
        found=False
        for reply in replies:
            a=dict(reply);text=a.pop('body') or '';a['message_sha256']=hashlib.sha256(text.encode()).hexdigest();a['body_scope']='FIRST_64000_CHARACTERS'
            matches=list(dict.fromkeys((m[0].casefold(),m[1].lower()) for m in URL.findall(text)))
            if len(matches)>8:holds.append({'user':r,'reply':a,'reason':'LINK_BUDGET'});continue
            for repo,oid in matches:
                found=True;links.append({'user':r,'reply':a,'repo':repo,'commit':oid})
        if not found:holds.append({'user':r,'reason':'NO_DIRECT_FULL_COMMIT_LINK'})
    return links,holds,{'after':after,'next_after':cursor,'more':len(rows)>limit,'examined':min(limit,len(rows))}

def observe_commit(repo,oid,bindings,db):
    """Match explicitly bound mirror AND indexed commit, verify raw commit bytes.
    Single-parent tree diff, no external diff/rename detector, no checkout or source execution.
    """
    base={'repo':repo,'commit':oid,'status':'HOLD','changes':[]}
    try:
        req(OID.fullmatch(oid),'Invalid full object ID.')
        path=bindings.get(repo);req(path is not None,'No explicit repository binding.')
        row=db.execute('''SELECT r.id,r.detail FROM revisions r JOIN feeds f ON f.id=r.feed WHERE f.kind='git' AND f.path=? AND r.item=? AND r.digest=? ORDER BY r.id DESC LIMIT 1''',(path,'commit:'+oid,oid)).fetchone()
        req(row is not None,'Commit not in the bound mirror index.')
        with callosum.localgit.LocalGit(Path(path)) as git:
            raw=git.object(oid,'commit');algo=hashlib.sha1 if len(oid)==40 else hashlib.sha256
            req(algo(b'commit '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==oid,'Commit hash mismatch.')
            parents=[line[7:].decode('ascii') for line in raw.split(b'\n\n',1)[0].splitlines() if line.startswith(b'parent ')]
            req(len(parents)==1 and OID.fullmatch(parents[0]),'Root or merge commit: not a single-parent consequence.')
            diff=git.read('diff-tree','--no-commit-id','--no-renames','--no-ext-diff','--no-textconv','--name-status','-r','-z',parents[0],oid)
        fields=diff.split(b'\0');req(fields[-1]==b'' and (len(fields)-1)%2==0,'Malformed change list.')
        req(0<len(fields)-1<=128,'Empty or broad commit; not a bounded consequence.')
        changes=[]
        for status,filename in zip(fields[0:-1:2],fields[1:-1:2]):
            status=status.decode('ascii');name=filename.decode('utf8');req(status in ('A','M','D','T') and 0<len(name)<=500,'Unsupported change.')
            changes.append({'action':status,'path':name})
        base.update(status='VERIFIED_LOCAL_COMMIT_CHANGE',parent=parents[0],commit_sha256=hashlib.sha256(raw).hexdigest(),index_revision=row['id'],mirror=path,changes=sorted(changes,key=lambda x:(x['path'],x['action'])))
    except (ValueError,OSError,UnicodeError,TimeoutError) as exc:base['reason']=str(exc)[:180]
    except Exception as exc:base['reason']=type(exc).__name__
    return base

def scan(store,word,bindings,after=0,limit=50):
    callosum.verify_donors();word=form(word) if word is not None else None;bindings=binding_map(bindings)
    with closing(callosum.db_read(store)) as db:
        db.execute('BEGIN');links,holds,page=locate(db,word,after,limit);cache={};events=[]
        req(len(links)<=128 and len({(x['repo'],x['commit']) for x in links})<=32,'Too many linked commits in this page; reduce --limit.')
        for link in links:
            k=(link['repo'],link['commit'])
            if k not in cache:cache[k]=observe_commit(*k,bindings,db)
            event={'link':link,'observation':cache[k],'relation':'REPLY_CITES_COMMIT_NOT_CAUSATION'}
            event['id']=digest(event);events.append(event)
    return {'expression':word,'events':events,'holds':holds,'page':page,'store':str(Path(store).expanduser().resolve()),'authority':'NONE','source_execution':'NONE'}

def empty():return {'schema':SCHEMA,'authority':'NONE','events':[],'feedback':[],'cuts':[]}

def load(home,identifier=None):
    h=home.head(APP,KEY);identifier=identifier or (h and h['id'])
    if not identifier:return None
    row=home.read(identifier,APP);p=row['payload'];req(row['key']==KEY and row['kind']==KIND and row['visibility']=='private' and p['sha256']==digest(p['model']) and p['model']['schema']==SCHEMA,'Incorrect memory stream.')
    return row

def extend(model,cut):
    req(cut['authority']=='NONE' and model['schema']==SCHEMA,'Wrong schema or authority.')
    result=json.loads(json.dumps(model));known={e['id'] for e in result['events']}
    for e in cut['events']:
        if e['id'] not in known:result['events'].append(e);known.add(e['id'])
    req(len(result['events'])<=MAX_EVENTS,'Event budget exhausted; preserve this cut.')
    summary={k:cut[k] for k in ('expression','page','store')};summary['hold_count']=len(cut['holds']);summary['event_ids']=[x['id'] for x in cut['events']]
    if summary not in result['cuts']:result['cuts'].append(summary)
    req(len(result['cuts'])<=MAX_EVENTS,'Cut budget exhausted.')
    return result

def keep(home,model,parent,confirm):
    req(confirm is True,'Explicit confirmation required.')
    return home.put(app=APP,key=KEY,kind=KIND,title='SEMANTIC GENESIS',summary=f"{len(model['events'])} historical citation observations; hypotheses, no execution authority.",payload={'model':model,'sha256':digest(model)},source={'engine':'SEMANTIC GENESIS 023','claim':'reply citation and local Git change, not causal meaning'},visibility='private',expected_parent=parent,confirmed=True)

def predict(word,model,exclude_conversations=(),exclude_commits=()):
    word=form(word); groups=defaultdict(list);seen=set()
    for e in model['events']:
        l=e['link'];o=e['observation'];u=l['user']
        if (u['expression']!=word and word not in u.get('tokens',[])) or u['conversation'] in exclude_conversations or l['commit'] in exclude_commits or o['status']!='VERIFIED_LOCAL_COMMIT_CHANGE':continue
        key=(u['conversation'],l['repo'],l['commit'])
        if key in seen:continue
        seen.add(key)
        # A signature is a *changed path*, not a semantic opcode. Multiple paths remain alternatives.
        for c in o['changes']:groups[(l['repo'],c['action'],c['path'])].append((key,e['id']))
    candidates=[]
    for signature,entries in sorted(groups.items()):
        # Distinct conversations AND distinct commits; replicas and cross-posts cannot vote twice.
        conv={k[0] for k,_ in entries};commits={k[2] for k,_ in entries}
        if min(len(conv),len(commits))<2:continue
        sid=digest(list(signature));fb=[x for x in model['feedback'] if x['expression']==word and x['signature']==sid]
        candidates.append({'signature':sid,'repo':signature[0],'action':signature[1],'path':signature[2],'conversations':len(conv),'commits':len(commits),'event_ids':sorted({i for _,i in entries}),'human_supported':sum(x['verdict']=='supported' for x in fb),'human_refused':sum(x['verdict']=='refused' for x in fb)})
    active=[c for c in candidates if not c['human_refused']]
    # Distinct observed but not repeated signatures are retained as unconfirmed evidence counts.
    status='HOLD_NO_REPEATED_EVIDENCE' if not active else 'HOLD_COMPETING_CONSEQUENCES' if len(active)>1 else 'CANDIDATE_ASSOCIATION'
    return {'expression':word,'status':status,'candidates':candidates,'other_observed_signatures':len(groups)-len(candidates),'authority':'NONE','semantic_claim':'NONE_FROM_ASSOCIATION','execution':'NONE'}

def discover(model):
    """Contrast words across verified observations, without a supplied lexicon.
    A repeated association specific within this *sample* is an inquiry lead only.
    Distinct conversation/commit pairs deduplicated; no semantic promotion.
    """
    sample={}
    for e in model['events']:
        l=e['link'];u=l['user'];o=e['observation']
        if o['status']!='VERIFIED_LOCAL_COMMIT_CHANGE':continue
        key=(u['conversation'],l['repo'],l['commit'])
        if key not in sample:sample[key]=(set(u.get('tokens',[])),{digest([l['repo'],c['action'],c['path']]) for c in o['changes']})
        else:sample[key][0].update(u.get('tokens',[]))
    counts=defaultdict(int)
    for ts,_ in sample.values():
        for w in ts:counts[w]+=1
    words=sorted((w for w,n in counts.items() if n>=2 and n<len(sample)),key=lambda w:(-counts[w],w));out=[]
    total_words=len(words);words=words[:4096]
    for w in words:
        p=predict(w,model)
        if p['status']!='CANDIDATE_ASSOCIATION':continue
        active=[c for c in p['candidates'] if not c['human_refused']];c=active[0];sid=c['signature']
        present=[ss for ts,ss in sample.values() if w in ts];absent=[ss for ts,ss in sample.values() if w not in ts]
        if not absent or not present:continue
        precision=sum(sid in ss for ss in present)/len(present);background=sum(sid in ss for ss in absent)/len(absent)
        if precision<=background or precision<0.8:continue
        out.append({'expression':w,'candidate':c,'present_pairs':len(present),'absent_pairs':len(absent),'sample_precision':precision,'background_rate':background,'contrast':precision-background,'status':'DISCOVERED_INQUIRY_LEAD_NOT_MEANING'})
    out.sort(key=lambda r:(-r['contrast'],-r['candidate']['commits'],r['expression']))
    return {'leads':out[:64],'total_leads':len(out),'sample_pairs':len(sample),'candidate_word_budget':4096,'candidate_words_examined':len(words),'candidate_words_truncated':total_words>len(words),'sample_scope':'BOUNDED_OBSERVED_CITATIONS_NOT_REPRESENTATIVE','authority':'NONE'}

def feedback(model,word,signature,verdict,note):
    req(verdict in ('supported','refused') and isinstance(note,str) and 1<=len(note)<=1000,'Bounded human feedback required.')
    req(any(c['signature']==signature for c in predict(word,model)['candidates']),'Unknown candidate.')
    result=json.loads(json.dumps(model));event={'expression':form(word),'signature':signature,'verdict':verdict,'note':note,'class':'HUMAN_REPORTED_ASSOCIATION_REVIEW'}
    event['id']=digest(event)
    if event not in result['feedback']:result['feedback'].append(event)
    req(len(result['feedback'])<=MAX_EVENTS,'Feedback budget exhausted.')
    return result

def ask(text,word,model,store):
    p=predict(word,model);return {'reading':p,'original_inquiry':callosum.inquiry(text,store),'candidate_inquiries':[{'signature':c['signature'],'inquiry':callosum.inquiry(c['path'].replace('/',' ').replace('.',' '),store)} for c in p['candidates'][:4] if not c['human_refused']],'authority':'NONE'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--home',type=Path);p.add_argument('--store',type=Path,default=callosum.DEFAULT);s=p.add_subparsers(dest='cmd',required=True)
    s.add_parser('head');s.add_parser('cut');s.add_parser('discover')
    for cmd in ('scan','survey'):
        q=s.add_parser(cmd)
        if cmd=='scan':q.add_argument('word')
        q.add_argument('--bindings',type=Path,required=True);q.add_argument('--after',type=int,default=0);q.add_argument('--limit',type=int,default=50);q.add_argument('--parent');q.add_argument('--confirm',action='store_true')
    q=s.add_parser('read');q.add_argument('word');q.add_argument('--id')
    q=s.add_parser('ask');q.add_argument('text');q.add_argument('--word',required=True);q.add_argument('--id')
    q=s.add_parser('feedback');q.add_argument('word');q.add_argument('signature');q.add_argument('verdict',choices=('supported','refused'));q.add_argument('note');q.add_argument('--parent');q.add_argument('--confirm',action='store_true')
    v=p.parse_args();h=MemoryHome(v.home)
    if v.cmd=='head':out=h.head(APP,KEY)
    elif v.cmd=='cut':
        row=load(h);out={'id':row['id'],'cuts':row['payload']['model']['cuts']} if row else None
    elif v.cmd in ('scan','survey'):
        req(v.bindings.stat().st_size<=65536,'Binding file too large.');cut=scan(v.store,getattr(v,'word',None),json.loads(v.bindings.read_text()),v.after,v.limit);out=cut
        if v.confirm:
            row=load(h);req((row and row['id'])==v.parent,'Inspect current head before keeping.');out={'cut':cut,'kept':keep(h,extend(row['payload']['model'] if row else empty(),cut),v.parent,True)}
    else:
        row=load(h,getattr(v,'id',None));req(row is not None,'No semantic memory yet.');m=row['payload']['model']
        if v.cmd=='discover':out=discover(m)
        elif v.cmd=='read':out=predict(v.word,m)
        elif v.cmd=='ask':out=ask(v.text,v.word,m,v.store)
        else:out=keep(h,feedback(m,v.word,v.signature,v.verdict,v.note),v.parent,v.confirm)
    print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
