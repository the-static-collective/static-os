"""Actual native resource and cancellation controls; fresh private proof directory."""
import argparse,json,os,sys,time,subprocess
from pathlib import Path as P
from recording import *
def main():
 a=argparse.ArgumentParser();a.add_argument('--bin',type=P,required=True);a.add_argument('--models',type=P,required=True);a.add_argument('--out',type=P,required=True);args=a.parse_args()
 d=args.out.resolve();d.mkdir();r=Room(d/'room');r.enroll(args.bin,args.models,True)
 q={'schema':'static.recording.dream/v1','caption':'Original quiet experimental instrumental tone textures','seed':32,'lm_seed':46,'duration':10,'bpm':96,'keyscale':'C major','steps':8,'wall_seconds':120,'rss_mib':128}
 proof={}
 j=r.submit(q,True)['id'];x=r.run(j,True);assert x['state']=='HOLD_MEMORY' and x['meters']['ace-lm']['peak_rss_kib']>=128*1024 and not (r.jobdir(j)/'dream.wav').exists();proof['actual_resource_hold']=x['meters']
 # Actual running cancellation; wait for planning phase and child log
 j=r.submit({**q,'rss_mib':7000},True)['id']
 with (d/'cancel.log').open('wb') as f:
  child=subprocess.Popen([sys.executable,'-B',str(ROOT/'cli.py'),'--home',str(r.home),'run',j,'--confirm'],stdout=f,stderr=subprocess.STDOUT)
  end=time.monotonic()+45
  while time.monotonic()<end and child.poll() is None:
   if (r.jobdir(j)/'ace-lm.log').is_file() and (r.jobdir(j)/'ace-lm.log').stat().st_size>0:break
   time.sleep(.15)
  assert child.poll() is None and r.job(j)['state']=='PLANNING';r.cancel(j);child.wait(timeout=45)
 x=r.job(j);assert x['state']=='CANCELLED' and not (r.jobdir(j)/'dream.wav').exists();proof['actual_running_cancel']=x['meters']
 # Alter only reference copy; original weights untouched. Full rehash of exact same-size fake.
 fake=d/'models-counterfeit';fake.mkdir();lock=read_json(ROOT/'model-lock.json');names=list(lock['files'])
 for n in names:
  if n==names[0]:
   with (fake/n).open('xb') as f:f.truncate(lock['files'][n]['bytes'])
  else:os.link(args.models.resolve()/n,fake/n)
 custody=read_json(r.home/'local-custody.json');custody['model_dir']=str(fake);atomic(r.home/'local-custody.json',canonical(custody))
 j=r.submit(q,True)['id'];x=r.run(j,True);assert x['state']=='HOLD_CUSTODY' and 'Model changed' in x['reason'];proof['same_size_counterfeit_hold']=x['reason']
 (d/'proof.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2))
if __name__=='__main__':main()
