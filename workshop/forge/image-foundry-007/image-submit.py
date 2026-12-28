#!/usr/bin/env python3
"""GHoT's native external adapter: durable queue submission only."""
import os,json,sys,pathlib
from image_foundry import Store,need
raw=sys.stdin.buffer.read(16001);need(len(raw)<=16000,'Bounded submission required')
a=json.loads(raw);need(a.get('schema')=='static.image-foundry.submission/v1' and a.get('confirmed') is True,'Explicit submission required')
need(os.environ.get('GHOT_EXTERNAL_CAPABILITY')=='foundry.image.submit','Native declared capability required')
store=Store(pathlib.Path(os.environ['IMAGE_FOUNDRY_HOME']),pathlib.Path(os.environ['IMAGE_FOUNDRY_LOCK']))
print(json.dumps(store.submit(a['parameters'],True)))
