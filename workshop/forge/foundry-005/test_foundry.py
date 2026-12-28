"""Independent local controls for bounded Foundry acceptance; requires prior fixture work copy."""
import argparse,json,os,pathlib,subprocess,sys,tempfile,unittest,zipfile,hashlib
from foundry import witness,inspect_quarry,sha,canon,ROOT
P=pathlib.Path
def run_controls(platform,archive,quarry):
 results={}
 def cmd(store,z):
  return subprocess.run([sys.executable,'-B',str(ROOT/'foundry.py'),'--platform',str(platform),'--store',str(store),'restore','--file',str(z),'--confirm'],capture_output=True,text=True,timeout=120)
 with tempfile.TemporaryDirectory() as t:
  t=P(t)
  with zipfile.ZipFile(archive) as z:
   m=json.loads(z.read('manifest.json'));files={n:z.read(n) for n in m['files']}
  def packed(name,chosen,rehash=True):
   target=t/name
   mm={**m,'files':{n:sha(b) if rehash else m['files'][n] for n,b in chosen.items()}}
   with zipfile.ZipFile(target,'x') as w:
    for n,b in chosen.items():w.writestr(n,b)
    w.writestr('manifest.json',canon(mm))
   return target
  altered=dict(files);altered['book.html']+=b'altered'
  cp=cmd(t/'bad-book',packed('bad.zip',altered,False))
  assert cp.returncode!=0 and 'work copy altered' in cp.stderr and not (t/'bad-book').exists()
  results['tampered_payload_refused_before_restore']=True
  rehashed=packed('rehashed.zip',altered)
  cp=cmd(t/'bad-witness',rehashed)
  assert cp.returncode!=0 and 'book witness differs' in cp.stderr
  results['rehashed_wrong_book_refused_by_native_memory_witness']=True
  memory_only={n:b for n,b in files.items() if n in ('book.html','return.json','memory/memory.sqlite3')}
  cp=cmd(t/'memory-only',packed('memory-only.zip',memory_only))
  assert cp.returncode!=0 and ('Photo room not available' in cp.stderr or 'Saved handoff bytes unavailable' in cp.stderr or 'Unsafe saved handoff folder' in cp.stderr)
  results['memory_only_cannot_reopen_native_handoff']=True
  altered=dict(files);native=next(n for n in altered if n.endswith('/handoff.json'));altered[native]+=b' '
  cp=cmd(t/'bad-handoff',packed('rehashed-handoff.zip',altered))
  assert cp.returncode!=0 and 'Saved handoff bytes unavailable or changed' in cp.stderr
  results['rehashed_changed_native_manifest_refused']=True
  altered=dict(files);altered['memory/first-light-041/anything/../../unexpected']=b'no'
  cp=cmd(t/'bad-path',packed('path.zip',altered))
  assert cp.returncode!=0 and 'unapproved work-copy path' in cp.stderr and not (t/'bad-path').exists()
  results['traversal_refused']=True
  result=inspect_quarry(quarry);assert result['edges']==55 and result['execution']=='NONE'
  results['candidate_catalog_grants_no_execution']=True
 return results
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--platform',type=P,required=True);p.add_argument('--archive',type=P,required=True);p.add_argument('--quarry',type=P,required=True);a=p.parse_args()
 print(json.dumps(run_controls(a.platform,a.archive,a.quarry),indent=2))
