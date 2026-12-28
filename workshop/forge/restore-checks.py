#!/usr/bin/env python3
"""Restore the deliberately selected local runtime supplement, no fetch/overwrite."""
import argparse,hashlib,pathlib,zipfile,stat
EXPECTED='d1e37b2d696d09163ebe4de12ec84ffbc844a37c21e181c68b5f62869d27bda1'
ALLOWED={'donors','receipts','atlas','authority-031','navigator-index-032','library-index-034','practice','tests','longwave'}
def restore(zip_path,workshop):
 b=zip_path.read_bytes()
 if hashlib.sha256(b).hexdigest()!=EXPECTED:raise ValueError('Wrong Workshop local-runtime package.')
 workshop=workshop.absolute()
 if not workshop.is_dir() or workshop.is_symlink():raise ValueError('Select an existing Workshop directory.')
 with zipfile.ZipFile(zip_path) as z:
  files=z.infolist()
  if not 1<=len(files)<=1200 or sum(x.file_size for x in files)>40*1024*1024:raise ValueError('Unexpected local runtime contents.')
  planned=[];seen=set()
  for item in files:
   q=pathlib.PurePosixPath(item.filename)
   if q.is_absolute() or len(q.parts)<2 or q.parts[0] not in ALLOWED or any(x in ('..','.','') or '\\' in x or ':' in x for x in q.parts) or stat.S_ISLNK(item.external_attr>>16) or item.filename in seen:raise ValueError('Unexpected local runtime path.')
   seen.add(item.filename)
   dest=workshop.joinpath(*q.parts);raw=z.read(item)
   if any(p.is_symlink() for p in [dest,*dest.parents] if p==workshop or workshop in p.parents) or dest.exists() and (not dest.is_file() or dest.read_bytes()!=raw):raise ValueError('Refuse to replace differing local runtime file.')
   planned.append((dest,raw))
  for dest,raw in planned:
   dest.parent.mkdir(parents=True,exist_ok=True)
   if not dest.exists():
    with dest.open('xb') as f:f.write(raw)
 print('Local runtime ready; source checkout preserved.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('bundle',type=pathlib.Path);p.add_argument('workshop',type=pathlib.Path);a=p.parse_args();restore(a.bundle,a.workshop)
