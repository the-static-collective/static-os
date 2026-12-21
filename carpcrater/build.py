from pathlib import Path
if __name__ != "__main__":
    raise ImportError("Run this builder as a script")
BASE=Path(__file__).resolve().parent
import base64,json,hashlib,re
def encode(s):return base64.b64encode(s.encode()).decode()
def case(q,g,tests,hyps):
 return dict(schema="motif.reason-case/v1",question=q,goal=g,tests=[dict(id='t'+str(i+1),label=t,cost=c,risk=0) for i,(t,c) in enumerate(tests)],hypotheses=[dict(id='h'+str(i+1),label=h,plan=p,predictions={'t'+str(k+1):('yes' if v=='y' else 'no') for k,v in enumerate(vs)}) for i,(h,p,vs) in enumerate(hyps)],reports=[])
cases=[
case("Why does this build fail offline?","Find the first missing piece before changing the machine.",[
("Does the required runtime print its version?",.02),("Are all the listed input files present?",.04),("Can the build resolve its packages from local storage?",.32),("Does the log show an attempt to contact a remote service?",.06)],[
("Missing runtime","Check the executable path and required version. Retest in a fresh shell.","nynn"),
("Missing input","Check the manifest against the copied folder, including hidden files and assets. Restore the missing input and retry.","ynyn"),
("Uncached package","Use the lockfile to identify the missing version. Prepare a local package cache and repeat the disconnected build.","yynn"),
("Remote service required","Locate the service call in the log. Test a local adapter or a recorded input for this operation.","yyyy"),
("Build or configuration error","Inspect the first local error and compare settings against a known working build.","yyyn")]),
case("Where did the audio drop out?","Trace a silent radio preview from the player back to its source.",[("Does a known good clip play through these speakers?",.03),("Does the source clip play in a separate player?",.06),("Does the mix meter move?",.02),("Does the recorded output play locally?",.08)],[
("Playback device","Confirm the output device using a known good clip.","nnyn"),("Source file","Compare the source duration and format with the playlist entry.","ynnn"),("Mixer routing","Inspect the active input and channel mute state.","yynn"),("Recorder","Check the recording path and selected mix bus.","yyyn"),("Stream or client","Compare the local recording with the player feed and check the client buffer.","yyyy")]),
case("Which explanation fits?","Choose a useful first check.",[("What can you check?",.05)],[("Explanation A","Verify A independently.","y"),("Explanation B","Verify B independently.","n")])]
sources=['canonical','reach','fence','bind','reason_spine']
src={n:(BASE/'vendor'/('' if n=='reason_spine' else 'loadout')/(n+'.py')).read_text(encoding='utf-8') for n in sources}
pins={'LOADOUT':'c0af9aed6d2f55ca7a2790ec1d180ecc69ee5fc7','JAR-VIS':'989ce05506007e5ec268d823c7cac66ba01c1471','sha256':{n+'.py':hashlib.sha256(s.encode()).hexdigest() for n,s in src.items()}}
py="""#!/usr/bin/env python3
# CarpCrater 002 | generated decision aid | Python 3.10+
# Run without arguments for the embedded case, or pass - to read JSON on stdin.
# Original LOADOUT and JAR-VIS/MOTIF functions joined into one module.
# Only intra-package imports and repeated future imports removed.
from __future__ import annotations
import base64, sys
PINS = """ +repr(pins)+'\n'
for n,s in src.items():
 py+='\n# --- '+n+'.py ---\n'+re.sub('^from (?:__future__|loadout[.][a-z]+) import .*$', '', s,flags=re.M)
py+=(BASE/'runner.txt').read_text(encoding='utf-8')
s=(BASE/"shell.html").read_text(encoding='utf-8').replace('@CASES@',encode(json.dumps(cases))).replace('@PINS@',json.dumps(pins)).replace('@PY@',encode(py))
s=s.replace('@FORGE@',(BASE/'forge.js').read_text(encoding='utf-8'))
s=s.replace('@RUNTIME@',encode((BASE/'line_tool.py').read_text(encoding='utf-8')))
s=s.replace('@DEMO@',encode((BASE/'example.json').read_text(encoding='utf-8')))
s=s.replace('@TEMPLATE@',encode(s)).replace('@SEED@',encode(json.dumps(cases[0],separators=(',',':')))).replace('@SHELF@',encode('[]'))
out=BASE/'CarpCrater-002.html'
out.write_bytes(s.encode('utf-8'))
print(out)
