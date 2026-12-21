#!/usr/bin/env python3
"""Boot one parent on two machines, fork its actual child and boot that fork."""
import argparse
import importlib.util
import json
from pathlib import Path
import re

spec=importlib.util.spec_from_file_location('resurrection',Path(__file__).with_name('static-resurrection.py'))
r=importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


def check_plan(trace,ram,cpus,expected):
    offers=re.findall(r'^GHOT OFFER mib=(\d+) cpus=(\d+) history=(\w+) fold=(\w+)$',trace,re.M)
    r.require(len(offers)==1,'missing or ambiguous offer')
    m,c,h,f=offers[0]
    r.require(320<=int(m)<=ram and int(c)==cpus,'hardware mismatch')
    r.require((h,f)==('eligible' if ram>=600 else 'held','eligible' if cpus>=2 else 'held'),
              'unexpected component eligibility')
    lines=[s for s in trace.splitlines() if s.startswith('MOTIF ')]
    winner=int(ram>=600)+2*int(cpus>=2)
    r.require(lines==[
        'MOTIF PROBE history score=900000 outcome='+('yes' if winner&1 else 'no'),
        'MOTIF PROBE spare score=800000 outcome='+('yes' if winner&2 else 'no'),
        f'MOTIF VERIFY_HYPOTHESIS_NOT_TRUTH h{winner} {expected}'],'unexpected MOTIF trace')
    return {'memory_mib':int(m),'cpus':int(c),'history':h,'fold':f}


def prove(seed,out):
    files=r.verify(seed)['files']
    r.require({'parts.c','lib/libc.so','vmlinuz'}<=set(files),'prepare the musl seed and Linux first')
    r.require(',' not in str(out),'comma in serial filename')
    out.mkdir()
    root=out/'parent.cpio'
    r.image(seed,'humkin',root)
    events=[]

    def generation(label,parent,history,ram,cores,request,expected):
        ref=out/(label+'-reference.cpio')
        child=out/(label+'.cpio')
        r.image(seed,expected,ref,history)
        event=r.boot(seed/'vmlinuz',parent,history[-1],expected,child,ram,request,cores)
        r.require(ref.read_bytes()==child.read_bytes(),'reference mismatch '+label)
        trace=(out/event['log']).read_text()
        r.require('GHOT REVALIDATED '+expected in trace.splitlines(),'missing offer recheck')
        r.require(f'RELATTE FORK revision={len(history)} recipe={expected}' in trace.splitlines(),
                  'missing recipe lineage')
        if request=='auto':
            event['offer']=check_plan(trace,ram,cores,expected)
        event.update(request=request,ram=ram,cpus=cores,reference=r.sha(ref),
                     lineage=history+[expected],trace_sha256=r.sha(out/event['log']))
        events.append(event)
        return child

    generation('lean',root,['humkin'],512,1,'auto','mix-t')
    rich=generation('rich',root,['humkin'],768,2,'auto','mix-tfd')
    fork=generation('fork',rich,['humkin','mix-tfd'],768,2,'add-n','mix-tfdn')
    generation('return',fork,['humkin','mix-tfd','mix-tfdn'],768,2,'humkin','humkin')
    result={'schema':'static-os.moonkarp/4','seed':r.sha(seed/'origin.json'),
            'kernel':files['vmlinuz'],'runtime':files['lib/libc.so'],'boots':events,
            'scope':'x86-64 TCG, no NIC or disk. Shared host-built Linux and musl.'}
    r.write(out/'verified.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('seed',type=Path)
    cli.add_argument('output',type=Path)
    a=cli.parse_args()
    prove(a.seed,a.output)
