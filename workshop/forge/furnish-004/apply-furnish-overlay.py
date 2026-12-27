#!/usr/bin/env python3
"""Bounded HOME/ToolShed 003 → 004 offline platform update; no home reads or app data writes."""
import argparse,hashlib,json,os,pathlib,shutil,tempfile
P=pathlib.Path;HERE=P(__file__).resolve().parent
NEW=['furnish_server.py','room_shed.py','room_runtime.py','room-catalog.json','manager-004.html','rooms.js','research.html','research.css','research.js','browser-proof-004.py']
HOME_FILES=['home.py','porch.html','start-home.sh']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checked_path(root,rel):
 p=root/rel
 if not p.resolve().is_relative_to(root):raise ValueError('Path outside reviewed root')
 for q in (p,*p.parents):
  if q==root:break
  if q.is_symlink():raise ValueError('Held linked destination')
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
 if root==P('/') or not (root/'opt/static-os/stage/stage.json').is_file():raise ValueError('Choose a stopped mounted HOME 003 root or staging image, never the running root')
 platform=checked_path(root,'opt/static-toolshed');parent=platform/'parent-004'
 if parent.exists() or any((platform/n).exists() for n in NEW):raise ValueError('Furnish overlay exists or collides')
 pins=json.loads((HERE/'parent-pins.json').read_text())
 for n,d in pins['platform_sha256'].items():
  if sha(checked_path(root,'opt/static-toolshed/'+n))!=d:raise ValueError('ToolShed 003 parent differs: '+n)
 previous={}
 for n in HOME_FILES:
  p=checked_path(root,'opt/static-home/'+n)
  if sha(p)!=pins['sha256'][n]:raise ValueError('HOME parent differs: '+n)
  previous[n]=(p.read_bytes(),p.stat().st_mode&0o777)
 sources={n:(HERE/n).read_bytes() for n in NEW};updates={n:(HERE/'home-overlay'/n).read_bytes() for n in HOME_FILES}
 parent.mkdir();created=[];changed=[]
 try:
  for n,(b,m) in previous.items():replace(parent/n,b,m)
  for n,b in sources.items():replace(platform/n,b,0o644);created.append(platform/n)
  for n in HOME_FILES:replace(root/'opt/static-home'/n,updates[n],previous[n][1]);changed.append(n)
 except BaseException:
  for n in reversed(changed):replace(root/'opt/static-home'/n,*previous[n])
  for p in created:p.unlink()
  shutil.rmtree(parent);raise
 print('FURNISH_OVERLAY_INSTALLED; no room activated and no user data accessed.')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stopped-home-root',type=P,required=True);a=p.parse_args();apply(a.stopped_home_root)
