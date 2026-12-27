"""031 Evidence Bench: exact official-source snapshots and competing readings.

Only quoted-text existence can be positively verified. Never current law, authority to act,
authenticity of a user-provided file, or correctness of any interpretation.
"""
from __future__ import annotations
import base64,copy,datetime as dt,hashlib,importlib.util,json,re,subprocess,tempfile,shutil
from pathlib import Path
from urllib.parse import urlsplit
from covenant_desk import canonical,digest,bounded,docx
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'authority-031'; DONOR=ROOT/'donors/covenant-031'
SCHEMA='static-workshop.covenant-hearing/v1'
SOURCE_INDEX_SHA='3af2b2141be7532f0f11afbc23933908451564e023020806b18d22ba886e9a58'
DONOR_INDEX_SHA='751510c8a904a7750d643987d98b20efc10c89f5fc75b9ad136a98aa5f495159'
LIMIT='Research review only. Matching quotation is not legal applicability, currentness, enforceability, factual truth, or permission to act.'
PUBLISHER='Minnesota Revisor of Statutes'; MN='Minnesota, United States'
SECTION=re.compile(r'[0-9]{1,4}[A-Z]?\.[0-9]{1,5}[A-Z]?\Z')
CITE=re.compile(r'(?:(?:Minn(?:esota)?\.?\s+Stat(?:utes)?\.?\s*)?§?\s*)?([0-9]{1,4}[A-Z]?\.[0-9]{1,5}[A-Z]?)\s*(?:\(([a-z])\))?\s*\Z',re.I)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def today():return dt.datetime.now(dt.timezone.utc).date().isoformat()
def date(v):
    if not isinstance(v,str) or dt.date.fromisoformat(v).isoformat()!=v:raise ValueError('Use a real YYYY-MM-DD date.')
    return v
def norm(s):return ' '.join(s.replace('\u200b','').replace('\ufeff','').split())
def valid_locator(year,section):
    if type(year) is not int or not 1900<=year<=2100 or not isinstance(section,str) or not SECTION.fullmatch(section):raise ValueError('Use a Minnesota statute section and explicit edition year.')
    return f'https://www.revisor.mn.gov/statutes/{year}/cite/{section}/pdf'
def parse_statute(text,year,section):
    valid_locator(year,section)
    lines=[]
    for page in text.replace('\u200b','').split('\f'):
        for line in page.splitlines():
            if re.search(r'MINNESOTA STATUTES\s+\d{4}',line) and re.search(r'\d',line):
                if f'MINNESOTA STATUTES {year}' not in norm(line) or section not in line:raise ValueError('PDF page header does not match requested edition and section.')
                continue
            if 'Official Publication of the State of Minnesota' in line or norm(line)=='Revisor of Statutes':continue
            lines.append(line)
    if not re.search(r'MINNESOTA STATUTES\s+'+str(year),text.replace('\u200b','')):raise ValueError('Requested edition header not found.')
    first=next((i for i,x in enumerate(lines) if x.strip()),None)
    if first is None or not lines[first].strip().startswith(section+' '):raise ValueError('Requested section title not found.')
    body=lines[first:]
    history=next((i for i,x in enumerate(body) if re.match(r'^\s*History:',x)),len(body))
    if history==len(body):raise ValueError('Complete statute history marker not found; unsupported source layout.')
    body=body[:history]
    starts=[(i,re.match(r'^\s*\(([a-z])\)\s+',x)) for i,x in enumerate(body)]
    starts=[(i,m.group(1)) for i,m in starts if m]
    out={}
    if starts:
        if len({p for _,p in starts})!=len(starts):raise ValueError('Repeated paragraph labels; unsupported section structure.')
        title=norm(' '.join(body[:starts[0][0]]))
        for j,(i,p) in enumerate(starts):
            end=starts[j+1][0] if j+1<len(starts) else len(body);out[p]=norm(' '.join(body[i:end]))
    else:
        title=norm(body[0]);out['section']=norm(' '.join(body[1:]))
    if not out or any(not v for v in out.values()):raise ValueError('No bounded provision text extracted.')
    return {'title':title,'paragraphs':out}
def extract_pdf(raw):
    if not raw.startswith(b'%PDF-') or len(raw)>2*1024*1024:raise ValueError('Expected a PDF up to 2 MB.')
    binary=shutil.which('pdftotext')
    if not binary:raise ValueError('Local pdftotext required to extract a new PDF; existing snapshots still work.')
    with tempfile.TemporaryDirectory(prefix='covenant-authority-') as d:
        src=Path(d)/'authority.pdf';out=Path(d)/'authority.txt';src.write_bytes(raw)
        try:subprocess.run([binary,'-layout','-enc','UTF-8',str(src),str(out)],check=True,timeout=20,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except (OSError,subprocess.SubprocessError) as e:raise ValueError('PDF text extraction failed.') from e
        if not out.is_file() or out.stat().st_size>400000:raise ValueError('Extracted statutory text exceeds local bound.')
        return out.read_bytes()
def source_record(pdf,raw_text,year,section,retrieved):
    date(retrieved); parsed=parse_statute(raw_text.decode('utf-8'),year,section)
    return {'id':f'mn-{year}-{section}','jurisdiction':MN,'publisher':PUBLISHER,'origin_family':'mn-revisor-statutes','kind':'statute','edition':year,'section':section,'retrieved':retrieved,'url':valid_locator(year,section),'pdf_sha256':sha(pdf),'text_sha256':sha(raw_text),**parsed}
def build_index():
    rows=[]
    for f in sorted(SOURCE.glob('*.pdf')):
        section,year=f.stem.split('-');raw=f.read_bytes();txt=f.with_suffix('.txt').read_bytes()
        r=source_record(raw,txt,int(year),section,'2026-12-27');r.update(pdf=f.name,text=f.with_suffix('.txt').name)
        rows.append(r)
    return {'schema':'static-workshop.authority-snapshots/v1','records':rows,'boundary':LIMIT}
def bundled():
    raw_index=(SOURCE/'source-index.json').read_bytes()
    if sha(raw_index)!=SOURCE_INDEX_SHA:raise ValueError('Official source index pin mismatch.')
    index=json.loads(raw_index)
    if index.get('schema')!='static-workshop.authority-snapshots/v1':raise ValueError('Unknown source index.')
    rows={}
    for r in index['records']:
        pdf=(SOURCE/r['pdf']).resolve();txt=(SOURCE/r['text']).resolve()
        if not pdf.is_relative_to(SOURCE.resolve()) or not txt.is_relative_to(SOURCE.resolve()):raise ValueError('Source pointer escaped the shelf.')
        raw=pdf.read_bytes();t=txt.read_bytes();rebuilt=source_record(raw,t,r['edition'],r['section'],r['retrieved'])
        if any(rebuilt[k]!=r[k] for k in rebuilt):raise ValueError('Source snapshot mismatch; stop and recover pinned bytes.')
        rows[r['id']]={**r,'provenance':'CURATED_OFFICIAL_CAPTURE','pdf_path':'/authority-031/'+r['pdf']}
    return rows
def pin_donors():
    raw=(DONOR/'pins.json').read_bytes()
    if sha(raw)!=DONOR_INDEX_SHA:raise ValueError('Native donor index pin mismatch.')
    m=json.loads(raw)
    for r in m['files']:
        f=(DONOR/r['path']).resolve()
        if not f.is_relative_to(DONOR.resolve()) or sha(f.read_bytes())!=r['sha256']:raise ValueError('Native Covenant donor pin mismatch.')
    return m
def native(name,rel):
    spec=importlib.util.spec_from_file_location(name,DONOR/rel);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def engines():
    pin_donors()
    return native('bench_witness','witness-evidence/scripts/witness.py'),native('bench_elements','lex-vivens/references/recapitulation-004/elements.py'),native('bench_lab','jurisprudence-lab/scripts/lab.py')
def citation(value):
    if not isinstance(value,str) or len(value)>160:raise ValueError('Use a section and paragraph.')
    m=CITE.fullmatch(value.strip())
    if not m:raise ValueError('Use a specific citation such as 325L.07(a).')
    return m.group(1).upper(),(m.group(2).lower() if m.group(2) else 'section')
class Bench:
    def __init__(self):self.imports={}
    def sources(self):return {**bundled(),**self.imports}
    def options(self):
        rows=self.sources();pins=pin_donors()
        return {'sources':[{'id':x['id'],'title':x['title'],'edition':x['edition'],'section':x['section'],'jurisdiction':x['jurisdiction'],'publisher':x['publisher'],'url':x['url'],'retrieved':x['retrieved'],'pdf_sha256':x['pdf_sha256'],'paragraphs':list(x['paragraphs']),'provenance':x['provenance'],'pdf_path':x.get('pdf_path')} for x in rows.values()], 'donor_count':len(pins['files']),'boundary':LIMIT,'review_date':today()}
    def open(self,source_id):
        r=self.sources().get(source_id)
        if not r:raise ValueError('Source not on local shelf.')
        return r
    def import_pdf(self,year,section,data):
        section=bounded(section,20).upper();valid_locator(year,section)
        if not isinstance(data,str) or len(data)>2800000:raise ValueError('Choose a PDF under 2 MB.')
        pdf=base64.b64decode(data,validate=True);txt=extract_pdf(pdf);r=source_record(pdf,txt,year,section,today())
        for existing in bundled().values():
            if existing['pdf_sha256']==r['pdf_sha256']:
                return {'id':existing['id'],'provenance':existing['provenance'],'message':'PDF is byte-identical to the curated official capture.'}
        if len(self.imports)>=8:raise ValueError('Eight imported snapshots allowed per local session; save your receipt and reopen the desk.')
        r['id']='import-'+r['id']+'-'+r['pdf_sha256'][:16];r['provenance']='USER_IMPORTED_PDF_ORIGIN_UNVERIFIED';self.imports[r['id']]=r
        return {'id':r['id'],'provenance':r['provenance'],'message':'PDF bytes and local text extraction checked. Claimed official URL/publisher not independently authenticated by this import.'}
    def import_excerpt(self,title,jurisdiction,edition,locator,url,text):
        title=bounded(title,250);jurisdiction=bounded(jurisdiction,200);locator=bounded(locator,250);url=bounded(url,500);text=bounded(text,28000)
        if not all((title,jurisdiction,locator,text)):raise ValueError('Supply source title, jurisdiction, exact locator and copied source text.')
        if type(edition) is not int or not 1000<=edition<=2100:raise ValueError('Enter the edition year printed on the source; if uncertain, investigate before comparison.')
        if url:
            parsed=urlsplit(url)
            if parsed.scheme not in ('https','http') or not parsed.netloc or parsed.username or parsed.password:raise ValueError('Enter a public source pointer or leave blank. No URL is opened.')
        if len(self.imports)>=8:raise ValueError('Eight imported sources allowed per local session.')
        raw_hash=sha(text.encode('utf-8'));sid='excerpt-'+digest({'title':title,'jurisdiction':jurisdiction,'edition':edition,'locator':locator,'url':url,'text_sha256':raw_hash})[:24]
        r={'id':sid,'jurisdiction':jurisdiction,'publisher':'Unverified supplied source','origin_family':'unverified-local-source','kind':'user excerpt','edition':edition,'section':locator,'retrieved':today(),'url':url or 'supplied local excerpt','pdf_sha256':None,'text_sha256':raw_hash,'title':title,'paragraphs':{'excerpt':norm(text)},'provenance':'USER_PASTED_TEXT_ORIGIN_UNVERIFIED'}
        self.imports[sid]=r
        return {'id':sid,'provenance':r['provenance'],'message':'Exact pasted text retained for this local session. Its publisher, edition, completeness and authority are not verified.'}
    def verify(self,source_id,cite,quote='',event_date='',jurisdiction=MN,reextract=False):
        r=self.open(source_id);quote=bounded(quote,2500)
        if r['kind']=='user excerpt':section=bounded(cite,250);paragraph='excerpt'
        else:section,paragraph=citation(cite)
        if event_date:date(event_date)
        status='HOLD_CITATION_MISMATCH';passage=r['paragraphs'].get(paragraph) if section==r['section'] else None
        if passage:
            if not quote:status='CITATION_LOCATED_QUOTE_MISSING'
            elif norm(quote) in passage:status='EXACT_TEXT_MATCH'
            else:status='QUOTE_NOT_FOUND_IN_CITED_PARAGRAPH'
        same_elsewhere=[p for p,t in r['paragraphs'].items() if norm(quote) and norm(quote) in t and p!=paragraph]
        scope_quote='UNRESOLVED';omitted=[];quote_span=None
        if status=='EXACT_TEXT_MATCH':
            qtext=norm(quote);at=passage.index(qtext);quote_span={'start':at,'end':at+len(qtext),'basis':'normalized cited passage, zero-based code-point offsets'};scope_quote='WHOLE_PASSAGE' if norm(re.sub(r'^\([a-z]\)\s*','',passage))==qtext or passage==qtext else 'PARTIAL_PASSAGE_READ_FULL_CONTEXT'
            if scope_quote!='WHOLE_PASSAGE':
                outside=passage[:at]+' '+passage[at+len(qtext):]
                omitted=sorted(set(x.lower() for x in re.findall(r'\b(?:solely|only|except(?: as)?|unless|other than|subject to|to the extent|if|not|other applicable law)\b',outside,re.I)))

        date_check='EVENT_DATE_UNSPECIFIED' if not event_date else 'EDITION_YEAR_MATCH_ONLY' if int(event_date[:4])==r['edition'] else 'EDITION_EVENT_YEAR_DIFFER'
        scope='JURISDICTION_LABEL_MATCH_ONLY' if jurisdiction.strip().casefold()==r['jurisdiction'].casefold() else 'JURISDICTION_NOT_MATCHED'
        recheck='PINNED_EXTRACTION_AND_PDF_HASH_CHECKED' if r['provenance']=='CURATED_OFFICIAL_CAPTURE' else 'LOCAL_TEXT_ONLY_ORIGIN_UNVERIFIED' if r['kind']=='user excerpt' else 'IMPORTED_PDF_EXTRACTED_LOCAL_ORIGIN_UNVERIFIED'
        if reextract:
            if r['kind']=='user excerpt':recheck='LOCAL_TEXT_ONLY_NO_PDF_TO_REEXTRACT'
            elif not r.get('pdf'):recheck='IMPORTED_ALREADY_REEXTRACTED_ON_INTAKE'
            else:
                extracted=extract_pdf((SOURCE/r['pdf']).read_bytes())
                parsed=parse_statute(extracted.decode('utf-8'),r['edition'],r['section'])
                if parsed['paragraphs']!=r['paragraphs'] or parsed['title']!=r['title']:raise ValueError('Independent extraction differs; do not rely on the match.')
                recheck='FRESH_LOCAL_PDF_EXTRACTION_MATCH'
        result={'source_id':source_id,'citation':cite,'normalized_section':section,'paragraph':paragraph,'quote':quote,'passage':passage,'status':status,'other_matching_paragraphs':same_elsewhere,'quote_scope':scope_quote,'quote_span':quote_span,'omitted_qualifier_cues':omitted,'pdf_sha256':r['pdf_sha256'],'extraction_sha256':r['text_sha256'],'source_url':r['url'],'edition':r['edition'],'retrieved':r['retrieved'],'provenance':r['provenance'],'date_check':date_check,'jurisdiction_check':scope,'source_recheck':recheck,'legal_reliance':False,'boundary':LIMIT}
        return {**result,'quote_receipt_sha256':digest(result)}
    def compare_editions(self,left,right):
        a=self.open(left);b=self.open(right)
        if a['section']!=b['section'] or a['jurisdiction']!=b['jurisdiction'] or a['edition']==b['edition']:raise ValueError('Choose two editions of the same statutory section.')
        rows=[]
        for k in sorted(set(a['paragraphs'])|set(b['paragraphs'])):
            x=a['paragraphs'].get(k);y=b['paragraphs'].get(k)
            rows.append({'paragraph':k,'status':'TEXT_UNCHANGED' if x==y else 'ADDED' if x is None else 'REMOVED' if y is None else 'TEXT_CHANGED','before':x,'after':y})
        same=all(x['status']=='TEXT_UNCHANGED' for x in rows)
        duplicate_witness=None
        if same and all(x['provenance']=='CURATED_OFFICIAL_CAPTURE' for x in (a,b)):
            W,_,_=engines();day=today();events=[]
            rev={'status':'reviewed','reviewer':'local-byte-witness','observed':day,'valid_until':day,'evidence':['Exact normalized provision comparison, not legal review']}
            for i,x in enumerate((a,b),1):
                events.append({'id':'s'+str(i),'date':day,'kind':'source','payload':{'kind':'document','actor':x['publisher'],'origin':x['origin_family'],'content_hash':x['pdf_sha256'],'pointer':x['url'],'observed':x['retrieved'],'parents':[],'custody':[{'from':None,'to':'local source shelf','date':x['retrieved'],'content_hash':x['pdf_sha256'],'evidence':'Pinned source bytes'}],'review':rev}})
            events.append({'id':'c','date':day,'kind':'claim','payload':{'statement':'Same normalized provision, modeled two-independent-origin test only','jurisdiction':a['jurisdiction'],'threshold':2,'requires':[]}})
            for i in (1,2):events.append({'id':'l'+str(i),'date':day,'kind':'link','payload':{'source':'s'+str(i),'claim':'c','direction':'support','rationale':'Identical normalized provision text, but shared declared origin','review':rev}})
            journal=W.seal({'id':'edition-overlap-'+digest([a['id'],b['id']])[:20],'jurisdiction':a['jurisdiction'],'synthetic':True,'events':events})
            duplicate_witness=W.run(journal,day)['claims']['c']
        return {'left':a['id'],'right':b['id'],'left_sha256':a['pdf_sha256'],'right_sha256':b['pdf_sha256'],'same_pdf_bytes':a['pdf_sha256']==b['pdf_sha256'],'same_normalized_provisions':same,'same_declared_publisher_family':a['origin_family']==b['origin_family'],'native_independence_test':duplicate_witness,'rows':rows,'boundary':'Text comparison only. Unchanged wording is not a determination of legal treatment, effective dates, or independent authority.'}
    def practice(self):
        return {'clause':'Proposed clause: any typed name in an electronic message automatically binds both parties.','question':'Does recognition of electronic signatures alone settle formation, consent, intent, attribution and statutory scope?','jurisdiction':MN,'event_date':'2026-12-26','review_date':today(),'synthetic':True,'reading_a':'An otherwise valid signature or contract should not be rejected merely because it is electronic. Could this agreed electronic process be used for an ordinary service agreement?','reading_b':'Electronic form alone does not establish the parties’ agreement, intent, attribution, scope or satisfaction of other law. This proposed automatic-binding language may overstate what the cited rule says.','counter_a':'What if there was no agreement to transact electronically or the instrument is excluded?','counter_b':'What if both parties actually consented, signed with intent, and the transaction is within scope?','facts':['Are both parties within the relevant transaction and jurisdiction?','Did each party agree to transact electronically?','Did the purported signer intend to sign?','Was the record or signature actually that person’s act?','Does a statutory exclusion or other substantive rule apply?','Which law applied on the event date, including later amendments and relevant decisions?'],'graph_anchor':'ID-07','draft_ref':None,'citations':[
         {'source_id':'mn-2026-325L.07','citation':'325L.07(a)','quote':'may not be denied legal effect or enforceability solely because it is in electronic form','direction':'support_a','rationale':'Text distinguishes electronic form from other grounds of invalidity.'},
         {'source_id':'mn-2026-325L.05','citation':'325L.05(b)','quote':'each of which has agreed to conduct transactions by electronic means','direction':'support_b','rationale':'Agreement to use electronic means is a separate scope question.'},
         {'source_id':'mn-2026-325L.02','citation':'325L.02(h)','quote':'with the intent to sign the record','direction':'support_b','rationale':'Definition includes intent; a typed name alone does not prove that intent.'},
         {'source_id':'mn-2026-325L.09','citation':'325L.09(a)','quote':'if it was the act of the person','direction':'support_b','rationale':'Attribution needs evidence of the person’s act.'},
         {'source_id':'mn-2026-325L.03','citation':'325L.03(e)','quote':'does not apply to the creation and execution of wills, codicils, or trusts','direction':'support_b','rationale':'Scope exclusions and exceptions matter; read the complete paragraph, including its trust qualification.'},
         {'source_id':'mn-2026-325L.04','citation':'325L.04','quote':'on or after August 1, 2000','direction':'context','rationale':'Temporal condition is stated; applicability still requires complete event-date law review.'}]}
    def blank(self):
        return {'clause':'','question':'','jurisdiction':'','event_date':'','review_date':today(),'synthetic':False,'reading_a':'','reading_b':'','counter_a':'','counter_b':'','facts':['What decisive facts remain unverified?'],'graph_anchor':'ID-09','draft_ref':None,'citations':[]}
    def normalize(self,raw):
        if not isinstance(raw,dict):raise ValueError('Provide a hearing worksheet.')
        allowed={'clause','question','jurisdiction','event_date','review_date','synthetic','reading_a','reading_b','counter_a','counter_b','facts','graph_anchor','draft_ref','citations'}
        if set(raw)!=allowed or type(raw['synthetic']) is not bool:raise ValueError('Missing or unexpected hearing worksheet fields.')
        d={k:bounded(raw[k],4000 if k=='clause' else 1800) for k in ('clause','question','jurisdiction','event_date','review_date','reading_a','reading_b','counter_a','counter_b','graph_anchor')}
        if not all(d[k] for k in ('clause','question','jurisdiction','reading_a','reading_b','counter_a','counter_b')):raise ValueError('Enter the clause, jurisdiction, question, and both readings with a countercase.')
        if d['reading_a'].casefold()==d['reading_b'].casefold():raise ValueError('Enter two genuinely different proposed readings.')
        if d['event_date']:date(d['event_date'])
        date(d['review_date'])
        if d['review_date']>today():raise ValueError('Review date cannot be in the future.')
        if d['graph_anchor'] not in ('ID-07','ID-09','OW-03','OW-05'):raise ValueError('Choose a bounded discovery anchor.')
        if not isinstance(raw['facts'],list) or not 1<=len(raw['facts'])<=12:raise ValueError('Provide 1–12 decisive factual questions.')
        d['facts']=[bounded(x,500) for x in raw['facts']]
        if any(not x for x in d['facts']):raise ValueError('Fact questions cannot be blank.')
        if not isinstance(raw['citations'],list) or len(raw['citations'])>10:raise ValueError('Use up to ten cited passages.')
        d['citations']=[]
        for x in raw['citations']:
            if not isinstance(x,dict) or set(x)!={'source_id','citation','quote','direction','rationale'}:raise ValueError('Malformed citation entry.')
            row={k:bounded(v,2500 if k=='quote' else 1000) for k,v in x.items()}
            if row['direction'] not in ('support_a','support_b','refute_a','refute_b','context') or not row['rationale']:raise ValueError('Label the proposed reading and give a rationale.')
            d['citations'].append(row)
        ref=raw['draft_ref']
        if ref is not None:
            if not isinstance(ref,dict) or set(ref)!={'receipt_sha256','clause_id','clause_sha256'} or any(not isinstance(ref.get(k),str) or not re.fullmatch(r'[a-f0-9]{64}',ref[k]) for k in ('receipt_sha256','clause_sha256')) or not re.fullmatch(r'C\d{2}',str(ref.get('clause_id'))) or ref['clause_sha256']!=sha(d['clause'].encode('utf-8')):raise ValueError('Clause text no longer matches the draft reference. Remove pointer before reviewing edited wording.')
        d['draft_ref']=ref
        d['synthetic']=raw['synthetic'];return d
    def hearing(self,raw):
        d=self.normalize(raw);W,E,L=engines();review_day=d['review_date'];sources=self.sources()
        quote_receipts=[self.verify(x['source_id'],x['citation'],x['quote'],d['event_date'],d['jurisdiction']) for x in d['citations']]
        events=[];source_ids={}
        def event(i,k,p):events.append({'id':i,'date':review_day,'kind':k,'payload':p})
        def reviewed(status='reported',evidence=()):
            return {'status':status,'reviewer':'local-byte-witness' if status=='reviewed' else 'proposed-reading-not-independently-reviewed','observed':review_day,'valid_until':review_day,'evidence':list(evidence)}
        for q in quote_receipts:
            s=sources[q['source_id']]
            if s['retrieved']>review_day:raise ValueError('This review predates the source capture. Start a new review.')
            if s['id'] in source_ids:continue
            sid='source-'+str(len(source_ids)+1);source_ids[s['id']]=sid
            curated=s['provenance']=='CURATED_OFFICIAL_CAPTURE'
            event(sid,'source',{'kind':'document','actor':PUBLISHER if curated else 'unverified local importer','origin':s['origin_family'] if curated else 'unverified-local-source','content_hash':(s['pdf_sha256'] or s['text_sha256']),'pointer':s['url']+' · edition '+str(s['edition']),'observed':s['retrieved'],'parents':[],'custody':[{'from':None,'to':'local authority shelf','date':s['retrieved'],'content_hash':(s['pdf_sha256'] or s['text_sha256']),'evidence':'Locally retained source artifact SHA256 verified when imported or re-opened; not a legal chain certification'}],'review':reviewed('reviewed' if curated else 'reported',['Pinned raw PDF and extraction hash rechecked; review is narrowly byte existence, not legal authority'])})
        for name in ('a','b'):
            event('reading-'+name,'claim',{'statement':d['reading_'+name],'jurisdiction':d['jurisdiction'],'threshold':1,'requires':[]})
        literal_ids=[];element_evidence=[]
        for i,(x,q) in enumerate(zip(d['citations'],quote_receipts),1):
            cid='literal-'+str(i);literal_ids.append(cid)
            event(cid,'claim',{'statement':'Exact quotation exists in cited passage of '+q['source_id']+': '+(q['quote'] or '(missing quotation)'),'jurisdiction':d['jurisdiction'],'threshold':1,'requires':[]})
            match=q['status']=='EXACT_TEXT_MATCH'
            curated=q['provenance']=='CURATED_OFFICIAL_CAPTURE'
            if match:
                event('literal-link-'+str(i),'link',{'source':source_ids[q['source_id']],'claim':cid,'direction':'support','rationale':'Bounded exact normalized substring match in selected edition and paragraph; not legal inference.','review':reviewed('reviewed' if curated else 'reported',[q['quote_receipt_sha256']])})
            if x['direction']!='context':
                stance,name=x['direction'].split('_')
                # Even an exact source quote never promotes a legal interpretation as reviewed.
                event('reading-link-'+str(i),'link',{'source':source_ids[q['source_id']],'claim':'reading-'+name,'direction':stance,'rationale':x['rationale']+'; exact quote status '+q['status']+'; unresolved legal applicability','review':reviewed('reported',[q['quote_receipt_sha256']])})
                element_evidence.append({'id':'e'+str(i),'source':q['source_id']+' '+q['citation']+' '+q['quote_receipt_sha256'],'grade':'document_text' if match else 'source_locator','stance':('supports' if stance=='support' else 'contradicts') if match else 'context','element':'reading-'+name})
        # Saved narrow literal review and broader interpretation remain distinct decisions.
        if literal_ids:event('literal-review','decision',{'label':'Literal citation review only','requires':literal_ids,'binding':None})
        event('hearing-review','decision',{'label':'Hearing is research only','requires':['reading-a','reading-b'],'binding':None})
        journal=W.seal({'id':'hearing-'+digest(d)[:24],'jurisdiction':d['jurisdiction'],'synthetic':d['synthetic'],'events':events})
        witness=W.run(journal,review_day)
        if witness['status']=='BLOCKED':raise ValueError('Native evidence witness rejected the worksheet: '+witness.get('reason',''))
        requirements=[{'id':'reading-'+n,'question':d['reading_'+n],'authority':'Proposed reading only; primary authority and applicability require review','next_check':d['counter_'+n]} for n in ('a','b')]+[{'id':'fact-'+str(i),'question':v,'authority':'Independent fact and applicable-law check required','next_check':'Obtain and review actual evidence; do not infer from the quote.'} for i,v in enumerate(d['facts'],1)]
        elements=E.run({'elements':requirements,'routes':[{'id':'hearing','requires':[x['id'] for x in requirements],'authority':'No established legal conclusion','next':'Independent evidence and legal review.'}]},element_evidence)
        lab_input={'mode':'hearing','question':d['question'],'jurisdiction':d['jurisdiction'],'as_of':review_day,'synthetic':d['synthetic'],'graph_ids':[d['graph_anchor']],
            'facts':[{'text':v,'status':'missing'} for v in d['facts']],
            'claims':[{'id':'reading-'+n,'text':d['reading_'+n],'status':'hypothesis','counterargument':d['counter_'+n]} for n in ('a','b')],
            'positions':[{'side':'proponent','argument':d['reading_a'],'claim_ids':['reading-a']},{'side':'opponent','argument':d['reading_b'],'claim_ids':['reading-b']}],
            'thresholds':[{'issue':i,'status':'unknown'} for i in ('jurisdiction','operative law and date','actual capacity and assent','source treatment and adverse authority','available remedy')],
            'dispositive_facts':d['facts']}
        hearing=L.check(lab_input)
        result={'schema':SCHEMA,'input':d,'quote_receipts':quote_receipts,'journal':journal,'native_witness':witness,'native_elements':elements,'native_hearing':hearing,'execution_authorized':False,'legal_reliance':False,'boundary':LIMIT}
        return {**result,'receipt_sha256':digest(result)}
    def report_text(self,r):
        d=r['input'];lines=['EVIDENCE BENCH — RESEARCH MEMORANDUM — NOT A LEGAL OPINION','FICTIONAL FACT PATTERN' if d['synthetic'] else 'REPORTED / UNVERIFIED FACT PATTERN','Jurisdiction for review: '+d['jurisdiction'],'Event date: '+(d['event_date'] or 'UNKNOWN'),'Review date: '+d['review_date'],'','Clause: '+d['clause'],'Question: '+d['question'],'','Reading A (proposed): '+d['reading_a'],'Strongest challenge to A: '+d['counter_a'],'','Reading B (proposed): '+d['reading_b'],'Strongest challenge to B: '+d['counter_b'],'','Quoted source ledger (full quotes, offsets and source receipts in JSON)']
        if d['draft_ref']:lines.append('Draft pointer (text-bound, not authority): '+d['draft_ref']['clause_id']+' · '+d['draft_ref']['receipt_sha256'])
        for i,q in enumerate(r['quote_receipts'],1):
            x=d['citations'][i-1];quote=q['quote']
            if len(quote)>420:quote=quote[:420]+' [excerpt shortened in this memo; exact complete quote in JSON]'
            lines.extend([str(i)+'. '+q['citation']+' · edition '+str(q['edition'])+' · '+q['status'],'Source: '+q['source_url'],'PDF hash: '+(q['pdf_sha256'] or 'Not a PDF; supplied text SHA256 '+q['extraction_sha256']),'Words: '+quote,'Context: '+q['quote_scope']+'; '+q['date_check']+'; '+q['jurisdiction_check'],'Qualifier cues outside quote: '+(', '.join(q['omitted_qualifier_cues']) or 'None detected by bounded pattern check'),'Proposed stance: '+x['direction']+'; '+x['rationale'][:250],''])
        lines.extend(['Unverified decisive facts:',*[f'- {x}' for x in d['facts']],'','Native WITNESS status: '+r['native_witness']['status'],'Reading A: '+r['native_witness']['claims']['reading-a']['state'],'Reading B: '+r['native_witness']['claims']['reading-b']['state'],'Receipt SHA256: '+r['receipt_sha256'],LIMIT,'No legal reliance or execution authorized.'])
        return '\n'.join(lines)+'\n'
    def project(self,r):
        body={'schema':'static-workshop.covenant-hearing-project/v1','input':r['input'],'receipt_sha256':r['receipt_sha256'],'witness_head':r['native_witness']['head']}
        return {**body,'id':digest(body)}
    def reopen(self,p):
        if not isinstance(p,dict):raise ValueError('Choose a hearing project.')
        body={k:v for k,v in p.items() if k!='id'}
        if p.get('id')!=digest(body) or p.get('schema')!='static-workshop.covenant-hearing-project/v1':raise ValueError('Hearing project checksum mismatch.')
        r=self.hearing(p['input'])
        if r['receipt_sha256']!=p['receipt_sha256'] or r['native_witness']['head']!=p['witness_head']:raise ValueError('Original hearing changed; do not reuse its receipt.')
        return r
    def challenge(self,project,target,reason):
        r=self.reopen(project);reason=bounded(reason,1200)
        if not reason:raise ValueError('State the concern with this source or quote.')
        if not isinstance(target,str) or target not in {e['id'] for e in r['journal']['events'] if e['kind'] in ('source','link')}:raise ValueError('Select an existing source or link.')
        W,_,_=engines();old=r['journal'];j=copy.deepcopy(old);day=today()
        j['events'].append({'id':'challenge-1','date':day,'kind':'challenge','payload':{'target':target,'replacement':None,'reason':reason,'reviewer':'local-user-raised-concern','evidence':['Owner-entered local challenge; not independent factual proof']}})
        # Seal only the appended event, never replace accepted history hashes.
        ev=j['events'][-1];ev['prev_hash']=old['events'][-1]['hash'];ev['hash']=W.digest(ev)
        if j['events'][:-1]!=old['events']:raise ValueError('Prior journal bytes changed.')
        out=W.run(j,day)
        if out['status']=='BLOCKED':raise ValueError('Native witness rejected challenge: '+out.get('reason',''))
        return {'schema':'static-workshop.covenant-challenge/v1','previous_receipt_sha256':r['receipt_sha256'],'previous_head':r['native_witness']['head'],'target':target,'reason':reason,'journal':j,'witness':out,'execution_authorized':False,'boundary':'Challenge retained, prior receipt unchanged. Reopen affected decisions; no ruling.'}
    def dispatch(self,op,args):
        if op=='options':return self.options()
        if op=='source':return self.open(args.get('source_id'))
        if op=='import_pdf':return self.import_pdf(args.get('year'),args.get('section'),args.get('data'))
        if op=='import_excerpt':return self.import_excerpt(args.get('title'),args.get('jurisdiction'),args.get('edition'),args.get('locator'),args.get('url',''),args.get('text'))
        if op=='verify':return self.verify(args.get('source_id'),args.get('citation'),args.get('quote',''),args.get('event_date',''),args.get('jurisdiction',MN),args.get('reextract') is True)
        if op=='practice':return self.practice()
        if op=='compare_editions':return self.compare_editions(args.get('left'),args.get('right'))
        if op=='blank':return self.blank()
        if op=='hearing':return self.hearing(args.get('worksheet'))
        if op=='export':
            r=self.hearing(args.get('worksheet'))
            if r['receipt_sha256']!=args.get('receipt_sha256'):raise ValueError('Worksheet changed. Review again.')
            report=self.report_text(r)
            return {'project':self.project(r),'receipt':r,'report_text':report,'report_docx_base64':base64.b64encode(docx(report)).decode() if len(report)<=28000 else None}
        if op=='reopen':return self.reopen(args.get('project'))
        if op=='challenge':
            if args.get('confirmed') is not True:raise ValueError('Confirm keeping the concern in a new receipt.')
            return self.challenge(args.get('project'),args.get('target'),args.get('reason'))
        raise ValueError('Unknown evidence bench operation.')
