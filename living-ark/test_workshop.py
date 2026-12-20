from pathlib import Path
import io
import json
import subprocess as sp
import sys
import tarfile
import tempfile
import unittest
import ark_shards as shards
import ark_workshop as w

class WorkshopTests(unittest.TestCase):
    def test_new_prepare_build_modify_loop_preserves_git_source(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            project=w.new_project(root,'seed-one')
            original=w.git(project,'rev-parse','HEAD')
            rows=w.inventory(root)['sources'];self.assertEqual(len(rows),1)
            prepared=w.prepare(root,project)
            artifact=w.build(root,prepared,'python-zipapp')
            output=sp.check_output([sys.executable,str(artifact)],text=True)
            self.assertIn('seed-one is alive',output)
            receipt=json.loads(artifact.with_suffix('.pyz.receipt.json').read_text())
            self.assertEqual(receipt['source_commit'],original)
            self.assertFalse(receipt['edited_since_prepare'])
            (prepared/'__main__.py').write_text('print("new work")\n')
            changed=w.build(root,prepared,'python-zipapp')
            self.assertTrue(json.loads(changed.with_suffix('.pyz.receipt.json').read_text())['edited_since_prepare'])
            self.assertEqual(w.git(project,'rev-parse','HEAD'),original)
            self.assertEqual(w.git(project,'status','--porcelain'),'')
            (prepared/'__main__.py').write_text('this is not valid python !!!')
            with self.assertRaises(SyntaxError):w.build(root,prepared,'python-zipapp')
            self.assertFalse((project/'.ark-source.json').exists())
    def test_gather_matching_shard_and_reject_other_identity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'a';peer=Path(d)/'b';other=Path(d)/'c'
            for p in (root,peer,other):p.mkdir()
            passport=Path(d)/'passport.json';shards.export_passport(root,passport);shards.import_passport(peer,passport)
            project=w.new_project(root,'source')
            mirror=peer/'source.git'
            sp.run(['git','clone','--bare',str(project),str(mirror)],check=True,capture_output=True)
            w.add_shard(root,peer)
            inventory=w.inventory(root)
            self.assertEqual(len(inventory['sources']),2)
            self.assertEqual(len({row['commit'] for row in inventory['sources']}),1)
            p=w.prepare(root,mirror)
            self.assertTrue((p/'__main__.py').is_file())
            with self.assertRaisesRegex(ValueError,'same Ark ID'):w.add_shard(root,other)
    def test_unsafe_git_archive_members_refused_before_writes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name,kind in [('../escape',tarfile.REGTYPE),('link',tarfile.SYMTYPE),('.ark-source.json',tarfile.REGTYPE)]:
                archive=root/'bad.tar';target=root/'target';target.mkdir(exist_ok=True)
                with tarfile.open(archive,'w') as t:
                    item=tarfile.TarInfo(name);item.type=kind;item.linkname='../elsewhere'
                    if kind==tarfile.REGTYPE:item.size=1;t.addfile(item,io.BytesIO(b'x'))
                    else:t.addfile(item)
                with self.assertRaises(ValueError):w.unpack(archive,target)
                self.assertEqual(list(target.iterdir()),[])
            self.assertFalse((root/'escape').exists())
    def test_dirty_working_project_not_misrepresented_as_commit(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);project=w.new_project(root,'starter')
            (project/'__main__.py').write_text('print("uncommitted")')
            with self.assertRaisesRegex(ValueError,'uncommitted'):w.prepare(root,project)

if __name__=='__main__':unittest.main()
