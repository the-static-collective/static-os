"""Private Postgres receipt outbox. Local backups never depend on this service."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import uuid
from ark_shards import atomic


def queue(root, report):
    # Deliberately exclude paths, error text, repository names, and credentials.
    identity={k:report[k] for k in ('mirror_id','node_id','created_utc','slice')}
    uuid.UUID(identity['mirror_id']);uuid.UUID(identity['node_id'])
    body={'schema':'living-ark.run.v1',**identity,
          'providers':[{k:d[k] for k in ('provider','status') if k in d} for d in report['discovery']],
          'attempted':len(report['repositories']),
          'ok':sum(r['status']=='OK' for r in report['repositories']),
          'failed':sum(r['status']!='OK' for r in report['repositories'])}
    encoded=json.dumps(body,sort_keys=True,separators=(',',':')).encode()
    identifier=hashlib.sha256(encoded).hexdigest()
    path=root/'.ark'/'outbox'/(identifier+'.json')
    if not path.exists():atomic(path,{'receipt_id':identifier,'body':body})
    return identifier


def sync(root, service=None, runner=sp.run):
    service=service or os.environ.get('ARK_RECEIPT_SERVICE')
    if not service: raise RuntimeError('Set ARK_RECEIPT_SERVICE to your local PostgreSQL service name to enable private receipt sync.')
    if not re.fullmatch(r'[A-Za-z0-9_-]+',service):raise ValueError('Invalid PostgreSQL service name.')
    sent=0
    for path in sorted((root/'.ark'/'outbox').glob('*.json')):
        done=path.with_suffix('.sent')
        if done.exists():continue
        item=json.loads(path.read_text())
        identifier=item['receipt_id'];body=item['body']
        if not re.fullmatch('[0-9a-f]{64}',identifier):raise ValueError('Invalid receipt ID.')
        uuid.UUID(body['mirror_id']);uuid.UUID(body['node_id'])
        payload=base64.b64encode(json.dumps(body,sort_keys=True,separators=(',',':')).encode()).decode()
        # Base64 plus validated digest makes input data, never SQL syntax.
        sql="INSERT INTO living_ark.run_receipts(receipt_id,mirror_id,node_id,body) SELECT '"+identifier+"', (d->>'mirror_id')::uuid, (d->>'node_id')::uuid, d FROM (SELECT convert_from(decode('"+payload+"','base64'),'UTF8')::jsonb AS d) q ON CONFLICT (receipt_id) DO NOTHING;\n"
        result=runner(['psql','service='+service,'-X','-w','-q','--set','ON_ERROR_STOP=1'],input=sql,text=True,capture_output=True,timeout=45)
        if result.returncode:raise RuntimeError('Receipt sync failed; local outbox retained. Check the local PostgreSQL service and permissions.')
        done.write_text('accepted or already present\n',encoding='utf-8');sent+=1
    return sent


def status(root,service=None,runner=sp.run):
    from ark_shards import manifest
    service=service or os.environ.get('ARK_RECEIPT_SERVICE')
    if not service or not re.fullmatch(r'[A-Za-z0-9_-]+',service):raise ValueError('Configure ARK_RECEIPT_SERVICE first.')
    identifier=str(uuid.UUID(manifest(root)['mirror_id']))
    sql="SELECT COALESCE(json_agg(q),'[]'::json)::text FROM (SELECT DISTINCT ON (node_id) node_id, body->>'slice' AS slice, body->>'created_utc' AS observed_utc, body->>'ok' AS ok, body->>'failed' AS failed FROM living_ark.run_receipts WHERE mirror_id='"+identifier+"'::uuid ORDER BY node_id, body->>'created_utc' DESC) q;"
    result=runner(['psql','service='+service,'-X','-w','-A','-t','--set','ON_ERROR_STOP=1'],input=sql,text=True,capture_output=True,timeout=45)
    if result.returncode:raise RuntimeError('Could not read shared receipt status; check service permissions.')
    return json.loads(result.stdout)
