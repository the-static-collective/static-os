import json,sys,random,subprocess,itertools,re
from pathlib import Path
from vendor import reason_spine
def check(x,msg):
 if not x: raise ValueError(msg)
import os, tempfile
base=Path(__file__).resolve().parent
s=(base/'CarpCrater-002.html').read_text(encoding='utf-8')
tmp=tempfile.TemporaryDirectory()
os.chdir(tmp.name)
Path('CarpCrater-002.html').write_bytes(s.encode())
js=s.split('<script>')[1].split('</script>')[0]
pre="""const fs=require('fs'), html=fs.readFileSync('CarpCrater-002.html','utf8'),ui={},document={documentElement:{outerHTML:html},getElementById(id){return ui[id]??={addEventListener(){},textContent:id==='seed'?html.split('application/octet-stream">')[1].split('<')[0]:''}},querySelectorAll(){return []},addEventListener(){}},scrollTo=()=>{};"""
post="""
save=(n,b)=>fs.writeFileSync('test-'+n,b);
exportCase('py');exportCase('html');exportCase('case');exportCase('receipt');show('build');startEdit();show('examples');show('observe');
console.log(JSON.stringify(process.argv[2]?JSON.parse(fs.readFileSync('cases.json','utf8')).map(analyze):samples))
"""
Path('node.cjs').write_bytes((pre+js+post).encode())
samples=json.loads(subprocess.check_output(['node','node.cjs']))
def invoke(arg=None):
 return json.loads(subprocess.check_output([sys.executable,'-I','-S','test-carp-case.py']+(['-'] if arg else []),input=arg))
check(invoke()['loadout']['disposition']=='BIND','gate')
check(invoke()['case']==samples[0],'python case')
check(invoke(Path('test-carp-receipt.json').read_bytes())['result']==reason_spine.analyze(samples[0]),'receipt')
cases=[]
for x in samples:
 for obs in itertools.product(['yes','no',None],repeat=len(x['tests'])):
  cases.append(dict(x,reports=[{'test':t['id'],'source_root':'A','outcome':o,'status':'reviewed','review_receipt':'unit'} for t,o in zip(x['tests'],obs) if o]))
random.seed(108)
for i in range(200):
 x=json.loads(json.dumps(random.choice(cases)))
 for h in x['hypotheses']:
  for k in h['predictions']:h['predictions'][k]=random.choice(['yes','no','unknown'])
 for t in x['tests']:t['risk']=random.choice([0,.2,1.2])
 for _ in range(3):
  x['reports'].append(dict(test=random.choice(x['tests'])['id'],source_root=random.choice(['A','B']),outcome=random.choice(['yes','no','unknown']),status=random.choice(['reported','reviewed']),review_receipt='test'))
 cases.append(x)
Path('cases.json').write_text(json.dumps(cases))
results=json.loads(subprocess.check_output(['node','node.cjs','analyze']))
for j,(x,r) in enumerate(zip(cases,results)):
 m=reason_spine.analyze(x)
 check((r['status'],r['next'],r['live'],r['ranks'])==(m['result'],(m['next_probe'] or {}).get('id'),m['remaining_hypotheses'],[dict(id=t['id'],bits=t['classical_information_gain_bits'],score=t['selection_score']) for t in m['ranked_probes']]),str(j))

print('Planner match', len(cases), 'of', len(cases))
check(Path('test-carp-workshop.html').read_bytes()==s.encode(),'HTML self-copy')
odd='Can a case survive </script> and 音 & ō?'
other='c.question='+json.dumps(odd)+';c.reports.push({test:"t1",source_root:"A",outcome:"no",status:"reviewed",review_receipt:"private note"});'
Path('node.cjs').write_bytes((pre+js+other+post).encode())
subprocess.check_output(['node','node.cjs'])
child=Path('test-carp-workshop.html').read_text(encoding='utf-8')
check(invoke()['case']['question']==odd and not invoke()['case']['reports'],'clean python')
receipt=Path('test-carp-receipt.json').read_bytes()
check(invoke(receipt)['result']['remaining_hypotheses']==['h1'],'receipt with answer')
Path('CarpCrater-002.html').write_bytes(child.encode())
childjs=child.split('<script>')[1].split('</script>')[0]
Path('node.cjs').write_bytes((pre+childjs+post).encode())
subprocess.check_output(['node','node.cjs'])
check(Path('test-carp-workshop.html').read_bytes()==child.encode(),'second generation HTML')
check(invoke()['case']['question']==odd and not invoke()['case']['reports'],'second generation Python')
print('PASS - Python binding, receipt replay, HTML reproduction, text escaping and evidence reset')
os.chdir(base)
tmp.cleanup()
