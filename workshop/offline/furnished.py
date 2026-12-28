"""040: four bounded desks under a common arrival and private return. No dispatch of arbitrary code."""
import collections,hashlib,importlib.util,json,pathlib,re,secrets,shutil,subprocess,sys,tempfile,threading,time
from contextlib import closing
import house,ghot_archive as ghot,site_forge,compost,circulation
from static_memory import MemoryHome,canonical,digest
ROOT=pathlib.Path(__file__).resolve().parent
APP='furnished-040'
PINS=ROOT/'donors/furnish-040/pins.json'
PIN_SHA='d2f9b536c2c3ddfe0904c4aa5ec3ab32995d61af87702ad465a8f2131ab9685e'
KINDS={'duplicates':'Check for duplicates or count files','compare':'Compare two folders','knowledge':'Find old research or notes','site':'Make a local website draft'}
def need(v,m):
 if not v:raise ValueError(m)
def verify_sources():
 need(house.sha(PINS)==PIN_SHA,'Furnished source manifest mismatch.')
 pins=json.loads(PINS.read_bytes())
 for name,sha in pins.items():
  p=ROOT/name;need(p.is_file() and house.sha(p)==sha,'Source changed: '+name)
 return house.sha(PINS)
def atlas_route(id):
 house.source_check()
 spec=importlib.util.spec_from_file_location('furnished_atlas',ROOT/'atlas/library.py')
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m.route(id)
def discovery(kind):
 verify_sources()
 if kind in ('duplicates','compare'):return house.discover()
 if kind=='knowledge':
  r=atlas_route('search-archive');need(r['status']=='HELD_REUSE_CANDIDATE','Compost source not resolved.')
  c=next(x for x in json.loads((ROOT/'atlas/instrument-cards.json').read_bytes()) if x['id']=='search-archive')
  need(house.gitblob(ROOT/'donors/compost/compost.py')==c['blob'] and house.sha(ROOT/'donors/compost/compost.py')==c['sha256'],'Compost exact source differs.')
  return {'status':r['status'],'lookup':r['lookup'],'boundary':'Existing native Compost exact source; actual archive must be selected separately.'}
 if kind=='site':
  pinset=site_forge.verify_sources()
  r=atlas_route('local-business-theme')
  return {'status':'REVIEWED_LOCAL_IMPLEMENTATION','related_atlas_candidate':r,'native_donors':site_forge.PINS,'pinset':pinset,'boundary':'The Atlas WordPress packaging candidate is distinct from the data-only local Site Forge runtime.'}
 raise ValueError('Unknown desk.')
def recommend(intent):
 need(isinstance(intent,str) and 0<len(intent.strip())<=500,'Describe what you want to do.')
 s=intent.casefold();choices=[]
 if re.search(r'\b(duplicate[s]?|identical files|same bytes|count files|inventory|fingerprint|hash files)\b',s):choices.append('duplicates')
 if re.search(r'\b(compare|comparison|diff|missing|verify)\b',s) and re.search(r'\b(folder[s]?|collection[s]?|backup[s]?|files)\b',s):choices.append('compare')
 if re.search(r'\b(search|find|recover|recall|remember|retrieve|look up)\b',s) and re.search(r'\b(research|notes|conversations?|archive|drive|work|ideas?)\b',s) and not ('duplicates'in choices and 'report'in s):choices.append('knowledge')
 if re.search(r'\b(website|web site|webpage|web page|landing page|site draft)\b',s):choices.append('site')
 if re.search(r'\b(delete|erase|wipe|overwrite|upload|publish|deploy|send|rename|move|install)\b',s):return {'choices':choices,'state':'hold','note':'A file change or external effect needs a different explicit request. Nothing runs.'}
 return {'choices':choices,'state':'recommend' if len(choices)==1 else 'clarify','note':'Choose one desk. No tools run at arrival.'}
def call_native(home,mode,args={}):
 p=house.recovered(home);need(house.status(home)['state']=='prepared' and house.sha(p)==house.LEX_SHA,'Recover the file instrument first.')
 node=shutil.which('node');need(node,'Local Node.js required.')
 r=subprocess.run([node,str(ROOT/'furnished_native.cjs'),mode,str(p)],input=json.dumps(args),encoding='utf-8',capture_output=True,timeout=30,cwd=ROOT)
 need(r.returncode==0,(r.stderr or 'Native compare failed.')[:400]);return json.loads(r.stdout)
def safe_folder(raw):
 need(isinstance(raw,str),'Choose an absolute local folder.');raw=raw.strip()
 if len(raw)>=2 and raw[0]==raw[-1]=='"':raw=raw[1:-1]
 p=ghot.root_path(raw);need(p!=pathlib.Path(p.anchor),'Choose a specific folder.');return p
def compare(home,args,plan):
 p=safe_folder(args['primary']);r=safe_folder(args['reference']);need(p!=r and p not in r.parents and r not in p.parents,'Choose two nonoverlapping folders.')
 current=house.native('infer',house.recovered(home),{'intent':args['intent']});need(current==plan and current['status']=='planned' and current['steps']==['inventory','hash','compare'],'Native plan changed.')
 a,askip,anon=house.collect(p,args['scope'],True);b,bskip,bnon=house.collect(r,args['scope'],True)
 left={x['path']:x['sha256'] for x in a};right={x['path']:x['sha256'] for x in b}
 both=set(left)&set(right)
 out={'missingFromPrimary':sorted(set(right)-set(left)),'onlyInPrimary':sorted(set(left)-set(right)),'changed':sorted(k for k in both if left[k]!=right[k]),'unchanged':sorted(k for k in both if left[k]==right[k])}
 checked=False;allrows=a+b
 if a and b and len(a)<=5000 and len(b)<=5000 and all(x['size']<=32*1024**2 for x in allrows) and sum(x['size'] for x in allrows)<=256*1024**2:
  actual=call_native(home,'compare',{'intent':args['intent'],'primary':a,'reference':b})
  need({k:sorted(v) for k,v in actual['comparison'].items()}==out,'Native comparison disagrees with independent grouping.')
  checked=True
 return {'primary':str(p),'reference':str(r),'scope':args['scope'],'primary_count':len(a),'reference_count':len(b),'comparison':out,'primary_manifest':a,'reference_manifest':b,'skipped_primary':askip,'skipped_reference':bskip,'excluded_by_extension':[anon,bnon],'coverage':'partial — missing/extra may be unresolved' if askip or bskip else 'observed selected scope','native_comparison_checked':checked,'boundary':'Historical exact-byte path comparison; not deletion permission. No originals changed.'}
def archive_read(dbpath,query):
 need(isinstance(query,str) and 0<len(query.strip())<=300,'Enter short search terms.')
 p=pathlib.Path(dbpath)
 if not p.is_file():return {'state':'missing','items':[],'note':'Index your ChatGPT export or notes in Workshop first.'}
 need(not ghot.is_link(p.lstat()),'Archive index link refused.')
 import sqlite3
 with closing(sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True,timeout=5)) as db:
  db.row_factory=sqlite3.Row;at=time.monotonic();db.set_progress_handler(lambda:int(time.monotonic()-at>8),10000)
  items=[]
  for row in compost.search(db,query,limit=24):
   if row['flag']:continue
   try:ref=circulation.snapshot(db,row['occurrence'])
   except ValueError:continue
   items.append({'ref':ref,'title':row['title'],'role':row['role'],'branch':row['branch'],'excerpt':row['preview'],'occurrence':row['occurrence'],'status':'historical archive excerpt; unverified statement'})
   if len(items)==8:break
 return {'state':'ready','items':items,'coverage':'bounded exact-token keyword search; not proof of absence','authority':'none'}
def packet_rows(packet):
 need(isinstance(packet,dict) and set(packet)=={'body','sha256'},'Choose a Furnish private research packet.')
 body=packet['body'];need(isinstance(body,dict) and body.get('schema')=='static.furnish.drive-notes/1' and digest(canonical(body))==packet['sha256'],'Research packet checksum or schema mismatch.')
 need(len(canonical(body))<=85000,'Research packet too large.')
 rows=body.get('rows');need(isinstance(rows,list) and len(rows)<=100,'Bounded packet only.')
 for row in rows:
  need(isinstance(row,dict) and row.get('kind') in ('excerpt','metadata'),'Invalid source row.')
  need(isinstance(row.get('title'),str) and isinstance(row.get('text'),str) and len(row['text'])<=4000 and isinstance(row.get('source_id'),str),'Invalid source text.')
  need(isinstance(row.get('url'),str) and re.fullmatch(r'https://(?:docs\.google\.com/document/d/|drive\.google\.com/file/d/)[A-Za-z0-9_-]+(?:[/][^\s]*)?',row['url']),'Source URL must identify a Drive file.')
  if row['kind']=='excerpt':need(type(row.get('start'))==type(row.get('end'))==int and 0<=row['start']<row['end'] and bool(row.get('revision')),'Excerpt requires exact revision and range.')
  else:need(not row['text'],'Metadata-only lead cannot claim text.')
 return rows
def drive_read(packet,query):
 rows=packet_rows(packet);need(isinstance(query,str) and 0<len(query.strip())<=300,'Enter search terms.')
 terms=set(re.findall(r'\w{2,}',query.casefold()));need(terms,'Enter search terms.')
 ranked=[]
 for row in rows:
  words=set(re.findall(r'\w{2,}',(row['title']+' '+row['text']).casefold()))
  score=len(terms&words)
  if score:ranked.append((score,row))
 ranked.sort(key=lambda pair:-pair[0])
 return {'state':'ready','items':[dict(row,standing='historical captured excerpt' if row['kind']=='excerpt' else 'metadata lead; body not inspected') for score,row in ranked[:12]],'packet_sha256':packet['sha256'],'coverage':'selected packet only; no live Drive access','authority':'none'}
def prove_knowledge():
 with tempfile.TemporaryDirectory() as t:
  with closing(compost.connect(pathlib.Path(t))) as db:compost.ingest(db,ROOT/'donors/compost/demo.json')
  r=archive_read(pathlib.Path(t)/'compost.sqlite3','neglected song');need(r['items'] and all(len(i['ref']['card'])==64 for i in r['items']),'Native Compost fixture failed.')
 return {'checks':['native indexed synthetic archive','retrieved source-linked bounded excerpts'], 'count':len(r['items'])}
def prove_site():
 r=site_forge.starter_recipe('auto-repair');c=site_forge.sample('auto-repair');b=site_forge.make_site(r,c);p=site_forge.pack('project',r,c)
 need(site_forge.unpack(p)['checked']=='Exact original HTML reconstructed.','Native rendering replay failed.')
 need(not site_forge.status(r,site_forge.empty())['ready'],'Missing contact or details incorrectly accepted.')
 return {'checks':['exact native page and project reconstruction','blank business information held'], 'html_sha256':b['sha256'],'source_pinset':site_forge.verify_sources()}
class Desk:
 def __init__(self,owner):
  self.owner=owner;self.home=owner.memory.mem.home;self.mem=MemoryHome(self.home);self.tokens={};self.pending={};self.lock=threading.Lock();self.busy=threading.Lock()
 def tool(self,kind):
  need(kind in KINDS,'Choose a desk.');head=self.mem.head(APP,'tool-'+kind)
  if not head:return {'state':'recoverable','label':KINDS[kind]}
  item=self.mem.read(head['id'],APP)
  try:
   need(item['payload']['pinset']==verify_sources(),'Pinset changed.')
   if kind in ('duplicates','compare'):need(house.status(self.home)['state']=='prepared','File instrument held.')
   if kind=='site':need(item['payload']['proof']['source_pinset']==site_forge.verify_sources(),'Site donors changed.')
   return {'state':'ready','label':KINDS[kind],'proof':item['payload']['proof']}
  except ValueError:return {'state':'held','label':KINDS[kind],'note':'Source or recovered proof changed; no automatic replacement.'}
 def prepare(self,kind,confirmed):
  need(confirmed is True,'Choose to prepare this particular instrument.');state=self.tool(kind)
  if state['state']=='ready':return state
  need(state['state']=='recoverable','Instrument held; preserve existing evidence.')
  d=discovery(kind)
  if kind in ('duplicates','compare'):
   p=house.prepare(self.home,True);proof=p['proof']['proof'] if kind=='duplicates' else call_native(self.home,'prove')
  elif kind=='knowledge':proof=prove_knowledge()
  else:proof=prove_site()
  self.mem.put(app=APP,key='tool-'+kind,kind='instrument-proof',title=KINDS[kind],summary='Exact sources checked; synthetic native proof.',payload={'pinset':verify_sources(),'discovery':d,'proof':proof},source={'status':'local fixed recipe, not general execution grant'},confirmed=True)
  return self.tool(kind)
 def preview(self,a):
  kind=a.get('kind');need(kind in KINDS,'Choose one desk.');need(self.tool(kind)['state']=='ready','Recover and test that desk first.')
  intent=a.get('intent');rec=recommend(intent);need(rec['state']!='hold','Request held. No external effect or source mutation.')
  # A proposed route is never enough to run. Explicit desk choice is a separate input.
  data={'intent':intent,'kind':kind};plan=None
  if kind in ('duplicates','compare'):
   scope=a.get('scope');need(scope in ('audio','all'),'Choose file scope.')
   path=safe_folder(a.get('primary'));data.update(scope=scope,primary=str(path))
   if kind=='duplicates':
    plan=house.compile_plan(self.home,intent,scope);need(plan['status']=='planned','Native intent held: '+plan['reason'])
   else:
    ref=safe_folder(a.get('reference'));need(ref!=path and path not in ref.parents and ref not in path.parents,'Choose two nonoverlapping folders.')
    data['reference']=str(ref);plan=house.native('infer',house.recovered(self.home),{'intent':intent});need(plan['status']=='planned' and plan['steps']==['inventory','hash','compare'],'Phrase the request as Compare two folders.')
  elif kind=='knowledge':
   q=a.get('query');need(isinstance(q,str) and 0<len(q.strip())<=300,'Supply short search terms; explicit selected scope.')
   mode=a.get('mode');need(mode in ('local','drive'),'Choose archive or selected Drive research packet.')
   data.update(query=q,mode=mode)
   if mode=='drive':packet_rows(a.get('packet'));data['packet']=a['packet']
  else:
   content=a.get('content');recipe=a.get('recipe');s=site_forge.status(recipe,content)
   if not s['ready']:return {'token':None,'missing':s['missing'],'status':'clarify'}
   data.update(content=site_forge.validate_content(content),recipe=site_forge.valid_recipe(recipe))
  token=secrets.token_hex(20)
  with self.lock:self.tokens.clear();self.tokens[token]=(data,plan,time.monotonic())
  hints=[]
  for r in self.history():
   card=self.mem.read(r['id'],APP)
   if card['payload']['verdict']=='helpful' and card['payload']['report']['kind']==kind:hints.append(r['id'])
  return {'token':token,'status':'preview','kind':kind,'plan':plan,'input':{k:v for k,v in data.items() if k not in ('packet','content')},'prior_helpful':hints[:5],'authority':'none; explicit confirmation required'}
 def history(self):return [r for r in self.mem.rows(APP,limit=200) if r['app']==APP and r['kind']=='work-report']
 def run(self,a):
  need(a.get('confirmed') is True,'Confirm just this local operation.')
  with self.lock:v=self.tokens.pop(a.get('token'),None)
  need(v is not None,'Preview expired or already used.');data,plan,created=v;need(time.monotonic()-created<=600,'Preview expired.');kind=data['kind'];need(self.tool(kind)['state']=='ready','Source changed; held.')
  need(self.busy.acquire(False),'Another desk is running.')
  try:
   if kind=='duplicates':result=house.execute(self.home,data['intent'],data['scope'],data['primary'],plan)
   elif kind=='compare':result=compare(self.home,data,plan)
   elif kind=='knowledge':result=archive_read(self.owner.dbpath(),data['query']) if data['mode']=='local' else drive_read(data['packet'],data['query'])
   else:
    built=site_forge.make_site(data['recipe'],data['content'])
    result={'html':built['html'],'sha256':built['sha256'],'receipt':built['receipt'],'project':site_forge.pack('project',data['recipe'],data['content']),'template':site_forge.pack('template',data['recipe']),'boundary':'Local draft; no publication, submission or actual authorization.'}
  finally:self.busy.release()
  report={'schema':'static.furnished.report/1','kind':kind,'intent':data['intent'],'created':house.timestamp(),'source_pinset':verify_sources(),'result':result,'effects':'local only; original source bytes untouched; no external effect'}
  report['sha256']=digest(canonical(report));need(len(canonical(report))<8*1024**2,'Report too large; choose a smaller scope.')
  with self.lock:
   self.pending[report['sha256']]=report
   while len(self.pending)>4:self.pending.pop(next(iter(self.pending)))
  return report
 def dispatch(self,op,a):
  if op=='status':return {'tools':{k:self.tool(k) for k in KINDS},'history':self.history(),'unknown':house.discover('furnish-unknown-capability')['status']}
  if op=='recommend':return recommend(a.get('intent'))
  if op=='prepare':
   with self.lock:return self.prepare(a.get('kind'),a.get('confirmed'))
  if op=='source':return discovery(a.get('kind'))
  if op=='preview':return self.preview(a)
  if op=='run':return self.run(a)
  if op=='sample':return {'recipe':site_forge.starter_recipe('auto-repair'),'content':site_forge.sample('auto-repair')}
  if op=='keep':
   need(a.get('confirmed') is True and a.get('verdict') in ('unrated','helpful','not_helpful'),'Explicit private keep and optional verdict required.')
   with self.lock:r=self.pending.get(a.get('id'))
   need(r is not None,'Only a completed report from this session can be kept.')
   key=r['sha256'];prior=self.mem.head(APP,key)
   v=r['result'];k=r['kind']
   if k=='duplicates':summary=f"{v['files']} files, {len(v['duplicate_groups'])} duplicate groups"
   elif k=='compare':summary=f"{len(v['comparison']['missingFromPrimary'])} missing, {len(v['comparison']['changed'])} changed, {len(v['comparison']['onlyInPrimary'])} extra"
   elif k=='knowledge':summary=f"{len(v['items'])} source results · {v['state']}"
   else:summary='Local HTML draft · '+v['project']['body']['content']['name']
   return self.mem.put(app=APP,key=key,kind='work-report',title=KINDS[r['kind']],summary=summary+' · '+a['verdict'],payload={'report':r,'verdict':a['verdict']},source={'report_sha256':key},expected_parent=prior['id'] if prior else None,confirmed=True)
  if op=='return':
   card=self.mem.read(a.get('id'),APP);need(card['app']==APP and card['kind']=='work-report','Not a Furnish report.')
   r=card['payload']['report'];need(r['sha256']==digest(canonical({k:v for k,v in r.items() if k!='sha256'})),'Saved result mismatch.');return card['payload']
  raise ValueError('Unknown Furnish operation.')
def dispatch(owner,op,a):
 if not hasattr(owner,'furnished040'):owner.furnished040=Desk(owner)
 return owner.furnished040.dispatch(op,a)
