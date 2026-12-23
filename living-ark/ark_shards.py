"""Portable mirror identity, stable source slices, and dated copy observations."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import socket
import uuid

SCHEMA = 'living-ark.passport.v1'
MAX_BYTES = 32 * 1024**2


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name+'.tmp-'+uuid.uuid4().hex)
    try:
        temp.write_text(json.dumps(data, indent=2), encoding='utf-8')
        os.replace(temp, path)
    finally:
        if temp.exists(): temp.unlink()


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def slice_numbers(value):
    try: index, total = map(int, value.split('/'))
    except (ValueError, AttributeError): raise ValueError('Slice must look like 1/3 (slice 1 of 3).')
    if not 1 <= index <= total <= 64: raise ValueError('Choose 1 to 64 slices, and a slice number within that range.')
    return index, total


def selected(source_id, spec):
    index, total = slice_numbers(spec)
    # Fixed hash: adding sources never moves existing assignments for this total.
    return int.from_bytes(hashlib.sha256(source_id.encode('utf-8')).digest()[:8], 'big') % total == index-1


def key(provider, project):
    return {'GitHub': 'github:', 'GitLab': 'gitlab:', 'GitBook': 'gitbook:'}[provider] + (project.lower() if provider=='GitHub' else project)


def valid_source(source):
    if not isinstance(source, str) or ':' not in source: return False
    provider, project = source.split(':',1)
    import re
    return provider in ('github','gitlab','gitbook') and bool(re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+', project)) and all(p not in ('.','..') for p in project.split('/')) and (provider!='gitbook' or project.count('/')==1)


def validate(data):
    if not isinstance(data,dict) or data.get('schema')!=SCHEMA: raise ValueError('This is not an Ark passport.')
    uuid.UUID(data['mirror_id'])
    if not isinstance(data.get('sources'), list) or len(data['sources'])>10000 or not all(valid_source(s) for s in data['sources']): raise ValueError('Invalid passport source inventory.')
    observations = data.get('observations', [])
    if not isinstance(observations,list) or len(observations)>10000: raise ValueError('Invalid passport observations.')
    for item in observations:
        if not isinstance(item,dict) or not valid_source(item.get('source_id')) or item.get('status') not in ('OK','FAILED'): raise ValueError('Invalid copy observation.')
        uuid.UUID(item['node_id'])
        dt.datetime.fromisoformat(item['observed_utc'])
        if not isinstance(item.get('label'), str) or len(item['label'])>120: raise ValueError('Invalid node label.')
        refs = item.get('remote_refs',{})
        if not isinstance(refs,dict) or len(refs)>100000: raise ValueError('Invalid ref inventory.')
        import re
        if any(not isinstance(r,str) or not r.startswith(('refs/heads/','refs/tags/')) or not isinstance(v,str) or not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}',v) for r,v in refs.items()): raise ValueError('Invalid ref observation.')
    return data


def read_passport(path):
    if path.stat().st_size>MAX_BYTES: raise ValueError('Passport exceeds 32 MiB.')
    return validate(json.loads(path.read_text(encoding='utf-8-sig')))


def identity():
    path=Path.home()/'.living-ark'/'node.json'
    if path.exists():
        data=json.loads(path.read_text(encoding='utf-8'))
        uuid.UUID(data['node_id'])
        return data
    data={'node_id':str(uuid.uuid4()),'label':socket.gethostname()[:120]}
    atomic(path,data)
    return data


def manifest(root):
    path=root/'.ark'/'passport.json'
    if path.exists(): return read_passport(path)
    data={'schema':SCHEMA,'mirror_id':str(uuid.uuid4()),'sources':[],'observations':[]}
    atomic(path,data)
    return data


def merge_observations(first, second):
    found={}
    for item in first+second:
        k=(item['node_id'],item['source_id'])
        if k not in found or item['observed_utc']>found[k]['observed_utc']:
            found[k]=item
    return sorted(found.values(), key=lambda x:(x['node_id'],x['source_id']))


def catalog(root, sources):
    data=manifest(root)
    data['sources']=sorted(set(data['sources'])|set(sources))
    atomic(root/'.ark'/'passport.json',data)
    return data


def note_results(root, rows, node=None):
    node=node or identity()
    data=manifest(root)
    records=[{'source_id':key(row['provider'],row['repository']), 'node_id':node['node_id'],
              'label':node['label'], 'status':row['status'], 'observed_utc':now(),
              'remote_refs':row.get('remote_refs',{})} for row in rows]
    data['observations']=merge_observations(data['observations'],records)
    atomic(root/'.ark'/'passport.json',data)


def export_passport(root, destination):
    if destination.resolve()==(root/'.ark'/'passport.json').resolve(): raise ValueError('Choose a separate export file.')
    data=manifest(root)
    atomic(destination,data)
    return data['mirror_id']


def import_passport(root, source):
    incoming=read_passport(source)
    target=root/'.ark'/'passport.json'
    if target.exists():
        current=manifest(root)
        if current['mirror_id']!=incoming['mirror_id']:
            raise ValueError('Different Ark identity. Join on a fresh archive folder before your first backup; existing identities are never replaced.')
        incoming['sources']=sorted(set(current['sources'])|set(incoming['sources']))
        incoming['observations']=merge_observations(current['observations'],incoming['observations'])
    atomic(target,incoming)
    return incoming['mirror_id']


def coverage(root, node=None):
    node=node or identity()
    data=manifest(root)
    lines=[f'Ark ID: {data["mirror_id"]}',f'This node: {node["label"]} ({node["node_id"]})',
           'Dated observations only; peer reports are unverified on this computer. No automatic sync.',
           'Only successful Update Ark runs create copy observations; old mirrors need one update.']
    for source in data['sources']:
        records=[r for r in data['observations'] if r['source_id']==source]
        own=[r for r in records if r['node_id']==node['node_id']]
        peers=[r for r in records if r['node_id']!=node['node_id'] and r['status']=='OK']
        local=('last local attempt '+own[0]['status']+' at '+own[0]['observed_utc']) if own else 'no local update observation'
        remote='; peer reports: '+', '.join(r['label']+' at '+r['observed_utc'] for r in peers) if peers else ''
        lines.append(source+' — '+local+remote)
    return '\n'.join(lines)
