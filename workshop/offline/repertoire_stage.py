#!/usr/bin/env python3
"""Stage selected native source bytes from a pinned local mirror, never execute them.
The bundled donor cuts are intentionally incomplete source-only review inputs.
"""
from pathlib import Path
import argparse,json,re
import repertoire as r
import laboratory as lab
from static_memory import req

SCHEMA='static-workshop.native-donor-cuts/v1'

def source_path(path):
    req(type(path) is str and 1<=len(path)<=500 and re.fullmatch(r'[A-Za-z0-9_. /-]+',path) and all(x not in ('','.','..') for x in path.split('/')),'Invalid relative source path.')
    return path

def stage(cut,bindings,out=None):
    req(type(cut) is dict and set(cut)=={'id','repo','commit','files','unresolved'},'Invalid cut shape.')
    req(r.NAME.fullmatch(cut['id']) and r.OID.fullmatch(cut['commit']) and type(cut['files']) is list and 1<=len(cut['files'])<=32 and type(cut['unresolved']) is list and cut['unresolved'],'Bounded, explicitly incomplete source cut required.')
    records=[];pending=[];seen=set();repo=cut['repo'];oid=cut['commit']
    with r.git_for(repo,bindings) as g:
        commit=g.object(oid,'commit');r.check_oid(oid,'commit',commit)
        for f in cut['files']:
            req(type(f) is dict and set(f)=={'path','blob'},'Invalid source pin.')
            path=source_path(f['path']);req(path not in seen and r.OID.fullmatch(f['blob']),'Duplicate or invalid pin.');seen.add(path)
            actual=r.verified_tree_entry(g,commit,oid,path);req(actual==f['blob'],'Exact tree path does not resolve to pinned blob: '+path)
            raw=g.object(actual,'blob');r.check_oid(actual,'blob',raw);pending.append((path,raw));records.append({'path':path,'blob':actual,'sha256':r.rawsha(raw),'bytes':len(raw)})
    req(sum(len(x[1]) for x in pending)<=16*1024*1024,'Source staging budget exceeded.')
    receipt={'schema':'static-workshop.native-source-stage/v1','cut':cut['id'],'repo':repo,'commit':oid,'commit_sha256':r.rawsha(commit),'files':records,'unresolved':cut['unresolved'],'status':'SOURCE_SLICE_VERIFIED_NOT_EXECUTABLE_CLOSURE','authority':'NONE','source_execution':'NONE'};receipt['id']=r.digest(receipt)
    if out is not None:
        out=Path(out);req(not out.exists() and not out.is_symlink(),'Choose a new source staging directory.');out.mkdir(parents=True,exist_ok=False)
        for path,raw in pending:
            dest=out/'sources'/path;dest.parent.mkdir(parents=True,exist_ok=True);lab.write_new(dest,raw)
        lab.write_json(out/'source-stage-receipt.json',receipt)
    return receipt

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('cut');p.add_argument('--bindings',type=Path,required=True);p.add_argument('--cuts',type=Path,default=lab.ROOT/'native-donor-cuts.json');p.add_argument('--out',type=Path);a=p.parse_args()
    cuts=r.strict_json(lab.checked_file(a.cuts,65536));req(cuts.get('schema')==SCHEMA,'Unknown cut schema.');matches=[x for x in cuts['cuts'] if x['id']==a.cut];req(len(matches)==1,'Choose a unique cut.')
    result=stage(matches[0],r.binds(r.strict_json(lab.checked_file(a.bindings,65536))),a.out);print(json.dumps(result,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
