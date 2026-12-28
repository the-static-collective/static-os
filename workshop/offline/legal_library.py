"""034 — metadata-only capture and independent official heading checks.
No network calls, credentials, provider access, automated retrieval, or legal treatment assertions.
"""
from html.parser import HTMLParser
from pathlib import Path
import hashlib,re,json
import legal_study as study
from covenant_desk import bounded,digest
from legal_navigator import check_pins,tokenize
ROOT=Path(__file__).resolve().parent
INDEX=ROOT/'library-index-034'
WI_BASE='https://docs.legis.wisconsin.gov'
PROVIDERS={
 'Westlaw': {'url':'https://www.hclawlib.org/law-library-news/2023/January/Westlaw-Patron-Access','help':'Use the library’s own login; register/validate OnePass if required. Only use permitted features. Sign off promptly; the library has two simultaneous remote seats. Copy a citation or use Copy with Reference if your patron interface offers it; paste only source references you may retain. Check KeyCite if available.'},
 'NMOneSource': {'url':'https://nmonesource.com/nmos/en/nav.do','help':'Official research portal for NM laws, rules and appellate opinions. Choose relevant collection, edition and source. Use the citation shown on the document and save only permitted references. Public site returned HTTP 403 during this build; no text or automatic retrieval was verified.'},
 'LexisNexis': {'url':'https://www.hclawlib.org/online-research/search-databases/legal-databases','help':'Use authorized on-site or remote access where offered. Capture citation and your own notes. Use Shepard’s if available; record the source and date of the check, not a purported automatic validity verdict.'},
 'Public official source': {'url':'https://lawlibrary.nmcourts.gov/resources/new-mexico/','help':'Use the official court, legislature or agency page. A heading or URL is not a full source reading or a treatment check.'},
 'Librarian research lead': {'url':'https://mn.gov/law-library/','help':'Record the named source, location in the communication or report and date; independently retrieve the original authority before relying on it.'}}
DOORS=[
 {'label':'MN State Law Library', 'url':'https://mn.gov/law-library/','scope':'MN · public research directory'},
 {'label':'MN state statutes', 'url':'https://www.revisor.mn.gov/statutes/','scope':'MN · official source'},
 {'label':'WI legislature: current statutes', 'url':WI_BASE+'/statutes/prefaces/toc','scope':'WI · official current collection'},
 {'label':'WI legislature: historic statutes', 'url':WI_BASE+'/archive/law','scope':'WI · historical source lookup; edition must be checked'},
 {'label':'WI administrative code', 'url':WI_BASE+'/code/admin_code','scope':'WI · official current collection'},
 {'label':'WI administrative register', 'url':WI_BASE+'/code/register','scope':'WI · changes/historical research door'},
 {'label':'New Mexico Supreme Court Law Library research resources','url':'https://lawlibrary.nmcourts.gov/resources/new-mexico/','scope':'NM · verified public official directory'},
 {'label':'NMOneSource home','url':PROVIDERS['NMOneSource']['url'],'scope':'NM · official portal; direct retrieval blocked in build'},
 {'label':'NMOneSource chapter 40, article 10A research pointer','url':'https://nmonesource.com/nmos/nmsa/en/item/4375/index.do#!b/a10A','scope':'NM · librarian-supplied link; content not retrieved'},
 {'label':'NMOneSource chapter 39, article 4A research pointer','url':'https://nmonesource.com/nmos/nmsa/en/item/4373/index.do#!b/a4A','scope':'NM · librarian-supplied link; content not retrieved'},
 {'label':'NM court forms library','url':'https://nmcourts.gov/forms-library','scope':'NM · public court form directory; no form selected'}]
# Match exact, explicit citation tokens only. No invented case names or courts.
PATTERNS=[
 ('WI','statute',r'(?<!\w)(?:WI\s+ST|Wis\.?\s+Stat\.?(?:\s+Ann\.?)?)\s*§?\s*(?P<sec>\d{2,3}\.\d{2,4})(?![.\d])(?P<sub>(?:\s*\([0-9a-z]+\)){0,4})(?P<year>\s*\((?:19|20)\d\d\))?'),
 ('MN','statute',r'(?<!\w)(?:MN\s+ST|Minn\.?\s+Stat\.?(?:\s+Ann\.?)?)\s*§?\s*(?P<sec>\d{1,3}[A-Z]?\.\d{1,5}(?:-\d+)?[A-Z]?)(?![.\d])(?P<sub>(?:\s*\([0-9a-z]+\)){0,4})(?P<year>\s*\((?:19|20)\d\d\))?'),
 ('NM','statute',r'(?<!\w)(?:NMSA(?:\s+1978)?|NM\s+ST)\s*§?\s*(?P<sec>\d{1,2}-\d{1,2}[A-Z]?-\d{1,4})(?![-\d])(?P<sub>(?:\s*\([0-9a-z]+\)){0,4})(?P<year>\s*\((?:19|20)\d\d\))?'),
 ('NM','opinion',r'(?<!\w)(?:19|20)\d\d-NM(?:SC|CA)-\d{3}(?!\d)'),
 ('WI','opinion',r'(?<!\w)(?:19|20)\d\d\s+WI(?:\s+App)?\s+\d{1,4}(?!\d)'),
 ('','opinion',r'(?<!\w)\d{1,4}\s+(?:N\.\s*W\.\s*[23]d|P\.\s*[23]d|F\.\s*[234]th|F\.\s*[23]d|F\.\s*Supp\.\s*[23]d|U\.\s*S\.)\s+\d{1,5}(?!\d)'),
 ('','opinion',r'(?<!\w)(?:19|20)\d\d\s+WL\s+\d{4,10}(?!\d)')]
def sha(data):return hashlib.sha256(data).hexdigest()
class WIHeadings(HTMLParser):
 def __init__(self,chapter):super().__init__(convert_charrefs=True);self.chapter=chapter;self.rows=[];self.open=False;self.stack=0;self.buf=[];self.link=None
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='div':
   if self.open:self.stack+=1
   elif 'qstoc_entry' in a.get('class','').split():self.open=True;self.stack=1;self.buf=[];self.link=None
  if self.open and tag=='a':
   href=a.get('href','');m=re.fullmatch(r'/document/statutes/('+self.chapter+r'\.\d{2,4})',href)
   if m:self.link=(m.group(1),WI_BASE+href)
 def handle_data(self,data):
  if self.open:self.buf.append(data)
 def handle_endtag(self,tag):
  if self.open and tag=='div':
   self.stack-=1
   if not self.stack:
    self.open=False
    if self.link:
     sec,url=self.link;label=' '.join(''.join(self.buf).split())
     if label.startswith(sec):self.rows.append({'section':sec,'title':label[len(sec):].strip(),'url':url})
def parse_wi(raw,chapter):
 parser=WIHeadings(chapter);parser.feed(raw.decode('utf-8-sig'));rows=parser.rows;study.req(rows and len({r['section'] for r in rows})==len(rows),'WI source heading table missing or ambiguous.')
 return rows
def index():
 manifest=(INDEX/'pins.json').read_bytes();study.req(sha(manifest)=='d952a7050b4b4a56d3716a08aac4997184da0a33238c5e86a7658a05d357a661','Official source manifest changed.')
 pins=json.loads(manifest);rows=[]
 for p in pins['sources']:
  raw=(INDEX/p['file']).read_bytes();study.req(sha(raw)==p['sha256'],'Captured official source changed; hold lookup.')
  rows.extend({**r,'capture_date':pins['capture_date'],'chapter':p['chapter'],'source_sha256':p['sha256']} for r in parse_wi(raw,p['chapter']))
 return {'rows':rows,'sources':pins['sources']}
def citation_parts(value):
 for jur,kind,pat in PATTERNS:
  m=re.fullmatch(pat,value,re.I)
  if m:return jur,kind,m
 return None
def canonical_id(citation):
 v=citation_parts(citation)
 if not v:return citation.casefold().strip()
 jur,k,m=v
 if k=='statute':
  return '|'.join((jur,m['sec'].upper(),re.sub(r'\s+','',m['sub']).casefold(),(m['year'] or '').strip()))
 return re.sub(r'[.\s]+','',citation).upper()
def lookup(citation):
 v=citation_parts(citation)
 if not v:return {'status':'unsupported exact citation; use manual reference','matches':[]}
 jur,k,m=v;sec=m.groupdict().get('sec')
 if k=='statute' and jur=='WI':
  rows=[{**r,'jurisdiction':'WI','status':'official heading match; current snapshot only; check text and event-date edition'} for r in index()['rows'] if r['section']==sec]
 elif k=='statute' and jur=='MN':
  rows=[{'section':x['section'],'title':x['title'],'url':x['url'],'jurisdiction':'MN','status':'official heading match; '+x['status']+'; check text and edition','capture_date':'2026-12-27'} for x in check_pins()['rows'] if x.get('section','').casefold()==sec.casefold()]
 else:rows=[]
 return {'status':'heading found; not a text or authority check' if rows else 'no local exact heading; use selected official research door','matches':rows}
def heading_search(query,jur):
 query=bounded(query,400)
 if jur=='WI':rows=index()['rows']
 elif jur=='MN':rows=[{'section':r.get('section',''),'title':r['title'],'url':r['url'],'status':r['status']} for r in check_pins()['rows'] if r['kind']=='Statute heading']
 else:return {'rows':[],'status':'No local heading capture for this jurisdiction. Use the official source door.'}
 q=set(tokenize(query));out=[]
 for r in rows:
  score=100 if query==r['section'] else len(set(tokenize(r['title']))&q)
  if score:out.append((score,r))
 out.sort(key=lambda x:(-x[0],x[1]['section']))
 return {'rows':[x[1] for x in out[:30]],'status':'heading candidates only; open original text and verify applicable version'}
def preview(project,text,issue,provider):
 active=study.check(project);text=bounded(text,24000);issue=bounded(issue,400);study.req(issue and provider in PROVIDERS,'Choose question and source provider.')
 # The pasted body is never kept or returned. Only matched short citation identifiers.
 candidates=[]
 for jur,kind,pat in PATTERNS:
  for m in re.finditer(pat,text,re.I):
   cite=' '.join(m.group(0).split())
   candidates.append((m.start(),cite,jur,kind))
 candidates.sort()
 seen=set();rows=[]
 previously={(e['data']['issue'].casefold(),canonical_id(e['data']['citation'])) for e in active.values() if e['kind']=='source'}
 for pos,cite,jur,kind in candidates:
  ident=canonical_id(cite)
  if ident in seen:continue
  seen.add(ident)
  study.req(len(rows)<60,'Select fewer references per pass (maximum 60).')
  rows.append({'citation':cite,'jurisdiction_from_citation':jur,'kind_hint':kind,'duplicate_candidate':(issue.casefold(),ident) in previously,'lookup':lookup(cite)})
 packet={'schema':'static-workshop.citation-preview/v1','parent':project['head'],'issue':issue,'provider':provider,'references':rows}
 return {**packet,'receipt_sha256':digest(packet)}
def keep(project,text,issue,provider,receipt,selected,confirmed):
 study.req(confirmed is True,'Explicitly confirm keeping the selected references.')
 v=preview(project,text,issue,provider);study.req(v['receipt_sha256']==receipt,'Input or notebook changed. Preview again.')
 study.req(isinstance(selected,list) and len(selected)<=60 and all(type(i)==int and 0<=i<len(v['references']) for i in selected) and len(set(selected))==len(selected),'Select distinct reference rows.')
 p=project;kept=0;skipped=0
 for i in selected:
  r=v['references'][i]
  if r['duplicate_candidate']:skipped+=1;continue
  d={k:'' for k in study.FIELDS}
  d.update(issue=issue,jurisdiction=r['jurisdiction_from_citation'],kind=r['kind_hint'],citation=r['citation'],provider=provider,stance='unresolved',treatment='not checked',access='reference and own notes',reading='Citation lead only. Retrieve complete original, check jurisdiction, edition, pinpoint and later treatment.')
  p=study.append(p,'source',d,None,True);kept+=1
 return {'project':p,'kept':kept,'skipped':skipped}
def dispatch(op,a):
 if op=='options':return {'providers':PROVIDERS,'doors':DOORS,'wi_count':len(index()['rows'])}
 if op=='headings':return heading_search(a.get('query',''),a.get('jurisdiction',''))
 if op=='preview':return preview(a['project'],a['text'],a['issue'],a['provider'])
 if op=='keep':return keep(a['project'],a['text'],a['issue'],a['provider'],a['receipt'],a['selected'],a.get('confirmed'))
 if op=='lookup':return lookup(a['citation'])
 raise ValueError('Unknown library action.')
