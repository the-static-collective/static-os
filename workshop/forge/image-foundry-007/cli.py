#!/usr/bin/env python3
"""Owner-local CLI for the Image Foundry. Each execution requires explicit confirmation."""
import argparse,pathlib,sys,os,json
from image_foundry import Store,ROOT,SCHEMA,MODEL_ID,need,validate,canonical,atomic
P=pathlib.Path
def donor_dir():
 for n in (ROOT/'native',ROOT.parent/'foundry-005/native'):
  if (n/'ghot/reference_node.py').is_file() and (n/'capillary/capillary.py').is_file():return n
 raise ValueError('Recover the checked native Foundry 005 GHoT and Capillary donors')
def native_submit(store,params,confirmed):
 need(confirmed is True,'Explicit queue submission required')
 native=donor_dir()
 sys.path.insert(0,str(native/'capillary'));from capillary import select_capability
 # Actual existing local worker candidate; this does not misrepresent external image engine as an already-admitted owner source.
 d=json.loads((ROOT/'foundry-005-discovery.json').read_text());route=select_capability('foundry.local-worker',d['radar'],d['declarations'])
 need(route['status']=='HELD_EXACT_SOURCE_CANDIDATE' and route['execution']=='NONE','Native worker source held')
 os.environ['GHOT_HOME']=str(store.home/'ghot-private')
 os.environ['GHOT_ADAPTER_MANIFESTS']=str(ROOT/'adapter-manifest.json')
 os.environ['IMAGE_FOUNDRY_HOME']=str(store.home);os.environ['IMAGE_FOUNDRY_LOCK']=str(store.lock_path.resolve())
 sys.path.insert(0,str(native/'ghot'));from reference_node import execute
 task,receipt=execute('foundry.image.submit',{'schema':'static.image-foundry.submission/v1','parameters':validate(params),'confirmed':True},constraints={'queue_only':True,'execution':False,'publication':False})
 need(receipt['status']=='ok',str(receipt.get('error')))
 r=receipt['output']['result'];need(r['state']=='QUEUED' and r['execution']=='NONE','Unexpected native adapter outcome')
 atomic(store.jobdir(r['id'])/'admission.json',canonical({'schema':'static.image-foundry.admission/v1','capillary_receipt':route['receipt_sha256'],'ghot_receipt':receipt['receipt_id'],'task_id':task['task_id'],'execution':'NONE'}))
 return {**r,'ghot_receipt':receipt['receipt_id'],'capillary_receipt':route['receipt_sha256']}
def params(a):
 return {'schema':SCHEMA,'prompt':a.prompt,'seed':a.seed,'width':a.width,'height':a.height,'steps':a.steps,'model':MODEL_ID,'threads':a.threads,'wall_seconds':a.wall,'rss_mib':a.rss}
def main():
 p=argparse.ArgumentParser();p.add_argument('--home',type=P,default=P.home()/'.static-image-foundry');p.add_argument('--lock',type=P);s=p.add_subparsers(dest='op',required=True)
 for name in ('engine-prepare','model-enroll'):
  q=s.add_parser(name);q.add_argument('path',type=P);q.add_argument('--confirm',action='store_true')
 q=s.add_parser('engine-activate');q.add_argument('id');q.add_argument('--expected');q.add_argument('--confirm',action='store_true')
 s.add_parser('status');s.add_parser('list')
 q=s.add_parser('submit');q.add_argument('--prompt',required=True);q.add_argument('--seed',type=int,default=42);q.add_argument('--width',type=int,default=256);q.add_argument('--height',type=int,default=256);q.add_argument('--steps',type=int,default=6);q.add_argument('--threads',type=int,default=6);q.add_argument('--wall',type=int,default=300);q.add_argument('--rss',type=int,default=6144);q.add_argument('--confirm',action='store_true')
 for name in ('run','cancel','reconcile','result','receive'):
  q=s.add_parser(name);q.add_argument('id')
  if name in ('run','reconcile','receive'):q.add_argument('--confirm',action='store_true')
  if name=='receive':q.add_argument('--memory-home',type=P)
 q=s.add_parser('save');q.add_argument('id');q.add_argument('file',type=P);q.add_argument('--confirm',action='store_true')
 q=s.add_parser('restore');q.add_argument('file',type=P);q.add_argument('--confirm',action='store_true')
 a=p.parse_args();store=Store(a.home,a.lock)
 if a.op=='engine-prepare':r=store.prepare_engine(a.path,a.confirm)
 elif a.op=='engine-activate':r=store.activate_engine(a.id,a.expected,a.confirm)
 elif a.op=='model-enroll':r=store.enroll_model(a.path,a.confirm)
 elif a.op=='status':r=store.status()
 elif a.op=='list':r=store.list()
 elif a.op=='submit':r=native_submit(store,params(a),a.confirm)
 elif a.op=='run':r=store.run(a.id,a.confirm)
 elif a.op=='cancel':r=store.cancel(a.id)
 elif a.op=='reconcile':r=store.reconcile(a.id,a.confirm)
 elif a.op=='result':r=store.result(a.id)[0]
 elif a.op=='save':r=store.export(a.id,a.file,a.confirm)
 elif a.op=='restore':r=store.restore(a.file,a.confirm)
 elif a.op=='receive':
  if a.memory_home:
   # Use the actual existing Static Memory Home implementation; no new memory engine.
   source=P(os.environ.get('STATIC_MEMORY_SOURCE','/opt/static-os/source/workshop/offline'))
   sys.path.insert(0,str(source))
  r=store.receive_generated(a.id,a.confirm,a.memory_home)
 print(json.dumps(r,indent=2))
if __name__=='__main__':main()
