"""Apply exact 004 -> 006 apphouse door only to an offline reviewed staging root. No home/registry writes."""
import argparse,pathlib,hashlib,json,os,tempfile,shutil
P=pathlib.Path;HERE=P(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,m):
 if not v:raise ValueError(m)
def safe(root,rel):
 p=root/rel;need(p.resolve().is_relative_to(root.resolve()),'Unsafe root path')
 for q in (p,*p.parents):
  if q==root:break
  need(not q.is_symlink(),'Linked path held')
 return p
def write(p,b,mode):
 fd,n=tempfile.mkstemp(prefix='.apphouse-',dir=p.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
  os.chmod(n,mode);os.replace(n,p)
 finally:
  if os.path.exists(n):os.unlink(n)
def apply(root):
 root=root.resolve();need(root!=P('/') and (root/'opt/static-os/stage/stage.json').is_file(),'Use an offline staged HOME root, never the live system')
 spec=json.loads((HERE/'overlay-pins.json').read_text());out=safe(root,'opt/static-apphouse');need(not out.exists(),'Apphouse already exists')
 previous={};updates={};package={}
 for n,h in spec['parent_004'].items():
  q=safe(root,'opt/static-home/'+n);b=q.read_bytes();need(sha(b)==h,'Parent 004 changed: '+n);previous[n]=(b,q.stat().st_mode&0o777)
  b=(HERE/'home-overlay'/n).read_bytes();need(sha(b)==spec['replacement_files'][n],'Replacement bytes changed');updates[n]=b
 for n,h in spec['platform_files'].items():
  b=(HERE/n).read_bytes();need(sha(b)==h,'Apphouse package changed: '+n);package[n]=b
 out.mkdir();changed=[]
 try:
  parent=out/'parent';parent.mkdir()
  for n,(b,m) in previous.items():write(parent/n,b,m)
  for n,b in package.items():
   dest=out/n;dest.parent.mkdir(parents=True,exist_ok=True);write(dest,b,0o644)
  for n,b in updates.items():write(safe(root,'opt/static-home/'+n),b,previous[n][1]);changed.append(n)
 except BaseException:
  for n in reversed(changed):write(safe(root,'opt/static-home/'+n),*previous[n])
  shutil.rmtree(out);raise
 print('APPHOUSE_006_HOME_OVERLAY_READY; no user data or activation changed.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stopped-home-root',type=P,required=True);a=p.parse_args();apply(a.stopped_home_root)
