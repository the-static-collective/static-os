"""Bounded copy-only routing, metadata timeline and explicit external tool bridge."""
from pathlib import Path
from datetime import datetime,timezone
import csv, io, json, hashlib, re, sqlite3, tempfile, shutil, secrets, time, zipfile, subprocess
from contextlib import closing
from xml.parsers import expat
import evidence_desk as E
MAX_XML=512*1024*1024; MAX_ROWS=200000; MAX_TABLE=32*1024*1024
SCHEMA='static.evidence.timeline/v1'
def utc(v):
 return v.astimezone(timezone.utc).isoformat(timespec='microseconds').replace('+00:00','Z')
def timestamp(raw,encoding):
 try:
  if encoding=='iso-offset':
   ensure=E.ensure
   ensure(isinstance(raw,str) and re.fullmatch(r'\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)',raw),'Timestamp lacks explicit offset or is not strict ISO.')
   d=datetime.fromisoformat(raw.replace('Z','+00:00'));return utc(d)
  if encoding in ('epoch-ms','epoch-s','mtime-ns'):
   if isinstance(raw,bool) or not re.fullmatch(r'-?\d{1,20}',str(raw)):return None
   v=int(raw);div={'epoch-ms':1000,'epoch-s':1,'mtime-ns':1000000000}[encoding]
   return utc(datetime.fromtimestamp(v/div,timezone.utc))
 except (ValueError,OverflowError,OSError,TypeError):return None
 return None
def observation(batch,item,locator,field,raw,encoding,category,basis):
 raw=str(raw)[:256] if raw is not None else None
 addr={'batch':batch['id'],'item':item['id'],'sha256':item['sha256'],'locator':str(locator),'field':field}
 return {'id':E.digest(addr),'source':addr,'path':item['rel'],'category':category,'basis':basis,'raw':raw,'encoding':encoding,'utc':timestamp(raw,encoding) if raw is not None else None}
def checked_file(root,b,r,which='01-preserved'):
 p=E.file_at(root,b,r,which);E.ensure(E.filehash(p)==r['sha256'],'Source copy bytes no longer agree with manifest.');return p
def file_times(m):
 out=[]
 for b in m['batches']:
  for r in b['files']:
   if r.get('source_time_kind'):
    out.append(observation(b,r,'archive member','dos_time',E.canonical(r.get('source_raw_time')),'unmapped','archive-member-time','ZIP DOS timestamp; timezone unknown; never an event time.'))
   else:out.append(observation(b,r,'file','source_mtime_ns',r['mtime_ns'],'mtime-ns','filesystem','Observed filesystem modified time only, not a message/recording date.'))
 return out
def sms_xml(stream,max_bytes=MAX_XML,max_rows=MAX_ROWS):
 """Documented SyncTech XML structure; no message bodies, addresses, attachments or text returned."""
 parser=expat.ParserCreate();rows=[];depth=0;root=None;read=0;ordinal=0
 def deny(*args):raise ValueError('DTD/entities refused.')
 parser.StartDoctypeDeclHandler=deny;parser.EntityDeclHandler=deny;parser.ExternalEntityRefHandler=deny
 def start(name,attrs):
  nonlocal depth,root,ordinal
  depth+=1;E.ensure(depth<=32,'XML nesting exceeds limit.')
  if depth==1:
   E.ensure(name in ('smses','calls'),'Not a supported SMS Backup & Restore root.');root=name
  elif depth==2 and ((root=='smses' and name in ('sms','mms')) or (root=='calls' and name=='call')):
   ordinal+=1;E.ensure(ordinal<=max_rows,'Record limit exceeded; full index not admitted.')
   rows.append({'record':ordinal,'kind':name,'date':attrs.get('date')})
 def end(name):
  nonlocal depth
  depth-=1
 parser.StartElementHandler=start;parser.EndElementHandler=end
 while True:
  data=stream.read(64*1024);read+=len(data);E.ensure(read<=max_bytes,'XML byte limit exceeded.')
  if not data:break
  parser.Parse(data,False)
 parser.Parse(b'',True);E.ensure(root is not None,'No supported XML root.')
 return {'root':root,'rows':rows,'bytes':read}
def is_sms_xml_name(r):
 return r['rel'].lower().endswith('.xml') and bool(re.search(r'(?:^|[/_-])(?:sms|smses|calls|calllog|backup)(?:[/_.-]|\d|$)',r['rel'].lower()))
def parse_xml_item(p,r):
 if p.suffix.lower()=='.xml':
  with p.open('rb') as f:return sms_xml(f),None
 # Explicitly recognized SMS backup ZIP filename plus single XML member only; no extraction.
 E.ensure(p.suffix.lower()=='.zip','Not a supported backup file.')
 with zipfile.ZipFile(p,'r') as z:
  files=[x for x in z.infolist() if not x.is_dir()]
  E.ensure(len(files)==1 and files[0].filename.lower().endswith('.xml'),'Only a ZIP with one XML member is supported by this route.')
  x=files[0];E.ensure(x.file_size<=MAX_XML and not x.flag_bits&1,'Encrypted or oversized XML member held.')
  with z.open(x) as f:return sms_xml(f),x.filename
def db_metadata(root,b,r,interpret=False):
 related=[x for x in b['files'] if x['rel']==r['rel'] or x['rel'] in [r['rel']+s for s in ('-wal','-shm','-journal')]]
 E.ensure(sum(x['size'] for x in related)<=512*1024*1024,'Database group exceeds native review limit.')
 with tempfile.TemporaryDirectory(prefix='pipeline-db-',dir=root/'04-reports') as d:
  for x in related:E.copy_one(checked_file(root,b,x),Path(d)/Path(x['rel']).name,x)
  p=Path(d)/Path(r['rel']).name
  with closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=1)) as db:
   db.execute('PRAGMA query_only=ON');db.execute('PRAGMA trusted_schema=OFF');st=time.monotonic();db.set_progress_handler(lambda:int(time.monotonic()-st>5),10000)
   tables=[x[1] for x in db.execute('PRAGMA table_list') if x[2]=='table' and not x[1].startswith('sqlite_')][:100]
   out={'tables':tables,'sidecars':[x['rel'] for x in related if x!=r],'group':[{k:x[k] for k in ('rel','sha256','size')} for x in related],'events':[]}
   if 'sms' in tables:
    cols={x[1] for x in db.execute('PRAGMA table_info(sms)')}
    if {'_id','date'}<=cols:
     # No body, number or contact fields are selected.
     for rid,date in db.execute('SELECT _id,date FROM sms ORDER BY _id LIMIT ?',(MAX_ROWS+1,)):
      E.ensure(len(out['events'])<MAX_ROWS,'SMS row bound reached; no partial result admitted.')
      raw=date if isinstance(date,(int,str)) else None
      out['events'].append(observation(b,r,'sms/_id='+str(rid)[:120],'date',raw,'epoch-ms' if interpret else 'unmapped','current-sms-row','Current readable database row; operator selected epoch-ms mapping.' if interpret else 'Current readable database row; date units not attested.'))
   return out
def table_columns(root,item):
 m=E.open_manifest(root);b,r=E.lookup(m,item);E.ensure(r['rel'].lower().endswith(('.csv','.tsv')) and r['size']<=MAX_TABLE,'Choose a bounded CSV or TSV item.')
 p=checked_file(root,b,r)
 with p.open('r',encoding='utf-8-sig',newline='') as f:
  reader=csv.reader(f,delimiter='\t' if p.suffix.lower()=='.tsv' else ',');head=next(reader,[])
 E.ensure(0<len(head)<=150 and len(set(head))==len(head) and all(len(x)<=150 for x in head),'Ambiguous or oversized table headers.')
 return {'item':item,'columns':head,'path':r['rel'],'sha256':r['sha256'],'note':'Choose an actual timestamp column and documented encoding. No naive timezone guessing.'}
def mapped_table(root,b,r,mapping):
 E.ensure(mapping.get('encoding') in ('iso-offset','epoch-ms','epoch-s','unmapped'),'Unsupported time mapping.')
 head=table_columns(root,r['id'])['columns'];col=mapping.get('column');E.ensure(col in head,'Choose an exact header.')
 p=checked_file(root,b,r);items=[]
 with p.open('r',encoding='utf-8-sig',newline='') as f:
  reader=csv.DictReader(f,delimiter='\t' if p.suffix.lower()=='.tsv' else ',')
  for n,row in enumerate(reader,1):
   E.ensure(n<=MAX_ROWS,'Table row bound reached; no partial mapping admitted.')
   E.ensure(None not in row and row.get(col) is not None,'Malformed table row.')
   items.append(observation(b,r,'data-row:'+str(n),col,row.get(col),mapping['encoding'],'tool-report-time','Timestamp as recorded in this report, operator-selected column and encoding; not independently corroborated.'))
 return items
def build_plan(root,options):
 m=E.open_manifest(root);items=[]
 for b in m['batches']:
  for r in b['files']:items.append((b,r))
 E.ensure(len(items)<=100000,'More than 100,000 files in this case; split examination into smaller cases.')
 media=[r['id'] for b,r in items if r['type'] in E.MEDIA];db=[r['id'] for b,r in items if r['type']=='sqlite']
 xml=[r['id'] for b,r in items if is_sms_xml_name(r) or r['rel'].lower().endswith('.zip') and re.search(r'(?:^|[/_-])(?:sms|smses|calls|calllog)(?:[/_.-]|\d|$)',r['rel'].lower())]
 tables=[{'id':r['id'],'path':r['rel']} for b,r in items if r['rel'].lower().endswith(('.csv','.tsv')) and r['size']<=MAX_TABLE]
 images=[r['id'] for b,r in items if r['type']=='image-candidate'];ff=shutil.which('ffprobe')
 limit=int(options.get('probe_limit',12));E.ensure(0<=limit<=60,'Probe at most 60 selected media candidates per run.')
 opts={'probe_media':options.get('probe_media') is True,'probe_limit':limit,'sms_ms':options.get('sms_ms') is True,'mappings':options.get('mappings',[])}
 E.ensure(isinstance(opts['mappings'],list) and len(opts['mappings'])<=20,'Too many mappings.')
 allowed={x['id'] for x in tables};seen=set()
 for x in opts['mappings']:
  E.ensure(isinstance(x,dict) and set(x)=={'item','column','encoding','basis'} and x['item'] in allowed and x['item'] not in seen and isinstance(x['basis'],str) and 1<=len(x['basis'].strip())<=300,'Invalid table mapping or missing interpretation basis.');seen.add(x['item']);E.ensure(x['encoding'] in ('iso-offset','epoch-ms','epoch-s','unmapped') and x['column'] in table_columns(root,x['item'])['columns'],'Invalid table time mapping.')
 steps=[{'id':'verify','tool':'Byte witness','state':'ready','count':len(items),'why':'Recheck preserved and working copies before analysis.'},{'id':'file-times','tool':'Native file inventory','state':'after verify','count':len(items),'why':'Retain source modification times as metadata, never event times.'},
 {'id':'xml','tool':'SyncTech XML metadata reader','state':'after verify' if xml else 'not applicable','count':len(xml),'why':'Recognized backup filename candidates; verify XML root and parse only date attributes.'},
 {'id':'sqlite','tool':'Native SQLite schema/date review','state':'after verify' if db else 'not applicable','count':len(db),'why':'Fresh temporary copy including sidecars; no bodies or contacts; numeric date mapping explicit.'},
 {'id':'media','tool':'FFprobe','state':'after verify' if media and opts['probe_media'] and ff and limit else 'held / not applicable','count':min(len(media),limit),'why':'Requires trusted installed FFprobe and opt-in; metadata, never recording identity.'},
 {'id':'reports','tool':'Mapped CSV/TSV timestamps','state':'after verify' if opts['mappings'] else 'held — choose column and encoding','count':len(opts['mappings']),'why':'No timezone guessing or semantic merge.'},
 {'id':'aleapp','tool':'ALEAPP','state':'manual or explicit trusted CLI bridge','count':len(m['batches']),'why':'Only acquired working folders/archives; inspect version and imports. Not needed for ordinary XML.'},
 {'id':'carve','tool':'PhotoRec / Autopsy','state':'manual review only','count':len(images),'why':'Image filename candidates are not proof of suitable decrypted media; no device or original-media action.'}]
 return {'schema':'static.evidence-tool-plan/v1','manifest_sha256':E.digest(m),'options':opts,'steps':steps,'xml':xml[:100],'db':db[:100],'media':media[:limit],'media_total':len(media),'db_total':len(db),'xml_total':len(xml),'table_candidates':tables[:100],'ffprobe':ff,'authority':'NONE','note':'Metadata analysis of supplied verified copies; external tools are separate explicit decisions.'}
def run(root,plan,progress=lambda s:None):
 m=E.open_manifest(root);E.ensure(E.digest(m)==plan['manifest_sha256'],'Manifest changed; assemble again.')
 # Recompute the plan, so no submitted task list or executable path can grant authority.
 E.ensure(plan==build_plan(root,plan['options']),'Tool plan changed; assemble again.')
 v=E.verify_case(root,progress);E.ensure(v['result']['all_match'],'Case copy mismatch; analysis held. Review verification receipt.')
 events=file_times(m);results=[];held=[];total=len(plan['xml'])+len(plan['db'])+len(plan['media'])+len(plan['options']['mappings']);i=0
 def handle(which,item,fn):
  nonlocal i
  b,r=E.lookup(m,item);progress(f'{which}: {i+1} of {total} candidate tasks')
  try:
   val,obs=fn(b,r);E.ensure(len(events)+len(obs)<=500000,'Timeline event budget reached; this candidate is held.');events.extend(obs);results.append({'task':which,'item':item,**val})
  except Exception as e:held.append({'task':which,'item':item,'reason':str(e)[:220]})
  i+=1
 def readxml(b,r):
  out,member=parse_xml_item(checked_file(root,b,r),r);obs=[observation(b,r,('zip:'+member+'/' if member else '')+x['kind']+'['+str(x['record'])+']','date',x['date'],'epoch-ms','backup-'+x['kind'],'SyncTech backup record date in epoch milliseconds; backup record, not independent proof of event.') for x in out['rows']]
  return {'kind':out['root'],'rows':len(obs),'source_member':member},obs
 for item in plan['xml']:handle('sms-backup-xml',item,readxml)
 def read_db(b,r):
  d=db_metadata(root,b,r,plan['options']['sms_ms']);obs=d.pop('events');return {**d,'rows':len(obs)},obs
 for item in plan['db']:handle('sqlite-current-metadata',item,read_db)
 if plan['options']['probe_media'] and plan['ffprobe']:
  for item in plan['media']:
   handle('ffprobe',item,lambda b,r:({'probe':E.media_probe(root,r['id'],True)},[]))
 for mapping in plan['options']['mappings']:
  def read_table(b,r):
   obs=mapped_table(root,b,r,mapping);return {'mapping':mapping,'rows':len(obs)},obs
  handle('mapped-report',mapping['item'],read_table)
 if plan['xml_total']>len(plan['xml']):held.append({'task':'xml','reason':'More than 100 XML candidates; use smaller batches.'})
 if plan['db_total']>len(plan['db']):held.append({'task':'sqlite','reason':'More than 100 database candidates; use smaller batches.'})
 if plan['media_total']>len(plan['media']) or not plan['options']['probe_media'] and plan['media_total']:held.append({'task':'ffprobe','reason':'Unprobed media remains; never treat absence of probe as absence of audio.'})
 if plan['table_candidates'] and len(plan['options']['mappings'])<len(plan['table_candidates']):held.append({'task':'report-time','reason':'Unmapped CSV/TSV timestamp columns remain held.'})
 events.sort(key=lambda o:(o['utc'] is None,o['utc'] or '',o['id']))
 body={'schema':SCHEMA,'created_utc':E.now(),'manifest_sha256':plan['manifest_sha256'],'verification_receipt':v['receipt'],'plan':plan,'observations':events,'results':results,'held':held,'authority':'NONE','boundary':'Source-linked observations only. Near dates, same bytes and matching text never prove identity, deletion, chronology or attribution.'}
 path=root/'04-reports'/('timeline-'+secrets.token_hex(8)+'.json');E.write_new(path,E.canonical({'body':body,'sha256':E.digest(body)})+'\n')
 return {'timeline':path.name,'observations':len(events),'dated':sum(x['utc'] is not None for x in events),'undated':sum(x['utc'] is None for x in events),'tasks_completed':len(results),'held':held,'report':str(path)}
def open_timeline(root,name):
 E.ensure(isinstance(name,str) and re.fullmatch(r'timeline-[0-9a-f]{16}\.json',name),'Select a saved timeline.')
 p=root/'04-reports'/name;E.ensure(p.is_file() and p.resolve()==p and p.stat().st_size<=350*1024*1024,'Timeline unavailable or exceeds bound.')
 val=json.loads(p.read_text(encoding='utf-8'));d=val['body'];E.ensure(val['sha256']==E.digest(d) and d['schema']==SCHEMA,'Timeline checksum mismatch.')
 return d
def list_saved(root):
 return sorted([p.name for p in (root/'04-reports').glob('timeline-*.json') if p.is_file()],reverse=True)
def timeline_view(root,name,category='all',start='',end='',offset=0,query=''):
 d=open_timeline(root,name);E.ensure(category=='all' or isinstance(category,str),'Invalid category.')
 for x in [start,end]:E.ensure(not x or re.fullmatch(r'\d{4}-\d{2}-\d{2}',x),'Use YYYY-MM-DD.')
 E.ensure(not start or not end or start<=end,'Date range reversed.')
 query=str(query).casefold()[:200];offset=max(0,int(offset));rows=[];types={}
 for o in d['observations']:
  types[o['category']]=types.get(o['category'],0)+1
  if category!='all' and o['category']!=category:continue
  if (start or end) and (not o['utc'] or (start and o['utc'][:10]<start) or (end and o['utc'][:10]>end)):continue
  if query and query not in (o['path']+' '+o['source']['locator']+' '+o['category']).casefold():continue
  rows.append(o)
 return {'total':len(rows),'items':rows[offset:offset+80],'offset':offset,'types':types,'held':d['held'],'stale':E.digest(E.open_manifest(root))!=d['manifest_sha256'],'manifest_sha256':d['manifest_sha256'],'note':d['boundary']}
def export_timeline(root,name):
 d=open_timeline(root,name);p=root/'04-reports'/('timeline-export-'+secrets.token_hex(8)+'.csv')
 def cell(v):
  s='' if v is None else str(v)
  return "'"+s if s[:1] in ('=','+','-','@','\t','\r') else s
 with p.open('x',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['Observation ID','UTC if mapped','Raw time','Encoding','Category','Basis','Batch','Item','Source hash','File','Locator','Field'])
  for o in d['observations']:
   s=o['source'];w.writerow([cell(x) for x in (o['id'],o['utc'],o['raw'],o['encoding'],o['category'],o['basis'],s['batch'],s['item'],s['sha256'],o['path'],s['locator'],s['field'])])
 return {'path':str(p),'sha256':E.filehash(p)}
def aleapp_preview(root,batch,executable):
 m=E.open_manifest(root);b=next((b for b in m['batches'] if b['id']==batch),None);E.ensure(b is not None,'Select source batch.')
 p=E.abs_path(executable);E.ensure(p.is_file() and p.name.lower() in ('aleapp.exe','aleapp','aleapp.appimage') and p.stat().st_size<1024*1024*1024,'Choose the trusted extracted ALEAPP CLI executable, not an installer or ZIP.')
 return {'batch':batch,'executable':str(p),'sha256':E.filehash(p),'manifest_sha256':E.digest(m),'source':str(root/'02-working'/b['id']),'authority':'NONE','note':'Hash identifies chosen local executable, not publisher trust. It will execute with your local user rights only after explicit confirmation.'}
def aleapp_run(root,preview,progress=lambda s:None):
 E.ensure(aleapp_preview(root,preview['batch'],preview['executable'])==preview,'Selected executable or manifest changed; review again.')
 v=E.verify_case(root,progress);E.ensure(v['result']['all_match'],'Case copies changed; tool held.')
 plan=E.tool_plan(root,preview['batch'],'ALEAPP');out=Path(plan['output']);log=root/'05-custody'/('aleapp-'+out.name+'.log');exe=preview['executable'];cmd=[exe,'-t','fs','-i',plan['input'],'-o',plan['output']]
 progress('Running explicitly approved ALEAPP CLI on verified working copy only.')
 status='failed_or_interrupted';code=None;err=None
 try:
  with log.open('xb') as f:
   ret=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=900,check=False,cwd=str(Path(exe).parent));code=ret.returncode;status='returned_zero_review_output' if code==0 else 'returned_nonzero'
 except (OSError,subprocess.TimeoutExpired) as e:err=str(e)[:300]
 post=E.verify_case(root,progress);receipt={'tool':'ALEAPP','exe_sha256':preview['sha256'],'command':cmd,'input_parent':preview['batch'],'output':str(out),'log':str(log),'status':status,'exit_code':code,'error':err,'input_still_matches':post['result']['all_match'],'recorded_utc':E.now(),'authority':'NONE','note':'Exit code alone is not parsed-artifact success. Inspect log/reports; import as derived batch only after reviewing them.'}
 p=root/'05-custody'/('aleapp-run-'+out.name+'.json');E.write_new(p,E.canonical(receipt)+'\n');return {**receipt,'receipt':str(p)}

# Exact crossing from ChatGPT export shelf to Evidence Desk. No bulk extraction.
def archive_candidates(raw):
 from archive_shelf import sig,load_json
 from pathlib import PurePosixPath
 p=E.abs_path(raw);E.ensure(p.is_file() and p.suffix.lower()=='.zip','Choose the local ChatGPT export ZIP.')
 identity=sig(p);found=[]
 with zipfile.ZipFile(p) as z:
  meta=load_json(z,'library_files.json');E.ensure(isinstance(meta,list),'Expected library_files.json list in the local export.')
  bybase={}
  for x in z.infolist():
   if not x.is_dir():bybase.setdefault(PurePosixPath(x.filename).name,[]).append(x)
  for item in meta:
   if not isinstance(item,dict):continue
   name=item.get('file_name');fid=item.get('file_id')
   if not isinstance(name,str) or not re.fullmatch(r'(?i)(?:sms|smses|calls|calllog)[a-z0-9_.-]{0,160}\.(?:xml|zip)',name):continue
   if not isinstance(fid,str) or not re.fullmatch(r'file_[0-9a-fA-F]{16,64}',fid):continue
   choices=bybase.get(fid+'.dat',[])
   if len(choices)!=1:continue
   x=choices[0]
   if x.flag_bits&1 or x.file_size>MAX_XML:continue
   found.append({'id':E.digest({'file_id':fid,'member':x.filename,'crc':x.CRC,'bytes':x.file_size,'name':name}),'name':name,'member':x.filename,'size':x.file_size,'crc':x.CRC,'compressed':x.compress_size,'dos_time':list(x.date_time)})
 E.ensure(sig(p)==identity,'Archive changed during metadata inspection.')
 unique={x['id']:x for x in found}
 return {'path':str(p),'identity':identity,'candidates':list(unique.values()),'note':'Only exact file-ID/payload matches of named SMS or call backup candidates. No message content read during scan.'}
def archive_import(root,preview,candidate_id,note,progress=lambda s:None):
 from archive_shelf import sig
 m=E.open_manifest(root);E.ensure(len(m['batches'])<200,'Batch limit reached.');E.ensure(not any(x['kind']=='practice' for x in m['batches']),'Real archive intake belongs in a separate real case (practice test uses a synthetic export in an empty case).')
 p=E.abs_path(preview['path']);E.ensure(not E.under(p,root) and not E.under(root,p),'Archive must be separate from case.')
 fresh=archive_candidates(str(p));E.ensure(fresh==preview,'Archive identity or candidate mapping changed; inspect again.')
 c=next((x for x in preview['candidates'] if x['id']==candidate_id),None);E.ensure(c is not None,'Select one exact reviewed candidate.')
 E.ensure(shutil.disk_usage(root).free>2*c['size']+16*1024*1024,'Insufficient space for two complete copies.')
 E.ensure(not any(x.get('archive_locator',{}).get('candidate_id')==candidate_id and x.get('archive_locator',{}).get('identity')==preview['identity'] for x in m['batches']),'This exact archive member is already admitted.')
 bid='b-'+secrets.token_hex(8);pres=root/'01-preserved'/bid;work=root/'02-working'/bid;pres.mkdir();work.mkdir()
 dest=pres/E.safe_rel(c['name']);h=hashlib.sha256();count=0
 with zipfile.ZipFile(p) as z:
  x=z.getinfo(c['member']);E.ensure(x.CRC==c['crc'] and x.file_size==c['size'],'Archive member changed.')
  with z.open(x) as f,dest.open('xb') as o:
   for data in iter(lambda:f.read(E.CHUNK),b''):
    count+=len(data);E.ensure(count<=c['size'],'Member exceeds declared size.');h.update(data);o.write(data);progress('Preserving selected archive member: '+str(count)+' / '+str(c['size'])+' bytes')
   o.flush();__import__('os').fsync(o.fileno())
  E.ensure(count==c['size'] and E.filehash(dest)==h.hexdigest(),'Preserved member copy mismatch.')
  check=hashlib.sha256()
  with z.open(x) as f:
   for data in iter(lambda:f.read(E.CHUNK),b''):check.update(data)
  E.ensure(check.hexdigest()==h.hexdigest(),'Second source-member read mismatch.')
 E.ensure(sig(p)==preview['identity'],'Archive changed during import.')
 r={'id':E.idfor(bid,c['name']),'rel':c['name'],'size':count,'mtime_ns':None,'source_raw_time':c['dos_time'],'source_time_kind':'ZIP DOS timestamp; timezone unknown','sha256':h.hexdigest(),'type':E.classify(dest),'wav_header_seconds':None}
 E.ensure(E.copy_one(dest,work/E.safe_rel(c['name']),r)==r['sha256'],'Working copy mismatch.')
 locator={'identity':preview['identity'],'candidate_id':candidate_id,'member':c['member'],'crc32':c['crc'],'original_name':c['name'],'dos_time':c['dos_time'],'member_sha256':r['sha256']}
 b={'id':bid,'kind':'historical-backup','parent':None,'practice_lineage':False,'source':str(p),'note':E.clean(note),'recorded_utc':E.now(),'files':[r],'skipped':[],'bytes':count,'archive_locator':locator}
 m['batches'].append(b);E.new_manifest(root,m);return b
