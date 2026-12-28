"""Workshop 019: local, source-linked inquiry across Compost's existing archive.
No model, network, execution of retrieved code, or authority from search hits.
"""
import argparse, hashlib, json, re, sqlite3, sys, time
from pathlib import Path
from contextlib import closing
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'donors'/'compost'))
import compost, intake, localgit
sys.path.insert(0,str(ROOT/'donors'/'motif'))
import reason_spine

# Byte-pinned native donors carried unchanged from Workshop 018.
PINS={
 "donors/motif/reason_spine.py":"408572e492beae578910eac077042ccee093ec1e64572d2efa0f98ec5a726a4c",
 "web/living-lexicon.js":"ca92613a1f6e5988d69949de07f8dc6e705b160f5903c9f4f852259ac01e4c2d",
 "donors/compost/compost.py":"58b4af9158fa764258ef494289d7ad6738b4004bafb36db3f3d7c34be93b8847",
 "donors/compost/intake.py":"9e2ff2f78945300bb4d1f13d50224f6556bf943e73955c648280394c3916d81c",
 "donors/compost/localgit.py":"d9f815d72ff337abe28ce9ebc9956ccccc52c0a47bf39bb5399fd7530d14a82e"}
def verify_donors():
    for name,expected in PINS.items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=expected:raise ValueError("Donor bytes changed: "+name)
DEFAULT=Path.home()/'Static-Compost-Private'
STOP=set('a an the to of and or in on at for from it we our i me my you your with what if how can could would should do did does is are was were be been have has had that this those these some thing stuff something really like just kinda wanna lets let s dude bro please maybe about into through across use using take make built build did already again then'.split())

def canonical(o):return json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def digest(o):return hashlib.sha256(canonical(o).encode()).hexdigest()
def terms(text):
    return list(dict.fromkeys(w for w in re.findall(r'[^\W_]+',text.casefold()) if len(w)>1 and w not in STOP))[:20]

def db_read(store):
    d=sqlite3.connect((Path(store).expanduser().resolve()/'compost.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=5)
    d.row_factory=sqlite3.Row
    d.execute('PRAGMA query_only=ON')
    start=time.monotonic();d.set_progress_handler(lambda: int(time.monotonic()-start>25),10000)
    return d

def retrieve(db,words,kind,limit=10):
    if not words:return []
    fts=' OR '.join('"'+w+'"' for w in words)
    # Separate pools: a large code repository cannot drown the conversation pool.
    # FTS matches are evidence candidates, not semantic entailment or verified claims.
    cond="s.type='git'" if kind=='git' else "s.type IN ('zip','json','blackstar','notes')"
    q=f'''SELECT c.id card_id,c.hash card_hash,c.kind,substr(c.body,1,4000) body,
    s.hash source_hash,s.name source_name,s.type source_type,s.complete,
    t.cid conversation_id,t.title,t.member,t.idx,t.origin,t.token,n.node,n.role,n.stamp,n.branch,
    h.rowid occurrence,h.start,h.end, bm25(words) score
    FROM words JOIN card c ON c.id=words.rowid JOIN hit h ON h.card=c.id
    JOIN thread t ON t.id=h.t JOIN source s ON s.id=t.s JOIN node n ON n.t=t.id AND n.node=h.node
    WHERE words MATCH ? AND c.flag=0 AND s.complete=1 AND {cond}
    ORDER BY score,h.rowid LIMIT ?'''
    out=[]; seen=set()
    for r in db.execute(q,(fts,limit*12)):
        v=dict(r)
        if v['card_hash'] in seen:continue
        seen.add(v['card_hash']);body=v.pop('body');v.pop('score')
        v['matched_terms']=[w for w in words if re.search(r'(?<!\w)'+re.escape(w)+r'(?!\w)',body,re.I)]
        # Return an excerpt around a hit rather than only the leading characters.
        m=next((re.search(re.escape(w),body,re.I) for w in v['matched_terms']),None)
        pos=max(0,m.start()-100) if m else 0
        v['excerpt']=body[pos:pos+700];v['excerpt_offset_in_card']=pos
        if kind=='git':
            rows=db.execute('''SELECT r.item,r.digest,r.detail,r.state,r.at,f.path,l.revision current_revision,r.id revision
              FROM revisions r JOIN feeds f ON f.id=r.feed LEFT JOIN latest l ON l.feed=r.feed AND l.item=r.item
              WHERE r.thread=(SELECT t FROM hit WHERE rowid=?) ORDER BY r.id DESC LIMIT 5''',(v['occurrence'],)).fetchall()
            v['git_locators']=[dict(x,detail=json.loads(x['detail'] or '{}'),current_at_index=x['revision']==x['current_revision']) for x in rows]
        v['evidence_id']='sha256:'+digest({k:v[k] for k in ('source_hash','conversation_id','node','card_hash','start','end')})
        out.append(v)
        if len(out)>=limit:break
    return out

def inquiry(text,store=DEFAULT,lexicon=None):
    if not isinstance(text,str) or not text.strip() or len(text)>2000:raise ValueError('Enter 1-2000 characters.')
    verify_donors()
    words=terms(text); coverage={}; pools={'conversation':[],'git':[]}
    p=Path(store).expanduser()/'compost.sqlite3'
    if p.is_file():
        with closing(db_read(store)) as db:
            coverage={r[0]:r[1] for r in db.execute('SELECT type,count(*) FROM source WHERE complete=1 GROUP BY type')}
            for k in pools:pools[k]=retrieve(db,words,k)
    # The hypotheses are explicit authored alternatives; native MOTIF ranks a
    # clarifier, not the user's mind. Never treat text from archives as instructions.
    case={'question':text,'goal':'Choose a useful local next step',
          'hypotheses':[{'id':'recover','predictions':{'need_build':'no','need_compare':'no'}},
                        {'id':'compose','predictions':{'need_build':'yes','need_compare':'no'}},
                        {'id':'compare','predictions':{'need_build':'no','need_compare':'yes'}}],
          'tests':[{'id':'need_build','cost':0.15,'risk':0},{'id':'need_compare','cost':0.2,'risk':0}], 'reports':[]}
    reasoning=reason_spine.analyze(case)
    cross=[]
    for a in pools['conversation']:
        for b in pools['git']:
            shared=sorted(set(a['matched_terms'])&set(b['matched_terms']))
            if shared:cross.append({'conversation':a['evidence_id'],'git':b['evidence_id'],'shared_terms':shared,'status':'LEXICAL_CANDIDATE_NOT_ANCESTRY'})
    cross.sort(key=lambda x:(-len(x['shared_terms']),x['conversation'],x['git']))
    state='CANDIDATE_CROSSINGS' if cross else 'HOLD_NO_CROSSING'
    if not coverage:state='HOLD_INDEX_MISSING_OR_EMPTY'
    return {'schema':'static-workshop.callosum/inquiry-v1','raw_input':text,'query_terms':words,
       'coverage':coverage,'state':state,'human_terminal':{'status':'BROWSER_HINT_ONLY','hint':lexicon} if lexicon is not None else {'status':'NOT_INVOKED_CLI'},
       'evidence':pools,'crossings':cross[:16],'motif':reasoning,'authority':'NONE','execution':'READ_ONLY_RETRIEVAL',
       'limitations':['Lexical retrieval, not general language understanding.','Index observations are historical and may be incomplete.','Shared words are not proof of lineage or compatibility.','No archive-sourced instructions executed.']}

def verify_git_sources(result):
    """Re-open recorded exact objects without checkout, fetch or execution."""
    checks=[];seen=set()
    for e in result['evidence']['git']:
        for loc in e['git_locators']:
            d=loc['detail'];oid=d.get('commit');blob=d.get('blob');item=loc['item']
            if not blob or not oid or not item.startswith('file:'):continue
            branch=d.get('branch','');prefix='file:'+branch+':'
            if not branch or not item.startswith(prefix):continue
            path=item[len(prefix):];key=(loc['path'],oid,blob,path)
            if key in seen:continue
            seen.add(key)
            check={'evidence_id':e['evidence_id'],'commit':oid,'blob':blob,'path':path,'mirror':loc['path'],'status':'HOLD_UNAVAILABLE'}
            try:
                if not all(isinstance(x,str) and re.fullmatch('[0-9a-f]{40}|[0-9a-f]{64}',x) for x in (oid,blob)) or len(oid)!=len(blob):raise ValueError('Invalid object identifier')
                root=Path(loc['path'])
                if root.is_symlink() or not root.is_dir():raise ValueError('Mirror unavailable')
                with localgit.LocalGit(root) as git:
                    observed=git.read('rev-parse','--verify',oid+':'+path).decode().strip()
                    if observed!=blob:raise ValueError('Commit path does not resolve to recorded blob')
                    data=git.object(blob,'blob')
                    actual=(hashlib.sha1 if len(blob)==40 else hashlib.sha256)(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
                    if actual!=blob:raise ValueError('Object digest mismatch')
                check.update(status='VERIFIED_EXACT_LOCAL_SOURCE',bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
            except Exception as err:check['reason']=str(err)[:180]
            checks.append(check)
            if len(checks)>=8:return checks
    return checks

def prepare(result,choice,verify=False):
    if choice not in ('recover','compose','compare'):raise ValueError('Choose a specific next step.')
    # No arbitrary commands. Local artifact is a replayable investigation handoff.
    evidence=[dict(e,role='historical_candidate') for pool in result['evidence'].values() for e in pool]
    steps={'recover':['Open the cited historical conversation or Git source.','Verify the source at its recorded digest and review later corrections.'],
           'compose':['Choose candidate source-owned interfaces from both archive pools.','Verify exact Git objects and dependencies; declare inputs, outputs and allowed effects.','Run only a separately approved isolated specimen; record refusal or measured outcome.'],
           'compare':['Inspect both sources and preserve contradictions.','Compare source identity, behavior and historical sequence; do not infer ancestry from overlap.']}[choice]
    return {'schema':'static-workshop.callosum/workpacket-v1','inquiry_digest':digest(result),'raw_input':result['raw_input'],'choice':choice,
       'state':'PREPARED_FOR_REVIEW' if evidence else 'HOLD_NO_EVIDENCE','evidence':evidence,'crossings':result['crossings'],'steps':steps,
       'source_checks':verify_git_sources(result) if verify else [],'source_checks_requested':verify,'authority':'NONE','source_execution':'NONE','external_effects':0,'privacy':'LOCAL_PRIVATE_DO_NOT_PUBLISH'}

def discover(root):
    root=Path(root).expanduser().resolve(strict=True)
    if not root.is_dir():raise ValueError('Mirror root must be a directory.')
    # Only explicit directory, child or grandchild. Do not walk object stores or follow links.
    out=[]
    def visit(p,depth):
        if p.is_symlink():return
        if (p/'HEAD').is_file() and (p/'objects').is_dir() or (p/'.git').is_dir():out.append(p);return
        if depth:
            for x in sorted(p.iterdir()):
                if not x.is_symlink() and x.is_dir() and not x.name.startswith('.'):visit(x,depth-1)
    visit(root,2);return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--store',type=Path,default=DEFAULT)
    sub=p.add_subparsers(dest='cmd',required=True)
    q=sub.add_parser('ask');q.add_argument('text');q.add_argument('--choose',choices=['recover','compose','compare']);q.add_argument('--out',type=Path);q.add_argument('--verify-sources',action='store_true')
    q=sub.add_parser('import-chat');q.add_argument('path',type=Path)
    q=sub.add_parser('mirrors');q.add_argument('root',type=Path);q.add_argument('--index',action='store_true')
    a=p.parse_args()
    if a.cmd=='ask':
        r=inquiry(a.text,a.store)
        if a.choose:r=prepare(r,a.choose,a.verify_sources)
        raw=json.dumps(r,ensure_ascii=False,indent=2)
        if a.out:
            with a.out.open('x',encoding='utf8') as f:f.write(raw+'\n')
            print('Created private packet:',a.out)
        else:print(raw)
    elif a.cmd=='import-chat':
        verify_donors()
        with closing(compost.connect(a.store)) as db:print(json.dumps(compost.ingest(db,a.path,reuse=True)))
    else:
        repos=discover(a.root); print(json.dumps({'repos':[str(x) for x in repos],'index_requested':a.index}),flush=True)
        if a.index:
            verify_donors()
            with closing(compost.connect(a.store)) as db:
                for repo in repos:
                    try: print(json.dumps(intake.register(db,'git',repo)),flush=True)
                    except Exception as e: db.rollback();print(json.dumps({'repo':str(repo),'state':'FAILED','error':str(e)}),flush=True)
if __name__=='__main__':main()
