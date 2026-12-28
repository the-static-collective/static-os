"""Install 008 desk on the exact stopped 007 HOME staging root, never a physical running root."""
import argparse,pathlib,hashlib,json,os,tempfile,shutil
P=pathlib.Path;HERE=P(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,m):
 if not v:raise ValueError(m)
def safe(root,rel):
 p=root/rel;need(p.resolve().is_relative_to(root.resolve()),'Unsafe path')
 for q in (p,*p.parents):
  if q==root:break
  need(not q.is_symlink(),'Linked path held')
 return p
def atomic(p,b,mode):
 fd,n=tempfile.mkstemp(prefix='.image-overlay-',dir=p.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
  os.chmod(n,mode);os.replace(n,p)
 finally:
  if os.path.exists(n):os.unlink(n)
def apply(root):
 root=root.resolve();need(root!=P('/') and (root/'opt/static-os/stage/stage.json').is_file(),'Choose exact offline staged HOME root')
 lock=json.loads((HERE/'overlay-pins.json').read_text());out=safe(root,'opt/static-recording-room');need(not out.exists(),'Recording desk already exists')
 prev={};repl={};pkg={}
 for target,data in lock['replacements'].items():
  path=safe(root,target);b=path.read_bytes();need(sha(b)==data['parent_sha256'],'007 parent differs: '+target)
  prev[target]=(b,path.stat().st_mode&0o777);r=(HERE/data['source']).read_bytes();need(sha(r)==data['replacement_sha256'],'Replacement differs');repl[target]=r
 for n,h in lock['platform'].items():
  b=(HERE/n).read_bytes();need(sha(b)==h,'Recording platform differs: '+n);pkg[n]=b
 # Existing public Foundry 005 donors can be recovered directly from its sibling source tree.
 for n,h in lock['donors'].items():
  q=HERE/'native'/n
  if not q.is_file():q=(HERE.parent/'image-foundry-007'/n if n=='image_foundry.py' else HERE.parent/'foundry-005/native'/n)
  b=q.read_bytes();need(sha(b)==h,'Native donor differs: '+n);pkg['native/'+n]=b
 out.mkdir();changed=[]
 try:
  parent=out/'parent';parent.mkdir()
  for target,(b,m) in prev.items():
   q=parent/target;q.parent.mkdir(parents=True,exist_ok=True);atomic(q,b,m)
  for n,b in pkg.items():
   q=out/n;q.parent.mkdir(parents=True,exist_ok=True);atomic(q,b,0o644)
  for target,b in repl.items():atomic(safe(root,target),b,prev[target][1]);changed.append(target)
 except BaseException:
  for target in reversed(changed):atomic(safe(root,target),*prev[target])
  shutil.rmtree(out);raise
 print('RECORDING_ROOM_008_OVERLAY_READY; no engine, weights, user home or activation touched.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stopped-home-root',type=P,required=True);a=p.parse_args();apply(a.stopped_home_root)
