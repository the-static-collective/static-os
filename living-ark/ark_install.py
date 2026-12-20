"""Install a pinned Static-OS Ark release side by side. No install hooks."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile

REPO='the-static-collective/static-os'


def api(path):
    raw=sp.check_output(['gh','api','--method','GET','repos/'+REPO+'/'+path],timeout=120)
    if len(raw)>16*1024**2: raise ValueError('Repository response too large.')
    return json.loads(raw)


def source(name, commit):
    if not re.fullmatch(r'[A-Za-z0-9_.-]+',name) or name in ('.','..'): raise ValueError('Invalid release filename.')
    entry=api('contents/living-ark/'+name+'?ref='+commit)
    if entry.get('encoding')!='base64': raise ValueError('Expected repository file content.')
    return base64.b64decode(entry['content'])


def install(root, commit, manifest, fetch=source):
    if not re.fullmatch('[0-9a-f]{40}',commit): raise ValueError('Expected a pinned Git commit.')
    version=manifest['version']
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',version): raise ValueError('Invalid release version.')
    entries=manifest['files']
    if not isinstance(entries,dict) or not 1<=len(entries)<=50 or 'ark_gui.py' not in entries: raise ValueError('Invalid release file list.')
    target=root/'versions'/(version+'-'+commit[:12])
    root.mkdir(parents=True,exist_ok=True)
    if not target.exists():
        stage=Path(tempfile.mkdtemp(prefix='ark-stage-',dir=root))
        try:
            for name, digest in entries.items():
                if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*',name): raise ValueError('Invalid release path.')
                content=fetch(name,commit)
                if hashlib.sha256(content).hexdigest()!=digest: raise ValueError('File digest mismatch: '+name)
                (stage/name).write_bytes(content)
            (stage/'installed.json').write_text(json.dumps({'repo':REPO,'commit':commit,'version':version}),encoding='utf-8')
            target.parent.mkdir(exist_ok=True); stage.rename(target)
        finally:
            if stage.exists(): shutil.rmtree(stage)
    for name,digest in entries.items():
        if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*',name) or hashlib.sha256((target/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Installed file differs from release: '+name)
    from ark_shards import atomic
    previous=root/'current.json'
    old=json.loads(previous.read_text()) if previous.exists() else None
    atomic(previous,{'version':version,'commit':commit,'path':str(target),'previous':old.get('path') if old else None})
    # cmd expands quoted directory names literally, including an apostrophe.
    launcher='@echo off\ncd /d "%~dp0"\nwhere py >nul 2>nul\nif errorlevel 1 (python "'+str(target/'ark_gui.py')+'") else (py -3 "'+str(target/'ark_gui.py')+'")\nif errorlevel 1 pause\n'
    (root/'Start-Living-Ark.cmd').write_text(launcher,encoding='utf-8')
    return target


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ref',default='main')
    parser.add_argument('--root',type=Path,default=Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'.local'/'share')))/'Static-OS'/'Living-Ark')
    args=parser.parse_args()
    # GitHub owns this repository; ref is resolved once before any files download.
    from urllib.parse import quote
    commit=api('commits/'+quote(args.ref,safe=''))['sha']
    manifest=json.loads(source('release.json',commit))
    target=install(args.root,commit,manifest)
    print('Installed:',target)
    print('Open:',args.root/'Start-Living-Ark.cmd')
    print('Previous versions retained. Restart to use this version.')

if __name__=='__main__': main()
