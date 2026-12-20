import importlib.util
import tempfile
from pathlib import Path
import subprocess as sp
import unittest
from unittest.mock import patch
import json
import sys
import os
from types import SimpleNamespace

spec=importlib.util.spec_from_file_location('ark',Path(__file__).with_name('living-ark.py'))
a=importlib.util.module_from_spec(spec); spec.loader.exec_module(a)

def g(*args): return sp.check_output(['git', *map(str,args)], text=True, stderr=sp.DEVNULL).strip()

class ArkTests(unittest.TestCase):
    def setUp(self):
        self.identity_patch=patch.object(a.shards,'identity',return_value={'node_id':'33333333-3333-4333-8333-333333333333','label':'fixture-node'})
        self.identity_patch.start();self.addCleanup(self.identity_patch.stop)

    def test_mirror_history(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); w=root/'work'; remote=root/'remote.git'; mirror=root/'backup.git'
            g('init','-b','main',w); g('-C',w,'config','user.name','Test'); g('-C',w,'config','user.email','test@example.invalid')
            (w/'x').write_text('first'); g('-C',w,'add','x'); g('-C',w,'commit','-m','first'); old=g('-C',w,'rev-parse','HEAD')
            g('-C',w,'branch','gone'); g('-C',w,'tag','v1'); g('clone','--bare',w,remote)
            result=a.update(['git'],str(remote),mirror,'first',floor=0)
            self.assertEqual(result['status'],'OK'); self.assertEqual(result['branches'],2)
            g('-C',w,'checkout','--orphan','rewrite'); (w/'x').write_text('new'); g('-C',w,'add','x'); g('-C',w,'commit','-m','rewrite')
            new=g('-C',w,'rev-parse','HEAD'); g('-C',w,'push','--force',remote,'HEAD:refs/heads/main'); g('-C',w,'push',remote,':refs/heads/gone'); g('-C',w,'tag','-f','v1'); g('-C',w,'push','--force',remote,'refs/tags/v1')
            result=a.update(['git'],str(remote),mirror,'second',floor=0)
            self.assertEqual(result['status'],'OK'); self.assertEqual(result['historical_tips']['refs/heads/main'],old)
            self.assertEqual(g('-C',mirror,'rev-parse','refs/heads/main'),new)
            self.assertEqual(g('-C',mirror,'rev-parse','refs/heads/gone'),old)
            self.assertEqual(g('-C',mirror,'rev-parse','refs/ark/objects/'+old),old)
            self.assertEqual(g('-C',mirror,'rev-parse','refs/tags/v1'),new)
            a.update(['git'],str(remote),mirror,'third',floor=0)
            with self.assertRaises(RuntimeError): a.update(['git'],str(remote),mirror,'disk',floor=10**18)
            other=root/'other.git'; g('clone','--bare',remote,other)
            with self.assertRaisesRegex(RuntimeError,'different origin'): a.update(['git'],str(other),mirror,'wrong',floor=0)
    def test_windows_crlf_failure_then_binary_fix(self):
        with tempfile.TemporaryDirectory(prefix="Ark Tranchn'ch ") as d:
            repo = Path(d)/'test.git'
            g('init','--bare',repo)
            oid = sp.check_output(['git','-C',str(repo),'hash-object','-w','--stdin'],input=b'regression fixture').decode().strip()
            ref = 'refs/ark/objects/'+oid
            broken = sp.run(['git','-C',str(repo),'update-ref','--stdin'],
                            input=f'create {ref} {oid}\r\n'.encode(),capture_output=True)
            self.assertNotEqual(broken.returncode,0)
            self.assertIn(b'extra input',broken.stderr)
            self.assertNotIn(ref,a.local_refs(repo,'refs/ark'))
            with patch.object(a.sp,'check_output',wraps=sp.check_output) as calls:
                a.archive_tips(repo,{'refs/tags/first':oid,'refs/tags/alias':oid})
                invocations=[c for c in calls.call_args_list if '--stdin' in c.args[0]]
                self.assertEqual(len(invocations),1)
                opts=invocations[0].kwargs
                self.assertIs(opts['text'],False)
                self.assertIsInstance(opts['input'],bytes)
                self.assertNotIn(b'\r',opts['input'])
                self.assertNotIn(b'\n',opts['input'])
            self.assertEqual(a.local_refs(repo,'refs/ark')[ref],oid)
            a.archive_tips(repo,{'refs/tags/first':oid})
            self.assertEqual(len(a.local_refs(repo,'refs/ark')),1)

    def test_windows_tool_lookup_without_initial_path(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/'Program Files (x86)'
            folder=base/'glab'; folder.mkdir(parents=True)
            exe=folder/'glab.exe'; exe.write_bytes(b'fixture only')
            env={'PATH':'','ProgramFiles(x86)':str(base)}
            proxy=SimpleNamespace(name='nt',environ=env,path=os.path,pathsep=os.pathsep)
            registry=SimpleNamespace(HKEY_CURRENT_USER=1,HKEY_LOCAL_MACHINE=2,
                                     OpenKey=lambda *args: (_ for _ in ()).throw(OSError('fixture')))
            def which(tool):
                for path in env.get('PATH','').split(os.pathsep):
                    candidate=Path(path)/(tool+'.exe')
                    if candidate.is_file(): return str(candidate)
            with patch.object(a,'os',proxy),patch.dict(sys.modules,{'winreg':registry}),patch.object(a.shutil,'which',which):
                locations=a.setup_tools()
            self.assertEqual(locations['glab'],str(exe))

    def test_error_receipt_includes_git_stderr(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(RuntimeError,'not a git repository'):
                a.git(Path(d),'rev-parse','HEAD')

    def test_backup_fetches_only_assigned_sources(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);seen=[]
            projects=[f'the-static-collective/repo-{i}' for i in range(30)]
            def update(cmd,url,path,stamp):
                seen.append(url); return {'status':'OK'}
            with patch.object(a,'github_projects',return_value=projects),patch.object(a,'gitlab_projects',return_value=([],'fixture')),patch.object(a,'update',update):
                result=a.backup(root,slice_spec='2/3')
            self.assertEqual(result,0)
            expected={'https://github.com/'+p+'.git' for p in projects if a.shards.selected(a.shards.key('GitHub',p),'2/3')}
            if a.shards.selected(a.shards.key('GitLab',a.GL_KNOWN),'2/3'):
                expected.add('https://gitlab.com/'+a.GL_KNOWN+'.git')
            self.assertEqual(set(seen),expected)
            self.assertEqual(len(a.shards.manifest(root)['sources']),31)
            report=json.loads(next(root.glob('living-ark-*.json')).read_text())
            self.assertEqual(report['slice'],'2/3')
            self.assertEqual(report['mirror_id'],a.shards.manifest(root)['mirror_id'])

    def test_lock_recovers_after_interrupted_process(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with a.update_lock(root):
                with self.assertRaisesRegex(RuntimeError, 'Another Living Ark'):
                    with a.update_lock(root): pass
            with a.update_lock(root): pass

    def test_discovery_pages(self):
        self.assertEqual(list(a.json_pages('[{"a":1}]\n[{"a":2}]')), [{'a':1},{'a':2}])
        self.assertEqual(list(a.json_pages('[]')),[])
    def test_independent_providers(self):
        for fail in ['GitHub','GitLab',None]:
            with self.subTest(fail=fail), tempfile.TemporaryDirectory() as d:
                root=Path(d); seen=[]
                def gh():
                    if fail=='GitHub': raise RuntimeError('auth failure')
                    return ['the-static-collective/sample']
                def gl():
                    if fail=='GitLab': raise RuntimeError('auth failure')
                    return ['new/repo'],'test'
                def update(cmd,url,p,stamp):
                    seen.append(url); return {'status':'OK'}
                with patch.object(a,'github_projects',gh),patch.object(a,'gitlab_projects',gl),patch.object(a,'update',update),patch.object(sys,'argv',['ark',str(root)]):
                    self.assertEqual(a.backup(root),1 if fail else 0)
                self.assertIn('https://gitlab.com/thestaticcollective/trojan-carp.git',seen)
                self.assertEqual('https://github.com/the-static-collective/sample.git' in seen,fail!='GitHub')
                self.assertEqual('https://gitlab.com/new/repo.git' in seen,fail!='GitLab')
                report=json.loads(next(root.glob('living-ark-*.json')).read_text())
                self.assertEqual(len(report['repositories']),len(seen)); self.assertTrue((root/'living-ark-v3.lock').exists())

if __name__=='__main__': unittest.main()
