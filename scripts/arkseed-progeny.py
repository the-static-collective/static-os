"""ARKSEED-003: recovered preservation machinery creates another generation.
Run with Python 3.10+ from a trusted checkout. No network required.
Only disposable temporary directories are removed.
"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("ark_local.py", "ark_providers.py", "ark_workshop.py", "ark_shards.py")
# Each generation imports only its own recovered modules in a fresh interpreter.
WORKER = r"""
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from ark_local import LocalFiles
from ark_providers import Source
mode, source, archive, destination, identifier, snapshot = sys.argv[2:]
p=LocalFiles([Path(source)])
if mode=="capture":
    s=p.discover()[0]
    r=p.capture(s,Path(archive))
    if r.status!="OK": raise RuntimeError("capture failed")
    print(json.dumps({"identifier":s.identifier,"snapshot":r.details["snapshot_id"]}))
elif mode=="restore":
    s=Source("local",identifier)
    r=p.restore(s,Path(archive),Path(destination),snapshot)
    if r["status"]!="OK": raise RuntimeError("restore failed")
    print(json.dumps(r))
else: raise ValueError(mode)
"""

def call(modules, mode, source, archive, destination="", identifier="", snapshot=""):
    return json.loads(subprocess.check_output(
        [sys.executable,"-I","-B","-S","-c",WORKER,str(modules),mode,
         str(source),str(archive),str(destination),identifier,snapshot],
        cwd=archive.parent,timeout=120))

def hashes(root):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}

def main():
    with tempfile.TemporaryDirectory(prefix="arkseed-progeny-") as tmp:
        base=Path(tmp)
        seed=base/"seed"
        seed.mkdir()
        for name in MODULES:
            shutil.copyfile(ROOT/"living-ark"/name,seed/name)
        expected=hashes(seed)
        first=base/"ark1"
        first_receipt=call(seed,"capture",seed,first)
        child=base/"child"
        # Bootstrap restore uses the trusted original provider; subsequent
        # operations use recovered copies only.
        shutil.rmtree(seed)
        call(ROOT/"living-ark","restore",seed,first,child,
             first_receipt["identifier"],first_receipt["snapshot"])
        if hashes(child)!=expected: raise RuntimeError("child bytes differ")
        second=base/"ark2"
        second_receipt=call(child,"capture",child,second)
        # Preserve a separate recovered interpreter module directory for
        # recovery; this is not proof of recovery without any bootstrap.
        rescuer=base/"rescuer"
        shutil.copytree(child,rescuer)
        shutil.rmtree(child)
        shutil.rmtree(first)
        grandchild=base/"grandchild"
        call(rescuer,"restore",child,second,grandchild,
             second_receipt["identifier"],second_receipt["snapshot"])
        if hashes(grandchild)!=expected: raise RuntimeError("grandchild bytes differ")
        third=base/"ark3"
        third_receipt=call(grandchild,"capture",grandchild,third)
        if len({first_receipt["snapshot"],second_receipt["snapshot"],third_receipt["snapshot"]})!=1:
            raise RuntimeError("lineage content changed")
        print(json.dumps({"schema":"arkseed.progeny/v1","generations":[first_receipt,second_receipt,third_receipt],
            "result":"RECOVERED_PROVIDER_RECAPTURED","limits":"four source modules only; trusted host Python and recovery bootstrap retained; no Workshop build, kernel boot, signed ancestry or authority transfer proven"},indent=2))

if __name__=="__main__":
    main()
