"""032 Legal Navigator — local route orientation, not legal advice or a filing engine."""
from __future__ import annotations
import datetime as dt,hashlib,importlib.util,json,re,subprocess,sys
from pathlib import Path
from covenant_desk import bounded,digest,docx
from base64 import b64encode
ROOT=Path(__file__).resolve().parent
DONOR=ROOT/'donors/navigator-032'; INDEX=ROOT/'navigator-index-032'
BOUNDARY='Navigation only. No legal entitlement, deadline calculation, forum determination, filing, service, advice about which form to file, or permission to contact anyone. Confirm operative law, court rules, current orders, dates and local procedure with appropriate qualified help.'
INDEX_PIN='9bfb4efdd564eb29823443728f8e987e28cfa2de73bd929d19ef9b377dfdabb5'
DONOR_PIN='705d8f0f3bae05f4fd7f66dfaa545fe9b303cee4e6d0817b3cbb59b260f40991'
SPINE_PIN='408572e492beae578910eac077042ccee093ec1e64572d2efa0f98ec5a726a4c'
LEX_ADAPTER_PIN='f4390732056633f814eab9a7e520348d1954cc296228ab04a3f6038cbbd7fd29'
def sha(x):return hashlib.sha256(x).hexdigest()
def native(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def check_pins():
    source=(INDEX/'index.json').read_bytes();pins=(DONOR/'pins.json').read_bytes()
    if sha(source)!=INDEX_PIN or sha(pins)!=DONOR_PIN:raise ValueError('Navigator index or source pins changed.')
    for row in json.loads(pins)['files']:
        p=(DONOR/row['path']).resolve()
        if not p.is_relative_to(DONOR.resolve()) or sha(p.read_bytes())!=row['sha256']:raise ValueError('Native Covenant source changed.')
    if sha((ROOT/'donors/motif/reason_spine.py').read_bytes())!=SPINE_PIN or sha((DONOR/'native_lex.py').read_bytes())!=LEX_ADAPTER_PIN:raise ValueError('Reasoning or adapter source changed.')
    idx=json.loads(source)
    captures={}
    for row in idx['rows']:
        if row['kind']=='Statute heading':filename='chapters/'+row['chapter']+'.html.txt'
        elif row['kind']=='Statute index part':filename='mn-statutes-index.html.txt'
        else:continue
        if filename not in captures:captures[filename]=row['source_sha256']
        elif captures[filename]!=row['source_sha256']:raise ValueError('Heading provenance disagrees.')
    for f,h in captures.items():
        if sha((INDEX/f).read_bytes())!=h:raise ValueError('Retained legal heading source changed.')
    return idx
def native_lex(text,domain,facts=None):
    check_pins()
    try:
        r=subprocess.run([sys.executable,'-I',str(DONOR/'native_lex.py')],input=json.dumps({'text':text,'domain':domain,'facts':facts or {}},ensure_ascii=False),encoding='utf-8',stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=8,check=True)
        v=json.loads(r.stdout)
    except (subprocess.SubprocessError,ValueError) as e:raise ValueError('Local historic term router could not complete.') from e
    # Older authority pointers are deliberately not returned as law.
    return {'concepts':[{'term':x['term'],'matched_phrases':x['signals'],'kind':'historical / discovery vocabulary'} for x in v['concepts']], 'routes':[{'id':x['id'],'status':x['status'],'missing':x['missing'],'description':x['description'],'authority':'Unverified historical route lead; source and jurisdiction need review'} for x in v['routes']],'authority':'none','facts_not_inferred':True}
def norm(s):return ' '.join(s.casefold().replace('’',"'").replace('–','-').split())
def phrase(s,t):return bool(re.search(r'(?<!\w)'+re.escape(norm(t))+r'(?!\w)',norm(s)))
# Navigation possibilities are not legal findings. Predicted answers only distinguish what information door might help.
def V(label,next_step,**predictions):return {'label':label,'next':next_step,'predictions':predictions}
def Q(label,cost=.08):return {'label':label,'cost':cost}
ROUTES={
'court':{'title':'I received court papers / I have a court case','domain':'procedure','signals':['court papers','served','summons','complaint','hearing','court date','judge','judgment','motion','subpoena','court order','lawsuit','appeal'],
 'terms':['notice','service of process','response','hearing','judgment','local rules'],'chapters':['595','491A','518','609'],'help':['filing-a-case','hearings','court-records','appellate-courts'],'forms':['civil','service-of-process','appeals'],
 'questions':{'decision':Q('Has the court already issued a decision or signed order?',.04),'hearing':Q('Is a hearing date printed on the papers?',.05),'summons':Q('Do the papers say summons, complaint, petition or subpoena?',.08)},
 'variants':[V('Find response or appearance instructions','Read the first page and all attached instructions. Locate the named court and ask qualified help to confirm the response deadline.',decision='no',summons='yes'),V('Prepare for an existing hearing','Locate the notice and exact date, court, hearing format and any existing orders. Check with court staff about scheduling and procedure.',hearing='yes'),V('Understand a decision or order','Obtain the complete signed order and notice of its entry. Ask qualified counsel about its effect and any review deadlines.',decision='yes'),V('Identify unclear papers','Read the document title and issuing court. Ask the clerk or self-help office what procedural information is available.',decision='unknown',hearing='unknown',summons='unknown')]},
 'family':{'title':'Family, parenting time, parentage or child support','domain':'family','signals':['child custody','parenting time','see my child','see my kids','my child','children','parentage','paternity','child support','visitation','divorce','custody order','other parent','moved to another state'],
 'terms':['parentage','custody','parenting time','existing order','interstate jurisdiction'],'chapters':['257','518','518A','518B','518D'],'help':['family'],'forms':['child-custody-parenting-time','paternity','family','child-support','protective-orders'],
 'questions':{'order':Q('Is there already a court order about custody, parenting time or related obligations?',.04),'interstate':Q('Are relevant people, orders or residence history in different states?',.08),'parentage':Q('Is legal parentage itself disputed or not yet established?',.12)},
 'variants':[V('Existing order: understand its terms and procedure','Get the complete current order, amendments and notices. Confirm with qualified local counsel the procedure for the requested change or enforcement.',order='yes'),V('Initial court-order research','Gather the relevant status records and check which court and procedure could apply; do not assume legal parentage or custody from caregiving.',order='no',interstate='no',parentage='unknown'),V('Interstate jurisdiction needs particular attention','Make a dated residence and prior-order timeline for qualified review in the relevant jurisdictions.',interstate='yes'),V('Parentage or legal status research','Collect the actual recognition, adjudication, registration or other status record, if any, for qualified review.',parentage='yes'),V('Unclear family status','Identify existing orders, actual legal status, relevant location and dates; no contact or filing is suggested.',order='unknown',interstate='unknown',parentage='unknown')]},
 'housing':{'title':'Rent, eviction, repairs, lease or deposit','domain':'property','signals':['landlord','tenant','rent','eviction','evict','lease','security deposit','apartment','no heat','no water','locked out','rental'],
 'terms':['landlord tenant','eviction','lease','repairs','security deposit'],'chapters':['504B'],'help':['housing'],'forms':['housing-landlord-tenant'],
 'questions':{'eviction':Q('Have you received a court eviction summons, complaint or hearing notice?',.03),'repair':Q('Is the main issue a repair or condition of the home?',.08),'deposit':Q('Is the issue mainly a deposit or money after moving out?',.1)},
 'variants':[V('Court eviction papers','Read the complete court notice and note the printed dates. Seek prompt local housing legal help and court procedural information.',eviction='yes'),V('Repair or living-condition research','Collect the lease, photos and dated written requests. Research local housing duties and process; do not assume a right to withhold rent.',repair='yes',eviction='no'),V('Deposit or money research','Gather the lease, condition records, payments and communications. Check local rules and available dispute processes.',deposit='yes',eviction='no'),V('Other lease or housing issue','Identify the current lease terms, notices, property location and actual issue before choosing a procedure.',eviction='unknown',repair='unknown',deposit='unknown')]},
 'money':{'title':'Someone owes money / a contract or small-dollar dispute','domain':'property','signals':['owes me','owe me','won’t pay','wont pay','not paid','unpaid invoice','refund','small claims','debt','contract','payment dispute','didn’t pay','did not pay','paid for'],
 'terms':['contract','damages','conciliation','judgment','restitution'],'chapters':['491A','325L','595'],'help':['money,-debt-and-property','civil'],'forms':['conciliation-small-claims-court','judgment-enforcement','civil'],
 'questions':{'judgment':Q('Is there already a court judgment about this money?',.04),'agreement':Q('Do you have a written agreement, invoice or other payment record?',.1),'item':Q('Is the main goal return of a specific belonging rather than money?',.08)},
 'variants':[V('Existing judgment: review available process','Find the actual judgment and notice of entry, plus payment history. Check the rules and possible lawful enforcement limits.',judgment='yes'),V('Payment or agreement dispute research','Gather agreement, invoice, payments and communication. Check claim type, proper parties, jurisdiction, amount and deadlines before choosing a process.',judgment='no',agreement='yes',item='no'),V('Specific property return research','Record the item and the evidence of possession or ownership; check the appropriate property-recovery process rather than assuming a money claim.',item='yes'),V('Unresolved payment dispute','Make a private amount-and-event ledger; review the actual transaction and local dispute options.',judgment='unknown',agreement='unknown',item='unknown')]},
 'property':{'title':'Borrowed, retained, damaged or sold belongings','domain':'property','signals':['give back','won’t return','wont return','will not return','borrowed','lent','belongings','my tools','kept my','holding my','sold my','property damage'],
 'terms':['personal property','possession','bailment','conversion','replevin'],'chapters':['491A','595'],'help':['money,-debt-and-property','civil'],'forms':['civil','conciliation-small-claims-court'],
 'questions':{'want_return':Q('Do you primarily want the specific item returned, not compensation?',.04),'sale':Q('Has the item been sold, destroyed, or is its location unknown?',.08),'order':Q('Is there a court order about the property already?',.1)},
 'variants':[V('Return of an item','Identify the exact property, agreements, receipts and possession history; research lawful recovery channels.',want_return='yes'),V('Loss or damage research','Preserve evidence of the item, condition, ownership and reported loss; check proper claims and evaluation.',sale='yes'),V('Existing order','Read all operative terms and restrictions; ask qualified help before acting.',order='yes'),V('Unclear property claim','Collect the transaction and possession records. Do not attempt self-help seizure or contact in violation of orders.',want_return='unknown',sale='unknown',order='unknown')]},
 'land':{'title':'Land, deed, title, recording or real estate','domain':'land','signals':['deed','land title','parcel','county recorder','real estate','record the deed','land transfer','land purchase','property deed','owner of record'],
 'terms':['conveyance','recording','title','deed','real property'],'chapters':['507','501C','524'],'help':['money,-debt-and-property','probate-and-mental-health'],'forms':['civil','probate'],
 'questions':{'signed':Q('Is there a signed deed or other existing transfer document?',.05),'record':Q('Is the immediate question whether or where an instrument is recorded?',.07),'dispute':Q('Are ownership, competing deeds or claims disputed?',.08)},
 'variants':[V('Recording and instrument research','Identify the land county and state, current instrument, record number and actual recording-office instructions. Verify title and formalities separately.',record='yes'),V('Competing title or transfer question','Keep all deeds and recording information; obtain qualified situs-specific title review before treating any owner listing as dispositive.',dispute='yes'),V('Proposed conveyance','Clarify the intended transfer, actual owner, legal description, encumbrances and approvals for professional review before signing or filing.',signed='no'),V('Land facts unresolved','Locate the parcel’s actual jurisdiction and documents; distinguish title, signing, delivery and recording.',signed='unknown',record='unknown',dispute='unknown')]},
 'trust':{'title':'Trust, estate, inheritance or stewardship','domain':'stewardship','signals':['trust','trustee','beneficiary','inheritance','estate planning','estate of','my will','write a will','last will','living will','probate','donor restrictions','charitable fund','restricted donation'],
 'terms':['trust','trustee','beneficiary','fiduciary','probate','accounting'],'chapters':['501C','524','507'],'help':['probate-and-mental-health'],'forms':['probate','guardianship-conservatorship'],
 'questions':{'existing':Q('Is there an existing signed trust instrument, will or estate proceeding?',.04),'account':Q('Is the issue how existing money or property is being managed?',.08),'create':Q('Is your main goal to plan a new instrument rather than contest an existing one?',.06)},
 'variants':[V('Existing instrument or estate','Obtain the actual instrument, amendments and appointments; determine actual authority and applicable procedure with qualified review.',existing='yes'),V('Stewardship / accounting research','Identify assets, legal owner, requester’s capacity, instrument terms and actual records; review duties and information rights.',account='yes'),V('Planning a possible new instrument','Use the Covenant discussion memorandum to organize proposed terms, title and duties. Have suitable counsel review formalities, tax and creditor questions.',create='yes',existing='no'),V('Status unresolved','Identify what document, property or existing role is at issue before assuming a trust or inheritance right.',existing='unknown',account='unknown',create='unknown')]},
 'business':{'title':'Business, nonprofit, cooperative or organization','domain':'stewardship','signals':['business formation','start a business','cooperative','coop','co-op','nonprofit','bylaws','board resolution','incorporate','articles of incorporation','charter','board approval'],
 'terms':['cooperative','articles','bylaws','governance','authority','registration'],'chapters':['308B','302A','317A','325L'],'help':['civil'],'forms':['civil'],
 'questions':{'existing':Q('Is there already a registered entity with governing documents?',.04),'authority':Q('Is someone’s authority to make a decision or sign the main question?',.08),'new':Q('Are you comparing forms for a new organization?',.07)},
 'variants':[V('Existing entity and governance','Get official registry information and the current articles, bylaws and resolutions. Trace authority, approvals and accountability.',existing='yes'),V('Specific delegated power','Identify the actual actor, role, action, resource and governing approval. Use the Covenant clause review for the proposed grant.',authority='yes'),V('Compare formation options','Write down mission, membership, activities, finances and constraints. Research actual entity options with appropriate professional help before filing.',new='yes'),V('Organizational context unresolved','Distinguish informal project, host arrangement and registered entity; verify status and intent before choosing forms.',existing='unknown',authority='unknown',new='unknown')]},
 'records':{'title':'Government records, agency notices or correction','domain':'evidence','signals':['public records','government records','agency denied','record correction','request records','data request','foia','agency notice','government data','records request','case records'],
 'terms':['government data','data practices','access','record correction','notice'],'chapters':['13','595'],'help':['court-records','civil'],'forms':['civil','subpoena'],
 'questions':{'court':Q('Are these court case records rather than agency records?',.05),'denial':Q('Has a specific agency provided a written denial or decision?',.07),'correction':Q('Do you want a specific factual record corrected rather than just access?',.08)},
 'variants':[V('Court case records','Identify court and record type, then consult official access instructions and restrictions.',court='yes'),V('Agency response or denial','Preserve the exact request, response and receipt dates. Identify the agency and governing access/review process.',denial='yes'),V('Specific record-correction research','Identify the exact record, statement, factual discrepancy and original evidence. Distinguish an inaccurate fact from an attributed allegation.',correction='yes'),V('Access to records research','Identify the record holder, requested record, jurisdiction, and source of access restrictions; check official public guidance.',court='unknown',denial='unknown',correction='unknown')]},
 'work':{'title':'Work, pay, employment or workplace injury','domain':'procedure','signals':['employer','unpaid wages','overtime','wages','paycheck','fired','workplace','work injury','workers compensation','employment','boss'],
 'terms':['wages','employment','workers compensation','labor standards'],'chapters':['181','176'],'help':['civil'],'forms':['civil'],
 'questions':{'injury':Q('Does the issue involve a work-related injury or illness?',.04),'pay':Q('Does it mainly concern hours worked, wages or deductions?',.07),'notice':Q('Did you receive a formal notice, denial, or scheduled proceeding?',.05)},
 'variants':[V('Work-related injury process','Preserve injury, work, notice and medical records and identify relevant agency or insurer; seek qualified help promptly.',injury='yes'),V('Pay and hours research','Gather pay statements, hours, agreements and relevant notices. Check the applicable state/federal agency coverage.',pay='yes'),V('Formal notice or denial','Identify the issuer, printed dates, and review instructions. Confirm deadlines independently.',notice='yes'),V('Other employment issue','Clarify the relationship, employer location and documents; check proper labor or other legal resources.',injury='unknown',pay='unknown',notice='unknown')]},
 'digital':{'title':'Digital records, deleted files, platform access or evidence','domain':'digital','signals':['account suspended','account suspension','deleted messages','missing files','digital records','screenshots','platform','locked my account','metadata','logs','texts deleted','evidence'],
 'terms':['authentication','preservation','contract','records','access'],'chapters':['595','13','325L'],'help':['court-records','civil'],'forms':['subpoena','civil'],
 'questions':{'account':Q('Is the main issue loss of access to a platform or account?',.06),'original':Q('Is an original file, export or device still available?',.05),'proceeding':Q('Is there a live proceeding, preservation notice or request for records?',.03)},
 'variants':[V('Platform access and terms research','Preserve existing copies and actual notices; identify terms version, account holder and available official support or export tools.',account='yes'),V('Evidence custody research','Preserve originals and work on copies. Record source, acquisition and history; a hash does not establish underlying truth.',original='yes'),V('Existing proceeding or preservation issue','Seek prompt procedural/legal review of actual preservation obligations and orders. Do not delete or alter source material.',proceeding='yes'),V('Digital source unresolved','Inventory available copies and record gaps privately. Avoid guessing about deletion, access rights or admissibility.',account='unknown',original='unknown',proceeding='unknown')]},
 'protection':{'title':'Safety, restraining or protective order / contact restrictions','domain':'procedure','signals':['protective order','restraining order','order for protection','no contact order','danco','domestic abuse','harassment restraining','threatened','in danger','abuse'],
 'terms':['protective order','contact restrictions','domestic abuse','harassment'],'chapters':['518B','609'],'help':['family','criminal'],'forms':['domestic-abuse','protective-orders','harassment'],
 'questions':{'order':Q('Is there a current order or condition restricting contact or conduct?',.04),'notice':Q('Have court papers or a hearing date been issued?',.07)},
 'variants':[V('Current restriction: read complete order','Obtain and review the entire operative order and amendments with qualified help. Do not contact a restricted person directly or through someone else.',order='yes'),V('Court papers or hearing','Read actual notice and orders; seek prompt legal and safety assistance as appropriate.',notice='yes'),V('Safety and protection information','If there is immediate danger, use local emergency services. Seek qualified legal or advocacy help for safe options; do not wait on software.',order='unknown',notice='unknown')]},
 'other':{'title':'Something else / I am not sure','domain':None,'signals':[],
 'terms':['legal information','court procedure','official sources'],'chapters':[],'help':['resources','filing-a-case'],'forms':[],
 'questions':{'papers':Q('Is there an actual notice, order, or court or agency paper to identify?',.05)},
 'variants':[V('Identify the paper and institution','Read the exact title and issuer; note any written dates. Seek appropriate procedural information.',papers='yes'),V('Describe the desired result','State what you would like to happen and which place or institution is involved; find qualified help if needed.',papers='no'),V('Unknown legal route','Choose the closest relationship or institution, or consult a law librarian or local legal professional.',papers='unknown')]}
}
JUR={'unknown':'Not sure / several jurisdictions','MN':'Minnesota (state)','NM':'New Mexico (state)','WI':'Wisconsin (state)','US':'United States (federal)','other':'Another jurisdiction'}
# Official gateways checked 2026-12-27, not individualized advice or live status.
def gateway(title,url,kind):return {'label':title,'url':url,'kind':kind,'checked':'2026-12-27','status':'official navigation pointer; recheck before use'}
GATE={
'MN':[gateway('Minnesota Judicial Branch help topics','https://mncourts.gov/help-topic-sections','Court procedure'),gateway('Minnesota Self-Help Centers','https://mncourts.gov/help-topics/self-help-centers','Human procedural help'),gateway('Minnesota State Law Library','https://mn.gov/law-library/','Research help'),gateway('Minnesota Revisor statutes','https://www.revisor.mn.gov/statutes/','Law'),gateway('Minnesota court rules','https://www.revisor.mn.gov/court_rules/','Court rules'),gateway('Court form categories','https://mncourts.gov/getforms','Forms')],
'NM':[gateway('New Mexico Courts self-representation information','https://selfrepresentation.nmcourts.gov/representing-yourself-in-court/','Human procedural help'),gateway('New Mexico court finder','https://nmcourts.gov/search-for-your-court/','Court directory'),gateway('New Mexico Access to Justice research and legal help','https://accesstojustice.nmcourts.gov/resources/if-you-are-representing-yourself/','Law, rules and human help'),gateway('New Mexico Courts Guide & File','https://nmcourts.gov/resources/guide-file-court-documents/','Forms and procedure')],
'WI':[gateway('Wisconsin courts self-help law center','https://www.wicourts.gov/services/public/selfhelp/','Human procedural help'),gateway('Wisconsin Legislature statutes resources','https://legis.wisconsin.gov/LRB/nav/wisconsin-stautes/','Law'),gateway('Wisconsin administrative code resources','https://legis.wisconsin.gov/lrb/nav/administrative-code/','Agency rules')],
'US':[gateway('U.S. Courts contact and federal court finder','https://www.uscourts.gov/contact-us','Court directory'),gateway('U.S. Courts filing FAQs','https://www.uscourts.gov/faqs-filing-a-case','Procedure'),gateway('Federal court forms','https://www.uscourts.gov/forms-rules/forms','Forms'),gateway('United States Code search','https://uscode.house.gov/search/usc01.shtml','Law')],
'other':[],'unknown':[]}
SPECIAL={'work':[gateway('MN Department of Labor and Industry worker rights','https://www.dli.mn.gov/workers/worker-rights-and-protection/job-rights-protections','Agency help'),gateway('MN workers compensation general information','https://www.dli.mn.gov/business/workers-compensation/work-comp-benefits-general-information','Agency help')],
'business':[gateway('MN Secretary of State business forms and fees','https://www.sos.mn.gov/business-liens/business-forms-fees/','Registration information'),gateway('MN cooperative forms index','https://www.sos.mn.gov/business-liens/business-forms-fees/minnesota-cooperative-forms/','Registration information')],
'records':[gateway('MN Data Practices Office','https://mn.gov/admin/data-practices/','Agency guidance')]}
GLOSS={'summons':'A document notifying a person of a legal proceeding or required appearance; check the actual notice and governing rules.','complaint':'A document setting out allegations and requested relief, not a finding that allegations are true.','motion':'A request asking a court to take a particular action in a case.','order':'A court’s direction or decision; read the complete operative document and amendments.','judgment':'A court’s formal decision; consequences and review procedures depend on the court and law.','jurisdiction':'A tribunal’s or institution’s legal power to hear or decide a matter; not established by geography alone.','service of process':'Delivery of legal papers through the procedures applicable to the case, not merely any notice.','affidavit':'A statement made under oath or affirmation, not automatically proof its contents are true.','statute':'A law enacted by a legislature; check the applicable version and effective dates.','rule':'A procedural or regulatory requirement; check the issuing authority, forum and version.','case law':'Court decisions interpreting or applying law; authority and later treatment matter.','form':'A document template to assist with procedure; a title alone does not establish that it fits your case.'}
def classify(text):
    text=bounded(text,2500);n=norm(text)
    if not text:return {'suggestions':[],'urgent_cues':[],'restriction_cues':[],'status':'CHOOSE_TOPIC'}
    urgent=[x for x in ['served','summons','subpoena','court tomorrow','hearing tomorrow','hearing today','deadline','eviction notice','eviction papers','immediate danger','threatened','arrested','court date','hearing notice','notice of hearing','order for protection','protective order','restraining order'] if phrase(n,x)]
    restricted=[x for x in ['no contact','no-contact','danco','contact restriction','restraining order','protective order','order for protection'] if phrase(n,x)]
    if any(phrase(n,x) for x in ['song','lyrics','music','riff']) and not any(phrase(n,x) for x in ['court','contract','law','legal','copyright','license','lawsuit']):
        return {'suggestions':[],'urgent_cues':urgent,'restriction_cues':restricted,'status':'NO_CLEAR_LEGAL_CONTEXT'}
    scored=[]
    for k,r in ROUTES.items():
        hits=[v for v in r['signals'] if phrase(n,v)]
        if hits:scored.append({'id':k,'title':r['title'],'matched_phrases':hits,'score':sum(min(4,len(v.split())) for v in hits)})
    scored.sort(key=lambda x:(-x['score'],x['id']))
    return {'suggestions':scored[:4],'urgent_cues':urgent,'restriction_cues':restricted,'status':'CHOOSE_TOPIC' if scored else 'NO_CLEAR_LEGAL_CONTEXT'}
def tokenize(s):return [w.rstrip('s') for w in re.findall(r"[a-z0-9]+",norm(s)) if len(w)>2 and w not in {'the','and','for','not','with','this','that','what','how','can','could','would','some','about','have','want','need','are','has','from','into'}]
def search(query,route='other',jurisdiction='MN',include_inactive=False,limit=12):
    if jurisdiction!='MN':return {'rows':[],'status':'NO_OFFLINE_HEADING_INDEX_FOR_SELECTED_JURISDICTION','boundary':'Use the selected jurisdiction’s official gateway. Minnesota headings are not substituted.'}
    query=bounded(query,600);r=ROUTES.get(route,ROUTES['other']);data=check_pins()['rows'];toks=set(tokenize(query));route_terms=set(tokenize(' '.join(r['terms'])));ranked=[]
    exact=re.fullmatch(r'(?:Minn\.?\s+Stat\.?\s*§?\s*)?([0-9]+[A-Z]?\.[0-9]+(?:-[0-9]+)?[A-Z]?)',query,re.I)
    for x in data:
        if exact:
            if x.get('section','').casefold()==exact.group(1).casefold():ranked.append((100,x))
            continue
        if x['status']=='inactive-heading' and not include_inactive:continue
        heading=set(tokenize(x['title']));hits=toks&heading
        guided=route_terms&heading
        relevant=x.get('chapter') in r['chapters'] or any(x['id'].endswith(y) for y in r['help']+r['forms'])
        if toks and not hits and not (relevant and guided):continue
        if not toks and not relevant:continue
        value=4*len(hits)+1.2*len(guided)+ (3 if relevant else 0) + (2 if x['kind']!='Statute heading' and relevant else 0)
        if query and phrase(x['title'],query):value+=5
        if value>0:ranked.append((value,x))
    ranked.sort(key=lambda v:(-v[0],v[1]['id']))
    return {'rows':[x for _,x in ranked[:limit]],'total_candidates':len(ranked),'status':'HEADING_RESULTS_ONLY','boundary':'Official headings captured 2026-12-27, not verified applicable provisions or approved forms.'}
def paper_type(header):
    header=bounded(header,350)
    cues=[x for x in ['notice of hearing','summons','complaint','petition','subpoena','judgment','order','motion','affidavit','notice of appeal','notice to vacate','agency determination'] if phrase(header,x)]
    return {'cues':cues,'boundary':'Words visible in header only, not authenticated document classification.'}
def options():
    idx=check_pins();return {'topics':{k:r['title'] for k,r in ROUTES.items()},'jurisdictions':JUR,'index_count':len(idx['rows']),'section_count':sum(r['kind']=='Statute heading' for r in idx['rows']),'form_and_help_count':sum(r['kind'] in ('Court forms category','Court help topic') for r in idx['rows']),'glossary':GLOSS,'boundary':BOUNDARY}
def blank():
    return {'text':'','route':'other','jurisdiction':'unknown','urgent':'unknown','restriction':'unknown','answers':{},'header':'','printed_date':'','received':'','note':'','synthetic':False}
SAMPLES=[
 {'label':'Someone borrowed my tools and will not return them','text':'Someone borrowed my tools and will not return them. I want the tools back.','route':'property','jurisdiction':'MN'},
 {'label':'I received papers and I do not know what they mean','text':'I received court papers and a hearing notice. I do not know what to do.','route':'court','jurisdiction':'MN'},
 {'label':'My landlord says I have to leave','text':'My landlord sent an eviction notice. I am not sure what it means.','route':'housing','jurisdiction':'MN'},
 {'label':'I want to understand a deed','text':'I have a deed for a parcel but am not sure it was recorded.','route':'land','jurisdiction':'MN'},
 {'label':'We want to start a cooperative','text':'Our group wants to start a cooperative and understand bylaws.','route':'business','jurisdiction':'MN'}]
def practice(i):
    if type(i) is not int or i<0 or i>=len(SAMPLES):raise ValueError('Choose a fictional example.')
    s=SAMPLES[i];return {**blank(),**{k:s[k] for k in ('text','route','jurisdiction')},'synthetic':True}
def normalize(raw):
    if not isinstance(raw,dict) or set(raw)!=set(blank()):raise ValueError('Unexpected navigation fields.')
    if raw['route'] not in ROUTES or raw['jurisdiction'] not in JUR or raw['urgent'] not in ('yes','no','unknown') or raw['restriction'] not in ('yes','no','unknown') or type(raw['synthetic']) is not bool:raise ValueError('Choose a topic and reported context.')
    r=ROUTES[raw['route']]
    if not isinstance(raw['answers'],dict) or not set(raw['answers'])<=set(r['questions']) or any(x not in ('yes','no','unknown') for x in raw['answers'].values()):raise ValueError('Unexpected navigation answer.')
    return {**raw,**{k:bounded(raw[k],n) for k,n in [('text',2500),('header',350),('printed_date',250),('received',250),('note',1200)]}}
def plan(raw,pace='balanced'):
    d=normalize(raw);r=ROUTES[d['route']];triage=classify(d['text']);paper=paper_type(d['header'])
    # Conservative navigation only. User answers narrow displayed doors, never establish legal facts.
    candidates=[v for v in r['variants'] if not any(a in ('yes','no') and v['predictions'].get(q) in ('yes','no') and a!=v['predictions'][q] for q,a in d['answers'].items())]
    conflicting=not bool(candidates)
    if conflicting:candidates=r['variants']
    candidates=sorted(candidates,key=lambda v:-sum(a in ('yes','no') and v['predictions'].get(k)==a for k,a in d['answers'].items()))
    unanswered={k:v for k,v in r['questions'].items() if k not in d['answers']}
    M=native('nav_spine',ROOT/'donors/motif/reason_spine.py')
    case={'question':'Which information door would make this legal research easier?','goal':'Choose one low-burden navigation question, not a legal conclusion.','hypotheses':[{'id':'door-'+str(i),'predictions':{k:v['predictions'].get(k,'unknown') for k in unanswered},'plan':v['label']} for i,v in enumerate(candidates)],'tests':[{'id':k,'cost':q['cost']+(0.75 if pace=='fewer' else 1.1 if pace=='none' else 0),'risk':0} for k,q in unanswered.items()],'reports':[]}
    mr=M.analyze(case);p=mr.get('next_probe');qnext={'id':p['id'],'label':unanswered[p['id']]['label'],'basis':'Native MOTIF ranks authored information-door alternatives; answers are reported navigation context only.'} if p and p['id'] in unanswered else None
    # Restriction and time pressure override convenience. No personalized legal facts inferred.
    cautions=[]
    if d['urgent']=='yes' or triage['urgent_cues'] or any(phrase(d['header'],x) for x in ('summons','subpoena','notice of hearing','eviction','order for protection')):
        cautions.append('Possible actual time-sensitive paper or situation. Read the complete notice and orders now; promptly confirm dates and options with appropriate qualified help. Do not wait for this navigator.')
    elif d['urgent']=='unknown':cautions.append('Timing is not established. Check whether a notice, hearing or deadline exists; no absence of a deadline is inferred.')
    if d['restriction']=='yes' or triage['restriction_cues'] or d['route']=='protection':
        cautions.append('If a contact or conduct restriction exists, read the complete operative order and use only authorized channels. Do not contact a restricted person directly or indirectly. For immediate danger, contact local emergency services.')
    if conflicting:cautions.append('Reported answers do not fit one authored navigation path. Keep alternatives open and verify the actual documents.')
    if d['jurisdiction']=='unknown':cautions.append('Jurisdiction not selected. The first useful check is which court, agency, state or property location actually appears in the relevant records.')
    guide=[]
    if d['jurisdiction']=='MN':
        idx=check_pins()['rows']
        # show explicit official category links, not a selection of individual forms
        for k in r['help']:
            hit=next((x for x in idx if x['id']=='mn-help-'+k),None)
            if hit:guide.append(hit)
        for k in r['forms']:
            hit=next((x for x in idx if x['id']=='mn-form-'+k),None)
            if hit:guide.append(hit)
        guide+=SPECIAL.get(d['route'],[])
    guide+=GATE.get(d['jurisdiction'],[])
    idxresult=search(d['text'],d['route'],d['jurisdiction'],False,8)
    facts={}
    if d['route']=='family':
        if d['answers'].get('order') in ('yes','no'):facts['parenting_order_exists']=d['answers']['order']=='yes'
        if d['restriction']=='yes' or triage['restriction_cues']:facts['contact_restriction']=True
    # Older route gates receive only stated navigation context; never verified status.
    lex=native_lex(d['text'],r['domain'],facts) if d['text'] and r['domain'] else {'concepts':[],'routes':[],'authority':'none'}
    if d['jurisdiction']!='MN' or d['route'] not in ('family','property','land','trust','business','digital'):lex['routes']=[]
    Mch=native('nav_mechanism',ROOT/'donors/covenant-030/living/mechanism/scripts/mechanism.py')
    # Model a research checklist, never a substantive action. Every fact remains unverified.
    checklist=[('forum','Identify actual jurisdiction, forum or responsible institution',d['jurisdiction']!='unknown'),('document','Read complete governing paper/instrument and actual orders',bool(d['header'])),('dates','Confirm operative dates and any deadline independently',bool(d['printed_date'])),('facts','Confirm decisive facts and provenance',bool(d['answers'])),('law','Review applicable primary law, rules, local procedures and treatment',False)]
    facts_model=[{'id':i,'status':'reported' if seen else 'unknown','value':'yes' if seen else 'unknown'} for i,_,seen in checklist]
    card={'id':'orientation','requires':[x[0] for x in checklist],'actor':'Person seeking navigation','capacity':'Not established','authority':'Not established','res':'Local research plan','trigger':'User selects information door','instrument':'Navigation worksheet only','forum':JUR[d['jurisdiction']],'consequence':'Prepare questions and source pointers; no legal action','countercase':'Wrong forum, dates, authority or facts could change path','falsifier':'A missing or conflicting prerequisite requires clarification'}
    mech=Mch.evaluate({'jurisdiction':JUR[d['jurisdiction']],'as_of':dt.date.today().isoformat(),'synthetic':d['synthetic'],'urgency':'imminent' if d['urgent']=='yes' or triage['urgent_cues'] else 'unknown' if d['urgent']=='unknown' else 'ordinary','facts':facts_model,'mechanisms':[card]})
    safety_gate=bool(d['restriction']=='yes' or triage['restriction_cues'] or d['route']=='protection')
    urgent_gate=bool(d['urgent']=='yes' or triage['urgent_cues'] or any(phrase(d['header'],x) for x in ('summons','subpoena','notice of hearing','eviction','order for protection')))
    safe_next=(next((x for x in cautions if x.startswith('If a contact')),cautions[0]) if safety_gate else cautions[0] if urgent_gate else 'Identify the actual court, agency or property jurisdiction on the relevant record before narrowing sources.' if d['jurisdiction']=='unknown' else candidates[0]['next'] if candidates else 'Choose a topic to continue.')
    res={'schema':'static-workshop.legal-navigator/v1','input':d,'topic':r['title'],'triage':triage,'paper':paper,'cautions':cautions,'next_useful_step':safe_next,'possible_doors':[{'label':x['label'],'next':x['next']} for x in candidates],'all_doors':[{'label':x['label'],'next':x['next']} for x in r['variants']],'next_question':qnext,'motif':mr,'native_mechanism':mech,'checklist':[{'id':i,'question':q,'status':'reported information; verify' if seen else 'unknown'} for i,q,seen in checklist],'research_terms':r['terms'],'source_navigation':guide,'heading_results':idxresult,'historic_router':lex,'boundary':BOUNDARY,'legal_reliance':False,'execution_authorized':False}
    return {**res,'receipt_sha256':digest(res)}
def memo(r):
    d=r['input'];lines=['LEGAL NAVIGATION WORKSHEET — NOT A COURT FILING OR LEGAL OPINION','Fictional practice' if d['synthetic'] else 'Reported information — not independently verified','Topic: '+r['topic'],'Jurisdiction selected: '+JUR[d['jurisdiction']],'','In my words: '+(d['text'] or 'Not yet entered'),'Document heading as written: '+(d['header'] or 'Unknown'),'Date printed on document (not a calculated deadline): '+(d['printed_date'] or 'Unknown'),'Date received as reported: '+(d['received'] or 'Unknown'),'Notes: '+d['note'],'','Next useful move: '+r['next_useful_step'],'','Cautions: ',*r['cautions'],'','Information doors:']
    lines += [v['label']+': '+v['next'] for v in r['possible_doors']]
    lines += ['','Questions to bring to qualified help:',*[x['question']+' · '+x['status'] for x in r['checklist']],'','Official source pointers (not selected forms):',*[s['label']+' — '+s['url'] for s in r['source_navigation']],'','Search terms: '+', '.join(r['research_terms']),'Receipt: '+r['receipt_sha256'],BOUNDARY]
    return '\n'.join(lines)+'\n'
def dispatch(op,args,pace='balanced'):
    if op=='options':return options()
    if op=='blank':return blank()
    if op=='classify':return classify(args.get('text',''))
    if op=='practice':return practice(args.get('index'))
    if op=='search':return search(args.get('query',''),args.get('route','other'),args.get('jurisdiction','MN'),args.get('include_inactive') is True)
    if op=='plan':return plan(args.get('worksheet'),pace)
    if op=='export':
        r=plan(args.get('worksheet'),pace)
        if r['receipt_sha256']!=args.get('receipt_sha256'):raise ValueError('Worksheet changed; review again.')
        t=memo(r);return {'memo':t,'docx':b64encode(docx(t)).decode(),'receipt':r}
    if op=='examples':return [{'label':x['label']} for x in SAMPLES]
    raise ValueError('Unknown navigator operation.')
