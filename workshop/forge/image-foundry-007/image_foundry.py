#!/usr/bin/env python3
"""Image Foundry 007: fixed native CPU engine, local deferred jobs, independent generated-work custody."""
from __future__ import annotations
import argparse,contextlib,ctypes,errno,fcntl,hashlib,io,json,os,pathlib,re,resource,shutil,signal,stat,subprocess,sys,tempfile,time,uuid,zipfile
from PIL import Image
P=pathlib.Path;ROOT=P(__file__).resolve().parent;HEX=re.compile(r'[0-9a-f]{64}\Z');ID=re.compile(r'[0-9a-f]{32}\Z')
MODEL_ID='sd15-emaonly-safetensors';SCHEMA='static.image-foundry.job/v1';MAX_PNG=16*1024**2
def need(v,m):
 if not v:raise ValueError(m)
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def regular(p):
 need(p.is_absolute() and p.is_file() and not any(q.is_symlink() for q in (p,*p.parents)) and not str(p).startswith(('/dev/','/sys/','/proc/')),'Expected ordinary unlinked local file.')
 return p
def digest_file(p,max_bytes=8*1024**3):
 regular(p);size=p.stat().st_size;need(0<size<=max_bytes,'File size outside checked bounds')
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def atomic(p,data):
 p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 fd,n=tempfile.mkstemp(prefix='.image-foundry-',dir=p.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.replace(n,p)
  d=os.open(p.parent,os.O_DIRECTORY);os.fsync(d);os.close(d)
 finally:
  if os.path.exists(n):os.unlink(n)
def read_json(p,cap=2*1024**2):
 need(p.is_file() and not p.is_symlink() and p.stat().st_size<=cap,'Missing or unsafe record')
 return json.loads(p.read_bytes())
def utc():return __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat()
def network_denial():
 # Linux seccomp is an actual worker-only boundary: no socket creation or connection.
 lib=ctypes.CDLL('libseccomp.so.2',use_errno=True)
 lib.seccomp_init.argtypes=[ctypes.c_uint32];lib.seccomp_init.restype=ctypes.c_void_p
 lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p];lib.seccomp_syscall_resolve_name.restype=ctypes.c_int
 lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint];lib.seccomp_rule_add.restype=ctypes.c_int
 lib.seccomp_load.argtypes=[ctypes.c_void_p];lib.seccomp_load.restype=ctypes.c_int
 lib.seccomp_release.argtypes=[ctypes.c_void_p];lib.seccomp_release.restype=None
 ctx=lib.seccomp_init(0x7fff0000);need(ctx,'Seccomp unavailable')
 try:
  for name in ('socket','socketpair','connect','bind','listen','accept','accept4','sendto','recvfrom','sendmsg','recvmsg'):
   n=lib.seccomp_syscall_resolve_name(name.encode())
   if n>=0:need(lib.seccomp_rule_add(ctx,0x00050000|errno.EPERM,n,0)==0,'Socket rule failed')
  need(lib.seccomp_load(ctx)==0,'Network-denial filter could not be loaded')
 finally:lib.seccomp_release(ctx)
def host_available():
 try:
  row=next(x for x in P('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))
  return int(row.split()[1])//1024
 except (OSError,StopIteration,ValueError):return 0
def validate(params):
 fields={'schema','prompt','seed','width','height','steps','model','threads','wall_seconds','rss_mib'}
 need(isinstance(params,dict) and set(params)==fields and params['schema']==SCHEMA,'Typed job required')
 p=params['prompt'];need(isinstance(p,str) and 1<=len(p.strip())<=1000 and '\x00' not in p,'Prompt must be bounded text')
 need(type(params['seed']) is int and 0<=params['seed']<2**31,'Use a fixed nonnegative seed')
 for n in ('width','height'):need(type(params[n]) is int and 128<=params[n]<=512 and params[n]%64==0,'Dimensions 128–512, multiples of 64')
 need(type(params['steps']) is int and 1<=params['steps']<=24,'Steps 1–24')
 need(type(params['threads']) is int and 1<=params['threads']<=8,'Threads 1–8')
 need(type(params['wall_seconds']) is int and 5<=params['wall_seconds']<=600,'Wall budget 5–600 seconds')
 need(type(params['rss_mib']) is int and 64<=params['rss_mib']<=7000,'RAM budget 64–7000 MiB')
 need(params['model']==MODEL_ID,'Unknown model reference; no automatic fetch')
 return dict(params)
def witness(path,w,h):
 b=path.read_bytes();need(0<len(b)<=MAX_PNG,'Output size held')
 with Image.open(io.BytesIO(b)) as im:need(im.format=='PNG' and im.size==(w,h),'Output format or dimensions differ');im.verify()
 with Image.open(io.BytesIO(b)) as im:im.load();need(im.size==(w,h),'Decode failed')
 return {'sha256':sha(b),'bytes':len(b),'format':'PNG','width':w,'height':h,'decoded':True}
class Store:
 def __init__(self,home,lock=None):
  self.home=P(home).absolute();need(not self.home.is_symlink(),'Unsafe work home');self.home.mkdir(mode=0o700,parents=True,exist_ok=True)
  self.lock_path=P(lock or ROOT/'engine-model-lock.json')
  self.jobs=self.home/'jobs';self.engines=self.home/'engine-objects';self.returns=self.home/'returns';self.generated=self.home/'first-light-generated'
  for d in (self.jobs,self.engines,self.returns,self.generated):d.mkdir(mode=0o700,exist_ok=True);need(not d.is_symlink(),'Unsafe work directory')
 @contextlib.contextmanager
 def locked(self,name='registry',blocking=True):
  fd=os.open(self.home/(name+'.lock'),os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
  try:
   try:fcntl.flock(fd,fcntl.LOCK_EX|(0 if blocking else fcntl.LOCK_NB))
   except BlockingIOError:raise ValueError('Another worker owns the local execution lease')
   yield
  finally:os.close(fd)
 def lock(self):
  d=read_json(self.lock_path);need(d.get('schema')=='static.image-foundry.lock/v1' and d['model']['id']==MODEL_ID,'Unknown reviewed lock');return d
 def engine_registry(self):
  p=self.home/'engine-registry.json'
  return read_json(p) if p.is_file() else {'active':None,'history':[]}
 def prepare_engine(self,path,confirm):
  need(confirm is True,'Explicit engine custody required')
  d=self.lock()['engine'];need(d.get('binary_sha256') and HEX.fullmatch(d['binary_sha256']),'Engine build is HOLD')
  path=regular(P(path).absolute());need(digest_file(path,128*1024**2)==d['binary_sha256'],'Engine binary differs from reviewed build')
  rec={'schema':'static.image-foundry.engine-object/v1','engine':d};rid=sha(canonical(rec));obj=self.engines/rid
  with self.locked():
   if not obj.exists():
    temp=P(tempfile.mkdtemp(prefix='.engine-',dir=self.engines))
    try:
     shutil.copyfile(path,temp/'sd-cli');os.chmod(temp/'sd-cli',0o700);atomic(temp/'receipt.json',canonical(rec));need(digest_file(temp/'sd-cli')==d['binary_sha256'],'Engine custody copy changed');temp.rename(obj)
    finally:
     if temp.exists():shutil.rmtree(temp)
   self.check_engine(rid)
  return {'id':rid,'state':'checked','active_unchanged':self.engine_registry()['active']}
 def check_engine(self,rid):
  need(isinstance(rid,str) and HEX.fullmatch(rid),'No exact admitted engine')
  obj=self.engines/rid;need(obj.is_dir() and not obj.is_symlink(),'Missing checked engine')
  receipt=read_json(obj/'receipt.json');need(set(x.name for x in obj.iterdir())=={'receipt.json','sd-cli'},'Unexpected engine files')
  need(sha(canonical(receipt))==rid and receipt['engine']==self.lock()['engine'],'Engine receipt differs')
  binary=regular(obj/'sd-cli');need(digest_file(binary,128*1024**2)==receipt['engine']['binary_sha256'],'Engine binary changed')
  return binary
 def activate_engine(self,rid,expected,confirm):
  need(confirm is True,'Explicit engine activation required')
  with self.locked():
   r=self.engine_registry();need(r['active']==expected,'Active engine changed');self.check_engine(rid);need(rid!=expected,'Already active')
   r['history'].append({'from':expected,'to':rid});r['active']=rid;atomic(self.home/'engine-registry.json',canonical(r))
  return {'active':rid}
 def enroll_model(self,path,confirm):
  need(confirm is True,'Explicit model custody required')
  p=regular(P(path).absolute());d=self.lock()['model']
  need(p.stat().st_size==d['bytes'] and digest_file(p)==d['sha256'],'Model bytes differ from approved immutable reference')
  atomic(self.home/'model.json',canonical({'schema':'static.image-foundry.model-location/v1','id':d['id'],'path':str(p),'sha256':d['sha256'],'bytes':d['bytes']}))
  return {'id':d['id'],'sha256':d['sha256'],'bytes':d['bytes'],'location':'local reference only'}
 def model(self):
  m=read_json(self.home/'model.json');d=self.lock()['model'];need(m['id']==d['id'] and m['sha256']==d['sha256'] and m['bytes']==d['bytes'],'Model reference changed')
  p=regular(P(m['path']));need(p.stat().st_size==d['bytes'] and digest_file(p)==d['sha256'],'Model weights changed');return p
 def jobdir(self,jid):
  need(isinstance(jid,str) and ID.fullmatch(jid),'Invalid job ID');p=self.jobs/jid;need(p.is_dir() and not p.is_symlink(),'Job unavailable');return p
 def job(self,jid):
  p=self.jobdir(jid);r=read_json(p/'job.json');need(r['id']==jid and sha(canonical(validate(r['parameters'])))==r['parameters_sha256'],'Job parameters changed');return r
 def update(self,jid,state,reason=None,**extras):
  with self.locked():
   r=self.job(jid);r['state']=state;r['updated']=utc();r['events'].append({'state':state,'at':r['updated'],'reason':reason})
   r.update(extras);r['reason']=reason;atomic(self.jobdir(jid)/'job.json',canonical(r));return r
 def submit(self,params,confirm):
  need(confirm is True,'Explicitly choose queue submission');d=validate(params);jid=uuid.uuid4().hex
  p=self.jobs/jid;p.mkdir(mode=0o700)
  stamp=utc();r={'schema':'static.image-foundry.job-state/v1','id':jid,'parameters':d,'parameters_sha256':sha(canonical(d)),'state':'QUEUED','created':stamp,'updated':stamp,'events':[{'state':'QUEUED','at':stamp,'reason':None}],'publication':False}
  atomic(p/'job.json',canonical(r));return {'id':jid,'state':'QUEUED','parameters_sha256':r['parameters_sha256'],'execution':'NONE'}
 def list(self):
  result=[]
  for p in sorted(self.jobs.iterdir(),reverse=True):
   if ID.fullmatch(p.name):
    try:result.append(self.job(p.name))
    except (OSError,ValueError,KeyError):pass
  return result[:100]
 def cancel(self,jid):
  with self.locked():
   r=self.job(jid)
   if r['state']=='QUEUED':
    r['state']='CANCELLED';r['reason']='cancelled before execution';r['updated']=utc();r['events'].append({'state':'CANCELLED','at':r['updated'],'reason':r['reason']});atomic(self.jobdir(jid)/'job.json',canonical(r))
   elif r['state']=='RUNNING':atomic(self.jobdir(jid)/'cancel.request',b'cancel\n')
   else:need(False,'Job cannot be cancelled from terminal state')
   return {'id':jid,'state':r['state'],'cancel_requested':True}
 def status(self):
  try:r=self.engine_registry();self.check_engine(r['active']);engine='READY'
  except (OSError,ValueError,KeyError):engine='HOLD'
  try:
   m=read_json(self.home/'model.json');p=P(m['path']);model='PRESENT (bytes rechecked before execution)' if p.is_file() and p.stat().st_size==m['bytes'] else 'HOLD'
  except (OSError,ValueError,KeyError):model='HOLD'
  return {'engine':engine,'model':model,'available_mib':host_available(),'jobs':self.list(),'generated_materials':len(list(self.generated.glob('*/material.json')))}
 def run(self,jid,confirm):
  need(confirm is True,'Explicit job execution required')
  with self.locked('worker',blocking=False):
   r=self.job(jid);need(r['state']=='QUEUED','Only a queued job may execute; no automatic retry')
   p=self.jobdir(jid);d=r['parameters'];start=time.monotonic();self.update(jid,'RUNNING','preflight')
   try:binary=self.check_engine(self.engine_registry()['active'])
   except (ValueError,OSError,KeyError) as e:return self.update(jid,'HOLD_ENGINE',str(e))
   try:model=self.model()
   except (ValueError,OSError,KeyError) as e:return self.update(jid,'HOLD_MODEL',str(e))
   if (p/'cancel.request').exists():return self.update(jid,'CANCELLED','cancelled during preflight')
   avail=host_available()
   if avail and d['rss_mib']>avail-768:return self.update(jid,'HOLD_RESOURCE','RAM budget would leave less than 768 MiB host headroom',available_mib=avail)
   # Fixed reviewed arguments; no shell, arbitrary paths, remote endpoints, or imported flags.
   tmp=p/'pending.png';final=p/'output.png';need(not tmp.exists() and not final.exists(),'Unexpected preexisting output')
   args=[str(binary),'--model',str(model),'--prompt',d['prompt'],'--seed',str(d['seed']),'--width',str(d['width']),'--height',str(d['height']),'--steps',str(d['steps']),'--threads',str(d['threads']),'--backend','cpu','--params-backend','cpu','--rng','cpu','--type','q8_0','--sampling-method','euler_a','--max-ram','5','--output',str(tmp)]
   def limits():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_NOFILE,(256,256))
    resource.setrlimit(resource.RLIMIT_FSIZE,(32*1024**2,32*1024**2));resource.setrlimit(resource.RLIMIT_CPU,(d['wall_seconds']*d['threads']+15,d['wall_seconds']*d['threads']+20))
    # VM mappings can exceed resident RAM: actual resident cap independently sampled.
    a=12*1024**3;resource.setrlimit(resource.RLIMIT_AS,(a,a))
    network_denial()
   peak=0;reason=None;usage=None;rc=None;t0=time.monotonic();proc=None
   try:
    with (p/'engine.log').open('xb') as log:
     env={'PATH':'/usr/local/bin:/usr/bin:/bin','HOME':str(p),'LANG':'C','OMP_NUM_THREADS':str(d['threads']),'OPENBLAS_NUM_THREADS':str(d['threads'])}
     proc=subprocess.Popen(args,cwd=p,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,preexec_fn=limits)
     self.update(jid,'RUNNING','native CPU process started',engine_started=True)
     while True:
      waited=os.wait4(proc.pid,os.WNOHANG)
      if waited[0]:
       rc=os.waitstatus_to_exitcode(waited[1]);usage=waited[2];proc.returncode=rc;break
      try:
       text=P(f'/proc/{proc.pid}/status').read_text();m=re.search(r'^VmRSS:\s+(\d+)',text,re.M)
       if m:peak=max(peak,int(m[1]))
      except OSError:pass
      if (p/'cancel.request').exists():reason='CANCELLED'
      elif peak>d['rss_mib']*1024:reason='RESOURCE_RSS'
      elif time.monotonic()-t0>d['wall_seconds']:reason='RESOURCE_WALL'
      elif host_available() and host_available()<512:reason='RESOURCE_HEADROOM'
      if reason:
       try:os.killpg(proc.pid,signal.SIGTERM)
       except ProcessLookupError:pass
       time.sleep(.2)
       try:os.killpg(proc.pid,signal.SIGKILL)
       except ProcessLookupError:pass
       _,status,usage=os.wait4(proc.pid,0);rc=os.waitstatus_to_exitcode(status);proc.returncode=rc;break
      time.sleep(.15)
   except (OSError,ValueError,subprocess.SubprocessError) as e:
    if proc is not None and proc.poll() is None:
     try:os.killpg(proc.pid,signal.SIGKILL)
     except ProcessLookupError:pass
     proc.wait()
    tmp.unlink(missing_ok=True);return self.update(jid,'FAILED_ENGINE',str(e))
   duration=round(time.monotonic()-t0,3);peak=max(peak,int(usage.ru_maxrss) if usage else 0)
   stats={'wall_seconds':duration,'total_job_seconds':round(time.monotonic()-start,3),'peak_rss_kib':peak,'exit_code':rc,'cpu_user_seconds':round(usage.ru_utime,3) if usage else None,'cpu_system_seconds':round(usage.ru_stime,3) if usage else None}
   if (p/'cancel.request').exists() and not reason:reason='CANCELLED'
   if peak>d['rss_mib']*1024 and not reason:reason='RESOURCE_RSS'
   if reason or rc!=0:
    tmp.unlink(missing_ok=True)
    state='CANCELLED' if reason=='CANCELLED' else 'HOLD_RESOURCE' if reason and reason.startswith('RESOURCE') else 'FAILED_ENGINE'
    return self.update(jid,state,reason or 'Native engine exited unsuccessfully',metrics=stats)
   try:
    w=witness(tmp,d['width'],d['height']);need(peak<=d['rss_mib']*1024,'Peak RSS passed declared budget')
   except (OSError,ValueError) as e:tmp.unlink(missing_ok=True);return self.update(jid,'FAILED_WITNESS',str(e),metrics=stats)
   os.replace(tmp,final)
   receipt={'schema':'static.image-foundry.result/v1','job_id':jid,'parameters':d,'parameters_sha256':r['parameters_sha256'],'engine':self.lock()['engine']['binary_sha256'],'model':self.lock()['model'],'generated_kind':'DIFFUSION_GENERATED','original_photograph':False,'execution':'CPU_ONLY_NATIVE','network':'socket-denied-seccomp','rng':'cpu','weight_runtime_type':'q8_0','sampling_method':'euler_a','publication':False,'metrics':stats,'witness':w}
   atomic(p/'result.json',canonical(receipt));return self.update(jid,'SUCCEEDED',None,metrics=stats,result_sha256=sha(canonical(receipt)),output_sha256=w['sha256'])
 def reconcile(self,jid,confirm):
  need(confirm is True,'Explicitly inspect incomplete job')
  with self.locked('worker',blocking=False):
   r=self.job(jid);need(r['state']=='RUNNING','No incomplete execution')
   return self.update(jid,'HOLD_UNKNOWN','Worker lease absent; do not auto-retry an ambiguous attempt')
 def result(self,jid):
  p=self.jobdir(jid);r=self.job(jid);need(r['state']=='SUCCEEDED','No witnessed output')
  rec=read_json(p/'result.json');need(sha(canonical(rec))==r['result_sha256'] and rec['job_id']==jid and rec['parameters']==r['parameters'],'Result receipt changed')
  need(witness(p/'output.png',rec['parameters']['width'],rec['parameters']['height'])==rec['witness'],'Result bytes changed')
  return rec,p/'output.png'
 def export(self,jid,out,confirm):
  need(confirm is True,'Choose to export this private result');r,img=self.result(jid);out=P(out).absolute();need(not out.exists(),'Choose new work copy')
  files={'result.json':canonical(r),'output.png':img.read_bytes()}
  manifest={'schema':'static.image-foundry.work-copy/v1','files':{n:sha(b) for n,b in files.items()},'model_included':False,'engine_included':False,'execution_authority':False}
  with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
   for n,b in files.items():z.writestr(n,b)
   z.writestr('manifest.json',canonical(manifest))
  return {'bytes':out.stat().st_size,'sha256':digest_file(out,32*1024**2)}
 def restore(self,archive,confirm):
  need(confirm is True,'Choose a private generated work copy')
  with zipfile.ZipFile(regular(P(archive).absolute())) as z:
   names=z.namelist();need(len(names)==3 and set(names)=={'manifest.json','result.json','output.png'} and sum(x.file_size for x in z.infolist())<=20*1024**2,'Unexpected work archive')
   m=json.loads(z.read('manifest.json'));need(m['schema']=='static.image-foundry.work-copy/v1' and m['engine_included'] is False and m['model_included'] is False and m['execution_authority'] is False and set(m['files'])=={'result.json','output.png'},'Invalid work manifest')
   files={n:z.read(n) for n in m['files']};need(all(sha(b)==m['files'][n] for n,b in files.items()),'Work payload altered')
  rec=json.loads(files['result.json']);params=validate(rec['parameters'])
  need(rec['schema']=='static.image-foundry.result/v1' and sha(canonical(params))==rec['parameters_sha256'] and rec['generated_kind']=='DIFFUSION_GENERATED' and rec['original_photograph'] is False and rec['publication'] is False and rec['execution']=='CPU_ONLY_NATIVE','Wrong material contract')
  need(rec['model']==self.lock()['model'] and rec['engine']==self.lock()['engine']['binary_sha256'],'Unknown engine or model witness reference')
  rid=sha(canonical(rec));dest=self.returns/rid;need(not dest.exists(),'Existing work preserved; already restored')
  temp=P(tempfile.mkdtemp(prefix='.return-',dir=self.returns))
  try:
   for n,b in files.items():(temp/n).write_bytes(b)
   need(witness(temp/'output.png',params['width'],params['height'])==rec['witness'],'Restored image differs')
   temp.rename(dest)
  finally:
   if temp.exists():shutil.rmtree(temp)
  return {'id':rid,'witness':rec['witness'],'model_required_to_view':False,'original_photograph':False}
 def receive_generated(self,rid,confirm,memory=None):
  need(confirm is True,'Choose to keep generated material in its separate First Light desk')
  need(isinstance(rid,str) and HEX.fullmatch(rid),'Invalid return ID')
  folder=self.returns/rid;rec=read_json(folder/'result.json');need(sha(canonical(rec))==rid,'Generated parent changed')
  w=witness(folder/'output.png',rec['parameters']['width'],rec['parameters']['height']);need(w==rec['witness'],'Generated preview changed')
  mat={'schema':'static.first-light.generated-material/v1','kind':'generated-diffusion','original_photograph':False,'parent_result':rid,'model_sha256':rec['model']['sha256'],'prompt':rec['parameters']['prompt'],'witness':w,'publication':False}
  dest=self.generated/rid;need(not dest.exists(),'Already kept; preserve prior');dest.mkdir()
  shutil.copyfile(folder/'output.png',dest/'preview.png');need(witness(dest/'preview.png',w['width'],w['height'])==w,'Generated handoff differs');atomic(dest/'material.json',canonical(mat))
  if memory:
   from static_memory import MemoryHome
   m=MemoryHome(P(memory));card=m.put(app='first-light-generated-007',key=rid,kind='generated-diffusion-material',title='Generated image · CPU diffusion',summary='Generated material, not original photography; private',payload=mat,source={'native_result':rid},visibility='private',confirmed=True)
   return {'material':mat,'memory_card':card['id']}
  return {'material':mat}
