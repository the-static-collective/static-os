#!/usr/bin/env python3
"""Carry only exact reviewed source inputs for one room. No user state or executable authority travels."""
import argparse,pathlib,json,hashlib,zipfile
P=pathlib.Path;HERE=P(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('app');p.add_argument('source',type=P);p.add_argument('new_zip',type=P);a=p.parse_args()
catalog=json.loads((HERE/'room-catalog.json').read_text())
if a.app not in catalog['apps']:raise SystemExit('Undeclared room')
src=a.source.resolve();spec=catalog['apps'][a.app];files={}
for row in spec['inputs']:
 f=src/row['path']
 if not f.resolve().is_relative_to(src) or not f.is_file() or any(x.is_symlink() for x in (f,*[q for q in f.parents if q.is_relative_to(src)])):raise SystemExit('Unavailable or unsafe pinned file')
 b=f.read_bytes()
 if len(b)!=row['bytes'] or hashlib.sha256(b).hexdigest()!=row['sha256']:raise SystemExit('Pinned source changed')
 files['source/'+row['path']]=b
files['README.txt']=b'Contains exact source inputs only. No archive, photographs, reports, memory, active pointers or credentials. Extract to a fresh directory; use the independent trusted ToolShed room catalog and the source directory, not a capsule-provided execution manifest.\n'
files['source-coordinate.json']=json.dumps({'source_commit':catalog['source_commit'],'local_runtime_sha256':catalog['local_runtime_sha256'],'app':a.app,'release':spec['release']},sort_keys=True).encode()
with zipfile.ZipFile(a.new_zip,'x',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,b in sorted(files.items()):
  i=zipfile.ZipInfo(name,(2026,12,27,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,b,compresslevel=9)
print(a.app,len(files),'source-only entries')
