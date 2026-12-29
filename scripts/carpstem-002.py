#!/usr/bin/env python3
"""Native multi-organ specialization. Host fixture, not an isolation or OS boot claim."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODULES=('grammar.py','interpreter.py','fabricator.py')
EFFECTS=['LOCAL_READ','LOCAL_COMPUTE','CREATE_LOCAL_ARTIFACT','COMPILE_SEED']
DONOR_BLOB='d5d05a1a4892f8d943a2271d6cad209d3b244e49'
OPERATIONS={'add':('int',4,7,11),'sub':('int',4,7,-3),'mul':('int',4,7,28),'eq':('int',4,7,False),'lt':('int',4,7,True),'and':('bool',True,False,False),'or':('bool',False,True,True),'min':('int',4,7,4),'max':('int',4,7,7)}
def req(ok,msg):
 if not ok:raise ValueError(msg)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def blob(p):
 b=Path(p).read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def packet(types,tokens):return dict(schema='carpstem.program/v1',inputs=types,tokens=tokens)
def checked_tissue(p,anchor):
 p=Path(p);req(p.is_dir() and not p.is_symlink(),'missing tissue')
 req({x.name for x in p.iterdir()}==set(MODULES)|{'manifest.json'},'missing or unexpected tissue')
 req(all(x.is_file() and not x.is_symlink() for x in p.iterdir()),'nonregular tissue')
 req(sha(p/'manifest.json')==anchor,'manifest identity mismatch')
 m=json.loads((p/'manifest.json').read_text())
 req(m['schema']=='carpstem.tissue/v1' and set(m['sha256'])==set(MODULES),'manifest')
 for f in MODULES:req(sha(p/f)==m['sha256'][f],f+' identity mismatch')
 return m
def invoke(p,role,value,anchor,raw=False):
 checked_tissue(p,anchor)
 proc=subprocess.run([sys.executable,'-I','-B',str((Path(p)/role).resolve())],input=json.dumps(value).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=p,env={'PATH':os.defpath,'LC_ALL':'C'},timeout=10)
 if proc.returncode:raise ValueError(proc.stderr.decode(errors='replace').strip())
 return proc.stdout if raw else json.loads(proc.stdout)
def run(args,**kwargs):
 return subprocess.run([str(a) for a in args],capture_output=True,timeout=30,check=True,**kwargs)
def as_cli(v):return int(v) if type(v) is bool else v
def expected_text(v):return json.dumps(v) if type(v) is bool else str(v)
def compile_tool(cc,src,dst):run([cc,'-std=c99','-Wall','-Wextra','-Werror','-O0',src,'-o',dst])
def execute_tool(tool,vals):
 return run([tool,*map(as_cli,vals)]).stdout.decode().strip()
def check_tool(tool,tissue,plan,cases,anchor):
 observed=[]
 for vals,expected in cases:
  independently=invoke(tissue,'interpreter.py',{'plan':plan,'values':vals},anchor)
  native=execute_tool(tool,vals)
  req(type(independently)==type(expected) and independently==expected and native==expected_text(expected),'three-way discrepancy')
  observed.append({'values':vals,'expected':expected,'interpreter':independently,'native':native})
 return observed
def specialize(cc,tissue,program,cases,dst,anchor):
 checked_tissue(tissue,anchor);req(not dst.exists(),'fresh output only')
 # Each independent organ is used as a subprocess with fixed JSON contract.
 plan=invoke(tissue,'grammar.py',program,anchor)
 source=invoke(tissue,'fabricator.py',plan,anchor,raw=True)
 dst.mkdir();(dst/'tool.c').write_bytes(source);compile_tool(cc,dst/'tool.c',dst/'tool')
 observations=check_tool(dst/'tool',tissue,plan,cases,anchor)
 shutil.copytree(tissue,dst/'tissue');checked_tissue(dst/'tissue',anchor)
 (dst/'plan.json').write_text(json.dumps(plan,sort_keys=True)+'\n')
 return {'program':program,'plan':plan,'native_source_sha256':sha(dst/'tool.c'),'native_sha256':sha(dst/'tool'),'tool_bytes':(dst/'tool').stat().st_size,'observations':observations}
def refuse(fn):
 try:fn()
 except (ValueError,subprocess.CalledProcessError):return 'refused'
 raise AssertionError('negative control accepted')
def trial(tissue,donor,loadout,receipt,cc='cc',allowed=EFFECTS):
 tissue,donor,receipt=Path(tissue).resolve(),Path(donor).resolve(),Path(receipt).absolute();req(not receipt.exists(),'fresh receipt only')
 anchor=sha(tissue/'manifest.json');m=checked_tissue(tissue,anchor)
 req(blob(donor)==DONOR_BLOB,'wrong original constructor')
 # Native LOADOUT is part of existing Static OS. It declares effects, not sandboxing.
 sys.path.insert(0,str(Path(loadout).resolve()))
 from loadout.bind import evaluate_binding,validate_execution_attempt
 params={'manifest_sha256':anchor,'receipt_name':receipt.name,'generations':3}
 binding=evaluate_binding({'capability':'static-os.carpstem-002','parameters':params,'reachable_effects':EFFECTS},allowed)
 req(validate_execution_attempt(binding,params)['disposition']=='BIND','LOADOUT refused')
 cc=shutil.which(cc);req(cc,'C compiler required')
 with tempfile.TemporaryDirectory(prefix='living-tissue-') as tmp:
  root=Path(tmp);initial=root/'starting-tissue';shutil.copytree(tissue,initial)
  original=root/'original.c';shutil.copyfile(donor,original);compile_tool(cc,original,root/'original')
  # Nine original primitive operations independently compared to fixed fixtures.
  baseline=[]
  for key,(typ,a,b,expected) in OPERATIONS.items():
   out=run([root/'original',key,typ,'bool' if type(expected) is bool else 'int']).stdout
   src=root/'baseline.c';src.write_bytes(out);run([cc,'-std=c99','-O0',src,'-o',root/'baseline'])
   req(execute_tool(root/'baseline',[a,b])==expected_text(expected),'donor baseline')
   baseline.append(key)
  for f in ('original.c','original','baseline.c','baseline'):(root/f).unlink()
  # Isomorphic vocabulary, new composition, no dormant original source or binary in staged carrier.
  first=root/'generation1'
  g1=specialize(cc,initial,packet(['int','int'],['arg0','arg1','add']),[([4,7],11),([-2,3],1)],first,anchor)
  shutil.rmtree(initial)
  # Distinct stand-alone work in specialized life: grammar rejects invalid request,
  # evaluator computes a comparison without compiling, emitter creates an independently runnable artifact.
  separate={}
  separate['grammar_type_refusal']=refuse(lambda:invoke(first/'tissue','grammar.py',packet(['int','bool'],['arg0','arg1','and']),anchor))
  held={'schema':'carpstem.plan/v1','inputs':['int','int'],'tokens':['arg0','arg1','lt'],'result':'bool'}
  separate['interpreter_comparison']=invoke(first/'tissue','interpreter.py',{'plan':held,'values':[4,7]},anchor);req(separate['interpreter_comparison'] is True,'standalone interpreter')
  standalone=invoke(first/'tissue','fabricator.py',held,anchor,raw=True);(root/'solo.c').write_bytes(standalone);compile_tool(cc,root/'solo.c',root/'solo');req(execute_tool(root/'solo',[7,4])=='false','standalone fabricator');separate['fabricator_comparison']='false';(root/'solo').unlink();(root/'solo.c').unlink()
  controls={}
  for role in MODULES:
   bad=root/'bad';shutil.copytree(first/'tissue',bad);(bad/role).unlink()
   controls['missing_'+role]=refuse(lambda:invoke(bad,'grammar.py',packet(['int'],['arg0']),anchor));shutil.rmtree(bad)
  bad=root/'bad';shutil.copytree(first/'tissue',bad);(bad/'grammar.py').write_bytes((bad/'grammar.py').read_bytes()+b'\n')
  controls['corrupt']=refuse(lambda:checked_tissue(bad,anchor));shutil.rmtree(bad)
  bad=root/'bad';shutil.copytree(first/'tissue',bad);(bad/'manifest.json').write_bytes((bad/'manifest.json').read_bytes()+b'\n')
  controls['changed_manifest']=refuse(lambda:checked_tissue(bad,anchor));shutil.rmtree(bad)
  controls['injection']=refuse(lambda:invoke(first/'tissue','fabricator.py',{'schema':'carpstem.plan/v1','inputs':['int'],'tokens':['arg0','system("bad")'],'result':'int'},anchor,raw=True))
  controls['budget']=refuse(lambda:invoke(first/'tissue','grammar.py',packet(['int'],['arg0']*65),anchor))
  controls['overflow_interpreter']=refuse(lambda:invoke(first/'tissue','interpreter.py',{'plan':g1['plan'],'values':[1000000,1]},anchor))
  controls['overflow_native']=refuse(lambda:execute_tool(first/'tool',[1000000,1]))
  before=sha(first/'tool')
  second=root/'generation2'
  # Three operations composed into an unseen typed program; not in original constructor vocabulary.
  g2=specialize(cc,first/'tissue',packet(['int','int'],['arg0','arg1','add','arg0','mul',{'int':2},'sub']),[([4,7],42),([2,3],8),([-2,3],-4)],second,anchor)
  req(sha(first/'tool')==before,'parent changed');controls['parent']='unchanged'
  shutil.rmtree(first)
  third=root/'generation3'
  g3=specialize(cc,second/'tissue',packet(['int','int'],['arg0','arg1','lt','arg0','arg1','eq','or']),[([4,7],True),([7,4],False),([4,4],True)],third,anchor)
  shutil.rmtree(second)
  recovered=[]
  for key,(typ,a,b,expected) in OPERATIONS.items():
   probe=root/'probe';g=specialize(cc,third/'tissue',packet([typ,typ],['arg0','arg1',key]),[([a,b],expected)],probe,anchor);recovered.append({'operation':key,'observations':g['observations']});shutil.rmtree(probe)
  result={'schema':'static-os.carpstem/2','result':'supports','authority':'none','ancestry':m['ancestry'],'manifest_sha256':anchor,'retained_tissue_bytes':sum(x.stat().st_size for x in (third/'tissue').iterdir()),'native_donor_baseline':baseline,'generations':[g1,g2,g3],'standalone':separate,'recovered_primitive_checks':recovered,'controls':controls,'binding':binding,'limits':'Host-side fresh directories and independent subprocesses; external harness, Python, C compiler and host donor remain accessible. No original constructor retained in staged carriers, no isolated guest/OS boot, no arbitrary synthesis or autonomous propagation.'}
  with receipt.open('x') as f:json.dump(result,f,indent=2,sort_keys=True)
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('donor');p.add_argument('receipt');p.add_argument('--loadout',default=str(ROOT/'carpcrater/vendor'));p.add_argument('--tissue',default=str(ROOT/'carpstem/tissue'));a=p.parse_args();print(json.dumps(trial(a.tissue,a.donor,a.loadout,a.receipt),indent=2))
