import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile
import unittest
from unittest.mock import patch
import ark_install
import ark_registry
from test_living_ark import a

class DistributionTests(unittest.TestCase):
    def test_gitlab_helper_path_with_apostrophe(self):
        if os.name=='nt':self.skipTest('POSIX shell regression fixture; native Windows run pending')
        with tempfile.TemporaryDirectory(prefix="Tranchn'ch ") as d:
            folder=Path(d); exe=folder/'glab'
            exe.write_text('#!/bin/sh\ncat >/dev/null\nprintf "username=fixture\\npassword=fixture-only\\n"\n')
            exe.chmod(0o700)
            env={**os.environ,'PATH':d+os.pathsep+os.environ['PATH'],'GIT_TERMINAL_PROMPT':'0'}
            payload=b'protocol=https\nhost=gitlab.com\n\n'
            bad=sp.run(['git','-c','credential.helper=','-c','credential.helper=!'+str(exe)+' auth git-credential','credential','fill'],input=payload,capture_output=True,env=env)
            self.assertNotEqual(bad.returncode,0)
            good=sp.run(a.GL_GIT+['credential','fill'],input=payload,capture_output=True,env=env)
            self.assertEqual(good.returncode,0,good.stderr)
            self.assertIn(b'username=fixture',good.stdout)
    def test_pinned_side_by_side_install_integrity_and_rollback_pointer(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);contents={'ark_gui.py':b'# fixture'}
            manifest={'version':'3.3.0','files':{k:hashlib.sha256(v).hexdigest() for k,v in contents.items()}}
            fetch=lambda name,commit:contents[name]
            one=ark_install.install(root,'a'*40,manifest,fetch)
            two=ark_install.install(root,'b'*40,manifest,fetch)
            pointer=json.loads((root/'current.json').read_text())
            self.assertEqual(pointer['previous'],str(one));self.assertTrue(one.exists());self.assertTrue(two.exists())
            before=(root/'current.json').read_bytes()
            with self.assertRaisesRegex(ValueError,'digest mismatch'):
                ark_install.install(root,'c'*40,manifest,lambda *x:b'wrong')
            self.assertEqual((root/'current.json').read_bytes(),before)
            with self.assertRaisesRegex(ValueError,'release path'):
                ark_install.install(root,'d'*40,{'version':'3.3.0','files':{'ark_gui.py':manifest['files']['ark_gui.py'],'../escape':'a'*64}},fetch)
            self.assertFalse((root/'escape').exists())
    def test_receipt_queue_retry_dedup_and_omits_sensitive_fields(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            report={'mirror_id':'11111111-1111-4111-8111-111111111111','node_id':'22222222-2222-4222-8222-222222222222','created_utc':'20261220T000000Z','slice':'1/2',
                    'discovery':[{'provider':'GitLab','status':'OK','account':'private-account'}],
                    'repositories':[{'status':'OK','repository':'secret-project','path':'secret-path','note':'secret-token'}]}
            first=ark_registry.queue(root,report);self.assertEqual(first,ark_registry.queue(root,report))
            content=next((root/'.ark'/'outbox').glob('*.json')).read_text()
            for secret in ('secret-token','secret-project','secret-path','private-account'):self.assertNotIn(secret,content)
            failed=lambda *args,**kwargs:sp.CompletedProcess([],1,'','fixture')
            with self.assertRaises(RuntimeError):ark_registry.sync(root,'fixture',failed)
            self.assertFalse(list((root/'.ark'/'outbox').glob('*.sent')))
            calls=[]
            def accepted(*args,**kwargs):
                calls.append(kwargs['input']);return sp.CompletedProcess([],0,'','')
            self.assertEqual(ark_registry.sync(root,'fixture',accepted),1)
            self.assertEqual(ark_registry.sync(root,'fixture',accepted),0)
            self.assertIn('ON CONFLICT (receipt_id) DO NOTHING',calls[0])
            self.assertEqual(len(calls),1)

if __name__=='__main__':unittest.main()
