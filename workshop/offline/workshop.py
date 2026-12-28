#!/usr/bin/env python3
"""Offline Workshop 001. Loopback-only desk; explicit local actions, no automatic cloud requests."""
from contextlib import closing
import argparse, hashlib, importlib.util, json, os, secrets, sqlite3, sys, threading, time, urllib.request, urllib.error, webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'donors'/'compost'))
import compost
import circulation
import digestion
from school import School,verify as verify_school,make_python
import dialogue
import review_plan
import cartridge
import site_forge
import kairos
import archive_shelf
import evidence_desk
import phone_dock
import ghot_archive
import callosum
import covenant_desk
import covenant_bench
import legal_navigator
import legal_study
import legal_library
import living_desk
import heartbeat
import correspondence
import nursery
import house
import furnished
import first_light
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
atlas=load('workshop_atlas',ROOT/'atlas/library.py')
motif=load('workshop_spine',ROOT/'donors/motif/reason_spine.py')
LEXICON_SHA='ca92613a1f6e5988d69949de07f8dc6e705b160f5903c9f4f852259ac01e4c2d'
DEFAULT=Path.home()/'Static-Compost-Private'
def cliptext(v,n=500):
 if not isinstance(v,str) or len(v)>n:raise ValueError(f'Expected text up to {n} characters.')
 return v.strip()
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def read_db(path):
 db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=5)
 db.row_factory=sqlite3.Row
 start=time.monotonic();db.set_progress_handler(lambda:int(time.monotonic()-start>8),10000)
 return db
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):raise ValueError('Local model redirect refused.')
def ollama(path,data=None):
 if path not in ('/api/tags','/api/generate'):raise ValueError('Unsupported local operation.')
 req=urllib.request.Request('http://127.0.0.1:11434'+path,data=None if data is None else canonical(data).encode(),headers={'Content-Type':'application/json'})
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
 with opener.open(req,timeout=90 if data else 4) as r:
  raw=r.read(512*1024+1)
  if len(raw)>512*1024:raise ValueError('Model response exceeded local limit.')
  return json.loads(raw)
def local_models():
 data=ollama('/api/tags');out=[]
 for m in data.get('models',[]):
  name=m.get('name',m.get('model',''));size=m.get('size',0)
  if isinstance(name,str) and name and 'cloud' not in name.lower() and isinstance(size,int) and size>0 and not m.get('remote_model') and not m.get('remote_host'):
   out.append({'name':name,'size':size,'digest':m.get('digest','')})
 return out
import memory_bridge
class Workshop:
 def __init__(self,store,demo_root=None,allow_model=False,school_path=None,fleet_path=None,memory_home=None):
  self.store=Path(store).expanduser().resolve(); self.demo_root=Path(demo_root or (Path.home()/'Static-Workshop-Demo-001')).resolve()
  self.school=School(school_path or (Path.home()/'Static-Workshop-School'/'lessons.json'));self.allow_model=allow_model;self.lock=threading.Lock(); self.job={'state':'idle'};self.previews={};self.kairos=kairos.Lab();self.shelf_job={'state':'idle'};self.shelf_previews={};self.evidence=evidence_desk.Desk();self.dock=phone_dock.Dock(self.evidence);self.fleet=ghot_archive.Fleet(fleet_path or Path.home()/'Static-GHoT-Archive'/'catalog.sqlite3')
  self.bench=covenant_bench.Bench()
  self.memory=memory_bridge.Desk(memory_home,self.school.path,self.fleet.path,self.dbpath(),self.shelf_path())
  if hashlib.sha256((ROOT/'web/living-lexicon.js').read_bytes()).hexdigest()!=LEXICON_SHA:raise RuntimeError('Living Lexicon owner hash mismatch.')
  for path,pin in {**json.loads((ROOT/'receipts/settlement-pins.json').read_text()),**json.loads((ROOT/'receipts/planz-pins.json').read_text()),**json.loads((ROOT/'receipts/resource-pins.json').read_text()),**json.loads((ROOT/'receipts/hotstreak-pins.json').read_text()),**json.loads((ROOT/'receipts/first-fruit-pins.json').read_text()),**json.loads((ROOT/'receipts/ghot-archive-pins.json').read_text())}.items():
   if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=pin['sha256']:raise RuntimeError('Settlement donor pin mismatch.')
 def dbpath(self,demo=False):return (self.demo_root if demo else self.store)/'compost.sqlite3'
 def status(self,demo=False):
  p=self.dbpath(demo)
  if not p.is_file():return {'state':'missing','counts':None,'demo':demo}
  try:
   with closing(read_db(p)) as d:counts=compost.stats(d)
   return {'state':'ready' if counts['sources'] else 'empty','counts':counts,'demo':demo}
  except sqlite3.Error:return {'state':'unreadable or busy','counts':None,'demo':demo}
 def search(self,q,demo=False):
  q=cliptext(q)
  if not q:raise ValueError('Describe a task or search term.')
  candidates=atlas.find(q)[:8];paths=atlas.files(q,limit=12)
  answer={'state':'missing','items':[],'status':'unverified'}
  p=self.dbpath(demo)
  if p.is_file():
   try:
    with closing(read_db(p)) as d:answer=circulation.ask(d,'auto',q,4,'archive');answer['state']='ready'
   except sqlite3.Error as e:answer={'state':'busy or incompatible archive index','items':[],'status':'unverified'}
  return {'question':q,'atlas':candidates,'paths':paths,'compost':answer,'archive_status':self.status(demo),'file_shelf':self.shelf_search(q,demo),'execution':'NONE','cloud_calls':0}
 def route(self,id):return atlas.route(cliptext(id,100))
 def source(self,id):
  id=cliptext(id,100);cards=json.loads((ROOT/'atlas/instrument-cards.json').read_text())
  c=next((c for c in cards if c['id']==id),None)
  if not c:raise ValueError('Unknown reviewed source card.')
  p=ROOT/'atlas'/c['source_file'];raw=p.read_bytes()
  if hashlib.sha256(raw).hexdigest()!=c['sha256']:raise ValueError('Source byte hash changed; refusing.')
  return {'card':c,'source':raw.decode('utf-8'),'route':atlas.route(id),'execution':'NONE'}
 def inspect(self,path):
  p=Path(cliptext(path,4096)).expanduser()
  if not p.is_absolute() or not p.is_file() or p.is_symlink():raise ValueError('Enter an absolute path to your local export file.')
  p=p.resolve(); kind,parts,other=compost.src.inventory(p)
  if kind not in ('zip','json','notes','blackstar'):raise ValueError('Unsupported archive.')
  st=p.stat(); token=secrets.token_urlsafe(24)
  preview={'token':token,'name':p.name,'type':kind,'parts':len(parts),'bytes':sum(x[1] for x in parts),'other_entries':other,'index_destination':str(self.store)}
  with self.lock:
   self.previews={token:(p,st.st_size,st.st_mtime_ns,time.monotonic())}
  return preview
 def start_import(self,token,demo=False):
  with self.lock:
   if self.job['state']=='running':raise ValueError('An import is already running.')
   if demo:
    p=ROOT/'donors/compost/demo.json';dest=self.demo_root
   else:
    check=self.previews.pop(token,None)
    if not check:raise ValueError('Inspect the selected archive again before indexing.')
    p,size,stamp,when=check
    if time.monotonic()-when>300 or (p.stat().st_size,p.stat().st_mtime_ns)!=(size,stamp):raise ValueError('Preview expired or input changed; inspect it again.')
    dest=self.store
   self.job={'state':'running','source':p.name,'progress':'Opening local index','demo':demo}
  def update(m):
   with self.lock:self.job['progress']=str(m)[:1000]
  def worker():
   try:
    with closing(compost.connect(dest)) as db:r=compost.ingest(db,p,progress=update)
    with self.lock:self.job.update(state='complete',result=r,progress='Index complete')
   except Exception as e:
    with self.lock:self.job.update(state='failed',progress=str(e)[:500])
  threading.Thread(target=worker,daemon=True).start()
  return self.job_status()
 def job_status(self):
  with self.lock:return dict(self.job)
 def reason(self,case):
  if not isinstance(case,dict):raise ValueError('Supply an authored structured case.')
  result=motif.analyze(case)
  return {'receipt':result,'case_sha256':hashlib.sha256(canonical(case).encode()).hexdigest(),'execution':'NONE'}
 def archive_case(self,occ,demo=False):
  if type(occ) is not int or occ<1:raise ValueError('Choose a feedback occurrence from the local index.')
  with closing(read_db(self.dbpath(demo))) as db:case=digestion.motif_case(db,occ)
  return {'case':case,'boundary':'Unreviewed archival feedback; cannot be used as verified fact.'}
 def local_list(self):
  if not self.allow_model:return {'state':'disabled','models':[]}
  try:return {'state':'ready','models':local_models()}
  except (OSError,ValueError,urllib.error.URLError):return {'state':'not reachable','models':[]}
 def local_ask(self,name,prompt):
  if not self.allow_model:raise ValueError('Restart with --local-model after configuring Ollama for local-only use.')
  prompt=cliptext(prompt,8000);name=cliptext(name,180)
  if not prompt:raise ValueError('Enter only the text you choose to send to the local model.')
  models=local_models()
  if name not in [m['name'] for m in models]:raise ValueError('Choose an installed, non-cloud model. No downloads are initiated.')
  result=ollama('/api/generate',{'model':name,'prompt':prompt,'system':'Provide a bounded suggestion, distinguish evidence from assumptions, and do not imply that actions have been executed.','stream':False,'options':{'num_predict':256},'keep_alive':0})
  return {'model':name,'text':str(result.get('response',''))[:20000],'status':'unverified proposal','execution':'NONE'}
 def shelf_path(self,demo=False):return (self.demo_root if demo else self.store)/'archive-shelf.sqlite3'
 def shelf_status(self,demo=False):
  p=self.shelf_path(demo)
  if not p.is_file():return {'state':'missing'}
  try:
   with closing(archive_shelf.ro(p)) as db:return archive_shelf.summary(db)
  except sqlite3.Error:return {'state':'busy'}
 def shelf_search(self,q,demo=False):
  p=self.shelf_path(demo)
  if not p.is_file():return {'entries':[],'missing':[]}
  try:
   with closing(archive_shelf.ro(p)) as db:return archive_shelf.search(db,cliptext(q,300))
  except sqlite3.Error:return {'entries':[],'missing':[],'state':'busy'}
 def shelf_inspect(self,path,demo=False):
  p=(ROOT/'practice/archive-shelf-demo.zip') if demo else Path(cliptext(path,4096)).expanduser()
  if not p.is_absolute() or not p.is_file() or p.is_symlink():raise ValueError('Paste an absolute path to a local export ZIP.')
  p=p.resolve();review=archive_shelf.inspect(p);token=secrets.token_urlsafe(24)
  with self.lock:self.shelf_previews={token:(p,{k:review[k] for k in ('bytes','mtime_ns','directory_sha256','entries')},demo,time.monotonic())}
  return {**review,'token':token,'private_index':str(self.shelf_path(demo))}
 def shelf_start(self,token,mode):
  if mode not in ('catalog','text','pdf'):raise ValueError('Choose a scan depth.')
  with self.lock:
   if self.shelf_job['state']=='running':raise ValueError('Archive shelf is already scanning.')
   check=self.shelf_previews.pop(token,None)
   if not check:raise ValueError('Inspect this ZIP again.')
   p,expected,demo,when=check
   if time.monotonic()-when>600:raise ValueError('Review expired. Inspect again.')
   self.shelf_job={'state':'running','progress':'Opening local archive shelf','demo':demo}
  def progress(m):
   with self.lock:self.shelf_job['progress']=m
  def worker():
   try:
    with closing(archive_shelf.connect(self.shelf_path(demo))) as db:r=archive_shelf.catalog(db,p,expected,progress,content=mode!='catalog',pdfs=mode=='pdf')
    with self.lock:self.shelf_job.update(state='complete',result=r,progress='Scan finished')
   except Exception as e:
    with self.lock:self.shelf_job.update(state='failed',progress=str(e)[:300])
  threading.Thread(target=worker,daemon=True).start()
  return dict(self.shelf_job)
 def shelf_verify(self,id,demo=False,recover=False):
  with closing(archive_shelf.ro(self.shelf_path(demo))) as db:return archive_shelf.verify_member(db,id,recover)
 def dispatch(self,op,args):
  if isinstance(op,str) and op.startswith("firstlight_"):return first_light.dispatch(self,op[11:],args)
  if isinstance(op,str) and op.startswith("furnish_"):return furnished.dispatch(self,op[8:],args)
  if isinstance(op,str) and op.startswith("house_"):return house.dispatch(self,op[6:],args)
  if isinstance(op,str) and op.startswith("nursery_"):return nursery.dispatch(self,op[8:],args)
  if isinstance(op,str) and op.startswith("correspond_"):return correspondence.dispatch(self,op[11:],args)
  if isinstance(op,str) and op.startswith("heartbeat_"):return heartbeat.dispatch(self,op[10:],args)
  if isinstance(op,str) and op.startswith("living_"):return living_desk.dispatch(self,op[7:],args)
  if isinstance(op,str) and op.startswith("library_"):return legal_library.dispatch(op[8:],args)
  if isinstance(op,str) and op.startswith("study_"):return legal_study.dispatch(op[6:],args)
  if isinstance(op,str) and op.startswith("navigator_"):return legal_navigator.dispatch(op[10:],args,self.school.dialogue_state()["pace"])
  if isinstance(op,str) and op.startswith("bench_"):return self.bench.dispatch(op[6:],args)
  if op=="covenant_keep_index":
   if args.get("confirmed") is not True:raise ValueError("Confirm keeping the private review index (hashes only).")
   r=covenant_desk.build(args.get("family"),args.get("values"),args.get("synthetic",False))
   if r["receipt_sha256"]!=args.get("receipt_sha256"):raise ValueError("Draft changed; review again.")
   mem=self.memory.mem;key="draft-"+r["draft_sha256"][:32];old=mem.head("covenant-desk",key)
   return mem.put(app="covenant-desk",key=key,kind="static-workshop.covenant-index/v1",title="Covenant discussion draft review",summary="Private hash-only index; no document text, names, legal conclusion or authority.",payload={"draft_sha256":r["draft_sha256"],"receipt_sha256":r["receipt_sha256"],"family":r["family"],"synthetic":r["synthetic"],"review_status":r["native_foundry"]["status"],"clause_count":len(r["ledger"]),"execution_authorized":False},visibility="private",source={"producer":"Covenant Desk 030","boundary":"Local structural witness only. Save project and receipt separately."},expected_parent=old["id"] if old else None,confirmed=True)
  if isinstance(op,str) and op.startswith("covenant_"):return covenant_desk.dispatch(op[9:],args)
  if isinstance(op,str) and op.startswith('memory_'):return self.memory.dispatch(op[7:],args)
  if isinstance(op,str) and op.startswith('fleet_'):return self.fleet.dispatch(op,args)
  if isinstance(op,str) and op.startswith('dock_'):return self.dock.dispatch(op,args)
  if isinstance(op,str) and op.startswith('evidence_'):return self.evidence.dispatch(op,args)
  demo=args.get('demo') is True
  if op=='callosum_inquiry':
   result=callosum.inquiry(args.get('text',''),self.demo_root if demo else self.store,args.get('lexicon'))
   return dict(result,inquiry_digest=callosum.digest(result))
  if op=='callosum_packet':
   result=callosum.inquiry(args.get('text',''),self.demo_root if demo else self.store,args.get('lexicon'))
   if args.get('inquiry_digest')!=callosum.digest(result):raise ValueError('Archive results changed; investigate again before saving.')
   return callosum.prepare(result,args.get('choice'),verify=args.get('verify') is True)
  if op=='shelf_inspect':return self.shelf_inspect(args.get('path',''),demo)
  if op=='shelf_start':return self.shelf_start(args.get('token'),args.get('mode'))
  if op=='shelf_job':return dict(self.shelf_job)
  if op=='shelf_status':return self.shelf_status(demo)
  if op=='shelf_search':return self.shelf_search(args.get('query',''),demo)
  if op=='shelf_verify':return self.shelf_verify(args.get('id'),demo,args.get('recover') is True)
  if op=='kairos_cases':return [{'id':c.id,'title':c.title,'story':c.story} for c in kairos.CASES.values()]
  if op=='kairos_start':return self.kairos.start(args.get('scenario'),self.school.dialogue_state()['pace'])
  if op=='kairos_step':return self.kairos.step(args.get('token'),args.get('action'))
  if op=='kairos_compare':return kairos.compare()
  if op=='site_options':
   card=next(c for c in atlas.find('website rescue') if c['id']=='local-business-theme')
   return {'patterns':site_forge.PATTERNS,'palettes':{k:v[0] for k,v in site_forge.PALETTES.items()},'blocks':site_forge.BLOCKS,'sources':site_forge.PINS,'atlas':card,'route':atlas.route(card['id']),'pinset':site_forge.verify_sources()}
  if op=='site_starter':
   r=site_forge.starter_recipe(args.get('starter'))
   return {'recipe':r,'content':site_forge.sample(r['starter']) if args.get('practice') is True else site_forge.empty()}
  if op=='site_status':
   result=site_forge.status(args.get('recipe'),args.get('content'))
   pace=self.school.dialogue_state()['pace']
   if not result['missing'] and result['optional']:
    import itertools
    ids=['optional-'+str(i) for i in range(len(result['optional']))]
    choices=list(itertools.product(['yes','no'],repeat=len(ids)))
    case={'question':'Which optional information is available to confirm?','goal':'Ask only when an optional detail would justify the declared cost.','hypotheses':[{'id':'possibility-'+str(i),'predictions':dict(zip(ids,v))} for i,v in enumerate(choices)],'tests':[{'id':k,'cost':1.01 if pace=='none' else .8 if pace=='fewer' else .15,'risk':0} for k in ids],'reports':[]}
    receipt=self.reason(case)['receipt'];probe=receipt.get('next_probe')
    result['motif']={'result':receipt['result'],'question':result['optional'][ids.index(probe['id'])] if probe and probe['id'] in ids else None,'basis':'Hypothetical availability, not a claim about the business.'}
   return result
  if op=='site_build':return site_forge.make_site(args.get('recipe'),args.get('content'))
  if op=='site_pack':return site_forge.pack(args.get('kind'),args.get('recipe'),args.get('content'))
  if op=='site_unpack':return site_forge.unpack(args.get('packet'))
  if op=='collection_review_plan':return review_plan.plan(**args)
  if op=='collection_memory':return self.school.collection_memory(**args)
  if op=='dialogue_state':return self.school.dialogue_state(args.get('goal',''))
  if op=='dialogue_feedback':return self.school.dialogue_feedback(**args)
  if op=='dialogue_compose':return dialogue.compose(args)
  if op=='dialogue_prepare':return dialogue.prepare(args)
  if op=='cartridge_catalog':return cartridge.catalog(self.school)
  if op=='cartridge_export':return cartridge.export_one(self.school,args.get('goal',''))
  if op=='cartridge_practice':return cartridge.practice()
  if op=='cartridge_preview':return cartridge.preview(self.school,args.get('cartridge'))
  if op=='cartridge_check':return cartridge.own_check(args.get('cartridge'),args.get('trial'))
  if op=='cartridge_keep':return cartridge.keep(self.school,args.get('cartridge'),args.get('trial'),args.get('review_sha256'),args.get('confirmed'))
  if op=='school_state':return self.school.state(args.get('goal',''))
  if op=='school_verify':return verify_school(args.get('tool'),args.get('holdout'))
  if op=='school_python':return make_python(args.get('tool'),args.get('holdout'))
  if op=='school_save':return self.school.save(args.get('goal',''),args.get('tool'),args.get('holdout'),args.get('confirmed'),args.get('revision',False))
  if op=='school_feedback':return self.school.feedback(args.get('style'),args.get('helpful'),args.get('confirmed'))
  if op=='school_export':return self.school.export()
  if op=='search':return self.search(args.get('query',''),demo)
  if op=='status':return self.status(demo)
  if op=='source':return self.source(args.get('id',''))
  if op=='route':return self.route(args.get('id',''))
  if op=='inspect':return self.inspect(args.get('path',''))
  if op=='import':return self.start_import(args.get('token',''))
  if op=='demo':return self.start_import('',True)
  if op=='job':return self.job_status()
  if op=='reason':return self.reason(args.get('case'))
  if op=='archive_case':return self.archive_case(args.get('occurrence'),demo)
  if op=='reason_example':return json.loads((ROOT/'donors/motif/reason-spine-001.json').read_text())
  if op=='models':return self.local_list()
  if op=='model':return self.local_ask(args.get('name',''),args.get('prompt',''))
  raise ValueError('Unknown operation.')
def serve(w,port=0,open_browser=True,start_page="/"):
 token=secrets.token_urlsafe(32)
 assets={'/first-light':('web/first-light.html','text/html'),'/first-light.js':('web/first-light.js','text/javascript'),'/first-light.css':('web/first-light.css','text/css'),'/furnished':('web/furnished.html','text/html'),'/furnished.js':('web/furnished.js','text/javascript'),'/furnished.css':('web/furnished.css','text/css'),'/house':('web/house.html','text/html'),'/house.js':('web/house.js','text/javascript'),'/house.css':('web/house.css','text/css'),'/nursery':('web/nursery.html','text/html'),'/nursery.js':('web/nursery.js','text/javascript'),'/correspondence':('web/correspondence.html','text/html'),'/correspondence.js':('web/correspondence.js','text/javascript'),'/heartbeat.js':('web/heartbeat.js','text/javascript'),'/living-desk':('web/living-desk.html','text/html'),'/living-desk.js':('web/living-desk.js','text/javascript'),'/legal-study':('web/legal-study.html','text/html'),'/legal-study.js':('web/legal-study.js','text/javascript'),'/law-navigator':('web/law-navigator.html','text/html'),'/law-navigator.js':('web/law-navigator.js','text/javascript'),'/law-navigator.css':('web/law-navigator.css','text/css'),'/covenant-bench':('web/covenant-bench.html','text/html'),'/covenant-bench.js':('web/covenant-bench.js','text/javascript'),'/covenant-bench.css':('web/covenant-bench.css','text/css'),'/covenant':('web/covenant.html','text/html'),'/covenant.js':('web/covenant.js','text/javascript'),'/covenant.css':('web/covenant.css','text/css'),'/callosum':('web/callosum.html','text/html'),'/callosum.js':('web/callosum.js','text/javascript'),'/memory-home':('web/memory-home.html','text/html'),'/memory-home.js':('web/memory-home.js','text/javascript'),'/memory-home.css':('web/memory-home.css','text/css'),'/archive-field':('web/archive-field.html','text/html'),'/archive-field.js':('web/archive-field.js','text/javascript'),'/archive-field.css':('web/archive-field.css','text/css'),'/phone-dock':('web/phone-dock.html','text/html'),'/phone-dock.js':('web/phone-dock.js','text/javascript'),'/phone-dock.css':('web/phone-dock.css','text/css'),'/pipeline':('web/pipeline.html','text/html'),'/pipeline.css':('web/pipeline.css','text/css'),'/pipeline.js':('web/pipeline.js','text/javascript'),'/evidence':('web/evidence.html','text/html'),'/evidence.css':('web/evidence.css','text/css'),'/evidence.js':('web/evidence.js','text/javascript'),'/first-fruit':('web/first-fruit.html','text/html'),'/first-fruit.css':('web/first-fruit.css','text/css'),'/first-fruit-ui.mjs':('web/first-fruit-ui.mjs','text/javascript'),'/first-fruit-engine.mjs':('web/first-fruit-engine.mjs','text/javascript'),'/first-fruit-scopes':('donors/first-fruit/scope-candidates.json','application/json'),'/first-fruit-return.js':('web/first-fruit-return.js','text/javascript'),'/hotstreak':('web/hotstreak.html','text/html'),'/hotstreak.css':('web/hotstreak.css','text/css'),'/hotstreak-ui.mjs':('web/hotstreak-ui.mjs','text/javascript'),'/hotstreak-engine.mjs':('web/hotstreak-engine.mjs','text/javascript'),'/hotstreak-witness.mjs':('web/hotstreak-witness.mjs','text/javascript'),'/hotstreak-save.mjs':('web/hotstreak-save.mjs','text/javascript'),'/resource':('web/resource.html','text/html'),'/resource.css':('web/resource.css','text/css'),'/resource-ui.mjs':('web/resource-ui.mjs','text/javascript'),'/resource-engine.mjs':('web/resource-engine.mjs','text/javascript'),'/resource-feast.mjs':('web/resource-feast.mjs','text/javascript'),'/resource-cards':('practice/resource/Jubilee-Seed-and-Skill-Cards.pdf','application/pdf'),'/archive-shelf':('web/archive-shelf.html','text/html'),'/archive-shelf.js':('web/archive-shelf.js','text/javascript'),'/archive-shelf.css':('web/archive-shelf.css','text/css'),'/planz':('web/planz.html', 'text/html'),'/planz.css':('web/planz.css', 'text/css'),'/planz-native.mjs':('web/planz-native.mjs', 'text/javascript'),'/planz-phase.mjs':('web/planz-phase.mjs', 'text/javascript'),'/planz-engine.mjs':('web/planz-engine.mjs', 'text/javascript'),'/planz-seed.mjs':('web/planz-seed.mjs', 'text/javascript'),'/planz-ui.mjs':('web/planz-ui.mjs', 'text/javascript'),'/planz-handoff.js':('web/planz-handoff.js', 'text/javascript'),'/settlement':('web/settlement.html','text/html'),'/settlement-ui.mjs':('web/settlement-ui.mjs','text/javascript'),'/settlement.css':('web/settlement.css','text/css'),'/settlement-engine.mjs':('web/settlement-engine.mjs','text/javascript'),'/settlement-witness.mjs':('web/settlement-witness.mjs','text/javascript'),'/settlement-reclamation.mjs':('web/settlement-reclamation.mjs','text/javascript'),'/plenty-native.mjs':('web/plenty-native.mjs','text/javascript'),'/clockwork-native.mjs':('web/clockwork-native.mjs','text/javascript'),'/kairos':('web/kairos.html','text/html'),'/kairos.js':('web/kairos.js','text/javascript'),'/kairos.css':('web/kairos.css','text/css'),'/reclamation-core.js':('web/reclamation-core.js','text/javascript'),'/site-forge':('web/site-forge.html','text/html'),'/site-forge.js':('web/site-forge.js','text/javascript'),'/site-forge.css':('web/site-forge.css','text/css'),'/collection-native.js':('web/collection-native.js','text/javascript'),'/collection-bind.js':('web/collection-bind.js','text/javascript'),'/collection-ui.mjs':('web/collection-ui.mjs','text/javascript'),'/collection-renderer.mjs':('web/collection-renderer.mjs','text/javascript'),'/':('web/desk.html','text/html'),'/school':('web/school.html','text/html'),'/desk.js':('web/desk.js','text/javascript'),'/desk.css':('web/desk.css','text/css'),'/jarvis-useful-delta.mjs':('web/jarvis-useful-delta.mjs','text/javascript'),'/advanced':('web/index.html','text/html'),'/school.js':('web/school.js','text/javascript'),'/school.css':('web/school.css','text/css'),'/carp-engine.js':('web/carp-engine.js','text/javascript'),'/app.js':('web/app.js','text/javascript'),'/style.css':('web/style.css','text/css'),'/living-lexicon.js':('web/living-lexicon.js','text/javascript'),'/atlas':('atlas/Static-Atlas-003.html','text/html')}
 for source in covenant_bench.bundled().values():
  assets[source["pdf_path"]]=("authority-031/"+source["pdf"],"application/pdf")
 class Handler(BaseHTTPRequestHandler):
  timeout=120
  def log_message(self,*a):pass
  def response(self,data,typ='application/json',code=200,atlas_page=False):
   if typ=='application/json':data=canonical(data).encode()
   self.send_response(code);self.send_header('Content-Type',typ+'; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer')
   csp="default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
   if self.path=='/resource':csp="default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' blob: data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
   if self.path in ('/site-forge','/furnished'):csp="default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
   if atlas_page:csp="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
   self.send_header('Content-Security-Policy',csp);self.end_headers();self.wfile.write(data)
  def do_GET(self):
   if self.headers.get('Host')!=host or self.path not in assets:return self.response({'error':'Unavailable'},code=404)
   p,typ=assets[self.path]
   if self.path.startswith('/authority-031/'):
    try:covenant_bench.bundled()
    except ValueError:return self.response({'error':'Source integrity check failed.'},code=409)
   if not (ROOT/p).is_file():return self.response({'error':'Optional local material unavailable'},code=404)
   return self.response((ROOT/p).read_bytes(),typ,atlas_page=self.path=='/atlas')
  def do_POST(self):
   if self.path!='/api' or self.headers.get('Host')!=host or self.headers.get('Origin')!=origin or not secrets.compare_digest(self.headers.get('X-Workshop-Key',''),token):return self.response({'error':'Local workshop session required'},code=403)
   try:
    n=int(self.headers.get('Content-Length','0'))
    if not 0<n<=2850000:raise ValueError('Request text too large.')
    data=json.loads(self.rfile.read(n))
    if not isinstance(data,dict) or not isinstance(data.get('args',{}),dict):raise ValueError('Invalid request.')
    if n>100000 and not str(data.get('op')).startswith(('study_','library_')) and data.get('op') not in ('covenant_extract_docx','covenant_extract_pdf','covenant_compare','covenant_proofread','bench_import_pdf','bench_hearing','bench_export','bench_reopen','bench_challenge'):raise ValueError('Request text too large.')
    out=w.dispatch(data.get('op'),data.get('args',{}));return self.response(out)
   except Exception as e:return self.response({'error':str(e)[:500]},code=400)
 server=ThreadingHTTPServer(('127.0.0.1',port),Handler);host='127.0.0.1:'+str(server.server_port);origin='http://'+host;url=origin+start_page+'#'+token
 print('WORKSHOP_URL='+url,flush=True);print('Local only. Leave this window open; Ctrl+C closes the desk.',flush=True)
 if open_browser:webbrowser.open(url)
 try:server.serve_forever()
 except KeyboardInterrupt:pass
 finally:server.server_close()
def main():
 p=argparse.ArgumentParser();p.add_argument('--store',type=Path,default=DEFAULT);p.add_argument('--demo-root',type=Path);p.add_argument('--port',type=int,default=0);p.add_argument('--no-browser',action='store_true');p.add_argument('--local-model',action='store_true');p.add_argument('--school-store',type=Path);p.add_argument('--fleet-store',type=Path);p.add_argument('--memory-home',type=Path);p.add_argument('--managed-rooms',action='store_true');p.add_argument('--covenant',action='store_true');p.add_argument('--covenant-bench',action='store_true');p.add_argument('--law-navigator',action='store_true');p.add_argument('--legal-study',action='store_true');p.add_argument('--living-desk',action='store_true');p.add_argument('--correspondence',action='store_true');p.add_argument('--nursery',action='store_true');p.add_argument('--house',action='store_true');p.add_argument('--furnished',action='store_true');p.add_argument('--first-light',action='store_true');a=p.parse_args()
 os.umask(0o077)
 if a.managed_rooms:
  from static_memory import default_home
  from memory_room import adopt
  home=a.memory_home or default_home()
  a.school_store=a.school_store or adopt(home,'school')
  a.fleet_store=a.fleet_store or adopt(home,'ghot')
  print('Managed school: '+str(a.school_store or 'original default')+'; managed GHoT: '+str(a.fleet_store or 'original default'),flush=True)
 serve(Workshop(a.store,a.demo_root,a.local_model,a.school_store,a.fleet_store,a.memory_home),a.port,not a.no_browser,'/first-light' if a.first_light else '/furnished' if a.furnished else '/house' if a.house else '/nursery' if a.nursery else '/correspondence' if a.correspondence else '/living-desk' if a.living_desk else '/legal-study' if a.legal_study else '/law-navigator' if a.law_navigator else '/covenant-bench' if a.covenant_bench else '/covenant' if a.covenant else '/')
if __name__=='__main__':main()
