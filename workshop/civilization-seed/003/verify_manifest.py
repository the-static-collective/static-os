from pathlib import Path
import hashlib,json
r=Path(__file__).resolve().parent
m=json.loads((r/'MANIFEST.json').read_text())
for k,v in m.items():
    p=r/k
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=v:raise SystemExit('HOLD changed/missing: '+k)
print('PASS manifest',len(m),'files')
