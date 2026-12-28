#!/usr/bin/env python3
"""Run synthetic, isolated source-linked experiments without touching personal memory."""
import argparse,json,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tests'))
from test_curious import setup
import curious as q

def benchmark():
    cases=[]
    for name in ('specific','target-counterexample','control-counterexample','target-only','unavailable','duplicates'):
        with tempfile.TemporaryDirectory(prefix='curious-024-demo-') as tmp:
            store,repo,bindings,home,training=setup(Path(tmp),name)
            run=q.investigate(store,training,q.empty(),bindings,None if name=='specific' else 'lomu',3 if name=='specific' else 1)
            cases.append({'fixture':name,'status':run['status'],'observations':run['resources']['local_git_observations'],'trials':[{'expression':t['expression'],'verdict':t['verdict'],'outcomes':{r['group']:r['outcome'] for r in t['results']},'remaining_pair_hypotheses':t['final_reasoning']['remaining_hypotheses'],'graph_valid':not q.native_fg().validate_packet(t['graph']),'frozen_plan_sha256':t['frozen_sha256']} for t in run['trials']],'holds':run['holds']})
    expected=[['PAIR_SUPPORTS']*3,['PAIR_REFUSES'],['PAIR_REFUSES'],['PAIR_UNRESOLVED'],['PAIR_UNRESOLVED'],[]]
    passed=all([t['verdict'] for t in c['trials']]==e for c,e in zip(cases,expected)) and all(t['graph_valid'] for c in cases for t in c['trials'])
    return {'schema':'curious-024-benchmark/v1','scope':'Synthetic archived conversations, real local Git commits, frozen model; no private archive or natural-language benchmark.','cases':cases,'passed':passed,'total_trials':sum(len(c['trials']) for c in cases),'total_git_observations':sum(c['observations'] for c in cases),'authority':'NONE','execution':'READ_ONLY_GIT_OBSERVATIONS; FIXTURE_SETUP_WRITES_TEMP_REPOSITORIES'}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path);v=p.parse_args();r=benchmark();data=json.dumps(r,ensure_ascii=False,indent=2);print(data)
    if v.out:
        with v.out.open('x',encoding='utf8') as f:f.write(data+'\n')
    sys.exit(0 if r['passed'] else 1)
