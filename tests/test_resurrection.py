"""Offline rebuild, byte comparisons, profile and seed refusal tests."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('resurrection',ROOT/'scripts/static-resurrection.py')
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


def unpack(data):
    """Read the newc records independently of the producer, without extracting."""
    files = {}
    pos = 0
    while True:
        if data[pos:pos+6] != b'070701':
            raise ValueError('invalid newc header')
        fields = [int(data[pos+6+i*8:pos+14+i*8],16) for i in range(13)]
        size, namesize = fields[6], fields[11]
        pos += 110
        name = data[pos:pos+namesize-1].decode('ascii')
        pos = (pos+namesize+3)&~3
        if name=='TRAILER!!!':
            if pos!=len(data):
                raise ValueError('trailing data')
            return files
        if name in files or pos+size>len(data):
            raise ValueError('duplicate or truncated record')
        files[name] = data[pos:pos+size]
        pos = (pos+size+3)&~3


class Proof(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="Static workshop ")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.seed = self.root/'seed'
        if 'STATIC_SEED' not in os.environ:
            self.skipTest('Set STATIC_SEED to a prepared seed directory')
        shutil.copytree(os.environ['STATIC_SEED'],self.seed)

    def test_repeat_and_rebuild_from_image_members(self):
        first = self.root/'first'
        r.image(self.seed,'humkin',first)
        entries = unpack(first.read_bytes())
        for name in r.INPUTS:
            self.assertEqual(entries[name],(self.seed/name).read_bytes(),name)
        self.assertEqual(entries['profile'],b'humkin')
        self.assertNotIn('vmlinuz',entries)
        second = self.root/'second'
        r.image(self.seed,'humkin',second)
        self.assertEqual(r.sha(first),r.sha(second))
        stage = self.root/'from-image'
        stage.mkdir()
        for name in r.INPUTS+['origin.json','init','tool']:
            p=stage/name
            p.parent.mkdir(exist_ok=True)
            p.write_bytes(entries[name])
            if name in ('cc','init','tool'):
                p.chmod(0o755)
        shutil.rmtree(self.seed)
        lesson=json.loads((ROOT/'carpcrater/example.json').read_bytes())
        for before,after in lesson['tests']:
            got=sp.check_output([stage/'tool',*before.splitlines()],text=True)
            self.assertEqual(got,after+'\n')
        sp.run([stage/'init','--build','library'],cwd=stage,check=True)
        changed=unpack((stage/'next.cpio').read_bytes())
        self.assertEqual(changed['profile'],b'library')
        self.assertEqual({k for k in entries if entries[k]!=changed[k]},{'profile','tool'})
        self.assertEqual(sp.check_output([stage/'new.tool','a|b|a|a|b|c'],text=True),'a\nb\n')

    @unittest.skipUnless(shutil.which('node'),'needs Node for the browser plan')
    def test_workshop_plan(self):
        sp.run(['node',str(ROOT/'carpcrater/test_forge.cjs'),str(self.root)],check=True)
        plan=json.loads((self.root/'static-os.json').read_bytes())
        for bad in [dict(plan,memory_mib=64),dict(plan,architecture='arm64'),dict(plan,run=True)]:
            with self.assertRaises(ValueError):
                r.realize(self.seed,bad,self.root/'bad')
        with self.assertRaisesRegex(ValueError,'LOADOUT'):
            r.realize(self.seed,plan,self.root/'bad',fence=['LOCAL_READ'])
        self.assertFalse((self.root/'bad').exists())
        dest=self.root/'OS'
        result=r.realize(self.seed,plan,dest)
        self.assertEqual(result['plan']['memory_mib'],512)
        self.assertEqual(result['gate']['disposition'],'BIND')
        self.assertEqual(unpack((dest/'root.cpio').read_bytes())['profile'],b'library')
        self.assertEqual(result['initramfs_sha256'],r.sha(dest/'root.cpio'))

    def test_modified_source(self):
        (self.seed/'compiler.c').write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError,'changed seed'):
            r.image(self.seed,'humkin',self.root/'out')
        self.assertFalse((self.root/'out').exists())

    def test_missing_runtime(self):
        (self.seed/'lib/libc.so.6').unlink()
        with self.assertRaisesRegex(ValueError,'changed seed'):
            r.verify(self.seed)

    def test_no_overwrite(self):
        dst=self.root/'original'
        dst.write_bytes(b'original')
        with self.assertRaises(FileExistsError):
            r.image(self.seed,'library',dst)
        self.assertEqual(dst.read_bytes(),b'original')

    def test_unknown_profile(self):
        with self.assertRaisesRegex(ValueError,'invalid profile'):
            r.image(self.seed,'unlisted',self.root/'image')


if __name__=='__main__':
    unittest.main()
