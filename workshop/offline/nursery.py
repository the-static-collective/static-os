"""Private deliberate nursery rehearsal, dormant checkpoint and independently launched return."""
import json,os,re,uuid,pathlib,subprocess,sys,shutil,datetime
from static_memory import validate_home,default_home,is_link
from heartbeat import fingerprint
ROOT=pathlib.Path(__file__).resolve().parent
def req(v,m):
 if not v:raise ValueError(m)
def origin(home):return validate_home(pathlib.Path(home or default_home()).expanduser().absolute())/'nursery-038'
def root(home):
 p=origin(home)
 if p.exists():req(p.is_dir() and not is_link(p.lstat()),'Unsafe nursery home.')
 p.mkdir(mode=0o700,exist_ok=True);return p
def call(cmd,a=None):
 r=subprocess.run(cmd,input=json.dumps(a,ensure_ascii=False) if a is not None else '',encoding='utf-8',capture_output=True,timeout=35,cwd=ROOT)
 if r.returncode:
  try:error=json.loads(r.stdout).get('error')
  except Exception:error=None
  raise ValueError(error or (r.stderr.strip()[-400:] or 'Native rehearsal failed.'))
 req(len(r.stdout)<=2_500_000,'Native output too large.');return json.loads(r.stdout)
def engine(op,checkpoint=None):
 node=shutil.which('node');req(node,'Install local Node.js 20+ first (no network or package install during rehearsal).')
 return call([node,str(ROOT/'nursery_engine.mjs'),op],checkpoint)
def memory(p,op,c,r=None):
 return call([sys.executable,'-I',str(ROOT/'nursery_memory_worker.py'),str(p/'memory')],{'op':op,'checkpoint':c,'result':r})
def load(p):
 req(p.is_file() and not is_link(p.lstat()) and p.stat().st_size<=2_500_000,'Missing or unsafe nursery receipt.')
 return json.loads(p.read_bytes())
def new_file(p,obj):
 raw=json.dumps(obj,ensure_ascii=False,indent=2).encode();fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
def run_path(home,id):
 req(isinstance(id,str) and re.fullmatch(r'[a-f0-9]{32}',id),'Choose a local rehearsal ID.')
 p=root(home)/id;req(p.is_dir() and not is_link(p.lstat()),'No selected rehearsal.');return p
def start(home,confirmed):
 req(confirmed is True,'Confirm this fictional deterministic rehearsal.')
 p=root(home)/uuid.uuid4().hex;p.mkdir(mode=0o700);c=engine('rehearse');new_file(p/'checkpoint.json',c);m=memory(p,'keep',c);new_file(p/'memory-receipt.json',m)
 return {'id':p.name,'checkpoint':c,'memory':m,'standing':'dormant'}
def resume(home,id,confirmed):
 req(confirmed is True,'Confirm cold return from the saved checkpoint.')
 p=run_path(home,id);c=load(p/'checkpoint.json');prior=load(p/'memory-receipt.json');r=engine('resume',c);m=memory(p,'return',c,r)
 req([x['initial_digest'] for x in m['records']]==[x['initial_digest'] for x in prior['records']],'Native seed identity changed.')
 if (p/'result.json').exists():req(load(p/'result.json')==r,'Cold replay output changed.')
 else:new_file(p/'result.json',r)
 return {'id':id,'checkpoint':c,'result':r,'memory':m,'standing':'returned'}
def list_runs(home):
 p=root(home);return [{'id':x.name,'standing':'returned' if (x/'result.json').is_file() else 'dormant' if (x/'memory-receipt.json').is_file() else 'held incomplete'} for x in sorted(p.iterdir(),key=lambda y:y.stat().st_mtime,reverse=True) if x.is_dir() and not is_link(x.lstat()) and re.fullmatch(r'[a-f0-9]{32}',x.name)][:50]
def export_notes(c,r):
 notes=[];exported=datetime.datetime.now(datetime.timezone.utc).isoformat()
 for group in ('isolated','shared'):
  for s in c[group]:
   version='seed-'+group+'-'+s['id']+'-genesis';title=group+' / '+s['label']
   text='Synthetic seed; date is export time; cut sequence not event chronology. Inherited purpose: '+s['purpose']+'\nInitial declared preferences: '+str(s['initial'])
   entries=[{'id':version+'-cut-'+str(h['cut']),'kind':'reflection','text':'Synthetic observation cut '+str(h['cut'])+': '+str(h['before'])+' → '+str(h['after'])+'; field '+h['field_sha256'],'createdAt':exported,'actorRef':s['id']} for h in s['history']]
   entries.append({'id':version+'-return','kind':'reflection','text':'Cold return; held-out choices: '+json.dumps([{k:v for k,v in x.items() if k in ('probe',group)} for x in r['comparisons'] if x['seed']==s['id']]),'createdAt':exported,'actorRef':s['id']})
   notes.append({'id':version,'title':title,'draft':text,'createdAt':exported,'updatedAt':exported,'versions':[{'id':version,'text':text,'title':title,'createdAt':exported}],'margins':[],'returnThreads':[{'id':version+'-thread','sourceVersionId':version,'createdAt':exported,'entries':entries}]})
 return {'schema':1,'notes':notes}
def dispatch(w,op,a):
 home=w.memory.mem.home
 if op=='list':return list_runs(home)
 if op=='start':return start(home,a.get('confirmed'))
 if op=='resume':return resume(home,a.get('id'),a.get('confirmed'))
 if op=='notes':
  p=run_path(home,a.get('id'));return export_notes(load(p/'checkpoint.json'),load(p/'result.json'))
 raise ValueError('Choose an explicit local rehearsal operation.')
