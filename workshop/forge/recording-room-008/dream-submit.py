import os,sys,json
from pathlib import Path
from recording import Room,need
raw=sys.stdin.buffer.read(16001);need(len(raw)<=16000,'Bounded request')
a=json.loads(raw);need(a.get('schema')=='static.recording.dream-submission/v1' and a.get('confirmed') is True,'Explicit submission needed')
need(os.environ.get('GHOT_EXTERNAL_CAPABILITY')=='recording.dream.submit','Native declaration required')
print(json.dumps(Room(Path(os.environ['RECORDING_HOME'])).submit(a['parameters'],True)))
