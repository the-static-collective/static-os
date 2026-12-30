import os,sys,json,uuid
from pathlib import Path
from quarry import canonical,sha,read,require
raw=sys.stdin.buffer.read(16001);require(len(raw)<=16000,'Bounded packet')
p=json.loads(raw);require(os.environ.get('GHOT_EXTERNAL_CAPABILITY')=='genesis.garage.plan.submit' and set(p)=={'schema','fixture_sha256','confirmed'} and p['schema']=='genesis-quarry.submission/v1' and p['confirmed'] is True,'Explicit local planning admission')
r=Path(__file__).resolve().parent
require(p['fixture_sha256']==sha(canonical(read(r/'garage.json'))),'Fixture changed')
out=Path(os.environ['GENESIS_JOB_HOME']);out.mkdir(parents=True,exist_ok=True)
j=uuid.uuid4().hex;d=out/j;d.mkdir()
q={'id':j,'state':'QUEUED','fixture_sha256':p['fixture_sha256'],'authority':'NONE','hardware':False};(d/'state.json').write_bytes(canonical(q))
print(json.dumps(q))
