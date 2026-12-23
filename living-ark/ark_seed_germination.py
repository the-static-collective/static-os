"""CARPSEED-RECON-005: explicit, offline, data-only MOTIF plan replay and lineage.

No imported source code is executed. This bounded evaluator checks a synthetic
MOTIF graph program; it is not a container sandbox, an authenticated identity,
or real-world execution/admission. Descendants preserve unchanged source bytes.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re

from ark_traveling_seed import (
    ARTIFACT, RECEIPT, SEED_MANIFEST, _check_receipt, _read_zip,
    _zip_files, digest, inspect_source_zip, json_bytes, MAX_ARCHIVE,
)

SCHEMA = 'living-ark.germination/v0'
CHAIN = 'germination-lineage.json'
TOKEN = re.compile(r'[a-zA-Z0-9_?.:-]{1,96}\Z')
HEX = re.compile(r'[a-f0-9]{64}\Z')
RESERVED = frozenset({'permits','authorizes','consent','admitted','verified',
                      'identity_verified','signature_valid','grant_authority'})


def _hash_json(value):
    return digest(json.dumps(value, sort_keys=True, separators=(',', ':'),
                             ensure_ascii=True).encode())


def _facts(value):
    if not isinstance(value, list) or len(value)>150:
        raise ValueError('INVALID_FACTS')
    result=[]
    for item in value:
        if (not isinstance(item, list) or not 2 <= len(item) <= 6 or
            any(not isinstance(v,str) or not TOKEN.fullmatch(v) for v in item)):
            raise ValueError('INVALID_FACT')
        result.append(tuple(item))
    if len(set(result))!=len(result):raise ValueError('DUPLICATE_FACT')
    return frozenset(result)


def _signature(op):
    kind=op['kind']
    if kind=='primitive':
        body=('primitive',op['role_types'],sorted(op['requires']),
              sorted(op['adds']),sorted(op['removes']))
    else:
        body=('composite',op['role_types'],
              [(c['operator'],c['roles']) for c in op['calls']],
              sorted(op['requires']),sorted(op['adds']),sorted(op['removes']),
              [list(x) for x in op['pins']])
    return digest(json.dumps(body,separators=(',', ':')).encode())


def _packet(raw):
    if not isinstance(raw,bytes) or len(raw)>160000:raise ValueError('PACKET_SIZE')
    try:p=json.loads(raw)
    except (TypeError,ValueError) as exc:raise ValueError('PACKET_JSON') from exc
    if (not isinstance(p,dict) or set(p)!={'schema','origin_claim','root','operators','checksum_sha256'}
        or p['schema']!='motif.portable-method.v0'
        or _hash_json({k:v for k,v in p.items() if k!='checksum_sha256'})!=p['checksum_sha256']):
        raise ValueError('PACKET_ENVELOPE')
    nodes=p['operators']
    if not isinstance(nodes,list) or not 1<=len(nodes)<=24:raise ValueError('PACKET_COUNT')
    catalog={}
    for op in nodes:
        if not isinstance(op,dict):raise ValueError('INVALID_OPERATOR')
        kind=op.get('kind'); name=op.get('id')
        base={'kind','id','role_types','requires','adds','removes','demonstrations','semantic_sha256'}
        needed=base if kind=='primitive' else base|{'status','depth','calls','pins'}
        if (kind not in ('primitive','composite') or set(op)!=needed or
            not isinstance(name,str) or not TOKEN.fullmatch(name) or
            not name.startswith('verb-' if kind=='primitive' else 'macro-') or name in catalog):
            raise ValueError('INVALID_OPERATOR')
        roles=op['role_types']
        if (not isinstance(roles,list) or not 1<=len(roles)<=8 or
            any(t not in ('person','bike') for t in roles)):
            raise ValueError('INVALID_ROLE_TYPES')
        for k in ('requires','adds','removes'):
            _facts(op[k])
        if any(item[0] in RESERVED for key in ('adds','removes') for item in op[key]):
            raise ValueError('PERMISSION_EFFECT_FORBIDDEN')
        if kind=='composite':
            if (op['status']!='CANDIDATE_ONLY' or type(op['depth']) is not int or
                not 2<=op['depth']<=12 or not isinstance(op['calls'],list) or
                not 2<=len(op['calls'])<=12 or not isinstance(op['pins'],list)):
                raise ValueError('INVALID_COMPOSITE')
            for call in op['calls']:
                if (not isinstance(call,dict) or set(call)!={'operator','roles'} or
                    not isinstance(call['operator'],str) or not isinstance(call['roles'],list) or
                    any(not isinstance(v,str) or not re.fullmatch(r'\?[0-7]',v) for v in call['roles'])):
                    raise ValueError('INVALID_CALL')
        if _signature(op)!=op['semantic_sha256']:
            raise ValueError('OPERATOR_SIGNATURE_MISMATCH')
        catalog[name]=op
    if p['root'] not in catalog or catalog[p['root']]['kind']!='composite':
        raise ValueError('ROOT_NOT_COMPOSITE')
    active=set();finished=set();sizes={}
    def visit(oid):
        if oid in active:raise ValueError('OPERATOR_CYCLE')
        if oid in finished:return sizes[oid]
        if oid not in catalog:raise ValueError('OPERATOR_DEPENDENCY_MISSING')
        active.add(oid);o=catalog[oid]; length=1
        if o['kind']=='composite':
            length=0
            pins={row[0]:row[1] for row in o['pins']}
            if len(pins)!=len(o['pins']) or set(pins)!={c['operator'] for c in o['calls']}:
                raise ValueError('DEPENDENCY_PINS_INVALID')
            for dep,pin in pins.items():
                if dep not in catalog or pin!=_signature(catalog[dep]):
                    raise ValueError('DEPENDENCY_PIN_MISMATCH')
            for c in o['calls']:
                dep=catalog.get(c['operator'])
                if (dep is None or len(c['roles'])!=len(dep['role_types']) or
                    any(int(v[1:])>=len(o['role_types']) or
                        o['role_types'][int(v[1:])]!=t
                        for v,t in zip(c['roles'],dep['role_types']))):
                    raise ValueError('DEPENDENCY_TYPE_MISMATCH')
                length+=visit(c['operator'])
            if length!=o['depth'] or length>12:raise ValueError('DEPTH_MISMATCH')
        active.remove(oid);finished.add(oid);sizes[oid]=length
        return length
    visit(p['root'])
    if finished!=set(catalog):raise ValueError('UNRELATED_OPERATOR')
    return p,catalog


def replay_method(packet_bytes:bytes, *, facts:list, roles:list, local_plan_review:bool=False):
    """Independent finite graph interpreter, never imports packaged source code."""
    if not local_plan_review:raise PermissionError('LOCAL_PLAN_REVIEW_REQUIRED')
    packet,catalog=_packet(packet_bytes)
    before=_facts(facts)
    if (not isinstance(roles,list) or len(roles)>8 or
        any(not isinstance(v,str) or not TOKEN.fullmatch(v) for v in roles)):
        raise ValueError('INVALID_ROLES')
    types={x[1]:x[0] for x in before if x[0] in ('person','bike') and len(x)==2}
    trace=[]
    def ground(items,bound):
        return frozenset(tuple(bound[int(word[1:])] if word.startswith('?') and word[1:].isdigit()
                              else word for word in item) for item in items)
    def apply(oid,values,world,depth=0):
        if depth>12:raise ValueError('REPLAY_DEPTH')
        op=catalog[oid]
        if (len(values)!=len(op['role_types']) or
            any(types.get(v)!=kind for v,kind in zip(values,op['role_types']))):
            raise ValueError('REPLAY_ROLE_TYPE')
        if op['kind']=='primitive':
            needs=ground(op['requires'],values)
            if not needs<=world:raise ValueError('REPLAY_PRECONDITION')
            following=(world-ground(op['removes'],values))|ground(op['adds'],values)
            if following==world:raise ValueError('REPLAY_NO_OP')
            trace.append({'operator':oid,'after_sha256':_hash_json([list(x) for x in sorted(following)])})
            return following
        following=world
        for c in op['calls']:
            bound=[values[int(v[1:])] for v in c['roles']]
            following=apply(c['operator'],bound,following,depth+1)
        advertised=(world-ground(op['removes'],values))|ground(op['adds'],values)
        if advertised!=following:raise ValueError('REPLAY_MACRO_EFFECT_MISMATCH')
        return following
    after=apply(packet['root'],roles,before)
    return {'schema':SCHEMA,'disposition':'SIMULATED_PLAN_ONLY',
            'operator':packet['root'],'packet_sha256':digest(packet_bytes),
            'before_sha256':_hash_json([list(x) for x in sorted(before)]),
            'after_sha256':_hash_json([list(x) for x in sorted(after)]),
            'primitive_trace':trace,'roles':roles,'facts':[list(x) for x in sorted(before)],
            'public_operator_admission':False,'external_effects':'NONE'}


def _received(directory):
    root=Path(directory)
    names={p.name for p in root.iterdir() if p.is_file()}
    permitted={ARTIFACT,RECEIPT,SEED_MANIFEST,CHAIN}
    if not {ARTIFACT,RECEIPT,SEED_MANIFEST}<=names or names-permitted:
        raise ValueError('RECEIVED_MEMBERS_INVALID')
    files={name:(root/name).read_bytes() for name in names}
    checked=inspect_source_zip(files[ARTIFACT])
    _check_receipt(files[RECEIPT],checked['source_digest'])
    manifest=json.loads(files[SEED_MANIFEST])
    if (manifest.get('schema')!='living-ark.traveling-seed/v0' or
        manifest.get('source_sha256')!=checked['source_digest'] or
        manifest.get('receipt_sha256')!=digest(files[RECEIPT]) or
        manifest.get('source_commits')!=checked['source_commits']):
        raise ValueError('RECEIVED_MANIFEST_MISMATCH')
    inner=_read_zip(files[ARTIFACT]); packet=inner.get('evidence/motif-method.json')
    if packet is None:raise ValueError('MOTIF_PACKET_MISSING')
    chain=json.loads(files[CHAIN]) if CHAIN in files else []
    if (not isinstance(chain,list) or len(chain)>32 or any(not isinstance(x,dict) or
        x.get('schema')!=SCHEMA for x in chain)):
        raise ValueError('INVALID_LINEAGE')
    return files,packet,chain,checked


def germinate(received_dir:Path, destination:Path, *, expected_parent_sha256:str,
              facts:list, roles:list, local_plan_review:bool=False)->dict:
    """Explicitly simulate received MOTIF data, then emit a portable daughter.

    A daughter carries the same source archive and an additional local receipt,
    not a claim of a newly discovered or publicly admitted operator.
    """
    if not isinstance(expected_parent_sha256,str) or not HEX.fullmatch(expected_parent_sha256):
        raise ValueError('EXPECTED_PARENT_HASH_REQUIRED')
    files,packet,chain,checked=_received(received_dir)
    if digest(_zip_files(files))!=expected_parent_sha256:
        raise ValueError('PARENT_SEED_HASH_MISMATCH')
    result=replay_method(packet,facts=facts,roles=roles,local_plan_review=local_plan_review)
    proof={**result,'parent_seed_sha256':expected_parent_sha256,
           'source_sha256':checked['source_digest'],'generation':len(chain)+1}
    new_files=dict(files)
    new_files[CHAIN]=json_bytes(chain+[proof])
    payload=_zip_files(new_files)
    if len(payload)>MAX_ARCHIVE:raise ValueError('DAUGHTER_TOO_LARGE')
    target=Path(destination)
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as stream:stream.write(payload)
    return {'schema':SCHEMA,'disposition':'DAUGHTER_SEALED',
            'daughter_sha256':digest(payload),'parent_sha256':expected_parent_sha256,
            'generation':len(chain)+1,'simulation':'PLAN_ONLY',
            'external_effects':'NONE','public_operator_admission':False}


def receive_daughter(seed:Path,destination:Path,*,expected_sha256:str)->dict:
    if not isinstance(expected_sha256,str) or not HEX.fullmatch(expected_sha256):
        raise ValueError('EXPECTED_HASH_REQUIRED')
    payload=Path(seed).read_bytes()
    if digest(payload)!=expected_sha256:raise ValueError('SEED_HASH_MISMATCH')
    files=_read_zip(payload,expected={ARTIFACT,RECEIPT,SEED_MANIFEST,CHAIN})
    dest=Path(destination)
    if dest.exists():raise FileExistsError('DESTINATION_EXISTS')
    # Verify the entire bundle in a disposable directory before publishing.
    import tempfile
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.daughter-',dir=dest.parent) as temporary:
        temp=Path(temporary)
        for key,value in files.items():(temp/key).write_bytes(value)
        _,packet,chain,_=_received(temp)
        if not chain:raise ValueError('LINEAGE_MISSING')
        last=chain[-1]
        verified=replay_method(packet,facts=last['facts'],roles=last['roles'],local_plan_review=True)
        for key in ('operator','packet_sha256','before_sha256','after_sha256','primitive_trace'):
            if verified[key]!=last.get(key):raise ValueError('LINEAGE_REPLAY_MISMATCH')
        temp.rename(dest)
    return {'schema':SCHEMA,'disposition':'DAUGHTER_RECEIVED',
            'daughter_sha256':expected_sha256,'generation':len(chain),
            'local_replay_verified':True,'external_effects':'NONE',
            'public_operator_admission':False}
