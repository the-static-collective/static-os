"""Recover pinned private forge components from an accessible Ark shard."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess as sp
import tempfile
import uuid
from zipfile import ZipFile
import ark_shards as shards
import ark_workshop as shop

PINS = {
    'freeforge-005': ('8efd53dac2492dc76e2beb730fce4c5dd05454be', 'freeforge/freeforge-005.zip', '714ac9eb33d5977a651873da2d034b8726a464043e232a11d1ba96c1efda3995'),
    'execution-006': ('8efd53dac2492dc76e2beb730fce4c5dd05454be', 'freeforge/freeforge-006.zip', 'cd70b696be7f357ed7ad52d3ce90dd377e4ea1ee4b36f51c4f6fd0453b89b485'),
    'phoenix-022': ('0f92edb531bad4b6f43249fccdc2c0da14e6556d', 'freeforge/phoenix-022/cannon-pilot', None),
    'carpforge': ('e5916b2ba42bc7c8fd61a8661f3cd6db876e0a86', 'carpforge', None),
}
ORIGINS = {'https://gitlab.com/thestaticcollective/trojan-carp.git', 'https://gitlab.com/thestaticcollective/trojan-carp', 'git@gitlab.com:thestaticcollective/trojan-carp.git', 'ssh://git@gitlab.com/thestaticcollective/trojan-carp.git'}


def git_bytes(repo, *args):
    return sp.check_output(['git', '-C', str(repo), *args], stderr=sp.PIPE, timeout=180)


def locate(root, commit):
    for row in shop.inventory(root)['sources']:
        if row['source'] not in ORIGINS:
            continue
        repo = Path(row['mirror'])
        try:
            if git_bytes(repo, 'rev-parse', '--verify', commit+'^{commit}').decode().strip() == commit:
                return repo
        except sp.CalledProcessError:
            continue
    raise RuntimeError('Pinned TROJAN CARP revision not accessible. Update its Ark slice or attach the shard containing it.')


def extract_zip(archive, target):
    reserved = {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]}
    with ZipFile(archive) as z:
        members = z.infolist()
        if len(members)>10000 or sum(m.file_size for m in members)>256*1024**2:
            raise ValueError('Forge archive exceeds limits.')
        seen=set()
        for m in members:
            rel=PurePosixPath(m.filename)
            mode=stat.S_IFMT(m.external_attr>>16)
            if not rel.parts or rel.is_absolute() or any(p in ('..','.git') or p.endswith((' ','.')) or p.upper().split('.')[0] in reserved or any(ord(c)<32 or c in '<>:"\\|?*' for c in p) for p in rel.parts) or mode not in (0,stat.S_IFREG,stat.S_IFDIR) or str(rel).casefold() in seen:
                raise ValueError('Unsafe ZIP member: '+m.filename)
            seen.add(str(rel).casefold())
        for m in members:
            dest=target.joinpath(*PurePosixPath(m.filename).parts)
            if m.is_dir(): dest.mkdir(parents=True,exist_ok=True)
            else:
                dest.parent.mkdir(parents=True,exist_ok=True)
                with z.open(m) as src, dest.open('xb') as out: shutil.copyfileobj(src,out)


def recover(root, name):
    if name not in PINS: raise ValueError('Unknown forge component.')
    commit,path,digest=PINS[name]
    repo=locate(root,commit)
    base=root/'workshop'/'forge';base.mkdir(parents=True,exist_ok=True)
    target=base/(name+'-'+commit[:10]+'-'+uuid.uuid4().hex[:6])
    with tempfile.TemporaryDirectory(dir=base) as temp:
        tmp=Path(temp);stage=tmp/'source';stage.mkdir()
        if digest:
            payload=git_bytes(repo,'show',commit+':'+path)
            if hashlib.sha256(payload).hexdigest()!=digest: raise ValueError('Pinned archive digest mismatch.')
            archive=tmp/'source.zip';archive.write_bytes(payload);extract_zip(archive,stage)
        else:
            paths=[path]
            if name=='carpforge':paths.append('experiments/mooncarp/001/MOONCARP.html')
            archive=tmp/'source.tar';archive.write_bytes(git_bytes(repo,'archive','--format=tar',commit,'--',*paths));shop.unpack(archive,stage)
        receipt={'schema':'living-ark.forge-recovery.v1','component':name,'source_commit':commit,'source_path':path,'archive_sha256':digest,'source_mirror':str(repo),'recovered_utc':shards.now(),'files':shop.files(stage),'execution':'not run'}
        stage.rename(target)
        shards.atomic(target.with_name(target.name+'.receipt.json'),receipt)
    return target


def generate_android(root, recovered, recipe):
    """Explicit local action. Run only the exact recovered generator and inputs."""
    if recipe not in ('carpseed','mooncarp'): raise ValueError('Choose a known CARPFORGE recipe.')
    recovered=recovered.resolve()
    if recovered.parent!=(root/'workshop'/'forge').resolve():raise ValueError('Select a recovered forge folder.')
    receipt=json.loads(recovered.with_name(recovered.name+'.receipt.json').read_text(encoding='utf-8'))
    commit=PINS['carpforge'][0]
    if receipt.get('component')!='carpforge' or receipt.get('source_commit')!=commit:raise ValueError('Recover CARPFORGE first.')
    # Verify every generator input against its Git blob, not merely editable receipt metadata.
    repo=locate(root,commit)
    paths=['carpforge/001/forge.mjs','carpforge/001/recipes/'+recipe+'.json']
    r=json.loads(git_bytes(repo,'show',commit+':'+paths[1]))
    expected={'carpseed':'carpforge/001/specimens/carpseed.html','mooncarp':'experiments/mooncarp/001/MOONCARP.html'}[recipe]
    if r['source']!=expected:raise ValueError('Unexpected pinned recipe source.')
    paths.append(expected)
    base=root/'workshop'/'forge-output';base.mkdir(parents=True,exist_ok=True)
    target=base/(recipe+'-'+uuid.uuid4().hex[:8])
    node=shutil.which('node')
    if not node:raise RuntimeError('Node.js is needed for CARPFORGE generation.')
    # Use a fresh isolated copy of the pinned inputs, not the editable recovered tree.
    with tempfile.TemporaryDirectory(dir=base) as temp:
        source=Path(temp)/'input';source.mkdir()
        for path in paths:
            p=source/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(git_bytes(repo,'show',commit+':'+path))
        result=sp.run([node,str(source/paths[0]),str(source),recipe,str(Path(temp)/'generated')],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120,check=True)
        generated=json.loads(result.stdout)
        (Path(temp)/'generated').rename(target)
    shards.atomic(target.with_name(target.name+'.receipt.json'),{'schema':'living-ark.forge-generation.v1','source_commit':commit,'recipe':recipe,'application_id':generated['applicationId'],'files':shop.files(target),'generated_utc':shards.now(),'apk':'not compiled','device':'not tested'})
    return target
