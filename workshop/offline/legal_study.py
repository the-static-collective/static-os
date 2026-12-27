"""033: private, portable research journal. Source discovery and learning, never legal conclusions."""
import re, json, datetime, copy
from covenant_desk import bounded, digest, docx
from legal_navigator import tokenize
from base64 import b64encode

SCHEMA='static-workshop.legal-study/v1'
LIMIT='Research notebook only: all captures and interpretations are user-reported, not verified authority, current treatment, applicable law, or advice. Check original text, controlling forum, operative version, and later treatment with qualified legal help. No filing, contact or deadlines.'
FIELDS={'issue':400,'jurisdiction':100,'kind':50,'citation':400,'issuer':200,'date':100,'locator':200,'provider':200,'text':8000,'reading':1800,'stance':40,'treatment':40,'treatment_note':500,'tags':300,'access':40}
KINDS=('opinion','statute','court rule','official guide','secondary source','research note')
STANCES=('supports','limits or contradicts','context','unresolved')
TREATMENTS=('not checked','reviewed - uncertain','negative or changed','reviewed - no concern reported')
ACCESS=('reference and own notes','permitted excerpt')
MAX_EVENTS=150
def req(ok,msg):
    if not ok:raise ValueError(msg)
def today():return datetime.date.today().isoformat()
def empty():return {'schema':SCHEMA,'events':[],'head':None}
def card(raw):
    req(isinstance(raw,dict) and set(raw)==set(FIELDS),'Unexpected capture fields.')
    r={k:bounded(raw[k],n) for k,n in FIELDS.items()}
    req(r['issue'] and r['citation'],'Give your research question and source citation or title.')
    req(r['kind'] in KINDS and r['stance'] in STANCES and r['treatment'] in TREATMENTS and r['access'] in ACCESS,'Choose a source/reading category.')
    req(r['access']=='permitted excerpt' or not r['text'],'Only include source text when permitted. Otherwise keep citation and your own notes.')
    req(not r['text'] or r['locator'],'Record the page, paragraph or section of the excerpt.')
    req(r['treatment']=='not checked' or r['treatment_note'],'Record where and when you checked treatment; a label alone is not evidence.')
    return r
def lesson(raw):
    req(isinstance(raw,dict) and set(raw)=={'issue','phrase','term','why'},'Unexpected learning fields.')
    r={k:bounded(v,400 if k in ('issue','why') else 120) for k,v in raw.items()}
    req(all(r.values()) and set(tokenize(r['phrase'])) and set(tokenize(r['term'])),'Enter a phrase, a research term, an issue and why it helped.')
    return r
def check(project):
    req(isinstance(project,dict) and set(project)=={'schema','events','head'} and project['schema']==SCHEMA,'Not a legal research notebook.')
    req(isinstance(project['events'],list) and len(project['events'])<=MAX_EVENTS,'Notebook exceeds this edition’s event limit.')
    prev=None;active={};history={}
    for e in project['events']:
        req(isinstance(e,dict) and set(e)=={'kind','parent','replaces','data','day','id'},'Invalid journal entry.')
        req(e['parent']==prev and digest({k:v for k,v in e.items() if k!='id'})==e['id'],'Journal chain changed. Reopen an intact backup.')
        req(isinstance(e['day'],str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}',e['day']),'Invalid capture date.')
        req(e['kind'] in ('source','term'),'Unknown journal entry.')
        clean=(card if e['kind']=='source' else lesson)(e['data'])
        req(clean==e['data'],'Noncanonical data.')
        if e['replaces'] is not None:
            old=active.get(e['replaces'])
            req(old and old['kind']==e['kind'],'Correction must refer to an active entry of the same kind.')
            del active[e['replaces']]
        req(e['id'] not in history,'Duplicate event id.')
        active[e['id']]=history[e['id']]=e;prev=e['id']
    req(prev==project['head'],'Journal head changed.')
    return active
def append(project,kind,data,replaces,confirmed):
    req(confirmed is True,'Confirm keeping this research entry.')
    active=check(project)
    req(kind in ('source','term'),'Choose a source or learned search phrase.')
    data=(card if kind=='source' else lesson)(data)
    if replaces is not None:
        req(replaces in active and active[replaces]['kind']==kind,'Choose a current entry to correct.')
        if active[replaces]['data']==data:return project
    else:
        if any(e['kind']==kind and e['data']==data for e in active.values()):return project
    req(len(project['events'])<MAX_EVENTS,'Notebook full; save it and begin a new volume.')
    e={'kind':kind,'parent':project['head'],'replaces':replaces,'data':data,'day':today()}
    e['id']=digest(e);out={'schema':SCHEMA,'events':project['events']+[e],'head':e['id']};check(out)
    req(len(json.dumps(out,ensure_ascii=False).encode())<1_250_000,'Notebook too large; start a new volume.')
    return out
def words(s):return set(tokenize(s))
def explore(project,query,issue='',jurisdiction=''):
    active=check(project);query=bounded(query,400);issue=bounded(issue,400);jurisdiction=bounded(jurisdiction,100)
    q=words(query);learned=[]
    for e in active.values():
        d=e['data']
        if e['kind']=='term' and (not issue or d['issue'].casefold()==issue.casefold()) and q and words(d['phrase'])<=q:
            learned.append({'id':e['id'],**d})
    rows=[]
    for e in active.values():
        if e['kind']!='source':continue
        d=e['data']
        if issue and d['issue'].casefold()!=issue.casefold():continue
        if jurisdiction and d['jurisdiction'].casefold()!=jurisdiction.casefold():continue
        expanded=q.copy()
        for x in learned:
            if x['issue'].casefold()==d['issue'].casefold():expanded|=words(x['term'])
        searchable=' '.join(d.values())
        matches=words(searchable)&expanded
        if expanded and not matches:continue
        rows.append((len(matches),e,sorted(matches)))
    rows.sort(key=lambda x:(-x[0],x[1]['id']))
    return {'matches':[{'entry':e,'matched':m} for _,e,m in rows],'learned':learned,'active_sources':sum(e['kind']=='source' for e in active.values()),'active_terms':sum(e['kind']=='term' for e in active.values()),'authority_verified':False}
def board(project,issue):
    active=check(project);issue=bounded(issue,400)
    rows=[e for e in active.values() if e['kind']=='source' and (not issue or issue.casefold()==e['data']['issue'].casefold())]
    groups={s:[e for e in rows if e['data']['stance']==s] for s in STANCES}
    missing=[]
    if not rows:missing.append('Find a source for this question, beginning with the relevant official authority.')
    if not any(e['data']['kind'] in ('opinion','statute','court rule') for e in rows):missing.append('Locate primary-source text, not only a guide or commentary.')
    if not groups['limits or contradicts']:missing.append('Look for exceptions, adverse decisions or different facts; absence in this notebook is not absence in law.')
    for e in rows:
        d=e['data'];m=[]
        if not d['jurisdiction'] or not d['issuer'] or not d['date']:m.append('court / issuer, jurisdiction, decision or edition date')
        if not d['locator']:m.append('pinpoint reference')
        if d['treatment'] in ('not checked','reviewed - uncertain','negative or changed'):m.append('current treatment / operative text / later changes')
        if not d['text']:m.append('consult original source text (no excerpt retained)')
        if m:missing.append(d['citation']+': '+ '; '.join(m))
    return {'groups':groups,'gaps':missing,'count':len(rows),'boundary':LIMIT}
def memo(project,issue):
    b=board(project,issue);lines=['PRIVATE LEGAL RESEARCH WORKSHEET','Question: '+(issue or 'All saved questions'),LIMIT,'','What still needs checking',*b['gaps'],'']
    for s,rows in b['groups'].items():
        lines.append(s.upper()+' (reader’s classification only)')
        for e in rows:
            d=e['data'];lines.extend([d['citation'],f"{d['kind']} | {d['jurisdiction'] or 'unknown'} | {d['issuer'] or 'unknown'} | {d['date'] or 'unknown'}",f"Pinpoint: {d['locator'] or 'not recorded'}; provider/reference: {d['provider'] or 'not recorded'}",f"Reader’s note: {d['reading']}",f"Treatment reported: {d['treatment']} — {d['treatment_note']}",'Retained excerpt not reproduced in worksheet; consult source.',''])
    lines.append('Notebook head: '+str(project['head']))
    return '\n'.join(lines)+'\n'
def dispatch(op,a):
    if op=='blank':return empty()
    p=a.get('project')
    check(p)
    if op=='append':return append(p,a.get('kind'),a.get('data'),a.get('replaces'),a.get('confirmed'))
    if op=='read':return {'entries':list(check(p).values()),'history':p['events'],'head':p['head']}
    if op=='search':return explore(p,a.get('query',''),a.get('issue',''),a.get('jurisdiction',''))
    if op=='board':return board(p,a.get('issue',''))
    if op=='memo':
        m=memo(p,a.get('issue',''));return {'text':m,'docx':b64encode(docx(m)).decode()}
    raise ValueError('Unknown research action.')
