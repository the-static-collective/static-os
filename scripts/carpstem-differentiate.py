#!/usr/bin/env python3
"""Recover from retained admitted organs; original constructor source is not an input."""
import argparse,importlib.util,json,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('carpstem002',HERE/'carpstem-002.py')
stem=importlib.util.module_from_spec(spec);spec.loader.exec_module(stem)
p=argparse.ArgumentParser();p.add_argument('tissue',type=Path);p.add_argument('anchor',help='Manifest SHA-256 from a separately trusted receipt');p.add_argument('request',type=Path);p.add_argument('destination',type=Path);p.add_argument('--loadout',type=Path,default=HERE.parent/'carpcrater/vendor');p.add_argument('--allow-effect',action='append',required=True)
a=p.parse_args();tissue=a.tissue.resolve();dst=a.destination.absolute();stem.checked_tissue(tissue,a.anchor)
stem.req(not dst.exists(),'destination must be new');stem.req(a.request.stat().st_size<=32768,'request budget')
r=json.loads(a.request.read_bytes());stem.req(set(r)=={'program','examples'} and isinstance(r['examples'],list) and 2<=len(r['examples'])<=64,'explicit independent examples required')
cases=[]
for v in r['examples']:
 stem.req(isinstance(v,dict) and set(v)=={'values','expected'} and isinstance(v['values'],list) and type(v['expected']) in (int,bool),'example shape')
 cases.append((v['values'],v['expected']))
sys.path.insert(0,str(a.loadout.resolve()))
from loadout.bind import evaluate_binding,validate_execution_attempt
params={'manifest_sha256':a.anchor,'program':r['program'],'examples':r['examples'],'destination':dst.name}
b=evaluate_binding({'capability':'static-os.carpstem-differentiate','parameters':params,'reachable_effects':stem.EFFECTS},a.allow_effect)
stem.req(validate_execution_attempt(b,params)['disposition']=='BIND','LOADOUT refused')
cc=shutil.which('cc');stem.req(cc,'C compiler required')
# On failure the staged temporary candidate is discarded and destination is untouched.
import tempfile
with tempfile.TemporaryDirectory(prefix='carpstem-admission-',dir=dst.parent) as tmp:
 stage=Path(tmp)/'candidate';g=stem.specialize(cc,tissue,r['program'],cases,stage,a.anchor)
 receipt={'schema':'carpstem.specialization-receipt/v1','binding':b,'manifest_sha256':a.anchor,'specimen':g,'authority':'none'}
 (stage/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 stem.req(not dst.exists(),'destination appeared during preparation')
 # pathlib rename would replace an empty dir on POSIX. mkdir with exist_ok=False prevents accidental overwrite.
 dst.mkdir()
 try:
  for path in stage.iterdir():shutil.move(str(path),dst/path.name)
 except Exception:
  # An incomplete output is explicit; never erase user-owned destination content.
  (dst/'INCOMPLETE').write_text('Transfer did not finish. Do not admit this carrier.\n');raise
 print(json.dumps(receipt,indent=2))
