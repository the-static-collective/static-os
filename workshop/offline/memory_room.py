"""Optional copy-first adoption of known native app memory rooms.
Originals preserved; no implicit switch; stale original before first adoption holds.
"""
from pathlib import Path
from contextlib import closing
import argparse,hashlib,json,os,sqlite3,shutil
from static_memory import default_home,validate_home,req,canonical,digest,utc
from memory_bridge import read_local_json,readonly
from ghot_archive import root_path,is_link
SPECS={'school':('workshop-school','lessons.json',lambda:Path.home()/'Static-Workshop-School'/'lessons.json'),
       'ghot':('ghot','catalog.sqlite3',lambda:Path.home()/'Static-GHoT-Archive'/'catalog.sqlite3')}
def fingerprint(p):
 p=Path(p);req(p.is_file() and not is_link(p.lstat()),'Native memory file missing or linked.');root_path(str(p.parent))
 def one(x):
  if not x.exists():return None
  a=x.lstat();req(not is_link(a) and x.is_file(),'Unsafe native state sidecar.')
  h=hashlib.sha256()
  with x.open('rb') as f:
   for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
  b=x.stat();req((a.st_size,a.st_mtime_ns)==(b.st_size,b.st_mtime_ns),'Native memory changed during check. Close other apps and retry.')
  return {'size':a.st_size,'sha256':h.hexdigest()}
 return {s:one(Path(str(p)+s)) for s in ('','-wal','-journal')}
def room(home,app):
 req(app in SPECS,'Choose a supported native room.');root=validate_home(home);name,file,_=SPECS[app];folder=root/'rooms'/name
 for p in [root/'rooms',folder]:
  if p.exists():req(not is_link(p.lstat()) and p.is_dir(),'Unsafe room directory.')
 return folder,folder/file
def prepare(home,app,source,confirmed=False):
 req(confirmed is True,'Confirm other app instances closed and copy only.');folder,target=room(home,app);source=Path(source).expanduser()
 req(source.is_absolute(),'Choose an absolute native source.');before=fingerprint(source)
 req(not folder.exists(),'Room already exists; preserve it and review rather than overwrite.')
 req(shutil.disk_usage(folder.parent.parent).free>2*sum(v['size'] for v in before.values() if v)+16*1024*1024,'Not enough room for a safe copy.')
 folder.mkdir(parents=True,exist_ok=False)
 try:
  if app=='school':
   d,h=read_local_json(source);req(d.get('schema')=='static.two-way-school/v1' and isinstance(d.get('lessons'),list) and isinstance(d.get('feedback'),list),'Unsupported notebook schema.')
   raw=source.read_bytes();req(digest(raw)==h,'Notebook changed.')
   with target.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
  else:
   with closing(readonly(source)) as orig:
    req(orig.execute('SELECT schema FROM meta').fetchone()[0]=='ghot.archive-field/v1','Unsupported GHoT database.')
    with closing(sqlite3.connect(target)) as copied:
     orig.backup(copied);req(copied.execute('PRAGMA integrity_check').fetchone()[0]=='ok','Copied database failed integrity check.')
  req(fingerprint(source)==before,'Original changed during preparation. No room adopted.')
  after=fingerprint(target)
  receipt={'schema':'static.native-room-preparation/v1','app':app,'source':str(source),'source_fingerprint':before,'copy_fingerprint':after,'prepared':utc(),'method':'exact JSON copy' if app=='school' else 'SQLite consistent backup'}
  with (folder/'prepared.json').open('x',encoding='utf8') as f:json.dump(receipt,f,indent=2)
  return {'room':str(target),'receipt':receipt,'note':'Copy prepared only. Original retained. Use managed launcher to adopt after checking original still unchanged.'}
 except Exception:
  # Preserve failed room for manual review; never touch original.
  raise
def adopt(home,app):
 folder,target=room(home,app)
 if not folder.exists():return None
 prepared=folder/'prepared.json';active=folder/'adopted.json'
 req(prepared.is_file() and not is_link(prepared.lstat()) and target.is_file() and not is_link(target.lstat()),'Prepared room incomplete. Review manually; no fallback.')
 d=json.loads(prepared.read_text(encoding='utf8'));req(d.get('schema')=='static.native-room-preparation/v1' and d.get('app')==app,'Invalid room preparation.')
 if active.exists():
  req(not is_link(active.lstat()),'Unsafe adopted marker.');mark=json.loads(active.read_text(encoding='utf8'));req(mark.get('schema')=='static.native-room-adoption/v1' and mark.get('prepared_sha256')==digest(canonical(d)),'Adoption marker disagrees with preparation.');return target
 req(fingerprint(Path(d['source']))==d['source_fingerprint'],'Original changed since preparation. Hold rather than switch to stale copy.')
 req(fingerprint(target)==d['copy_fingerprint'],'Prepared copy changed before adoption.')
 with active.open('x',encoding='utf8') as f:json.dump({'schema':'static.native-room-adoption/v1','prepared_sha256':digest(canonical(d)),'adopted':utc()},f)
 return target
def main():
 p=argparse.ArgumentParser();p.add_argument('--home',type=Path,default=default_home());p.add_argument('--app',choices=SPECS);p.add_argument('--source',type=Path);a=p.parse_args()
 app=a.app or input('Prepare a native memory copy: school or ghot? ').strip()
 req(app in SPECS,'Choose school or ghot.')
 default=SPECS[app][2]();raw=str(a.source) if a.source else input('Native file ['+str(default)+']: ').strip();src=Path(raw) if raw else default
 print('Copy only into Static Memory Home. Close other Workshop/Home Shelf windows, including old editions. Original remains. Subsequent managed launcher explicitly uses the new copy.')
 v=prepare(a.home,app,src,input('Type PREPARE to confirm: ')=='PREPARE');print(json.dumps(v,indent=2))
if __name__=='__main__':
 try:main()
 except Exception as e:print('Room not prepared/adopted:',e)
