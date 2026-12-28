"""Covenant Desk 030: local discussion drafts, independent structural review, text witnessing.

No legal authority or execution. No external requests. Inputs are proposals, not verified facts.
"""
from __future__ import annotations
import base64,datetime as dt,difflib,hashlib,importlib.util,io,json,os,re,zipfile,tempfile,subprocess,shutil
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
ROOT=Path(__file__).resolve().parent
DONORS=ROOT/'donors/covenant-030'
SCHEMA='static-workshop.covenant-draft/v1'
MAX_TEXT=28000
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
WQ='{'+W+'}'
LIMIT='Discussion draft only. No execution, filing, transfer, legal validity, or current-law conclusion. Obtain appropriate jurisdiction-specific review before relying on a consequential instrument.'
def canonical(o): return json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def digest(o): return hashlib.sha256(canonical(o)).hexdigest()
def raw_hash(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()
def bounded(s,size=1500):
    if not isinstance(s,str) or len(s)>size or any(ord(c)<32 and c not in '\t\r\n' for c in s):raise ValueError('Enter bounded plain text.')
    return s.strip()
def verify_sources():
    pins=json.loads((DONORS/'pins.json').read_text())
    for p in pins['files']:
        f=(DONORS/p['path']).resolve()
        if not f.is_relative_to(DONORS.resolve()) or hashlib.sha256(f.read_bytes()).hexdigest()!=p['sha256']:raise ValueError('Covenant donor bytes changed; hold review.')
    return pins
def native(name,rel):
    spec=importlib.util.spec_from_file_location(name,DONORS/rel);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
def engines():
    verify_sources()
    return native('covenant_foundry_030','living/constitutional-foundry/scripts/foundry.py'),native('covenant_mechanism_030','living/mechanism/scripts/mechanism.py'),native('covenant_lex_030','lex-vivens-021/skills/lex-vivens/scripts/bridge.py')
# Field names, user-facing questions, example only. Never fill unknowns with examples unless user loads the explicitly fictional case.
COMMON=[('title','Working title'),('jurisdiction','Jurisdiction or territory for review'),('as_of','Review date (YYYY-MM-DD)'),('party_a','First party / principal / founder'),('party_b','Second party / delegate / oversight body'),('purpose','Intended purpose'),('authority','Existing authority / supporting document (exact reference, if any)'),('source','Primary-law source or legal reviewer note (pinpoint, date; unverified here)')]
TYPES={
 'service':{'title':'Service agreement','a':'Client','b':'Provider','fields':[('scope','What work is included (and excluded)?'),('start','When may work begin?'),('fee','Price, currency and expenses'),('payment','Payment trigger and due date'),('acceptance','How will completion be checked?'),('change','How are extra work and changes approved?'),('exit','Cancellation, notice and work already completed'),('ownership','Deliverables, intellectual property and confidentiality'),('dispute','Dispute process and notice route')]},
 'charter':{'title':'Cooperative / covenant charter','a':'Members','b':'Steward or council','fields':[('membership','Membership, admission and exit'),('scope','Powers and limits of the steward'),('resources','Who owns, uses and accounts for resources?'),('approval','Approval, notice, quorum and recusal procedure'),('oversight','Who reviews and can replace the steward?'),('succession','Vacancy, succession and emergency limits'),('change','Amendment process and priority of instruments'),('exit','Wind-down and restricted resources'),('dispute','Dispute review and nonwaivable rights')]},
 'delegation':{'title':'Limited delegation / resolution proposal','a':'Principal','b':'Delegate','fields':[('scope','Exact delegated acts and permitted resource'),('limit','Financial, geographic or other restrictions'),('start','Effective date / trigger'),('end','Expiration date / event'),('approval','Required independent approval'),('records','Reporting and records'),('exit','Revocation and notice'),('dispute','Dispute process and preservation of rights')]},
 'trust':{'title':'Trust planning memorandum (not a trust deed)','a':'Proposed settlor','b':'Proposed trustee','fields':[('beneficiary','Proposed beneficiaries or purpose'),('resources','Property, current legal owner and restrictions'),('scope','Proposed trustee powers and duties'),('approval','Consent / acceptance / actual transfer steps to verify'),('oversight','Independent oversight, removal and accounting'),('succession','Successor and incapacity plan'),('exit','Termination, distribution and creditor review'),('dispute','Dispute process and local counsel questions')]}
}
OPTIONAL={'source','authority'}
COUNTERCASES={
 'purpose':'If a stated purpose is mistaken for a binding duty, what provision and actual assent show the difference?',
 'membership':'If a participant leaves with an open obligation or is excluded, who reviews the decision and what rights remain?',
 'office':'If an actor exceeds the proposed scope or the appointment expires, which authority and record would establish the limit?',
 'closing':'If only part of the promised work or payment occurs, who verifies the trigger and what remains unresolved?',
 'steward':'If an owner disputes title or a resource is restricted, who may control it, and what records establish that?',
 'protector':'If the reviewer has a conflict or cannot act, who may replace them and how is independent oversight preserved?',
 'vote':'If there is no quorum or a conflicted vote, what source establishes the actual notice, threshold and recusal rules?',
 'amend':'If a requested change conflicts with an existing obligation or third-party restriction, which approval and priority rule controls?',
 'dispute':'If notice is disputed or an urgent remedy is needed, what verified procedure and deadlines apply?',
 'succession':'If the original actor leaves or becomes unavailable, what actual appointment process and emergency limits apply?',
 'dissolution':'If winding down affects creditors, owners or restricted resources, what actual law and obligations govern the disposition?'}
DOC_LABEL={'purpose':'Purpose','scope':'Scope and limits','start':'Commencement','fee':'Compensation','payment':'Payment terms','acceptance':'Acceptance criteria','change':'Changes and amendments','exit':'Exit or termination','ownership':'Ownership and confidentiality','dispute':'Dispute procedure','membership':'Membership and exit','resources':'Resource and title register','approval':'Approval and conditions','oversight':'Oversight and removal','succession':'Succession','limit':'Express restrictions','end':'Expiration','records':'Recordkeeping','beneficiary':'Beneficiaries or proposed purpose'}

# Clause text is drawn from submitted fields, without choosing legal terms for parties.
# actor, action, trigger field, resource/limit field, pattern source, fields in clause
CLAUSES={
 'service':[
 ('a','identify contracting parties','start','scope','purpose','Parties and purpose',('purpose',)),
 ('b','perform stated services','start','scope','office','Work and scope',('scope','start')),
 ('a','pay proposed compensation','payment','fee','closing','Compensation and payment',('fee','payment')),
 ('a','review delivery','payment','acceptance','office','Acceptance',('acceptance',)),
 ('a','approve proposed changes','change','scope','amend','Changes',('change',)),
 ('a','consider termination and notice','exit','scope','dispute','Termination and notice',('exit',)),
 ('b','handle deliverables and information','acceptance','ownership','steward','Ownership and confidentiality',('ownership',)),
 ('a','use proposed dispute procedure','dispute','scope','dispute','Disputes',('dispute',))],
 'charter':[
 ('a','define purpose and membership','membership','purpose','membership','Purpose and membership',('purpose','membership')),
 ('b','exercise described powers','approval','scope','office','Powers and limits',('scope',)),
 ('b','steward stated resources','approval','resources','steward','Resources and accounting',('resources',)),
 ('a','decide through proposed procedure','approval','scope','vote','Decision procedure',('approval',)),
 ('a','oversee proposed stewardship','oversight','scope','protector','Oversight and removal',('oversight',)),
 ('a','review vacancies and succession','succession','scope','succession','Succession',('succession',)),
 ('a','consider amendments','change','scope','amend','Amendments and hierarchy',('change',)),
 ('a','consider lawful wind-down','exit','resources','dissolution','Wind-down',('exit',)),
 ('a','consider dispute review','dispute','scope','dispute','Disputes',('dispute',))],
 'delegation':[
 ('a','propose bounded delegation','start','scope','office','Delegation purpose and scope',('purpose','scope','limit')),
 ('b','perform only proposed acts','approval','limit','office','Duration and conditions',('start','end','approval')),
 ('b','report proposed actions','records','scope','steward','Records and oversight',('records',)),
 ('a','review revocation','exit','scope','protector','Revocation',('exit',)),
 ('a','consider dispute review','dispute','scope','dispute','Disputes',('dispute',))],
 'trust':[
 ('a','describe proposed purpose and beneficiaries','approval','beneficiary','purpose','Proposed purpose and beneficiaries',('purpose','beneficiary')),
 ('a','identify property and existing title','approval','resources','steward','Property and title questions',('resources',)),
 ('b','describe proposed trustee powers','approval','scope','office','Proposed powers and duties',('scope','approval')),
 ('a','consider oversight and accounting','oversight','resources','protector','Oversight',('oversight',)),
 ('a','consider succession','succession','scope','succession','Succession',('succession',)),
 ('a','consider termination and distribution','exit','resources','dissolution','Termination and distribution',('exit',)),
 ('a','consider review questions','dispute','scope','dispute','Disputes and review',('dispute',))]}
SAMPLES={
 'service':{'title':'Juniper repair website · fictional','party_a':'Juniper Bicycle Repair (fictional)','party_b':'Maple Web Studio (fictional)','purpose':'Build one repair-shop website','scope':'One editable page, contact form setup and an owner walkthrough. No hosting charges or ongoing maintenance.','start':'After both parties confirm the scope in writing','fee':'USD 250 fixed fee; no other expense without prior written approval','payment':'USD 125 after written approval to begin; USD 125 after documented acceptance','acceptance':'Shop owner tests contact form and edits hours in a demo; both parties record acceptance','change':'Both parties approve a written change with revised price and delivery date before extra work','exit':'Discussion needed: notice period, payment for accepted work and handoff on cancellation','ownership':'Discussion needed: final site files, existing third-party licenses, and customer data handling','dispute':'Written notice and a meeting; local counsel to review available remedies'},
 'charter':{'title':'Juniper tool library · fictional','party_a':'Participating members (fictional)','party_b':'Elected tool steward (fictional)','purpose':'Share tools responsibly','membership':'Members opt in; withdrawal process and outstanding loans recorded','scope':'Track loans and schedule maintenance; no authority to sell tools','resources':'Tools remain with their documented owners; maintain an inventory ledger','approval':'Proposed written notice and recorded member votes; confirm applicable quorum','oversight':'Disinterested members review records and proposed replacement','succession':'Temporary custodian reports inventory and returns keys','change':'Proposed amendments in writing; affected owners review','exit':'Return tools to documented owners; resolve outstanding obligations','dispute':'Record concerns; independent review and available remedies remain open'},
 'delegation':{'title':'Juniper equipment authorization · fictional','party_a':'Juniper tool-sharing group (fictional)','party_b':'Inventory steward (fictional)','purpose':'Receive and inventory borrowed equipment','scope':'Receive loaned equipment and record its condition; no sales','limit':'No purchase, borrowing funds, disposal, or transfer of title','start':'2027-01-01','end':'2027-02-01','approval':'Written owner consent per item before receipt','records':'Signed receipt and check-in log; report each completed intake','exit':'Principal reviews revocation and return of custody','dispute':'Preserve disputed records; resolve through independent review'},
 'trust':{'title':'Juniper conservation trust concept · fictional','party_a':'Hypothetical founder','party_b':'Hypothetical steward','purpose':'Explore stewardship of a shared garden','beneficiary':'Specific lawful purpose and beneficiary class to review','resources':'One hypothetical garden parcel; current owner and title not verified','scope':'Proposed garden stewardship only; duties and restrictions for counsel','approval':'No transfer or trustee acceptance has occurred','oversight':'Proposed independent annual review; removal authority to verify','succession':'Identify qualified successor and appointment process','exit':'Review distribution, restrictions and creditor interests with counsel','dispute':'Confirm local law and forum before any document is executed'}
}
def fields(kind):
    if kind not in TYPES:raise ValueError('Choose a supported document family.')
    return COMMON+TYPES[kind]['fields']
def setup(kind,practice=False):
    f=fields(kind);d={k:'' for k,_ in f}
    if practice:
        d.update(SAMPLES[kind]);d['jurisdiction']='Fictional example — no actual forum';d['as_of']='2026-12-27'
    return {'family':kind,'fields':[{'key':k,'label':v,'optional':k in OPTIONAL} for k,v in f],'values':d,'synthetic':bool(practice)}
def options():
    pins=verify_sources()
    lib=json.loads((DONORS/'living/constitutional-foundry/references/clause-library.json').read_text())
    return {'families':{k:v['title'] for k,v in TYPES.items()},'patterns':lib['patterns'],'source_count':len(pins['files']),'boundary':LIMIT,'sources':['Covenant Constitutional Foundry (native checker and 14 patterns)','Covenant MECHANISM (native evidence gates)','Lex Vivens 0.21 (native record topology)','Lex Covenant adversarial-review method']}
def normalize(kind,values,synthetic):
    if type(synthetic) is not bool or not isinstance(values,dict):raise ValueError('Supply a draft form.')
    f=fields(kind)
    if set(values)-{k for k,_ in f}:raise ValueError('Unexpected draft fields.')
    d={k:bounded(values.get(k,''),1500) for k,_ in f}
    if d['as_of']:
        try:
            if dt.date.fromisoformat(d['as_of']).isoformat()!=d['as_of']:raise ValueError()
        except ValueError:raise ValueError('Review date must be a real YYYY-MM-DD date.')
    return d
def build(kind,values,synthetic=False):
    d=normalize(kind,values,synthetic);F,M,L=engines();form=fields(kind);labels=dict(form);meta=TYPES[kind]
    patterns={p['id']:p for p in json.loads((DONORS/'living/constitutional-foundry/references/clause-library.json').read_text())['patterns']}
    missing=[k for k,_ in form if k not in OPTIONAL and (not d[k] or re.match(r'^(?:discussion needed|tbd\b|unknown\b|not yet decided)',d[k],re.I))]
    def value(k):return d[k] or '[[MISSING: '+labels[k]+']]'
    # Facts about real authority and assent never inferred from completed fields.
    facts=[{'id':'f-'+k,'status':'reported' if d[k] else 'unknown','value':'yes' if d[k] else 'unknown','evidence':'User supplied proposal field, not independently verified' if d[k] else ''} for k,_ in form]
    for k in ('capacity','assent','applicable-law','formalities'):
        facts.append({'id':'f-'+k,'status':'unknown','value':'unknown','evidence':''})
    roles=[{'id':r,'appoints_by':'external','removes_by':'external','oversees_by':'external'} for r in ('a','b')]
    titles={'a':meta['a'],'b':meta['b']}
    lines=['DISCUSSION DRAFT — NOT FOR EXECUTION',value('title'),meta['title'],'Jurisdiction for review: '+value('jurisdiction'),'Review date: '+value('as_of'),'','Parties / proposed roles:',
        meta['a']+': '+value('party_a'),meta['b']+': '+value('party_b'),'','Framework: proposed terms only; no authority, assent, legal status, property transfer or signature is established by this draft.','']
    clauses=[];powers=[];cards=[];ledger=[]
    for i,(actor,action,trigger,res,pattern,heading,ks) in enumerate(CLAUSES[kind],1):
        cid=f'C{i:02d}'
        lines.extend([f'{cid}. {heading}',f'Proposed term: the {titles[actor]} would {action}, subject to the following stated conditions and independent review.',*[DOC_LABEL.get(k,labels[k])+': '+value(k) for k in ks],''])
        req=list(dict.fromkeys(['f-party_a','f-party_b','f-jurisdiction','f-as_of','f-authority','f-capacity','f-applicable-law','f-formalities']+['f-'+k for k in (trigger,res,*ks)]))
        approvals=['f-assent']
        authority=d['authority'] or 'Actual authority unresolved'
        source=[d['source']] if d['source'] else []
        counter=COUNTERCASES[pattern]; native_pattern=patterns[pattern]
        clauses.append({'id':cid,'instrument':'instrument','kind':'operative','actor':actor,'action':action,'authority':authority,'trigger':value(trigger),'limit':value(res),'approvals':approvals,'requires':req,'source_receipts':source,'countercase':counter,'reviewer':'Independent qualified reviewer required'})
        powers.append({'id':'p-'+cid,'actor':actor,'action':action,'resource':res,'clause':cid,'effect':'grant','conditions':value(trigger)})
        cards.append({'id':cid,'requires':list(dict.fromkeys(req+approvals)),'actor':titles[actor]+': '+value('party_'+actor),'capacity':'Proposed capacity; not verified','authority':authority,'res':value(res),'trigger':value(trigger),'instrument':value('title'),'forum':value('jurisdiction'),'consequence':'Proposed '+action,'countercase':counter,'falsifier':'If legal authority or required assent is absent, do not rely on this clause.'})
        ledger.append({'id':cid,'heading':heading,'actor':titles[actor],'action':action,'trigger':value(trigger),'limit':value(res),'pattern':pattern,'pattern_task':native_pattern['drafting_task'],'pattern_verify':native_pattern['verify'],'pattern_source_status':native_pattern['source_status'],'source':d['source'] or 'No primary-law source supplied','source_status':'UNVERIFIED','countercase':counter})
    lines.extend(['Review and execution hold','Existing authority / supporting document: '+(d['authority'] or '[[MISSING: authority review]]'),'Source note: '+(d['source'] or '[[MISSING: current primary-law review]]'),'No signature lines or operative act are generated. '+LIMIT])
    sc=[{'id':name,'status':'untested','clauses':[clauses[0]['id']],'outcome':''} for name in sorted(F.SCENARIOS)]
    # Missing review dates stay visibly missing; a fixed placeholder date is NOT inserted into native data.
    foundry={'jurisdiction':d['jurisdiction'],'as_of':d['as_of'],'synthetic':synthetic,'purpose':d['purpose'],'roles':roles,'instruments':[{'id':'instrument','kind':kind,'status':'draft','depends_on':[]}],'facts':facts,'clauses':clauses,'powers':powers,'scenarios':sc,'gates':[{'id':'gate-review','requires':['f-applicable-law','f-assent','f-capacity','f-formalities']}]}
    review=F.check(foundry)
    mechanism=M.evaluate({'jurisdiction':d['jurisdiction'],'as_of':d['as_of'],'synthetic':synthetic,'urgency':'unknown','facts':facts,'mechanisms':cards}) if d['jurisdiction'] and d['as_of'] else {'mechanisms':[],'keyholes':[],'legal_reliance':False,'execution_authorized':False,'status':'HOLD: jurisdiction and review date required'}
    text='\n'.join(lines)+'\n'
    lex=L.review('topology',{'kind':'receipt','source':'locally generated draft-text observation sha256:'+raw_hash(text),'pinpoint':'whole discussion draft','existence':'documented','authenticity':'unknown','admissibility':'unknown','truth':'unknown'})
    payload={'schema':SCHEMA,'family':kind,'values':d,'synthetic':synthetic,'text':text,'draft_sha256':raw_hash(text),'missing':[{'field':k,'question':labels[k]} for k in missing],
        'ledger':ledger,'native_foundry':review,'native_mechanism':mechanism,'native_record_topology':lex,'dossier':foundry,'authority':'NONE','execution_authorized':False,'legal_reliance':False,'boundary':LIMIT}
    payload['receipt_sha256']=digest(payload)
    return payload
def project(r):
    # Private project file; never share automatically.
    p={'schema':'static-workshop.covenant-project/v1','family':r['family'],'values':r['values'],'synthetic':r['synthetic'],'draft_sha256':r['draft_sha256'],'receipt_sha256':r['receipt_sha256']}
    return {**p,'id':digest(p)}
def reopen(p):
    if not isinstance(p,dict):raise ValueError('Choose a Covenant draft project.')
    body={k:v for k,v in p.items() if k!='id'}
    if p.get('id')!=digest(body) or body.get('schema')!='static-workshop.covenant-project/v1':raise ValueError('Project checksum mismatch.')
    r=build(p['family'],p['values'],p['synthetic'])
    if r['draft_sha256']!=p['draft_sha256'] or r['receipt_sha256']!=p['receipt_sha256']:raise ValueError('Draft or checker reproduction changed; inspect before reuse.')
    return r
def text_input(s):
    if not isinstance(s,str) or len(s)>MAX_TEXT or any(ord(c)<32 and c not in '\t\r\n' for c in s):raise ValueError('Choose plain text up to 28,000 characters. For larger instruments review consecutive sections.')
    if not s.strip():raise ValueError('Enter or import a document first.')
    return s
def proofread(s):
    s=text_input(s);lines=s.splitlines();issues=[];numbers={};refs=[];terms={};labels={};acts={};dates={}
    def issue(code,i,message,suggestion=None):
        if len(issues)<300:
            issues.append({'code':code,'line':i,'excerpt':lines[i-1][:250] if i else '', 'message':message,'suggestion':suggestion})
    heading=re.compile(r'^\s*(?:C(\d+)|(?:Section|Clause|Article)\s+(\d+)|(\d+))\s*[.) :–-]',re.I)
    typos={'teh':'the','recieve':'receive','seperate':'separate','agremeent':'agreement','occured':'occurred','untill':'until','goverment':'government'}
    for i,line in enumerate(lines,1):
        for m in re.finditer(r'\b(?:teh|recieve|seperate|agremeent|occured|untill|goverment)\b',line,re.I):
            suggestion=typos[m.group().lower()]
            if m.group().isupper():suggestion=suggestion.upper()
            elif m.group()[0].isupper():suggestion=suggestion.capitalize()
            issue('POSSIBLE_TYPO',i,'Possible typo (check quotations and names): '+m.group(),suggestion)
        for m in re.finditer(r'\b([A-Za-z]{2,})\s+\1\b',line,re.I):issue('REPEATED_WORD',i,'Possible repeated word: '+m.group(),m.group(1))
        if re.search(r'\S {2,}\S',line):issue('SPACING',i,'Multiple spaces inside a line. Check whether intentional.')
        if re.search(r'\[\[MISSING:.*?\]\]|\[(?:TBD|INSERT[^\]]*|DATE|NAME|AMOUNT|ADDRESS)\]|\bTBD\b',line,re.I):issue('PLACEHOLDER',i,'Unresolved placeholder; confirm the intended information.')
        if re.search(r'\b(as soon as practicable|from time to time|reasonable time|promptly|at its discretion)\b',line,re.I):issue('AMBIGUOUS_TIMING_OR_DISCRETION',i,'Consider whether the trigger, deadline or limit should be more specific.')
        h=heading.match(line)
        if h:
            n=int(next(g for g in h.groups() if g is not None))
            if n in numbers:issue('DUPLICATE_CLAUSE',i,f'Number {n} already appears at line {numbers[n]}; check numbering or nested lists.')
            numbers.setdefault(n,i)
        for m in re.finditer(r'\b(?:see|under|pursuant to|as defined in)\s+(?:this\s+)?(?:section|clause|article)\s+(\d+)\b',line,re.I):refs.append((i,int(m.group(1))))
        for m in re.finditer(r'\b\d{4}-\d{2}-\d{2}\b',line):
            try:dt.date.fromisoformat(m.group())
            except ValueError:issue('INVALID_DATE',i,'Not a valid ISO calendar date: '+m.group())
        m=re.match(r'^\s*(Effective date|Start date|Expiration date|End date)\s*:\s*(\d{4}-\d{2}-\d{2})\s*[.]?$',line,re.I)
        if m:
            try:dates[m.group(1).lower()]=(dt.date.fromisoformat(m.group(2)),i)
            except ValueError:pass
        # Repeated explicitly labeled amounts/terms: flag, never infer a contradiction between unrelated sums.
        m=re.match(r'^\s*(Fee|Total fee|Purchase price|Deposit|Payment amount)\s*:\s*((?:USD\s*)?\$?\s*[\d,]+(?:\.\d{1,2})?)\s*[.]?$',line,re.I)
        if m:
            from decimal import Decimal
            key=m.group(1).lower();amt=Decimal(re.sub(r'[^\d.]','',m.group(2)))
            if key in labels and labels[key][0]!=amt:issue('AMOUNT_DRIFT',i,f'Same label has a different amount at line {labels[key][1]}. Confirm the intended amount.')
            labels.setdefault(key,(amt,i))
        m=re.match(r'^\s*[“”"]([^“”"]{1,70})[“”"]\s+means\s+(.+)$',line,re.I)
        if m:
            term=m.group(1).casefold();definition=m.group(2).strip().casefold()
            if term in terms and terms[term][0]!=definition:issue('DEFINITION_DRIFT',i,f'Defined term also has a different definition at line {terms[term][1]}.')
            terms.setdefault(term,(definition,i))
        m=re.match(r'^\s*([A-Za-z][A-Za-z -]{0,55}?)\s+(may|shall|must)\s+(not\s+)?([^.;!?]{2,120})\.?$',line,re.I)
        if m:
            key=(m.group(1).strip().casefold(),m.group(2).casefold(),m.group(4).strip().casefold())
            polarity=bool(m.group(3))
            if key in acts and acts[key][0]!=polarity:issue('POSSIBLE_POWER_CONFLICT',i,f'Same actor and act appear both permitted/required and prohibited (line {acts[key][1]}). Review exceptions and hierarchy.')
            acts.setdefault(key,(polarity,i))
    if len(numbers)>=2:
        for i,n in refs:
            if n not in numbers:issue('REFERENCE_NOT_FOUND',i,f'Clause {n} not found among detected headings. It may refer to another instrument.')
    start=dates.get('effective date') or dates.get('start date');end=dates.get('expiration date') or dates.get('end date')
    if start and end and end[0]<start[0]:issue('DATE_ORDER',end[1],f'End date precedes start/effective date at line {start[1]}.')
    if s.count('(')!=s.count(')'):issue('UNBALANCED_PARENS',0,'Parenthesis counts do not match. Check the complete source.')
    return {'schema':'static-workshop.covenant-proofread/v1','source_sha256':raw_hash(s),'character_count':len(s),'line_count':len(lines),'issues':issues,'issue_count':len(issues),'limited_to_detected_patterns':True,'original_preserved':True,'execution_authorized':False,'legal_reliance':False,'boundary':'Mechanical and pattern review only; no legal sufficiency or complete grammar check.'}
IMPACT={'obligation/permission':r'\b(?:shall|must|may|will|should|agree(?:s|d)?)\b','negation/exception':r'\b(?:not|never|no|unless|except|without|only)\b','money/quantity':r'(?:\b(?:USD|EUR|GBP)\s*)?\$?\b\d[\d,.]*(?:\s*%|\b)','date':r'\b\d{4}-\d{2}-\d{2}\b','defined term':r'[“"][^”"]+[”"]','transfer/rights':r'\b(?:waive|release|assign|transfer|consent|terminate|indemnif\w*|liabilit\w*|own\w*|authoriz\w*)\b'}
def compare(before,after):
    a=text_input(before);b=text_input(after);la=a.splitlines();lb=b.splitlines()
    if len(la)>2500 or len(lb)>2500:raise ValueError('Compare documents with at most 2,500 lines each.')
    rows=[]
    for op,i,j,k,l in difflib.SequenceMatcher(None,la,lb,autojunk=False).get_opcodes():
        if op=='equal':continue
        old='\n'.join(la[i:j]);new='\n'.join(lb[k:l]);flags=[]
        for label,pattern in IMPACT.items():
            if [m.group().casefold() for m in re.finditer(pattern,old,re.I)]!=[m.group().casefold() for m in re.finditer(pattern,new,re.I)]:flags.append(label)
        rows.append({'operation':op,'before_lines':[i+1,j] if j>i else [],'after_lines':[k+1,l] if l>k else [],'before':old,'after':new,'review_flags':flags or ['wording changed; inspect meaning']})
    return {'schema':'static-workshop.covenant-diff/v1','before_sha256':raw_hash(a),'after_sha256':raw_hash(b),'changes':rows,'change_count':len(rows),'execution_authorized':False,'boundary':'Text diff only. A flagged or unflagged change may alter rights; human review required.'}
def docx(text):
    s=text_input(text);out=io.BytesIO()
    paras=[]
    for i,line in enumerate(s.splitlines()):
        pstyle='<w:pPr><w:pStyle w:val="Title"/></w:pPr>' if i==0 else '<w:pPr><w:pStyle w:val="Heading1"/></w:pPr>' if re.match(r'^C\d+\.',line) else ''
        paras.append('<w:p>'+pstyle+'<w:r><w:t xml:space="preserve">'+escape(line)+'</w:t></w:r></w:p>')
    doc='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="'+W+'"><w:body>'+''.join(paras)+'<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080"/></w:sectPr></w:body></w:document>'
    styles='<?xml version="1.0" encoding="UTF-8"?><w:styles xmlns:w="'+W+'"><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:rPr><w:sz w:val="22"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:rPr><w:b/><w:color w:val="8C3922"/><w:sz w:val="30"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:rPr><w:b/><w:sz w:val="25"/></w:rPr></w:style></w:styles>'
    parts={'[Content_Types].xml':'<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>','_rels/.rels':'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>','word/document.xml':doc,'word/styles.xml':styles,'word/_rels/document.xml.rels':'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>'}
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in parts.items():z.writestr(n,b)
    return out.getvalue()
def extract_docx(raw):
    if len(raw)>2*1024*1024:raise ValueError('DOCX exceeds 2 MB local review limit.')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist()
        if len(names)>256 or len(set(names))!=len(names) or any(n.startswith('/') or '..' in Path(n).parts or '\\' in n for n in names):raise ValueError('Unsafe or ambiguous DOCX archive.')
        if 'word/document.xml' not in names:raise ValueError('DOCX has no main document.')
        item=z.getinfo('word/document.xml')
        if item.file_size>2*1024*1024:raise ValueError('Expanded document too large.')
        xml=z.read(item)
        # Decode before checking declarations so UTF-16 cannot hide a DTD.
        decoded=xml.decode('utf-16' if xml.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig')
        if '\x00' in decoded or '<!DOCTYPE' in decoded.upper() or '<!ENTITY' in decoded.upper():raise ValueError('External/internal DTD or entity definitions refused.')
        root=ET.fromstring(decoded)
        if any(x.tag in (WQ+'ins',WQ+'del',WQ+'moveFrom',WQ+'moveTo') for x in root.iter()):raise ValueError('Tracked changes detected. Review them in Word and export a confirmed copy first.')
        out=[]
        for p in root.iter(WQ+'p'):
            v=[]
            for x in p.iter():
                if x.tag==WQ+'t' and x.text:v.append(x.text)
                elif x.tag==WQ+'tab':v.append('\t')
                elif x.tag in (WQ+'br',WQ+'cr'):v.append('\n')
            out.append(''.join(v))
        text='\n'.join(out)+'\n';text_input(text)
        notices=['Main body text only; tables flattened in paragraph order; verify layout, signatures, images, fields, header/footer, footnotes, comments and exhibits against the original.']
        if any(re.match(r'word/(header|footer|footnotes|endnotes|comments)',n) for n in names):notices.append('Additional document parts detected and not included in extracted text.')
        if any(x.tag in (WQ+'drawing',WQ+'object',WQ+'fldSimple',WQ+'instrText',WQ+'vanish') for x in root.iter()):notices.append('Embedded content, fields or hidden formatting detected; inspect the original.')
        return {'text':text,'source_file_sha256':hashlib.sha256(raw).hexdigest(),'text_sha256':raw_hash(text),'notices':notices}
def extract_pdf(raw):
    if len(raw)>2*1024*1024 or not raw.startswith(b'%PDF-'):raise ValueError('Choose a PDF up to 2 MB.')
    binary=shutil.which('pdftotext')
    if not binary:raise ValueError('Local pdftotext is not installed. Paste the text or use DOCX; no download is initiated.')
    with tempfile.TemporaryDirectory(prefix='covenant-pdf-') as d:
        p=Path(d)/'source.pdf';out=Path(d)/'body.txt';p.write_bytes(raw)
        try:
            subprocess.run([binary,'-f','1','-l','80','-layout','-enc','UTF-8',str(p),str(out)],check=True,timeout=20,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except (subprocess.SubprocessError,OSError) as e:raise ValueError('Local PDF extraction failed; open the original and paste selected text.') from e
        if not out.is_file() or out.stat().st_size>MAX_TEXT*4:raise ValueError('Extracted PDF text too large; select sections.')
        text=out.read_text(encoding='utf-8').replace('\f','\n--- PDF PAGE BREAK ---\n')
        if not text.replace('--- PDF PAGE BREAK ---','').strip():raise ValueError('No text extracted. Scanned PDF or image-only source needs separate OCR and manual review.')
        text_input(text)
    return {'text':text,'source_file_sha256':hashlib.sha256(raw).hexdigest(),'text_sha256':raw_hash(text),'notices':['PDF text extraction, first 80 pages only. Verify completeness, page order, tables, signatures, scanned pages and exhibits against the original. No OCR or legal validity check.']}
def dispatch(op,args):
    if op=='options':return options()
    if op=='setup':return setup(args.get('family'),args.get('practice') is True)
    if op=='build':return build(args.get('family'),args.get('values'),args.get('synthetic',False))
    if op=='proofread':return proofread(args.get('text'))
    if op=='compare':return compare(args.get('before'),args.get('after'))
    if op in ('extract_docx','extract_pdf'):
        data=args.get('data')
        if not isinstance(data,str) or len(data)>2800000:raise ValueError('Choose DOCX up to 2 MB.')
        return (extract_docx if op=='extract_docx' else extract_pdf)(base64.b64decode(data,validate=True))
    if op=='export':
        r=build(args.get('family'),args.get('values'),args.get('synthetic',False))
        if r['receipt_sha256']!=args.get('receipt_sha256'):raise ValueError('Draft changed. Build and review it again.')
        return {'docx_base64':base64.b64encode(docx(r['text'])).decode(),'project':project(r),'receipt':r}
    if op=='reopen':return reopen(args.get('project'))
    raise ValueError('Unknown Covenant operation.')
