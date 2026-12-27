"""Native app projections and explicit owner-reviewed sharing. No auto migration."""
from pathlib import Path
from contextlib import closing
import json,os,sqlite3,subprocess,sys,hashlib,shutil
from static_memory import MemoryHome,token,req,canonical,digest,root_path,string
from ghot_archive import is_link
ROOT=Path(__file__).resolve().parent
def location(p):
 p=Path(p);return {'path':str(p),'status':'present' if p.is_file() else 'not found','note':'Expected native path; no contents opened.'}
def read_local_json(p,limit=8*1024*1024):
 p=Path(p);req(p.is_file() and not is_link(p.lstat()),'Native notebook is missing or linked.')
 root_path(str(p.parent));a=p.stat();req(a.st_size<=limit,'Native notebook exceeds safe import size.')
 raw=p.read_bytes();b=p.stat();req(a.st_size==len(raw) and a.st_mtime_ns==b.st_mtime_ns and a.st_size==b.st_size,'Notebook changed while reading. Retry.')
 return json.loads(raw),digest(raw)
def readonly(p):
 p=Path(p);req(p.is_file() and not is_link(p.lstat()),'Native database is missing or linked.');root_path(str(p.parent))
 db=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True,timeout=5);db.row_factory=sqlite3.Row;db.execute('PRAGMA query_only=ON');return db
def projection_ghot(path):
 with closing(readonly(path)) as db:
  req(db.execute('SELECT schema FROM meta').fetchone()[0]=='ghot.archive-field/v1','Unexpected GHoT schema.')
  out=dict(db.execute("""SELECT count(*) sources,
    (SELECT count(*) FROM files f JOIN scans q ON q.id=f.scan WHERE q.id=(SELECT id FROM scans q2 WHERE q2.source=q.source AND q2.state='complete' ORDER BY q2.finished DESC LIMIT 1)) files,
    (SELECT count(*) FROM files f JOIN scans q ON q.id=f.scan WHERE f.sha IS NOT NULL AND q.id=(SELECT id FROM scans q2 WHERE q2.source=q.source AND q2.state='complete' ORDER BY q2.finished DESC LIMIT 1)) hashes
    FROM sources""").fetchone())
  out['completed_scopes']=db.execute("SELECT count(DISTINCT source) FROM scans WHERE state='complete'").fetchone()[0]
  out['observed_cut']=[r[0] for r in db.execute("SELECT q.id FROM scans q WHERE q.id=(SELECT id FROM scans q2 WHERE q2.source=q.source AND q2.state='complete' ORDER BY q2.finished DESC LIMIT 1) ORDER BY q.id")]
  return out
def verify_donors():
 pins=json.loads((ROOT/'receipts/shared-memory-pins.json').read_text())
 for p,v in pins.items():req(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==v['sha256'],'Donor pin mismatch.')
def toaster_projection(raw):
 root=root_path(raw);verify_donors();node=shutil.which('node');req(node,'Node.js is not available on this computer. The bridge can also be run with a trusted Node installation.')
 r=subprocess.run([node,str(ROOT/'toaster-memory-bridge.cjs'),str(root)],capture_output=True,timeout=90,check=False)
 req(r.returncode==0,'Toaster memory held: '+r.stderr.decode('utf-8','replace')[:500]);req(len(r.stdout)<=8*1024*1024,'Toaster projection too large.')
 d=json.loads(r.stdout);req(d.get('projection',{}).get('schema')=='haunted-toaster/memory-projection/v1','Unknown Toaster projection.');return d
class Desk:
 def __init__(self,home,school,fleet,compost,archive):
  self.mem=MemoryHome(home);self.school=school;self.fleet=fleet;self.compost=compost;self.archive=archive
 def _keep(self,app,key,kind,title,summary,payload,source,visibility='private'):
  old=self.mem.head(app,key)
  return self.mem.put(app=app,key=key,kind=kind,title=title,summary=summary,payload=payload,source=source,visibility=visibility,expected_parent=old['id'] if old else None,confirmed=True)
 def dispatch(self,op,a):
  if op=='status':
   return {'home':str(self.mem.home),'native':[{'app':'workshop','name':'School lessons',**location(self.school)},{'app':'ghot','name':'Drive catalog',**location(self.fleet)},{'app':'compost','name':'Research library',**location(self.compost)},{'app':'archive-shelf','name':'Chat archive file index',**location(self.archive)},{'app':'toaster','name':'Toaster render archive','status':'choose native root below','note':'No filesystem discovery or implicit import.'}], 'cards':self.mem.rows(query=a.get('query',''),history=a.get('history') is True)}
  if op=='read':return self.mem.read(a['id'])
  if op=='verify':return self.mem.verify()
  if op=='backup':
   req(a.get('confirmed') is True,'Confirm private backup.');return self.mem.backup(a['path'])
  req(a.get('confirmed') is True,'Confirm the selected local memory action.')
  if op=='capture':
   app=a['app']
   if app=='workshop':
    d,h=read_local_json(self.school);req(d.get('schema')=='static.two-way-school/v1' and isinstance(d.get('lessons'),list) and isinstance(d.get('feedback'),list),'Unknown notebook schema.')
    return self._keep('workshop','school','static.two-way-school/v1','Coding school notebook',f"{len(d['lessons'])} lesson records; {len(d['feedback'])} feedback records. Private snapshot.",d,{'native_path':str(self.school),'source_sha256':h,'boundary':'native notebook remains in place'})
   if app=='ghot':
    d=projection_ghot(self.fleet);return self._keep('ghot','archive-field','ghot.archive-summary/v1','GHoT drive catalog',f"{d['sources']} sources, {d['files']} file observations, {d['hashes']} hashed observations.",d,{'native_path':str(self.fleet),'boundary':'summary only; filenames and actual catalog remain native'})
   if app=='toaster':
    d=toaster_projection(a['path']);v=d['projection'];return self._keep('toaster','render-projection','haunted-toaster/memory-projection/v1','Toaster render memory',f"{v['renderCount']} checked renders, {d['observed']['verdictSeen']} verdicts; native deterministic projection.",d,{'native_root':str(Path(a['path'])),'archive_cut':v['archiveCut'],'projection_sha256':v['projectionSha256'],'boundary':'projection only; originals remain native'})
   raise ValueError('Choose one implemented native adapter.')
  if op=='link':
   card=self.mem.read(a['id']);title=string(a['title'],240);summary=string(a['summary'],2000)
   # Only the human-written insight traverses. Native payload, path and private content do not.
   key='insight-'+digest(canonical({'from':card['id'],'title':title}))[:24]
   return self._keep('human',key,'static.shared-insight/v1',title,summary,{'insight':summary,'origin_app':card['app']},{'origin_card':card['id'],'claim':'human-reviewed local note; no execution authority'},'shared')
  if op=='withdraw':
   prior=self.mem.read(a['id']);req(prior['app']=='human' and prior['visibility']=='shared','Only human-reviewed shared insights can be withdrawn here.')
   current=self.mem.head(prior['app'],prior['key']);req(current and current['id']==prior['id'],'Select current shared card.')
   return self.mem.put(app=prior['app'],key=prior['key'],kind=prior['kind'],title=prior['title'],summary='Withdrawn from cross-app discovery.',payload={'withdrawn':True},source={'prior':prior['id']},visibility='private',expected_parent=prior['id'],confirmed=True)
  raise ValueError('Unknown memory action.')
