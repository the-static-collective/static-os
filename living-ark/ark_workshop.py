"""Read local Git shards, prepare pinned source, and build portable artifacts."""
import datetime as dt
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess as sp
import tarfile
import tempfile
import uuid
from zipfile import ZipFile, ZIP_DEFLATED
import ark_shards as shards


def git(repo,*args):
    result=sp.run(['git','-C',str(repo),*args],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120)
    if result.returncode: raise RuntimeError(result.stderr.strip()[-1200:])
    return result.stdout.strip()


def mirror_roots(root):
    config=root/'.ark'/'workshop-roots.json'
    return [root]+([Path(p) for p in json.loads(config.read_text())] if config.exists() else [])


def add_shard(root, peer):
    root=root.resolve();peer=peer.resolve()
    if root==peer:return
    own=shards.manifest(root)
    p=peer/'.ark'/'passport.json'
    if not p.is_file() or shards.read_passport(p)['mirror_id']!=own['mirror_id']:
        raise ValueError('Choose an accessible shard folder with the same Ark ID. Join it using passports first.')
    paths=mirror_roots(root)[1:]
    shards.atomic(root/'.ark'/'workshop-roots.json',sorted(set(map(str,paths+[peer]))))


def inventory(root):
    rows=[]
    errors=[]
    for base in mirror_roots(root):
        if not base.is_dir():errors.append(str(base)+': unavailable');continue
        if base!=root:
            try:
                if shards.read_passport(base/'.ark'/'passport.json')['mirror_id']!=shards.manifest(root)['mirror_id']:
                    errors.append(str(base)+': Ark ID changed');continue
            except (OSError,ValueError,KeyError):errors.append(str(base)+': invalid shard identity');continue
        paths=list(base.glob('*.git'))
        if (base/'GitLab').is_dir():paths+=list((base/'GitLab').rglob('*.git'))
        # New workshop projects are independent working Git repositories.
        if (base/'workshop'/'projects').exists():
            paths += [p for p in (base/'workshop'/'projects').iterdir() if (p/'.git').is_dir()]
        for path in sorted(paths):
            if not path.is_dir() or path.is_symlink():continue
            try:
                refs=git(path,'for-each-ref','--format=%(refname)')
                try:origin=git(path,'config','--get','remote.origin.url')
                except RuntimeError:origin='local:'+path.name
                try:commit=git(path,'rev-parse','--verify','HEAD^{commit}')
                except RuntimeError:commit=None
                rows.append({'source':origin,'mirror':str(path),'commit':commit,'refs':len(refs.splitlines()),'shard':str(base)})
            except (OSError,RuntimeError,sp.TimeoutExpired) as e:errors.append(str(path)+': '+str(e))
    rows.sort(key=lambda row:(row['source'],row['commit'] or '',row['mirror']))
    return {'observed_utc':shards.now(),'sources':rows,'errors':errors}


def safe_name(name):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,60}',name):raise ValueError('Use a short name with letters, numbers, underscores or dashes.')
    if name.upper() in {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]}:raise ValueError('Reserved Windows name.')
    return name


def files(root):
    result={}
    for p in sorted(root.rglob('*')):
        rel=p.relative_to(root)
        if '.git' in rel.parts:continue
        if p.is_symlink():raise ValueError('Symbolic links require a separate recipe: '+str(rel))
        if p.is_file() and rel.as_posix()!='.ark-source.json':
            result[rel.as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return result


def unpack(tar, target):
    used=set();total=0
    with tarfile.open(tar) as archive:
        members=archive.getmembers()
        if len(members)>50000:raise ValueError('Source tree exceeds 50,000 entries.')
        for m in members:
            rel=PurePosixPath(m.name)
            if rel.is_absolute() or '..' in rel.parts or any(':' in p or '\\' in p or p.endswith((' ','.')) or p.upper().split('.')[0] in {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]} for p in rel.parts) or '.git' in rel.parts or str(rel)=='.ark-source.json':
                raise ValueError('Unsafe or nonportable source path: '+m.name)
            if str(rel).casefold() in used:raise ValueError('Case-colliding source path: '+m.name)
            used.add(str(rel).casefold())
            if not m.isfile() and not m.isdir():raise ValueError('Links/special files need a separate preparation recipe: '+m.name)
            total+=m.size
            if total>2*1024**3:raise ValueError('Source exceeds 2 GiB preparation limit.')
        # Complete validation precedes writes.
        for m in members:
            path=target.joinpath(*PurePosixPath(m.name).parts)
            if m.isdir():path.mkdir(parents=True,exist_ok=True)
            else:
                path.parent.mkdir(parents=True,exist_ok=True)
                with archive.extractfile(m) as reader, path.open('wb') as writer:
                    import shutil
                    shutil.copyfileobj(reader,writer)


def prepare(root, mirror, ref='HEAD'):
    mirror=mirror.resolve()
    known={Path(row['mirror']).resolve() for row in inventory(root)['sources']}
    if mirror not in known:raise ValueError('Select a Git source listed by this workshop.')
    # A ref is an argument to rev-parse only; export receives only its resolved OID.
    commit=git(mirror,'rev-parse','--verify','--end-of-options',ref+'^{commit}')
    if not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}',commit):raise ValueError('Invalid resolved commit.')
    if git(mirror,'rev-parse','--is-bare-repository')!='true':
        if git(mirror,'status','--porcelain'):raise ValueError('Working project has uncommitted edits. Commit them before preparing a revision.')
    if any(line.startswith('160000 ') for line in git(mirror,'ls-tree','-r',commit).splitlines()):
        raise ValueError('Source uses submodules. Gather and pin those dependencies with a build recipe first.')
    base=root/'workshop'/'prepared';base.mkdir(parents=True,exist_ok=True)
    target=base/(safe_name((mirror.stem if mirror.suffix=='.git' else mirror.name).replace('.','-'))+'-'+commit[:10]+'-'+uuid.uuid4().hex[:6])
    with tempfile.TemporaryDirectory(dir=base) as temp:
        tar=Path(temp)/'source.tar'
        with tar.open('wb') as out:
            result=sp.run(['git','-C',str(mirror),'archive','--format=tar',commit],stdout=out,stderr=sp.PIPE,timeout=180)
            if result.returncode:raise RuntimeError(result.stderr.decode(errors='replace'))
        stage=Path(temp)/'source';stage.mkdir();unpack(tar,stage)
        for file in stage.rglob('*'):
            if file.is_file():
                with file.open('rb') as reader:
                    if reader.read(100).startswith(b'version https://git-lfs.github.com/spec/v1'):
                        raise ValueError('Source includes an LFS pointer; gather its payload before packaging.')
        evidence={'schema':'living-ark.prepared.v1','mirror':str(mirror),'commit':commit,'prepared_utc':shards.now(),'files':files(stage)}
        shards.atomic(stage/'.ark-source.json',evidence)
        stage.rename(target)
    return target


def build(root, prepared, recipe='source-zip'):
    prepared=prepared.resolve()
    base=(root/'workshop'/'prepared').resolve()
    if prepared.parent!=base:raise ValueError('Build a source folder prepared by this workshop.')
    source=json.loads((prepared/'.ark-source.json').read_text())
    contents={name:(prepared/name).read_bytes() for name in files(prepared)}
    current={name:hashlib.sha256(data).hexdigest() for name,data in contents.items()}
    if recipe=='python-zipapp':
        if '__main__.py' not in current:raise ValueError('Python app recipe requires __main__.py at the source root.')
        for name in current:
            if name.endswith('.py'):compile(contents[name],name,'exec')
    elif recipe!='source-zip':raise ValueError('Unknown build recipe.')
    output=root/'workshop'/'artifacts';output.mkdir(parents=True,exist_ok=True)
    target=output/(prepared.name+'-'+uuid.uuid4().hex[:6]+('.pyz' if recipe=='python-zipapp' else '.zip'))
    with tempfile.TemporaryDirectory(dir=output) as temporary:
        staged=Path(temporary)/target.name
        with ZipFile(staged,'x',ZIP_DEFLATED) as archive:
            for name,data in contents.items():
                info=__import__('zipfile').ZipInfo(name,date_time=(1980,1,1,0,0,0));info.compress_type=ZIP_DEFLATED
                archive.writestr(info,data)
        staged.rename(target)
    receipt={'schema':'living-ark.build.v1','recipe':recipe,'source_commit':source['commit'],
             'prepared':str(prepared),'files':current,'edited_since_prepare':current!=source['files'],
             'artifact':target.name,'artifact_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
             'built_utc':shards.now(),'execution':'not run','dependencies':'not installed'}
    shards.atomic(target.with_suffix(target.suffix+'.receipt.json'),receipt)
    return target


def new_project(root,name):
    name=safe_name(name)
    parent=root/'workshop'/'projects';parent.mkdir(parents=True,exist_ok=True)
    target=parent/name
    if target.exists():raise ValueError('That project already exists; choose another name.')
    with tempfile.TemporaryDirectory(dir=parent) as temp:
        stage=Path(temp)/'project';stage.mkdir()
        (stage/'__main__.py').write_text('"""A new local app, ready for the Living Ark workshop."""\nprint('+repr(name+' is alive. Edit this app, then commit and prepare a new revision.')+')\n',encoding='utf-8')
        (stage/'README.md').write_text('# '+name+'\n\nGenerated local starter. Run with Python 3. No external dependencies.\nEdit, commit, prepare the revision in Workshop, and build a Python app.\n',encoding='utf-8')
        git(stage,'init','--initial-branch=main')
        git(stage,'add','__main__.py','README.md')
        git(stage,'-c','core.hooksPath='+str(stage/'.no-hooks'),'-c','user.name=Living Ark scaffolder','-c','user.email=ark@localhost','-c','commit.gpgsign=false','commit','-m','Create local workshop starter')
        stage.rename(target)
    return target
