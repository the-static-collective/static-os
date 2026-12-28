import os,sys,json
from pathlib import Path
from projector import Studio,need
raw=sys.stdin.buffer.read(16001);need(len(raw)<=16000,'bounded packet')
a=json.loads(raw);need(os.environ.get('GHOT_EXTERNAL_CAPABILITY')=='projector.screening.submit' and a.get('schema')=='static.projector.submission/v1' and a.get('confirmed') is True,'explicit native queue admission')
print(json.dumps(Studio(Path(os.environ['PROJECTOR_HOME'])).submit(a['parameters'],True)))
