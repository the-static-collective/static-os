"""Prepare a new guest seed from the checked #114 source and exact GRAFT 030 donor."""
import argparse,hashlib,json,shutil
from pathlib import Path as P
ROOT=P(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('graft_source',type=P);p.add_argument('stage',type=P);a=p.parse_args();s=a.stage
def blob(path):
 b=path.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def copy_file(src,dst):dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
assert not s.exists()
t=ROOT/'carpstem/tissue';m=json.loads((t/'manifest.json').read_text())
assert digest(t/'manifest.json')=='5eb0021a65eb3593a05c52a0fdfcc08ef69e936278e833d4b5d14960a0889a16'
for name,v in m['sha256'].items():assert digest(t/name)==v
assert blob(a.graft_source)=='6a3731deaa6c715e5d32ffdcd36004cf01d54cdf'
for name,v in {'bind':'5898cc8b9a2c6cb78dc7cb95c03e0a1407b55665','canonical':'a76d0dfd178efc1bbc1d44c3208faddc365b54c5','fence':'095bb9a84e8c703f8633904bc3687d9519eec726','reach':'23b7b6e600f49200ef5d91812a1037f285e70c4e'}.items():
 f=ROOT/'carpcrater/vendor/loadout'/(name+'.py');assert blob(f)==v
 copy_file(f,s/'seed/loadout/loadout'/f.name)
for name,d in {'carpstem-002.py':'d0a874b136439712d1aaf15b7eabd019001d7931a82c3f4c5aba2789c083c524','carpstem-differentiate.py':'0405524275d8998e23ca2c9edfef6624095337350567b208973aafaaaf1ed35b'}.items():
 f=ROOT/'scripts'/name;assert digest(f)==d;copy_file(f,s/'seed/scripts'/name)
for name in (*m['sha256'],'manifest.json'):copy_file(t/name,s/'seed/tissue'/name)
for name in ('first.json','second.json','graft-cross.mjs','run-diagnose.py'):copy_file(ROOT/'carpstem/guest-003'/name,s/'seed'/name)
copy_file(a.graft_source,s/'seed/donors/visual-grammar-030.mjs')
copy_file(ROOT/'carpstem/guest-003/init',s/'init');(s/'init').chmod(0o755)
print('Fresh seed prepared. No original constructor included.')
