"""Bounded controls using the actual admitted CPU engine, known model and real synthetic work.
Run in a new private proof directory, never personal app storage.
"""
import argparse,pathlib,time,subprocess,json,sys,zipfile,os,base64,tempfile,hashlib
from image_foundry import Store,ROOT,SCHEMA,MODEL_ID,sha,canonical,atomic,digest_file
P=pathlib.Path
def main():
 p=argparse.ArgumentParser();p.add_argument('--engine',type=P,required=True);p.add_argument('--model',type=P,required=True);p.add_argument('--work-copy',type=P,required=True);p.add_argument('--new-proof-dir',type=P,required=True);a=p.parse_args();d=a.new_proof_dir.resolve();d.mkdir()
 s=Store(d/'controls');r=s.prepare_engine(a.engine.resolve(),True);s.activate_engine(r['id'],None,True)
 params={'schema':SCHEMA,'prompt':'Fictional resource and cancellation specimen, a red wooden cube on a desk','seed':34,'width':256,'height':256,'steps':8,'model':MODEL_ID,'threads':4,'wall_seconds':120,'rss_mib':6144}
 proof={}
 def job(v=None):return s.submit({**params,**(v or {})},True)['id']
 j=job();r=s.run(j,True);assert r['state']=='HOLD_MODEL' and not (s.jobdir(j)/'output.png').exists();proof['missing_model']={'state':r['state'],'reason':r['reason']}
 # A same-size sparse counterfeit tests the full cryptographic check, not merely size.
 fake=d/'same-size-counterfeit.safetensors'
 with fake.open('xb') as f:f.truncate(s.lock()['model']['bytes'])
 m=s.lock()['model'];atomic(s.home/'model.json',canonical({'schema':'static.image-foundry.model-location/v1','id':m['id'],'path':str(fake),'sha256':m['sha256'],'bytes':m['bytes']}))
 j=job();r=s.run(j,True);assert r['state']=='HOLD_MODEL' and 'changed' in r['reason'];proof['altered_same_size_weights']={'state':r['state'],'reason':r['reason']}
 fake.unlink();s.enroll_model(a.model.resolve(),True)
 j=job({'rss_mib':128});r=s.run(j,True);assert r['state']=='HOLD_RESOURCE' and r['reason']=='RESOURCE_RSS' and r['metrics']['peak_rss_kib']>128*1024 and not (s.jobdir(j)/'output.png').exists();proof['actual_resource_exhaustion']={'state':r['state'],'reason':r['reason'],'metrics':r['metrics']}
 # Launch the actual worker and wait for native process start before cancelling.
 j=job({'steps':20,'wall_seconds':180});log=d/'cancel-supervisor.log'
 with log.open('wb') as out:
  proc=subprocess.Popen([sys.executable,'-B',str(ROOT/'cli.py'),'--home',str(s.home),'run',j,'--confirm'],stdout=out,stderr=subprocess.STDOUT)
  until=time.monotonic()+120
  while time.monotonic()<until and proc.poll() is None:
   if s.job(j).get('engine_started'):break
   time.sleep(.1)
  assert s.job(j).get('engine_started') is True, 'Native worker did not start'
  s.cancel(j);proc.wait(timeout=45)
 r=s.job(j);assert r['state']=='CANCELLED' and not (s.jobdir(j)/'output.png').exists();proof['actual_running_cancellation']={'state':r['state'],'reason':r['reason'],'metrics':r.get('metrics')}
 # Real result, modified copy only. Original artifact stays unchanged.
 restore=Store(d/'receiver');out=restore.restore(a.work_copy.resolve(),True);proof['ordinary_return_without_model_binary']=out
 with zipfile.ZipFile(a.work_copy) as z:
  m=json.loads(z.read('manifest.json'));files={x:z.read(x) for x in m['files']}
 original=files['output.png']
 from PIL import Image
 import io
 with Image.open(io.BytesIO(original)) as im:
  im=im.convert('RGB');r,g,b=im.getpixel((0,0));im.putpixel((0,0),((r+1)%256,g,b));buf=io.BytesIO();im.save(buf,format='PNG');files['output.png']=buf.getvalue()
 # Rehashed manifest alone cannot change original result witness.
 m['files']['output.png']=sha(files['output.png']);bad=d/'modified-work.zip'
 with zipfile.ZipFile(bad,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in files.items():z.writestr(n,b)
  z.writestr('manifest.json',canonical(m))
 try:Store(d/'tampered-receiver').restore(bad,True)
 except (ValueError,OSError) as e:proof['modified_output_refused']=str(e)
 else:raise AssertionError('Altered output passed')
 assert digest_file(restore.returns/out['id']/'output.png',16*1024**2)==out['witness']['sha256']
 (d/'proof.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2))
if __name__=='__main__':main()
