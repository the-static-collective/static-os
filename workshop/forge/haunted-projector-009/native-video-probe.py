from pathlib import Path
import sys,os,subprocess,json,time,resource,signal,hashlib
import argparse
P=Path(__file__).resolve().parent
a=argparse.ArgumentParser();a.add_argument('--work',type=Path,required=True);a.add_argument('--check-only',action='store_true');o=a.parse_args()
sys.path.insert(0,str(P/'native'));sys.path.insert(0,str(P.parent/'image-foundry-007'))
from image_foundry import network_denial,host_available
w=o.work.resolve();d=w/'proof';d.mkdir(exist_ok=True);b=w/'sd-cpu';bin=b/'sd-cli'
if not o.check_only:assert not (w/'dream-take.avi').exists(),'Never overwrite a generated take'
lock=json.loads((P/'video-engine-lock.json').read_text());assert hashlib.sha256(bin.read_bytes()).hexdigest()==lock['binary_sha256']
for n,expected in lock['binary_files'].items():assert hashlib.sha256((b/n).read_bytes()).hexdigest()==expected
for q in json.loads((P/'video-model-lock.json').read_text()):
 f=w/'models'/q['name'];assert f.stat().st_size==q['bytes']
 with f.open('rb') as t:assert hashlib.file_digest(t,'sha256').hexdigest()==q['sha256']
args=[str(bin),'-M','dgl','--script',str(P/'animate-dream.dgl'),'--backend','cpu','--params-backend','cpu','--threads','6','--type','q8_0','--max-ram','5','--rng','cpu']
env={**os.environ,'LD_LIBRARY_PATH':str(b),'OMP_NUM_THREADS':'6'}
def setup():
 network_denial();resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_AS,(15*1024**3,15*1024**3));resource.setrlimit(resource.RLIMIT_FSIZE,(256*1024**2,256*1024**2));resource.setrlimit(resource.RLIMIT_NOFILE,(256,256));resource.setrlimit(resource.RLIMIT_CPU,(3600,3610))
def run(name,more,budget):
 start=time.monotonic();why=None
 with (d/(name+'.log')).open('wb') as out:
  child=subprocess.Popen(args+more,cwd=w,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,preexec_fn=setup,start_new_session=True)
  while True:
   ret=os.wait4(child.pid,os.WNOHANG)
   if ret[0]:rc=os.waitstatus_to_exitcode(ret[1]);usage=ret[2];child.returncode=rc;break
   try:rss=int(next(z for z in Path('/proc',str(child.pid),'status').read_text().splitlines() if z.startswith('VmRSS:')).split()[1])
   except (OSError,StopIteration):rss=0
   if time.monotonic()-start>budget:why='HOLD_WALL'
   elif rss>7*1024**2 or host_available()<512:why='HOLD_MEMORY'
   if why:
    try:os.killpg(child.pid,signal.SIGTERM)
    except ProcessLookupError:pass
    time.sleep(.3)
    try:os.killpg(child.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    _,status,usage=os.wait4(child.pid,0);rc=os.waitstatus_to_exitcode(status);child.returncode=rc;break
   time.sleep(.4)
 r={'exit':rc,'reason':why or ('NATIVE_ERROR' if rc else None),'wall_seconds':round(time.monotonic()-start,3),'peak_rss_kib':usage.ru_maxrss,'cpu_user_seconds':usage.ru_utime,'cpu_system_seconds':usage.ru_stime}
 (d/(name+'.json')).write_text(json.dumps(r,indent=2));print(name,r,flush=True);return r
r=run('video-check',['--check'],60)
if r['exit']:raise SystemExit('HOLD_CHECK')
if o.check_only:raise SystemExit(0)
r=run('video-dry-run',['--dry-run'],180)
if r['exit']:raise SystemExit('HOLD_DRY_RUN')
r=run('video-native',[],600)
if r['exit']:raise SystemExit('HOLD_NATIVE')
o=w/'dream-take.avi';assert o.is_file()
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(o)],text=True));v=next(x for x in probe['streams'] if x['codec_type']=='video');assert int(v['width'])==192 and int(v['height'])==192
subprocess.run(['ffmpeg','-v','error','-i',str(o),'-f','null','-'],check=True)
receipt={'status':'ACTUAL_CPU_ANIMATEDIFF','width':v['width'],'height':v['height'],'frames':v.get('nb_frames'),'duration':probe['format']['duration'],'sha256':hashlib.sha256(o.read_bytes()).hexdigest(),'bytes':o.stat().st_size,'native':r,'smoke_test_not_quality_claim':True}
(d/'video-generation.json').write_text(json.dumps(receipt,indent=2));print(receipt,flush=True)
