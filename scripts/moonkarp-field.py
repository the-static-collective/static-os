#!/usr/bin/env python3
"""Project a local boot proof into GHoT offers and a Static Briars runtime ledger.

Use the two pinned donor directories on PYTHONPATH. No discovery or dispatch.
"""
import argparse
import json
from pathlib import Path

from body_choice import compute_offer_id, verify_offer, now
from capability_composer import evaluate_candidate
from offline_witness import read_ledger, summarize, SCHEMA
from moonkarp import r, check_plan


def offer(rows):
    capability='moonkarp.fold-and-group'
    candidates=[]
    for name,row in zip(('lean','rich'),rows):
        o=row['offer']
        available=o['fold']==o['history']=='eligible'
        snapshot={'node_id':'replay-'+name,'location':'local','field_state':'awake',
                  'body':{'system':{'memory_bytes':o['memory_mib']<<20,'architecture':'x86_64'},
                          'offers':[{'capability':capability,'available':available}]}}
        candidates.append(evaluate_candidate(snapshot,capability,min_battery=None,
                          prefer_local=False,prefer_memory=True,prefer_plugged_in=False))
    r.require([c['eligible'] for c in candidates]==[False,True],'GHoT eligibility mismatch')
    obj={'kind':'ghot.body-choice.offer','version':'0','observed_at':now(),
         'capability':capability,'candidates':candidates,'requester_node_id':'moonkarp-replay',
         'laws':['Recorded VM snapshots only','No live assignment or execution']}
    obj['offer_id']=compute_offer_id(obj)
    return verify_offer(obj)


def field(root):
    proof=json.loads((root/'verified.json').read_bytes())
    rows=proof['boots']
    r.require(proof['schema']=='static-os.moonkarp/4' and len(rows)==4,'expected four boots')
    checks=[('lean','parent','mix-t'),('rich','parent','mix-tfd'),
            ('fork','rich','mix-tfdn'),('return','fork','humkin')]
    ledger=[]
    elapsed=0
    for i,(name,parent,target) in enumerate(checks):
        row=rows[i]
        log=root/(name+'.log')
        trace=log.read_text()
        r.require(row['input']==r.sha(root/(parent+'.cpio')) and
                  row['output']==row['reference']==r.sha(root/(name+'.cpio')) and
                  row['trace_sha256']==r.sha(log) and row['to']==target and
                  'STATIC EXPORTED' in trace.splitlines(),'proof mismatch '+name)
        if i<2:
            r.require(check_plan(trace,row['ram'],row['cpus'],target)==row['offer'],'offer mismatch')
        elapsed+=row['seconds']
        ledger.append(dict(schema=SCHEMA,experiment='moonkarp-automated-replay',
            observation='runtime-'+name,phase='A',observer='A',event='runtime-state-observed',
            marker=None,elapsed_seconds=int(elapsed),result='observed',**{'from':None,'to':None}))
    selected=offer(rows)
    path=root/'runtime.jsonl'
    with path.open('x') as out:
        for row in ledger:
            print(json.dumps(row,sort_keys=True),file=out)
    summary=summarize(read_ledger(path))
    r.require(summary['validated_records']==4 and not summary['cryptographic-delivery-proof'],
              'witness mismatch')
    r.write(root/'offer.json',selected)
    # The witness schema normally records human claims. Label the actual source.
    receipt={'schema':'static-os.field/4','source':'automated QEMU replay, no phone observation',
             'records':len(ledger),'witness':r.sha(path),'offer_id':selected['offer_id'],
             'proof':r.sha(root/'verified.json'),'seed':proof['seed'],'kernel':proof['kernel'],'runtime':proof['runtime'],
             'parent':rows[2]['input'],'child':rows[2]['output'],'lineage':rows[2]['lineage'],
             'delivery':'unknown','assignment':None}
    r.write(root/'field.json',receipt)
    print(json.dumps(receipt,indent=2))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('proof',type=Path)
    field(cli.parse_args().proof)
