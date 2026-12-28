"""Recording Room 008. Native ACE-Step work is a separately controlled local job.
No imported archive is executable. Audio and editable session are independent of source."""
from pathlib import Path as P
import os,sys,json,hashlib,uuid,tempfile,shutil,contextlib,fcntl,resource,subprocess,signal,time,re,io,zipfile,wave,struct,math,array
ROOT=P(__file__).resolve().parent
# Native checked Foundry 007 worker primitives.
sys.path.insert(0,str(ROOT/'native'));sys.path.insert(0,str(ROOT.parent/'image-foundry-007'))
from image_foundry import need,sha,canonical,atomic,read_json,digest_file,regular,network_denial,host_available,utc
HEX=re.compile(r'[0-9a-f]{64}\Z');ID=re.compile(r'[a-f0-9]{32}\Z')
LM='acestep-5Hz-lm-0.6B-Q8_0.gguf';DIT='acestep-v15-turbo-Q4_K_M.gguf';RATE=48000;MAX=32*1024**2
def valid(a):
 need(set(a)=={'schema','caption','seed','lm_seed','duration','bpm','keyscale','steps','wall_seconds','rss_mib'} and a['schema']=='static.recording.dream/v1','Typed dream packet')
 need(isinstance(a['caption'],str) and 1<=len(a['caption'].strip())<=800 and '\x00' not in a['caption'],'Caption')
 for k,lo,hi in [('seed',0,2**31-1),('lm_seed',0,2**31-1),('duration',10,30),('bpm',40,200),('steps',1,8),('wall_seconds',10,900),('rss_mib',128,7500)]:
  need(type(a[k]) is int and lo<=a[k]<=hi,k)
 need(a['keyscale'] in ('C major','A minor','G major','D minor'),'Bounded key')
 return dict(a)
def wav_info(b):
 need(0<len(b)<=MAX,'Bounded WAV')
 with wave.open(io.BytesIO(b),'rb') as w:
  n=w.getnframes();ch=w.getnchannels();rate=w.getframerate();width=w.getsampwidth()
  need(ch in (1,2) and rate==RATE and width==2 and 0<n<=RATE*60,'Expected 48kHz PCM16 mono/stereo, at most one minute')
  raw=w.readframes(n);need(len(raw)==n*ch*2,'Truncated audio')
  samples=array.array('h');samples.frombytes(raw)
  if sys.byteorder!='little':samples.byteswap()
  peak=max(abs(v) for v in samples)
  need(peak>0,'Silent audio')
  return {'sha256':sha(b),'bytes':len(b),'frames':n,'channels':ch,'rate':rate,'peak':peak},samples
def pcm(samples,ch=2):
 a=array.array('h',samples)
 if sys.byteorder!='little':a.byteswap()
 out=io.BytesIO()
 with wave.open(out,'wb') as w:w.setparams((ch,2,RATE,0,'NONE','not compressed'));w.writeframes(a.tobytes())
 return out.getvalue()
def synth_score(score):
 need(isinstance(score,dict) and type(score.get('tempoBpm')) in (int,float) and 40<=score['tempoBpm']<=240 and score.get('ppq')==480,'Score tempo')
 events=score.get('events');need(isinstance(events,list) and 0<len(events)<=128,'Bounded notes')
 span=60/score['tempoBpm']/480;last=0
 for e in events:
  need(all(type(e.get(k)) is int for k in ('tick','durationTicks','note','velocity')) and 0<=e['tick']<=24000 and 1<=e['durationTicks']<=4800 and 24<=e['note']<=96 and 1<=e['velocity']<=127,'Note bounds')
  last=max(last,e['tick']+e['durationTicks'])
 n=int((last*span+.35)*RATE);need(n<=RATE*60,'Score too long')
 out=[0.0]*n
 for e in events:
  start=round(e['tick']*span*RATE);d=max(1,int(e['durationTicks']*span*RATE));end=min(n,start+d+int(.12*RATE));freq=440*2**((e['note']-69)/12);amp=.13*e['velocity']/127
  for i in range(start,end):
   t=(i-start)/RATE;env=min(1,t/.012)*math.exp(-3*t)*min(1,max(0,(end-i)/(.09*RATE)))
   out[i]+=amp*env*(math.sin(2*math.pi*freq*t)+.18*math.sin(2*math.pi*freq*2*t))
 return pcm([int(max(-.99,min(.99,x))*32767) for x in out],1)
def mix(tracks,files):
 need(isinstance(tracks,list) and 1<=len(tracks)<=8,'Tracks')
 loaded=[];frames=0;used=set()
 for t in tracks:
  need(set(t)=={'id','kind','asset','offset_frames','gain_milli','muted'} and t['kind'] in ('PLAY_SYMBOLIC','PLAY_RECORDING','DREAM_NATIVE'),'Track')
  need(re.fullmatch(r'[a-z0-9-]{1,40}',t['id']) and t['id'] not in used,'Unique track');used.add(t['id'])
  need(type(t['offset_frames']) is int and 0<=t['offset_frames']<=RATE*30 and type(t['gain_milli']) is int and 0<=t['gain_milli']<=1000 and type(t['muted']) is bool,'Arrangement')
  inf,s=wav_info(files[t['asset']]);frames=max(frames,t['offset_frames']+inf['frames']);loaded.append((t,inf,s))
 need(frames<=RATE*60,'Mix too long')
 out=[0]*(frames*2)
 for t,inf,s in loaded:
  if t['muted']:continue
  o=t['offset_frames']*2;g=t['gain_milli']
  for i in range(inf['frames']):
   for c in (0,1):out[o+2*i+c]+=s[i*inf['channels']+(c if inf['channels']==2 else 0)]*g//1000
 peak=max(abs(x) for x in out);need(0<peak<=32767,'Mix is silent or clips; reduce track gains')
 return pcm(out)
class Room:
 def __init__(self,home):
  self.home=home.resolve();self.jobs=self.home/'jobs';self.sessions=self.home/'sessions';self.jobs.mkdir(mode=0o700,parents=True,exist_ok=True);self.sessions.mkdir(mode=0o700,parents=True,exist_ok=True);self.checked={}
 def jobdir(self,j):need(isinstance(j,str) and ID.fullmatch(j),'Job id');return self.jobs/j
 def job(self,j):return read_json(self.jobdir(j)/'state.json')
 def save(self,j,x):atomic(self.jobdir(j)/'state.json',canonical(x));return x
 def submit(self,p,confirm):
  need(confirm is True,'Confirm queue');p=valid(p);j=uuid.uuid4().hex;self.jobdir(j).mkdir(mode=0o700)
  return self.save(j,{'id':j,'state':'QUEUED','execution':'NONE','p':p,'events':[{'state':'QUEUED','at':utc()}],'publication':False})
 def native_submit(self,p,confirm):
  need(confirm is True,'Confirm');p=valid(p)
  native=ROOT/'native'
  if not (native/'ghot/reference_node.py').is_file():native=ROOT.parent/'foundry-005/native'
  sys.path.insert(0,str(native/'capillary'));from capillary import select_capability
  d=read_json(ROOT/'foundry-005-discovery.json');r=select_capability('foundry.local-worker',d['radar'],d['declarations']);need(r['status']=='HELD_EXACT_SOURCE_CANDIDATE' and r['execution']=='NONE','Held worker source')
  os.environ.update(GHOT_HOME=str(self.home/'ghot-private'),GHOT_ADAPTER_MANIFESTS=str(ROOT/'adapter-manifest.json'),RECORDING_HOME=str(self.home));sys.path.insert(0,str(native/'ghot'));from reference_node import execute
  task,rec=execute('recording.dream.submit',{'schema':'static.recording.dream-submission/v1','parameters':p,'confirmed':True},constraints={'queue_only':True,'execution':False,'publication':False})
  need(rec['status']=='ok',str(rec.get('error')));x=rec['output']['result'];need(x['state']=='QUEUED','Unexpected queue state')
  atomic(self.jobdir(x['id'])/'admission.json',canonical({'ghot_receipt':rec['receipt_id'],'capillary_receipt':r['receipt_sha256'],'execution':'NONE'}));return x
 def cancel(self,j):
  x=self.job(j);need(x['state'] in ('QUEUED','PLANNING','SYNTHESIZING'),'Not cancellable');d=self.jobdir(j);atomic(d/'cancel',b'cancel\n')
  with (d/'worker.lock').open('ab') as f:
   try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:return x
   x=self.job(j)
   if x['state']=='QUEUED':
    x.update(state='CANCELLED',reason='Cancelled before execution');x['events'].append({'state':'CANCELLED','at':utc()});self.save(j,x)
  return x
 def reconcile(self,j,confirm):
  need(confirm is True,'Explicit interrupted job review');d=self.jobdir(j)
  with (d/'worker.lock').open('ab') as f:
   fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);x=self.job(j)
   if x['state'] in ('PLANNING','SYNTHESIZING'):
    x.update(state='HOLD_UNKNOWN',reason='Worker absent; no automatic replay');x['events'].append({'state':'HOLD_UNKNOWN','at':utc()});self.save(j,x)
   return x
 def enroll(self,bin_dir,model_dir,confirm):
  need(confirm is True,'Confirm custody');bn=read_json(ROOT/'engine-lock.json');ml=read_json(ROOT/'model-lock.json');bin_dir=bin_dir.resolve();model_dir=model_dir.resolve()
  for n,x in bn['binaries'].items():need(digest_file(bin_dir/n)==x['sha256'],'Engine changed '+n)
  need({x.name for x in model_dir.iterdir() if x.suffix=='.gguf'}==set(ml['files']),'Exact model directory required')
  for n,x in ml['files'].items():need((model_dir/n).stat().st_size==x['bytes'] and digest_file(model_dir/n)==x['sha256'],'Model changed '+n)
  atomic(self.home/'local-custody.json',canonical({'bin_dir':str(bin_dir),'model_dir':str(model_dir),'engine_lock':sha(canonical(bn)),'model_lock':sha(canonical(ml))}))
 def custody(self):
  c=read_json(self.home/'local-custody.json');bn=read_json(ROOT/'engine-lock.json');ml=read_json(ROOT/'model-lock.json');need(c['engine_lock']==sha(canonical(bn)) and c['model_lock']==sha(canonical(ml)),'Custody version changed')
  b=P(c['bin_dir']);m=P(c['model_dir'])
  for n,x in bn['binaries'].items():need(digest_file(b/n)==x['sha256'],'Engine changed')
  need({x.name for x in m.iterdir() if x.suffix=='.gguf'}==set(ml['files']),'Exact model directory required')
  for n,x in ml['files'].items():need((m/n).stat().st_size==x['bytes'] and digest_file(m/n)==x['sha256'],'Model changed')
  return b,m
 def run(self,j,confirm):
  need(confirm is True,'Confirm run');d=self.jobdir(j)
  with (self.home/'one-native-worker.lock').open('ab') as g,(d/'worker.lock').open('ab') as f:
   fcntl.flock(g,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);x=self.job(j);need(x['state']=='QUEUED','No automatic replay')
   def transition(s,reason=None):
    x.update(state=s,reason=reason);x['events'].append({'state':s,'at':utc(),'reason':reason});self.save(j,x)
   if (d/'cancel').exists():transition('CANCELLED');return x
   try:b,m=self.custody()
   except (ValueError,OSError,KeyError) as e:transition('HOLD_CUSTODY',str(e));return x
   p=x['p'];req={'caption':p['caption'],'lyrics':'[Instrumental]','bpm':p['bpm'],'duration':p['duration'],'keyscale':p['keyscale'],'timesignature':'4','vocal_language':'en','inference_steps':p['steps'],'guidance_scale':1.0,'shift':3.0,'seed':p['seed'],'lm_seed':p['lm_seed'],'lm_model':LM,'synth_model':DIT,'output_format':'wav16','lm_batch_size':1,'synth_batch_size':1}
   atomic(d/'request.json',canonical(req));x['meters']={};x['execution']='LOCAL_CPU';transition('PLANNING')
   def stage(name,path):
    def setup():
     network_denial();resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_NOFILE,(256,256));resource.setrlimit(resource.RLIMIT_FSIZE,(MAX,MAX));resource.setrlimit(resource.RLIMIT_AS,(16*1024**3,16*1024**3));resource.setrlimit(resource.RLIMIT_CPU,(p['wall_seconds']*9+10,p['wall_seconds']*9+20))
    start=time.monotonic();rc=None;why=None;usage=None
    with (d/(name+'.log')).open('wb') as log:
     child=subprocess.Popen([str(b/name),'--models',str(m),'--request',str(path),'--device','CPU'],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,cwd=d,preexec_fn=setup,start_new_session=True,env={**os.environ,'OMP_NUM_THREADS':'4'})
     while True:
      ret=os.wait4(child.pid,os.WNOHANG)
      if ret[0]:rc=os.waitstatus_to_exitcode(ret[1]);usage=ret[2];child.returncode=rc;break
      try:rss=int(next(z for z in P('/proc',str(child.pid),'status').read_text().splitlines() if z.startswith('VmRSS:')).split()[1])
      except (OSError,StopIteration):rss=0
      if (d/'cancel').exists():why='CANCELLED'
      elif time.monotonic()-start>p['wall_seconds']:why='HOLD_WALL'
      elif rss>p['rss_mib']*1024 or host_available()<512:why='HOLD_MEMORY'
      if why:
       try:os.killpg(child.pid,signal.SIGTERM)
       except ProcessLookupError:pass
       time.sleep(.3)
       try:os.killpg(child.pid,signal.SIGKILL)
       except ProcessLookupError:pass
       _,status,usage=os.wait4(child.pid,0);rc=os.waitstatus_to_exitcode(status);child.returncode=rc;break
      time.sleep(.25)
    x['meters'][name]={'wall_seconds':round(time.monotonic()-start,3),'peak_rss_kib':usage.ru_maxrss,'cpu_user_seconds':usage.ru_utime,'cpu_system_seconds':usage.ru_stime,'exit':rc}
    self.save(j,x);return why or ('FAILED_NATIVE' if rc else None)
   error=stage('ace-lm',d/'request.json')
   if error:transition(error,'Planning held');return x
   try:
    plan=read_json(d/'request0.json');need(isinstance(plan.get('audio_codes'),str) and len(plan['audio_codes'])>0,'Actual musical plan missing')
   except (ValueError,OSError,KeyError,TypeError) as e:transition('HOLD_PLAN',str(e));return x
   # Bind plan as data, admit only exact native output, reject unexpected selectors.
   allowed={'caption','seed','lyrics','audio_codes','bpm','duration','keyscale','timesignature','vocal_language','lm_seed','inference_steps','guidance_scale','shift','solver','lm_mode','output_format','task_type','synth_model','lm_model'}
   if not (set(plan)<=allowed and plan.get('task_type')=='text2music' and plan.get('lyrics')=='[Instrumental]' and re.fullmatch(r'[0-9, ]{1,20000}',plan['audio_codes']) and plan.get('lm_model')==LM and plan.get('synth_model')==DIT and plan.get('duration')==p['duration'] and plan.get('output_format')=='wav16' and plan.get('seed')==p['seed'] and plan.get('lm_seed')==p['lm_seed'] and plan.get('inference_steps')==p['steps']):transition('HOLD_PLAN','Plan changed bounded selectors');return x
   x['plan_sha256']=digest_file(d/'request0.json');transition('SYNTHESIZING')
   error=stage('ace-synth',d/'request0.json')
   if error:transition(error,'Audio synthesis held');return x
   try:
    files=list(d.glob('request0*.wav'));need(len(files)==1,'Expected one native output')
    buf=files[0].read_bytes();info,_=wav_info(buf);need(abs(info['frames']/RATE-p['duration'])<1,'Native duration mismatch')
   except (ValueError,OSError,KeyError,wave.Error) as e:transition('HOLD_AUDIO',str(e));return x
   atomic(d/'dream.wav',buf);x['audio']=info;transition('SUCCEEDED');return x
# Portable session, separate from executable packages, custody, and queue identity.
SESSION='static.recording.session/v1'
def session_check(meta,files,verify_mix=True):
 need(isinstance(meta,dict) and set(meta)=={'schema','title','tracks','assets','provenance','revision','prior','publication'} and meta['schema']==SESSION and meta['publication'] is False,'Typed session')
 need(isinstance(meta['title'],str) and 1<=len(meta['title'])<=160 and type(meta['revision']) is int and 0<=meta['revision']<=10000,'Session title/revision')
 need(meta['prior'] is None or HEX.fullmatch(meta['prior']),'Parent identity')
 need(isinstance(meta['assets'],dict) and len(meta['assets'])<=30 and isinstance(meta['provenance'],dict),'Assets')
 for name,digest in meta['assets'].items():
  need(re.fullmatch(r'[a-z0-9-]{1,60}\.(wav|json|mid)',name) and name not in ('session.json','manifest.json','mix.wav') and isinstance(digest,str) and HEX.fullmatch(digest),'Asset filename/digest')
  need(name in files and sha(files[name])==digest,'Asset differs '+name)
  if name.endswith('.wav'):wav_info(files[name])
  if name.endswith('.json'):json.loads(files[name])
  if name.endswith('.mid'):need(files[name][:4]==b'MThd' and len(files[name])<=1024*1024,'Invalid MIDI')
 need(set(files)==set(meta['assets'])|{'mix.wav'},'Unexpected session asset')
 for t in meta['tracks']:
  need(t['asset'] in meta['assets'] and t['asset'].endswith('.wav'),'Track asset')
  if t['kind']=='PLAY_SYMBOLIC':
   sn=t['asset'].replace('.wav','-score.json');need(sn in files and synth_score(json.loads(files[sn]))==files[t['asset']],'Editable symbolic score differs from rendered stem')
  if t['kind']=='DREAM_NATIVE':
   r=files.get('dream-receipt.json');need(r is not None,'Dream needs native receipt')
   receipt=json.loads(r);need(receipt['state']=='SUCCEEDED' and receipt['audio']['sha256']==sha(files[t['asset']]) and receipt['plan_sha256']==sha(files['dream-plan.json']),'Dream evidence differs')
 if verify_mix:need(mix(meta['tracks'],files)==files['mix.wav'],'Independent arrangement render differs')
 return {'session_sha256':sha(canonical(meta)),'mix':wav_info(files['mix.wav'])[0],'track_count':len(meta['tracks']),'editable':True,'model_required':False,'publication':False}
def new_session(title,tracks,files,provenance,prior=None,revision=0):
 need('mix.wav' not in files,'Keep mix derived');files=dict(files);meta={'schema':SESSION,'title':title,'tracks':tracks,'assets':{k:sha(v) for k,v in files.items()},'provenance':provenance,'revision':revision,'prior':prior,'publication':False}
 files['mix.wav']=mix(tracks,files);return meta,files,session_check(meta,files)
def export_session(meta,files,out):
 result=session_check(meta,files);payload={**files,'session.json':canonical(meta)}; manifest={'schema':'static.recording.work-copy/v1','session_sha256':result['session_sha256'],'files':{k:sha(v) for k,v in payload.items()},'mix_sha256':result['mix']['sha256'],'authority':'NONE'}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for k,v in payload.items():z.writestr(k,v)
  z.writestr('manifest.json',canonical(manifest))
 return result
def restore_session(archive,room,confirmed):
 need(confirmed is True,'Confirm restore');need(archive.stat().st_size<=96*1024**2,'Bounded work copy')
 with zipfile.ZipFile(archive) as z:
  entries=z.infolist();names=[x.filename for x in entries];need(len(names)==len(set(names)) and 3<=len(names)<=32 and 'manifest.json' in names and 'session.json' in names,'Exact unique entries')
  need(all(re.fullmatch(r'[a-z0-9-]{1,60}\.(wav|json|mid)',x.filename) and not x.is_dir() and x.file_size<=MAX and not x.external_attr>>16&0o170000==0o120000 for x in entries) and sum(x.file_size for x in entries)<=96*1024**2,'Unsafe archive')
  m=json.loads(z.read('manifest.json'));need(m['schema']=='static.recording.work-copy/v1' and m['authority']=='NONE' and set(m['files'])==set(names)-{'manifest.json'},'Manifest')
  files={k:z.read(k) for k in m['files']};need(all(sha(v)==m['files'][k] for k,v in files.items()),'Payload mismatch')
  meta=json.loads(files.pop('session.json'));result=session_check(meta,files)
  need(result['session_sha256']==m['session_sha256'] and result['mix']['sha256']==m['mix_sha256'],'Witness differs')
 target=room.sessions/result['session_sha256'];need(not target.exists(),'Session already exists')
 target.mkdir(mode=0o700)
 for k,v in files.items():atomic(target/k,v)
 atomic(target/'session.json',canonical(meta));room.checked[result['session_sha256']]=(sha(canonical(meta)),{k:sha(v) for k,v in files.items()},result);return result
def load_session(room,sid):
 need(isinstance(sid,str) and HEX.fullmatch(sid),'Session id');d=room.sessions/sid;meta=read_json(d/'session.json')
 need(sha(canonical(meta))==sid,'Session identity differs')
 # Each access still rehashes every byte. Expensive independent mix and score rendering is
 # cached only inside this private process for the exact verified byte set.
 need(isinstance(meta.get('assets'),dict) and len(meta['assets'])<=30,'Bounded assets')
 files={}
 for k in [*meta['assets'],'mix.wav']:
  need(re.fullmatch(r'[a-z0-9-]{1,60}\.(wav|json|mid)',k) and (d/k).is_file() and not (d/k).is_symlink() and (d/k).stat().st_size<=MAX,'Unsafe asset')
  files[k]=(d/k).read_bytes()
 fp={k:sha(v) for k,v in files.items()};cached=room.checked.get(sid)
 if cached and cached[0]==sid and cached[1]==fp:r=cached[2]
 else:r=session_check(meta,files);room.checked[sid]=(sid,fp,r)
 return meta,files,r
def save_local(room,meta,files):
 r=session_check(meta,files);d=room.sessions/r['session_sha256'];need(not d.exists(),'Already saved');d.mkdir(mode=0o700)
 for k,v in files.items():atomic(d/k,v)
 atomic(d/'session.json',canonical(meta));room.checked[r['session_sha256']]=(r['session_sha256'],{k:sha(v) for k,v in files.items()},r);return r
def arrange_session(room,sid,tracks,confirmed):
 need(confirmed is True,'Confirm save revision');m,f,r=load_session(room,sid);need(len(tracks)==len(m['tracks']) and all(a['id']==b['id'] and a['asset']==b['asset'] and a['kind']==b['kind'] for a,b in zip(tracks,m['tracks'])),'Arrangement may alter only offset, gain, mute')
 f.pop('mix.wav');nm,nf,nr=new_session(m['title'],tracks,f,m['provenance'],sid,m['revision']+1);return save_local(room,nm,nf)
