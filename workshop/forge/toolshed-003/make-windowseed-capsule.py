#!/usr/bin/env python3
"""Package the pinned native sources without book history, installed objects or browser profile."""
import argparse,json,pathlib,zipfile,hashlib
P=pathlib.Path;HERE=P(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=P);p.add_argument('new_zip',type=P)
a=p.parse_args();src=a.source.resolve();catalog=json.loads((HERE/'catalog.json').read_text())
files={}
for rel in catalog['apps']['windowseed']['releases'].values():
 for row in rel['inputs']:
  f=src/row['source'];resolved=f.resolve()
  if not resolved.is_relative_to(src) or f.is_symlink() or not f.is_file():raise SystemExit('Unsafe pinned source: '+row['source'])
  b=f.read_bytes()
  if len(b)>2_000_000 or hashlib.sha256(b).hexdigest()!=row['sha256']:raise SystemExit('Changed pinned source: '+row['source'])
  files['source/'+row['source']]=b
files['catalog.json']=(HERE/'catalog.json').read_bytes()
files['README.txt']=b'WINDOWSEED SOURCE CAPSULE\nNo books or browser profile travel in this package. Extract to a new directory, point the trusted ToolShed 003 --source option at the source directory, and choose a pinned release. The installed ToolShed uses its own lock, not a catalog from an untrusted imported archive.\n'
with zipfile.ZipFile(a.new_zip,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,b in sorted(files.items()):
  info=zipfile.ZipInfo(name,date_time=(2026,12,27,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,b,compresslevel=9)
print(f'{len(files)} source-only entries; no user storage')
