#!/usr/bin/env python3
"""Install the bounded ToolShed platform service into an OFFLINE reviewed HOME 002 root.
This bootstrap is separate from user-level application activation; never uses user home.
"""
import argparse,hashlib,json,os,pathlib,tempfile,shutil
P=pathlib.Path;HERE=P(__file__).resolve().parent
FILES=['toolshed.py','catalog.json','manager.html','manager.js','test_toolshed.py','browser-proof.py']
MAP={'init-home.sh':'init','home.py':'opt/static-home/home.py','porch.html':'opt/static-home/porch.html','start-home.sh':'opt/static-home/start-home.sh'}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def safe(root,path):
 p=root/path
 if not p.resolve().is_relative_to(root):raise ValueError('Path leaves offline root')
 for parent in (p,*p.parents):
  if parent==root:break
  if parent.is_symlink():raise ValueError('Refuse linked destination')
 return p
def replace(p,b,mode):
 fd,n=tempfile.mkstemp(dir=p.parent,prefix='.'+p.name+'.')
 try:
  with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
  os.chmod(n,mode);os.replace(n,p)
 finally:
  if os.path.exists(n):os.unlink(n)
def apply(root):
 root=root.resolve()
 if root==P('/') or not (root/'opt/static-os/stage/stage.json').is_file():raise ValueError('Use a stopped mounted HOME 002 image or staged build root, never the running root')
 pins=json.loads((HERE/'parent-pins.json').read_text())['sha256'];out=safe(root,'opt/static-toolshed')
 if out.exists():raise ValueError('ToolShed already exists; preserve it')
 previous={}
 for name,path in MAP.items():
  target=safe(root,path)
  if not target.is_file() or digest(target)!=pins[name]:raise ValueError('Parent source differs: '+path)
  previous[name]=(target.read_bytes(),target.stat().st_mode&0o777)
 # Read all reviewed replacement bytes before the first write.
 updates={name:(HERE/'home-overlay'/name).read_bytes() for name in MAP}
 package={name:(HERE/name).read_bytes() for name in FILES}
 out.mkdir(mode=0o755)
 changed=[]
 try:
  parent=out/'parent';parent.mkdir()
  for name,(b,m) in previous.items():replace(parent/name,b,m)
  for name,b in package.items():replace(out/name,b,0o644)
  for name,path in MAP.items():
   target=safe(root,path);replace(target,updates[name],previous[name][1]);changed.append(name)
 except BaseException:
  for name in reversed(changed):replace(safe(root,MAP[name]),*previous[name])
  shutil.rmtree(out)
  raise
 print('TOOLSHED_HOME_BOOTSTRAP_INSTALLED; no application activated, no home data accessed.')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stopped-home-root',type=P,required=True);a=p.parse_args();apply(a.stopped_home_root)
