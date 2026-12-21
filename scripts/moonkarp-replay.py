#!/usr/bin/env python3
"""Explicitly rebuild a recipe from a local receipt and a trusted seed."""
import argparse
import json
from pathlib import Path
import re
import tempfile
from moonkarp import r


def replay(seed,receipt,output):
    with receipt.open('rb') as f:
        data=f.read(8193)
    r.require(len(data)<=8192,'receipt too large')
    obj=json.loads(data)
    r.require(isinstance(obj,dict) and obj.get('schema')=='static-os.field/4','invalid receipt')
    history=obj.get('lineage')
    r.require(isinstance(history,list) and 2<=len(history)<=41 and all(map(r.valid,history)),
              'invalid lineage')
    r.require(all(isinstance(obj.get(k),str) and re.fullmatch('[0-9a-f]{64}',obj[k])
                  for k in ('seed','parent','child','runtime','kernel')),'invalid digest')
    files=r.verify(seed)['files']
    r.require(obj['seed']==r.sha(seed/'origin.json') and obj['kernel']==files.get('vmlinuz')
              and obj['runtime']==files.get('lib/libc.so'),'different foundation')
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory() as tmp:
        for field,chain in [('parent',history[:-1]),('child',history)]:
            built=Path(tmp)/field
            r.image(seed,chain[-1],built,chain[:-1])
            r.require(r.sha(built)==obj[field],field+' digest mismatch')
        with output.open('xb') as out:
            out.write(built.read_bytes())
    print('REPLAY MATCH',r.sha(output))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('seed',type=Path)
    cli.add_argument('receipt',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    replay(args.seed,args.receipt,args.output)
