import hashlib
import json
from pathlib import Path
import subprocess as sp
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile
import forge_bridge as f
import ark_workshop as w

class ForgeTests(unittest.TestCase):
    def test_recover_pinned_zip_and_reject_bad_digest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); repo=root/'trojan-carp.git';repo.mkdir()
            def git(*args):return sp.check_output(['git','-C',str(repo),*args],stderr=sp.DEVNULL).strip().decode()
            git('init','-b','main');git('remote','add','origin','https://gitlab.com/thestaticcollective/trojan-carp.git')
            a=repo/'forge.zip'
            with ZipFile(a,'w') as z:z.writestr('forge/engine.py','print("fixture")\n')
            digest=hashlib.sha256(a.read_bytes()).hexdigest();git('add','forge.zip');git('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-m','fixture');commit=git('rev-parse','HEAD')
            with patch.dict(f.PINS,{'fixture':(commit,'forge.zip',digest)}):
                output=f.recover(root,'fixture')
                self.assertTrue((output/'forge/engine.py').is_file())
                receipt=json.loads(output.with_name(output.name+'.receipt.json').read_text());self.assertEqual(receipt['archive_sha256'],digest);self.assertEqual(receipt['execution'],'not run')
                self.assertEqual(git('rev-parse','HEAD'),commit)
            with patch.dict(f.PINS,{'fixture':(commit,'forge.zip','0'*64)}):
                with self.assertRaisesRegex(ValueError,'digest mismatch'):f.recover(root,'fixture')
    def test_traversal_and_case_collision(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);target=root/'out';target.mkdir()
            for names in [['../escape'],['a','A'],['x:stream'],['CON.txt']]:
                a=root/'test.zip'
                with ZipFile(a,'w') as z:
                    for n in names:z.writestr(n,'x')
                with self.assertRaises(ValueError):f.extract_zip(a,target)
                self.assertEqual(list(target.iterdir()),[])
    def test_missing_mirror(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(RuntimeError,'not accessible'):f.recover(Path(d),'execution-006')
    def test_tree_recovery_and_explicit_node_generation(self):
        import shutil
        if not shutil.which('node'):self.skipTest('Node not available')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); repo=root/'trojan-carp.git';repo.mkdir()
            def git(*args):return sp.check_output(['git','-C',str(repo),*args],stderr=sp.DEVNULL).strip().decode()
            git('init','-b','main');git('remote','add','origin','https://gitlab.com/thestaticcollective/trojan-carp.git')
            data={'carpforge/001/forge.mjs': 'import fs from "node:fs";const [root,id,out]=process.argv.slice(2);fs.mkdirSync(out);fs.writeFileSync(out+"/fixture.txt",id);console.log(JSON.stringify({applicationId:"fixture.app"}));', 'carpforge/001/recipes/carpseed.json':json.dumps({'source':'carpforge/001/specimens/carpseed.html'}), 'carpforge/001/specimens/carpseed.html':'fixture', 'experiments/mooncarp/001/MOONCARP.html':'fixture'}
            for name,value in data.items():
                p=repo/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(value)
            git('add','.');git('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-m','fixture');commit=git('rev-parse','HEAD')
            with patch.dict(f.PINS,{'carpforge':(commit,'carpforge',None)}):
                output=f.recover(root,'carpforge');self.assertTrue((output/'carpforge/001/forge.mjs').is_file())
                (output/'carpforge/001/forge.mjs').write_text('throw Error("edited copy must not run")')
                built=f.generate_android(root,output,'carpseed');self.assertEqual((built/'fixture.txt').read_text(),'carpseed')
                receipt=json.loads(built.with_name(built.name+'.receipt.json').read_text());self.assertEqual(receipt['apk'],'not compiled')
                self.assertEqual(git('rev-parse','HEAD'),commit)
