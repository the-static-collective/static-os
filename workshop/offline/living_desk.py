"""Workshop continuity adapter, private home and existing instrument retrieval."""
import subprocess,sys,json,os,re
from pathlib import Path
from static_memory import validate_home,default_home
ROOT=Path(__file__).resolve().parent
ROUTES={
 'general':('Workshop desk','/'), 'archive':('GHoT archive field','/archive-field'),
 'media':('Home media shelf','/archive-shelf'), 'research':('Atlas / Compost','/advanced'),
 'site':('Site Forge','/site-forge'), 'law':('Law Navigator','/law-navigator'),
 'legal-study':('Legal Study','/legal-study'), 'plan':('PlanZ','/planz'),
 'school':('Two-way Coding School','/school'), 'evidence':('Evidence Desk','/evidence'),
 'memory':('Memory Home','/memory-home'), 'other':('Discuss / choose manually','/')}
HINTS={'archive':('duplicate','hard drive','backup','folder','sd card','files'),'media':('media server','media shelf','music library'),'research':('research','archive','search','find','source','code'),'site':('website','site','wordpress','landing page'),'law':('law','court','parentage','custody','legal'),'legal-study':('citation','statute','law library','westlaw','case law'),'plan':('plan','garden','project','oasis'),'school':('learn','teach','coding','program','python'),'evidence':('evidence','forensic','phone data'),'memory':('memory','remember')}
def home_path(home):return validate_home(Path(home or default_home()).expanduser().absolute())/'nebula-living-desk'
def worker(home,op,args):
 p=subprocess.run([sys.executable,'-I',str(ROOT/'living_nebula_worker.py'),str(home_path(home))],input=json.dumps({'op':op,'args':args}),encoding='utf-8',capture_output=True,timeout=75)
 try:r=json.loads(p.stdout)
 except Exception:raise ValueError('Native Nebula worker failed; inspect local state before retrying.')
 if p.returncode or 'error' in r:raise ValueError(r.get('error','Native Nebula worker failed.'))
 return r
def dispatch(w,op,a):
 home=w.memory.mem.home
 if op=='options':return {'routes':{k:{'label':v[0],'path':v[1]} for k,v in ROUTES.items()}}
 if op=='orient':
  q=a.get('goal','');native=worker(home,'route',{'goal':q});recall=worker(home,'recall',{'query':q})
  # Native domain routing remains advisory; map specific Workshop instruments separately.
  lo=q.casefold();hints=[{'id':k,'label':ROUTES[k][0],'matched':[t for t in terms if t in lo]} for k,terms in HINTS.items() if any(t in lo for t in terms)]
  hints.sort(key=lambda x:(-len(x['matched']),x['id']))
  search=w.search(q,False)
  terms=[x for x in re.findall(r'[A-Za-z0-9_-]{3,}',q.casefold()) if x not in ('the','and','for','what','with','from','want','need')][:6]
  mem=list({r['id']:r for term in terms for r in w.memory.mem.rows(consumer='living-desk',query=term,limit=8)}.values())[:8]
  return {'native':native,'matches':hints,'recall':recall['records'],'reviewed_lessons':recall['reviewed_lessons'],'atlas':search['atlas'][:5],'archive_status':search['archive_status'],'compost':search['compost'],'shared_memory':mem,'execution':'NONE'}
 if op in ('list','history','save','focus','prepare_lesson','approve_lesson','cancel_lesson','review_lesson','recall'):return worker(home,op,a)
 raise ValueError('Choose a Living Desk operation. Local worker run requires separate launcher.')
def cli():
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--memory-home',type=Path);p.add_argument('--confirm',action='store_true');p.add_argument('--allow-unknown-power',action='store_true');p.add_argument('--recover',action='store_true');a=p.parse_args()
 v=worker(a.memory_home,'list',{});print(json.dumps([{'id':j['id'],'status':j['status'],'kind':j['job']['kind']} for j in v['queue']['jobs']],indent=2))
 if not a.confirm:
  word='Confirm every earlier worker is stopped and reconcile interrupted state? [y/N] ' if a.recover else 'Run up to three already approved local lesson jobs, zero inference? [y/N] '
  if input(word).strip().casefold()!='y':return
 if a.recover:r=worker(a.memory_home,'recover',{'confirmed':True})
 else:r=worker(a.memory_home,'run_local',{'confirmed':True,'allow_unknown_power':a.allow_unknown_power})
 print(json.dumps(r,indent=2))
if __name__=='__main__':cli()
