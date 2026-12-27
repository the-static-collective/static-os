#!/usr/bin/env python3
"""Static Workshop -> Static OS. Prepare a portable reviewed source payload.
No disk image is installed; stage is unprivileged and completely local.
"""
import argparse, hashlib, json, pathlib, subprocess, tarfile, io, shutil
P=pathlib.Path
ROOT=P(__file__).resolve().parents[2]
MOON='3a694c3cc1ffc38386aa4d503b686636412ab235'
GENESIS='1f41c919211b42b0549be8680b0aecb648943ba1'
def git(repo,*args):
 return subprocess.check_output(['git','-C',str(repo),*args])
def digest(b):return hashlib.sha256(b).hexdigest()
def exact_tree(repo,sha):
 real=git(repo,'rev-parse',sha+'^{commit}').decode().strip()
 if real!=sha:raise ValueError('Source pin mismatch: '+sha)
 return git(repo,'archive','--format=tar',sha)
def stage(repo,out,revision,checks=None):
 repo=repo.resolve(); out=out.absolute()
 if out.exists():raise ValueError('Choose a fresh destination.')
 if out.is_relative_to(repo):raise ValueError('Stage outside source checkout.')
 revision=git(repo,'rev-parse',revision+'^{commit}').decode().strip()
 arts={'static-os-source.tar':exact_tree(repo,revision),'moonkarp-004-source.tar':exact_tree(repo,MOON),'genesis-005-source.tar':exact_tree(repo,GENESIS)}
 with tarfile.open(fileobj=io.BytesIO(arts['static-os-source.tar'])) as arc:
  names=set(arc.getnames())
  for n in ('workshop/offline/workshop.py','workshop/windowseed/WINDOWSEED.html','workshop/forge/build-installable-image.sh'):
   if n not in names:raise ValueError('Source cut missing '+n)
 if checks is not None:
  import importlib.util
  spec=importlib.util.spec_from_file_location('runtime_checks',Path(__file__).with_name('restore-checks.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  b=checks.read_bytes()
  if digest(b)!=m.EXPECTED:raise ValueError('Wrong local runtime checks')
  arts['runtime-checks.zip']=b
 out.mkdir(parents=True)
 for name,data in arts.items():(out/name).write_bytes(data)
 receipt={'schema':'static.workshop.os-source-stage/v1','source_commit':revision,'moonkarp_commit':MOON,'genesis_commit':GENESIS,'files':{n:digest(b) for n,b in arts.items()},'status':'SOURCE_STAGED_NOT_IMAGE_OR_BOOT_PROOF','authority':'NONE'}
 (out/'stage.json').write_text(json.dumps(receipt,indent=2)+'\n')
 return receipt
def verify(out):
 data=json.loads((out/'stage.json').read_text())
 if data['schema']!='static.workshop.os-source-stage/v1' or data['moonkarp_commit']!=MOON or data['genesis_commit']!=GENESIS:raise ValueError('Unexpected source pins')
 required={'static-os-source.tar','moonkarp-004-source.tar','genesis-005-source.tar'}
 if set(data['files']) not in (required,required|{'runtime-checks.zip'}):raise ValueError('Unexpected file set')
 for n,h in data['files'].items():
  if digest((out/n).read_bytes())!=h:raise ValueError('Changed staged file '+n)
 return data
def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
 a=s.add_parser('stage');a.add_argument('repo',type=P);a.add_argument('output',type=P);a.add_argument('--revision',default='HEAD');a.add_argument('--checks',type=P)
 a=s.add_parser('verify');a.add_argument('output',type=P)
 a=s.add_parser('replay');a.add_argument('source',type=P);a.add_argument('output',type=P)
 a=p.parse_args()
 if a.action=='stage':result=stage(a.repo,a.output,a.revision,a.checks)
 elif a.action=='verify':result=verify(a.output)
 else:
  result=verify(a.source)
  if a.output.exists():raise ValueError('Choose a fresh output directory.')
  a.output.mkdir(parents=True)
  for n in [*result['files'],'stage.json']:shutil.copyfile(a.source/n,a.output/n)
  if verify(a.output)!=result:raise ValueError('Replayed source payload mismatch')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
