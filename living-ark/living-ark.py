"""Living Ark 3.5: incremental, local-only GitHub + GitLab source preservation."""
import argparse
import csv
import datetime as dt
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import ark_shards as shards
import ark_registry
import ark_gitbook
from contextlib import contextmanager
from urllib.parse import urlsplit

FLOOR = 5 * 1024**3
GH_OWNER = 'the-static-collective'
GL_KNOWN = 'thestaticcollective/trojan-carp'
GH_GIT = ['git', '-c', 'credential.helper=', '-c', 'credential.helper=!gh auth git-credential']
GL_GIT = ['git', '-c', 'credential.helper=', '-c', 'credential.helper=!glab auth git-credential']
REFS = ['refs/heads', 'refs/tags']
FETCH = ['+refs/heads/*:refs/heads/*', '+refs/tags/*:refs/tags/*']


def setup_tools():
    """Refresh the launcher's inherited PATH and find common Windows installs."""
    paths = os.environ.get('PATH', '').split(os.pathsep)
    if os.name == 'nt':
        import winreg
        for hive, key in ((winreg.HKEY_CURRENT_USER, 'Environment'),
                          (winreg.HKEY_LOCAL_MACHINE, r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment')):
            try:
                with winreg.OpenKey(hive, key) as handle:
                    paths.extend(os.path.expandvars(winreg.QueryValueEx(handle, 'Path')[0]).split(os.pathsep))
            except OSError:
                pass
        for env in ('ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA'):
            base = os.environ.get(env)
            if not base: continue
            base = Path(base)
            for rel in ('glab', 'GLab', 'GitLab CLI', 'Programs/glab', 'GitHub CLI', 'Git/cmd'):
                folder = base / rel
                if folder.is_dir(): paths.append(str(folder))
        local = os.environ.get('LOCALAPPDATA')
        if local:
            packages = Path(local) / 'Microsoft/WinGet/Packages'
            if packages.is_dir():
                # Only search the GLab package, not the whole user's disk.
                for package in packages.glob('GLab.GLab_*'):
                    for exe in package.rglob('glab.exe'):
                        paths.append(str(exe.parent))
    os.environ['PATH'] = os.pathsep.join(dict.fromkeys(p for p in paths if p))
    return {tool: shutil.which(tool) for tool in ('git', 'gh', 'glab')}


def run(*args, **kwargs):
    raw = isinstance(kwargs.get('input'), bytes)
    options = {'text': not raw, 'timeout': kwargs.pop('timeout', 900), 'stderr': sp.PIPE}
    if not raw: options.update(encoding='utf-8', errors='replace')
    options.update(kwargs)
    try:
        output = sp.check_output([str(a) for a in args], **options)
    except sp.CalledProcessError as e:
        detail = e.stderr or ''
        if isinstance(detail, bytes): detail = detail.decode('utf-8', errors='replace')
        raise RuntimeError(f'{Path(str(args[0])).name} failed (exit {e.returncode}): {detail.strip()[-3000:]}') from e
    if isinstance(output, bytes): output = output.decode('utf-8', errors='replace')
    return output.strip()


@contextmanager
def update_lock(root):
    """OS file lock: automatically released on crash or Ctrl+C."""
    lock = root / 'living-ark-v3.lock'
    with lock.open('a+b') as handle:
        handle.seek(0)
        handle.write(b'0')
        handle.flush()
        handle.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (OSError, BlockingIOError):
            raise RuntimeError('Another Living Ark 3 backup is running in this archive.')
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == 'nt':
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_UN)


def git(p, *args, **kwargs):
    return run('git', '-C', p, *args, **kwargs)


def parse_refs(output):
    return {ref: oid for oid, ref in (line.split(None, 1) for line in output.splitlines() if line.strip())}


def local_refs(p, *namespaces):
    return parse_refs(git(p, 'for-each-ref', '--format=%(objectname) %(refname)', *namespaces))


def remote_refs(cmd, url):
    return parse_refs(run(*cmd, 'ls-remote', '--refs', '--heads', '--tags', url))


def safe_project(project):
    return (isinstance(project, str) and bool(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*(?:/[A-Za-z0-9_][A-Za-z0-9_.-]*)+', project))
            and all(not s.endswith('.') for s in project.split('/'))
            and all(s.split('.')[0].upper() not in {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]} for s in project.split('/')))


def strip_git(s):
    return s[:-4] if s.endswith('.git') else s


def canonical_remote(url):
    if url.startswith('git@') and ':' in url:
        host, path = url[4:].split(':', 1)
    else:
        u = urlsplit(url)
        if u.scheme not in ('http', 'https', 'ssh') or not u.hostname:
            return url  # supports local paths for tests; production uses fixed URLs
        host, path = u.hostname, u.path.lstrip('/')
    return (host.lower(), strip_git(path).rstrip('/').lower() if host.lower() == 'github.com' else strip_git(path).rstrip('/'))


def archive_tips(p, old):
    # One permanent anchor per unique historical object; no repeated copies of objects.
    existing = local_refs(p, 'refs/ark/objects')
    new = {f'refs/ark/objects/{oid}': oid for oid in old.values() if f'refs/ark/objects/{oid}' not in existing}
    if new:
        # Binary NUL records avoid Python's Windows LF-to-CRLF conversion.
        records = b''.join(b'create ' + ref.encode('ascii') + b'\0' + oid.encode('ascii') + b'\0'
                           for ref, oid in sorted(new.items()))
        git(p, 'update-ref', '--stdin', '-z', input=records)


def update(cmd, url, p, stamp, floor=FLOOR):
    p.parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(p.parent).free < floor:
        raise RuntimeError('Less than 5 GiB free; no download performed.')
    if p.is_symlink():
        raise RuntimeError('Refusing to write through a symlink.')
    before = remote_refs(cmd, url)
    old = {}
    if not p.exists():
        tmp = p.with_name(p.name + '.partial-' + stamp)
        run(*cmd, 'clone', '--mirror', url, tmp)
        git(tmp, 'config', 'remote.origin.mirror', 'false')
        git(tmp, 'config', '--replace-all', 'remote.origin.fetch', FETCH[0])
        git(tmp, 'config', '--add', 'remote.origin.fetch', FETCH[1])
        git(tmp, 'config', 'remote.origin.prune', 'false')
        git(tmp, 'config', 'remote.origin.pruneTags', 'false')
        git(tmp, 'fsck', '--connectivity-only', '--no-dangling')
        tmp.rename(p)
    else:
        if git(p, 'rev-parse', '--is-bare-repository') != 'true':
            raise RuntimeError('Destination is not a bare mirror.')
        if canonical_remote(git(p, 'config', '--get', 'remote.origin.url')) != canonical_remote(url):
            raise RuntimeError('Existing mirror has a different origin; refusing to mix sources.')
        old = local_refs(p, *REFS)
        archive_tips(p, old)
        # Explicit URL and refspecs keep archive refs outside the fetch namespace.
        run(*cmd, '-C', p, '-c', 'fetch.prune=false', '-c', 'fetch.pruneTags=false',
            'fetch', '--no-prune', '--no-tags', '--no-auto-gc', url, *FETCH)
    git(p, 'fsck', '--connectivity-only', '--no-dangling')
    after = remote_refs(cmd, url)
    actual = local_refs(p, *REFS)
    mismatch = {ref: {'remote': oid, 'local': actual.get(ref)} for ref, oid in after.items() if actual.get(ref) != oid}
    return {'status': 'FAILED' if mismatch else 'OK',
            'note': 'Remote tips differ; retry.' if mismatch else '',
            'remote_changed_during_run': before != after,
            'branches': sum(ref.startswith('refs/heads/') for ref in after),
            'tags': sum(ref.startswith('refs/tags/') for ref in after),
            'retained_local_only_refs': sorted(actual.keys() - after.keys()),
            'historical_tips': {ref: oid for ref, oid in old.items() if after.get(ref) != oid},
            'archive_refs': len(local_refs(p, 'refs/ark')),
            'remote_refs': after, 'mismatches': mismatch, 'fsck': 'connectivity passed'}


def recovery_root(explicit):
    if explicit:
        p = Path(explicit).expanduser().resolve()
        if p.is_dir(): return p
        raise RuntimeError('Recovery folder does not exist.')
    base = Path.home() / 'Static-Collective-Recovery'
    candidates = sorted(p for p in base.iterdir() if p.is_dir() and (p/'repositories.txt').is_file()) if base.is_dir() else []
    if candidates: return candidates[-1]
    if base.is_dir() and (base/'repositories.txt').is_file(): return base
    raise RuntimeError('Recovery folder not found. Pass its full path as an argument.')


def github_projects():
    if run('gh', 'api', 'user', '--jq', '.login').lower() != GH_OWNER:
        raise RuntimeError('Wrong GitHub account; GitHub skipped to protect existing mirrors.')
    projects = sorted(set(run('gh', 'api', '--paginate', 'user/repos?affiliation=owner&per_page=100', '--jq', '.[].full_name').splitlines()))
    if not projects: raise RuntimeError('GitHub returned no repositories.')
    if any(not safe_project(p) or p.count('/') != 1 or p.split('/')[0].lower() != GH_OWNER for p in projects):
        raise RuntimeError('Unexpected GitHub repository name or owner.')
    return projects


def json_pages(output):
    # glab may print one JSON array per page, or one combined array.
    decoder = json.JSONDecoder()
    pos = 0
    while pos < len(output):
        while pos < len(output) and output[pos].isspace(): pos += 1
        if pos == len(output): break
        page, pos = decoder.raw_decode(output, pos)
        if not isinstance(page, list): raise RuntimeError('Unexpected GitLab API response.')
        yield from page


def gitlab_projects():
    if not shutil.which('glab'):
        raise RuntimeError('glab.exe was not found in PATH or common Windows installation folders. Use Check connections to see tool locations.')
    account = json.loads(run('glab', 'api', '--hostname', 'gitlab.com', 'user', timeout=45))
    if not isinstance(account, dict) or not account.get('username'):
        raise RuntimeError('GitLab authentication not verified.')
    data = run('glab', 'api', '--hostname', 'gitlab.com', '--paginate', 'projects?membership=true&per_page=100', timeout=120)
    if not data: raise RuntimeError('GitLab discovery returned an empty response.')
    projects = set()
    for project in json_pages(data):
        path = project.get('path_with_namespace') if isinstance(project, dict) else None
        if not safe_project(path): raise RuntimeError('Unexpected GitLab project path.')
        if not project.get('empty_repo', False): projects.add(path)
    return sorted(projects), account['username']


def known_gitlab(root, extra):
    projects = {GL_KNOWN, *extra}
    dest = root/'GitLab'
    # Revisit previously backed-up repositories even if no longer listed by API.
    if dest.is_dir():
        for p in dest.rglob('*.git'):
            if p.is_dir() and not p.is_symlink():
                name = strip_git(p.relative_to(dest).as_posix())
                if safe_project(name): projects.add(name)
    return projects


def save_report(root, stamp, rows, discovery):
    # Preserve original CSV shape for existing GUI/launcher consumers.
    csv_path = root/f'living-ark-{stamp}.csv'
    tmp = csv_path.with_suffix('.tmp')
    with tmp.open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['repository','status','note'])
        for d in discovery:
            if d['status'] != 'OK': w.writerow([d['provider']+' discovery','FAILED',d['note']])
        for r in rows:
            w.writerow([r['repository'] if r['provider']=='GitHub' else r['provider'].lower()+':'+r['repository'],r['status'],r.get('note','')])
    os.replace(tmp, csv_path)
    report = root/f'living-ark-{stamp}.json'
    tmp = report.with_suffix('.tmp')
    passport=shards.manifest(root)
    config=root/'.ark'/'slice.json'
    spec=json.loads(config.read_text()).get('slice','1/1') if config.exists() else '1/1'
    tmp.write_text(json.dumps({'created_utc':stamp,'mirror_id':passport['mirror_id'],'node_id':shards.identity()['node_id'],'slice':spec,'discovery':discovery,'repositories':rows},indent=2), encoding='utf-8')
    os.replace(tmp, report)


def backup(root, extra=(), slice_spec=None):
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    rows, discovery = [], []
    with update_lock(root):
        # Earlier versions used directory locks, which can survive a crash.
        # Never remove them automatically: an older runner may still own one.
        legacy = [p for p in (root/'living-ark.lock',root/'GitLab'/'living-ark-gitlab.lock') if p.is_dir()]
        if legacy:
            raise RuntimeError('Legacy Ark lock exists: ' + ', '.join(map(str, legacy)) + '. Close old Ark and recover its stale lock before updating.')
        config=root/'.ark'/'slice.json'
        spec=slice_spec or (json.loads(config.read_text()).get('slice','1/1') if config.exists() else '1/1')
        shards.slice_numbers(spec)
        shards.atomic(config,{'slice':spec})
        sources = []
        try:
            gh = github_projects()
            discovery.append({'provider':'GitHub','status':'OK','projects':len(gh)})
            for p in gh:
                sources.append(('GitHub', p, GH_GIT, 'https://github.com/'+p+'.git', root/(p.split('/')[-1]+'.git')))
        except (OSError, RuntimeError, sp.CalledProcessError, ValueError, sp.TimeoutExpired) as e:
            discovery.append({'provider':'GitHub','status':'FAILED','note':str(e)})
            print('GitHub discovery failed:', e, flush=True)
        dest = root/'GitLab'; dest.mkdir(exist_ok=True)
        projects = known_gitlab(root, extra)
        try:
            found, account = gitlab_projects(); projects.update(found)
            discovery.append({'provider':'GitLab','status':'OK','account':account,'discovered_projects':len(found),'total_projects':len(projects)})
        except (OSError, RuntimeError, sp.CalledProcessError, ValueError, sp.TimeoutExpired) as e:
            discovery.append({'provider':'GitLab','status':'FAILED','note':str(e),'known_projects':len(projects)})
            print('GitLab discovery incomplete:', e, flush=True)
        for p in sorted(projects):
            sources.append(('GitLab', p, GL_GIT, 'https://gitlab.com/'+p+'.git', dest.joinpath(*p.split('/')[:-1], p.split('/')[-1]+'.git')))
        passport=shards.catalog(root,[shards.key(p,r) for p,r,*_ in sources])
        planned_total=len(sources)
        sources=[item for item in sources if shards.selected(shards.key(item[0],item[1]),spec)]
        print(f'Ark {passport["mirror_id"]} | slice {spec}: {len(sources)} of {planned_total} discovered repositories assigned here.', flush=True)
        save_report(root, stamp, rows, discovery)
        for provider, repo, cmd, url, p in sources:
            print('Updating', provider, repo, flush=True)
            try:
                row = update(cmd, url, p, stamp)
            except (OSError, RuntimeError, sp.CalledProcessError, ValueError, sp.TimeoutExpired) as e:
                row = {'status':'FAILED','note':str(e)}
            row.update(provider=provider, repository=repo, source=url, path=str(p))
            rows.append(row); save_report(root, stamp, rows, discovery)
            shards.note_results(root,[row])
            print(row['status'], provider, repo, flush=True)
        # GitBook is opt-in and independent of Git mirror discovery/fetching.
        # No token means no GitBook request, and existing Git backups remain intact.
        gitbook_token = os.environ.get('GITBOOK_TOKEN')
        if gitbook_token:
            try:
                gb_sources = ark_gitbook.discover(gitbook_token)
                discovery.append({'provider':'GitBook','status':'OK','spaces':len(gb_sources)})
                shards.catalog(root,[shards.key('GitBook',org+'/'+space) for org,space in gb_sources])
                for org,space in gb_sources:
                    repo=org+'/'+space
                    if not shards.selected(shards.key('GitBook',repo),spec): continue
                    try:
                        result=ark_gitbook.snapshot(root,org,space,gitbook_token)
                    except (OSError,RuntimeError,ValueError) as e:
                        result={'status':'FAILED','note':type(e).__name__+': '+str(e)}
                    result.update(provider='GitBook',repository=repo)
                    rows.append(result)
                    shards.note_results(root,[result])
                    save_report(root,stamp,rows,discovery)
                    print(result['status'],'GitBook',repo,flush=True)
            except Exception as e:
                discovery.append({'provider':'GitBook','status':'FAILED','note':type(e).__name__+': '+str(e)})
                save_report(root,stamp,rows,discovery)
        report=json.loads((root/f'living-ark-{stamp}.json').read_text(encoding='utf-8'))
        receipt_id=ark_registry.queue(root,report)
        print('Local receipt queued: '+receipt_id,flush=True)
        if os.environ.get('ARK_RECEIPT_SERVICE'):
            try: print('Shared receipts synced:',ark_registry.sync(root),flush=True)
            except (OSError,RuntimeError,ValueError,sp.TimeoutExpired) as e: print('Receipt sync deferred:',e,flush=True)
        print(f'Updated {sum(r["status"]=="OK" for r in rows)} of {len(sources)} repositories. Report: {root}/living-ark-{stamp}.csv', flush=True)
        return 0 if (planned_total or any(d.get('provider')=='GitBook' and d.get('status')=='OK' for d in discovery)) and all(r['status']=='OK' for r in rows+discovery) else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--slice', dest='slice_spec', help='Stable repository slice, e.g. 1/3; retained for this archive')
    ap.add_argument('--check', action='store_true', help='Show tool paths and authenticated account names; no backup')
    ap.add_argument('root', nargs='?', help='Existing recovery folder (original positional argument)')
    ap.add_argument('--gitlab-project', action='append', default=[], help='Additional GitLab namespace/project path; repeat as needed')
    args = ap.parse_args()
    tools = setup_tools()
    print('Living Ark 3.5 — tool locations:', tools, flush=True)
    if args.check:
        passed = True
        for tool, cmd in (('gh', ['gh','api','user','--jq','.login']), ('glab', ['glab','api','--hostname','gitlab.com','user','--jq','.username'])):
            try:
                if not tools[tool]: raise RuntimeError(tool + ' executable not found')
                print(tool + ' account: ' + run(*cmd, timeout=45), flush=True)
            except (OSError, RuntimeError, sp.TimeoutExpired) as e:
                passed = False
                print(str(e), flush=True)
        return 0 if passed and tools['git'] else 1
    if any(not safe_project(p) for p in args.gitlab_project): ap.error('Invalid GitLab project path.')
    root = recovery_root(args.root)
    return backup(root, args.gitlab_project, args.slice_spec)


if __name__ == '__main__':
    try: sys.exit(main())
    except (OSError, RuntimeError, sp.CalledProcessError, ValueError, sp.TimeoutExpired) as e:
        print('ERROR:', e, file=sys.stderr); sys.exit(1)
