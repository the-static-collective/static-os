#!/usr/bin/env python3
"""ARKSEED-004: variation by native MoonKarp/MOTIF policy, bounded by LOADOUT.

Offline plan:
    python3 scripts/arkseed-variation.py plan
Seeded (explicit) construction, separate output and archive:
    python3 scripts/arkseed-variation.py build SEED OUTPUT ARCHIVE

Only the four MoonKarp hardware fixtures (512/768 MiB, 1/2 CPUs) are
admitted. The native C policy actually selects each recipe. Construction
uses Static OS's existing realize() and verified seed. No VM is booted.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'carpcrater/vendor'),str(ROOT/'living-ark')]
from loadout.bind import evaluate_binding,validate_execution_attempt
from ark_local import LocalFiles
from moonkarp import check_plan,r

EFFECTS=['LOCAL_READ','LOCAL_COMPUTE','CREATE_LOCAL_ARTIFACT']
MATRIX=((512,1),(512,2),(768,1),(768,2))
NATIVE=r"""
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "choice.h"
int main(int argc,char **argv) {
    if(argc!=3) return 2;
    char *e1=0,*e2=0;
    unsigned long memory=strtoul(argv[1],&e1,10);
    unsigned long cpus=strtoul(argv[2],&e2,10);
    if(!*argv[1]||*e1||!*argv[2]||*e2) return 3;
    char selected[32]={0};
    if(!plan((unsigned)memory,(unsigned)cpus,selected)) return 4;
    printf("ARKSEED SELECTED %s\n",selected);
    return 0;
}
"""

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def require(condition,message):
    if not condition:raise RuntimeError(message)

def binding(parameters,effects=EFFECTS,allowed=None):
    fence=effects if allowed is None else allowed
    gate=evaluate_binding({'capability':'static-os.arkseed-variation',
        'parameters':parameters,'reachable_effects':effects},fence)
    require(validate_execution_attempt(gate,parameters)['disposition']=='BIND',
            'LOADOUT refused variation')
    return gate

def inspect_profile(memory,cpus,allowed=None):
    if type(memory) is not int or type(cpus) is not int or (memory,cpus) not in MATRIX:
        raise ValueError('Only pinned MoonKarp hardware fixtures are supported')
    parameters={'schema':'static-os.arkseed.hardware/v1','memory_mib':memory,'cpus':cpus,
        'policy_sha256':sha(ROOT/'resurrection/choice.h')}
    gate=binding(parameters,allowed=allowed)
    with tempfile.TemporaryDirectory(prefix='arkseed-choice-') as work:
        executable=Path(work)/'choice'
        subprocess.run(['cc','-std=c11','-O0','-x','c','-I',str(ROOT/'resurrection'),
                        '-o',str(executable),'-'],input=NATIVE,text=True,
                       capture_output=True,check=True,timeout=60)
        trace=subprocess.check_output([str(executable),str(memory),str(cpus)],
                                      text=True,timeout=10)
    match=re.findall(r'^ARKSEED SELECTED (mix-[tb]?f?[du]?n?)$',trace,re.M)
    require(len(match)==1,'Missing/ambiguous native selection')
    expected='mix-t'+('f' if cpus==2 else '')+('d' if memory==768 else '')
    require(match[0]==expected,'Native policy selection mismatch')
    observation=check_plan(trace,memory,cpus,expected)
    require(r.valid(match[0]),'Invalid native recipe')
    return {'schema':'static-os.arkseed.choice/v1','hardware':parameters,
            'recipe':match[0],'observation':observation,
            'native_trace_sha256':hashlib.sha256(trace.encode()).hexdigest(),
            'gate':gate,'source':'native resurrection/choice.h'}

def plan():
    rows=[inspect_profile(memory,cpus) for memory,cpus in MATRIX]
    require(len({row['recipe'] for row in rows})==4,
            'Resource variation did not produce four distinct descendants')
    return {'schema':'static-os.arkseed.variation/v1','mode':'policy-only',
            'choices':rows,'same_policy':len({row['hardware']['policy_sha256'] for row in rows})==1,
            'variation_proven':True,'executed_boots':0,
            'limit':'native host-side policy proven; no seed, OS image, or QEMU boot'}

def build(seed,out,archive):
    seed=seed.resolve(strict=True)
    out=out.absolute()
    archive=archive.absolute()
    require(out!=archive and out not in archive.parents and archive not in out.parents,
            'Output and preservation root must be separate')
    require(not out.exists() and not archive.exists(),'New output and archive paths required')
    # First bind the selected finite world. Never construct on failed policy.
    parameters={'schema':'static-os.arkseed.construct/v1','seed_manifest_sha256':sha(seed/'origin.json'),
                'output':str(out),'archive':str(archive),
                'policy_sha256':sha(ROOT/'resurrection/choice.h')}
    gate=binding(parameters,effects=EFFECTS+['COMPILE_SEED'])
    seed_receipt=r.verify(seed)
    require('vmlinuz' in seed_receipt['files'] and 'parts.c' in seed_receipt['files'],
            'Requires a verified MoonKarp kernel + parts seed')
    variants=[]
    for memory,cpus in ((512,1),(768,2)):
        selected=inspect_profile(memory,cpus)
        plan_spec={'schema':'static-os.plan/4','architecture':'x86_64',
                   'purpose':selected['recipe'],'memory_mib':memory,'cpus':cpus}
        destination=out/('m'+str(memory)+'c'+str(cpus))
        # The owning resurrection engine enforces its own LOADOUT gate.
        receipt=r.realize(seed,plan_spec,destination)
        require(receipt['gate']['disposition']=='BIND' and receipt['boot']=='not attempted',
                'Unverified build receipt')
        require(sha(destination/'root.cpio')==receipt['initramfs_sha256'],
                'Descendant archive digest mismatch')
        variants.append({'choice':selected,'build':receipt,
                         'path':destination.name})
    require(variants[0]['build']['initramfs_sha256']!=
            variants[1]['build']['initramfs_sha256'],
            'Distinct hardware recipes produced identical images')
    provider=LocalFiles([out])
    source=provider.discover()[0]
    saved=provider.capture(source,archive)
    require(saved.status=='OK' and saved.details['verified'] is True,
            'Failed to preserve variation output')
    require(provider.verify(source,archive,saved.details['snapshot_id'])['status']=='OK',
            'Preserved descendants failed verification')
    report={'schema':'static-os.arkseed.variation/v1','mode':'seeded-construction',
        'seed_sha256':sha(seed/'origin.json'),'kernel_sha256':seed_receipt['files']['vmlinuz'],
        'policy_sha256':parameters['policy_sha256'],'variants':variants,
        'preservation':{'source_id':source.source_id,'snapshot_id':saved.details['snapshot_id']},
        'gate':gate,'boot':'not attempted',
        'limits':'host Linux x86-64 build; both use same trusted seed; no QEMU boot, lineage signature or autonomous hardware discovery'}
    print(json.dumps(report,indent=2))
    return report

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='action',required=True)
    sub.add_parser('plan')
    building=sub.add_parser('build')
    for name in ('seed','output','archive'):building.add_argument(name,type=Path)
    args=cli.parse_args()
    if args.action=='plan':print(json.dumps(plan(),indent=2))
    else:build(args.seed,args.output,args.archive)

if __name__=='__main__':main()
