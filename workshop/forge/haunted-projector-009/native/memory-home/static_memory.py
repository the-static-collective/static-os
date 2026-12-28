"""Static Memory Home v1: local, append-only app-owned memory and explicit shared cards.
Same-user cooperative namespace, not an OS-level access-control sandbox.
"""
from pathlib import Path
from contextlib import closing
import argparse,datetime,hashlib,json,os,re,sqlite3,sys,tempfile,shutil
from ghot_archive import is_link,req,root_path
SCHEMA='static.memory-home/v1';CARD='static.memory-card/v1';MAX=9*1024*1024
TOKEN=re.compile(r'[a-z0-9][a-z0-9._-]{0,95}\Z')
HEX=re.compile(r'[a-f0-9]{64}\Z')
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')
def digest(x):return hashlib.sha256(x).hexdigest()
def token(s):
 req(isinstance(s,str) and TOKEN.fullmatch(s),'Use a stable lowercase app/key token.');return s
def string(s,n,blank=False):
 req(isinstance(s,str) and len(s.encode('utf-8'))<=n and (blank or s.strip()),'Enter valid bounded text.');return s
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def default_home():return Path(os.environ.get('STATIC_MEMORY_HOME',str(Path.home()/'Static-Memory'))).expanduser()
def validate_home(raw):
 p=Path(raw).expanduser();req(p.is_absolute() and not str(p).startswith(('//','\\\\','/dev/','/proc/','/sys/')),'Choose an absolute local memory home.')
 for a in [p,*p.parents]:
  if a.exists():req(not is_link(a.lstat()),'Memory home may not traverse a link or reparse point.')
 p.mkdir(parents=True,exist_ok=True,mode=0o700);return root_path(str(p))
DDL="""
CREATE TABLE IF NOT EXISTS system(schema TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS cards(id TEXT PRIMARY KEY,app TEXT NOT NULL,key TEXT NOT NULL,parent TEXT,visibility TEXT NOT NULL,title TEXT NOT NULL,summary TEXT NOT NULL,body BLOB NOT NULL,created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS heads(app TEXT NOT NULL,key TEXT NOT NULL,id TEXT NOT NULL REFERENCES cards(id),PRIMARY KEY(app,key));
CREATE INDEX IF NOT EXISTS cards_app ON cards(app,key,created);
"""
def normalized_card(app,key,kind,title,summary,payload,visibility,source):
 token(app);token(key);string(kind,160);string(title,240);string(summary,2000,True)
 req(visibility in ('private','shared'),'Choose private or explicitly shared.')
 req(isinstance(source,dict),'Source must be a structured description.')
 req(isinstance(payload,(dict,list)),'Memory data must be structured JSON.')
 d=dict(schema=CARD,app=app,key=key,kind=kind,title=title,summary=summary,payload=payload,visibility=visibility,source=source)
 req(len(canonical(d))<=MAX,'Memory card is too large; retain native source and publish a smaller projection.')
 return d
def check_row(r):
 raw=bytes(r['body']);req(digest(raw)==r['id'],'Memory checksum mismatch. Hold this record.')
 v=json.loads(raw);req(v.get('schema')==CARD and v.get('app')==r['app'] and v.get('key')==r['key'] and v.get('parent')==r['parent'] and v.get('visibility')==r['visibility'] and v.get('title')==r['title'] and v.get('summary')==r['summary'],'Memory index disagrees with stored record.')
 return {**v,'id':r['id'],'created':r['created']}
def metadata(r):
 v=check_row(r);return {k:v[k] for k in ('id','app','key','kind','title','summary','visibility','parent','created')}
class MemoryHome:
 def __init__(self,home=None):self.home=Path(home or default_home())
 def db(self):
  self.home=validate_home(self.home);p=self.home/'memory.sqlite3'
  if p.exists():req(not is_link(p.lstat()) and p.is_file(),'Unsafe memory database path.')
  db=sqlite3.connect(p,timeout=10);db.row_factory=sqlite3.Row;db.execute('PRAGMA foreign_keys=ON');db.executescript(DDL)
  db.execute('INSERT OR IGNORE INTO system VALUES(?)',(SCHEMA,));db.commit()
  req([r[0] for r in db.execute('SELECT schema FROM system')]==[SCHEMA],'Unsupported memory schema; preserve it.');return db
 def head(self,app,key):
  token(app);token(key)
  with closing(self.db()) as db:
   r=db.execute('SELECT c.* FROM heads h JOIN cards c ON c.id=h.id WHERE h.app=? AND h.key=?',(app,key)).fetchone()
   return metadata(r) if r else None
 def put(self,*,app,key,kind,title,summary,payload,visibility='private',source,expected_parent=None,confirmed=False):
  req(confirmed is True,'Explicitly confirm keeping this memory card.')
  card=normalized_card(app,key,kind,title,summary,payload,visibility,source)
  req(expected_parent is None or isinstance(expected_parent,str) and HEX.fullmatch(expected_parent),'Invalid expected previous record.')
  with closing(self.db()) as db:
   db.execute('BEGIN IMMEDIATE')
   current=db.execute('SELECT c.* FROM heads h JOIN cards c ON c.id=h.id WHERE h.app=? AND h.key=?',(app,key)).fetchone()
   prior=current['id'] if current else None
   if current:
    old=check_row(current);same={k:old[k] for k in card}==card
    if same:db.commit();return {'result':'already kept','id':prior,'app':app,'key':key}
   req(expected_parent==prior,'Memory changed since you read it. Inspect the latest card and retry; no silent overwrite.')
   body=canonical({**card,'parent':prior});identifier=digest(body);created=utc()
   db.execute('INSERT INTO cards VALUES(?,?,?,?,?,?,?,?,?)',(identifier,app,key,prior,visibility,title,summary,body,created))
   db.execute('INSERT INTO heads VALUES(?,?,?) ON CONFLICT(app,key) DO UPDATE SET id=excluded.id',(app,key,identifier));db.commit()
   return {'result':'kept','id':identifier,'app':app,'key':key,'previous':prior}
 def rows(self,consumer=None,query='',history=False,limit=100):
  if consumer is not None:token(consumer)
  string(query,300,True);req(type(limit)==int and 1<=limit<=300,'Choose a bounded result count.')
  # consumer None is the human-controlled local admin desk. Other consumers see own private + shared heads only.
  with closing(self.db()) as db:
   base='SELECT c.* FROM cards c' if history and consumer is None else 'SELECT c.* FROM heads h JOIN cards c ON h.id=c.id'
   # Withdrawn shared cards are not in the cross-app current view.
   where=['(instr(lower(c.title),lower(?))>0 OR instr(lower(c.summary),lower(?))>0 OR instr(lower(c.app),lower(?))>0 OR instr(lower(c.key),lower(?))>0)'];args=[query]*4
   if consumer is not None:where.append("(c.app=? OR c.visibility='shared')");args.append(consumer)
   out=[]
   for r in db.execute(base+' WHERE '+' AND '.join(where)+' ORDER BY created DESC,id LIMIT ?',(*args,limit)):out.append(metadata(r))
   return out
 def read(self,identifier,consumer=None):
  req(isinstance(identifier,str) and HEX.fullmatch(identifier),'Choose an exact card ID.')
  if consumer is not None:token(consumer)
  with closing(self.db()) as db:
   r=db.execute('SELECT c.*,h.id AS current_id FROM cards c LEFT JOIN heads h ON h.app=c.app AND h.key=c.key WHERE c.id=?',(identifier,)).fetchone();req(r,'Memory card not found.')
   req(consumer is None or r['app']==consumer or r['visibility']=='shared' and r['current_id']==identifier,'Card not shared with this reader.')
   return check_row(r)
 def verify(self):
  n=0
  with closing(self.db()) as db:
   req(db.execute('PRAGMA quick_check').fetchone()[0]=='ok','Memory database integrity check failed.')
   for row in db.execute('SELECT * FROM cards'):
    check_row(row)
    if row['parent']:
     p=db.execute('SELECT app,key FROM cards WHERE id=?',(row['parent'],)).fetchone();req(p and p['app']==row['app'] and p['key']==row['key'],'Broken memory ancestry.')
    n+=1
   # Head references must all remain within their owner/key.
   req(db.execute('SELECT count(*) FROM heads h LEFT JOIN cards c ON c.id=h.id WHERE c.id IS NULL OR c.app<>h.app OR c.key<>h.key').fetchone()[0]==0,'Invalid current memory pointer.')
  return {'state':'checked','cards':n,'note':'Checks local bytes and ancestry, not truth or author authentication.'}
 def backup(self,destination):
  folder=root_path(destination);req(folder!=self.home.resolve() and self.home.resolve() not in folder.parents,'Choose another private backup folder, preferably another physical drive.')
  name='Static-Memory-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(4).hex()+'.sqlite3'
  target=folder/name
  fd=os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
  try:
   with closing(self.db()) as db,closing(sqlite3.connect(target)) as out:
    db.backup(out);req(out.execute('PRAGMA integrity_check').fetchone()[0]=='ok','Memory backup integrity check failed.')
    out.row_factory=sqlite3.Row
    n=0
    for row in out.execute('SELECT * FROM cards'):check_row(row);n+=1
   h=hashlib.sha256()
   with target.open('rb') as f:
    for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
   h=h.hexdigest()
   return {'path':str(target),'sha256':h,'cards':n,'note':'Backup contains memory cards and history, including private content; not native app databases, media, or credentials.'}
  except Exception:
   target.unlink(missing_ok=True);raise
def main():
 p=argparse.ArgumentParser(description='Static Memory local card interface');p.add_argument('--home',type=Path);p.add_argument('action',choices=('head','put','read','search','verify','backup'));p.add_argument('--app');p.add_argument('--key');p.add_argument('--id');p.add_argument('--query',default='');p.add_argument('--destination');a=p.parse_args();m=MemoryHome(a.home)
 if a.action=='put':
  raw=sys.stdin.buffer.read(MAX+1024);req(len(raw)<=MAX,'Memory message too large.');v=json.loads(raw);req(isinstance(v,dict),'Expected a card object.');req(a.app and v.get('app')==a.app,'Specify same producer app.');out=m.put(**v)
 elif a.action=='head':out=m.head(a.app,a.key)
 elif a.action=='search':req(a.app,'Specify reader app.');out=m.rows(a.app,a.query)
 elif a.action=='read':req(a.app,'Specify reader app.');out=m.read(a.id,a.app)
 elif a.action=='verify':out=m.verify()
 else:out=m.backup(a.destination)
 print(json.dumps(out,ensure_ascii=True))
if __name__=='__main__':
 try:main()
 except (ValueError,TypeError,OSError,sqlite3.Error,KeyError) as e:print(json.dumps({'error':str(e)}),file=sys.stderr);sys.exit(1)
