import pathlib,tempfile,unittest,shutil,os
from toolshed import Shed
P=pathlib.Path
SOURCE=P(os.environ.get('TEST_WINDOWSEED_SOURCE','/opt/static-os/source/workshop/windowseed'))
NODE=P(os.environ.get('TEST_NODE','/usr/local/bin/node'))
class Gate(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.p=P(self.t.name);self.s=Shed(self.p/'apps',SOURCE,NODE)
 def tearDown(self):self.t.cleanup()
 def test_native_both_releases(self):
  a=self.s.prepare('002');b=self.s.prepare('003');self.assertNotEqual(a['output_sha256'],b['output_sha256']);self.assertIsNone(self.s.state()['active'])
 def test_activation_and_rollback(self):
  a=self.s.prepare('002');self.s.activate(a['id'],None,True)
  b=self.s.prepare('003');self.assertEqual(self.s.state()['active']['release'],'002')
  self.s.activate(b['id'],a['id'],True);self.assertEqual(self.s.state()['active']['release'],'003')
  self.s.activate(a['id'],b['id'],True,rollback=True);self.assertEqual(self.s.state()['active']['release'],'002')
  self.assertEqual(len(Shed(self.p/'apps',SOURCE,NODE).state()['history']),3)
 def test_explicit_activation_and_stale_pointer(self):
  a=self.s.prepare('002')
  with self.assertRaises(ValueError):self.s.activate(a['id'],None,False)
  self.s.activate(a['id'],None,True);b=self.s.prepare('003')
  with self.assertRaises(ValueError):self.s.activate(b['id'],None,True)
  self.assertEqual(self.s.state()['active']['release'],'002')
 def test_tamper_held(self):
  a=self.s.prepare('002');self.s.activate(a['id'],None,True)
  b=self.s.prepare('003');(self.s.objects/b['id']/'index.html').write_text('altered')
  with self.assertRaises(ValueError):self.s.activate(b['id'],a['id'],True)
  self.assertEqual(self.s.state()['active']['release'],'002')
  (self.s.objects/a['id']/'index.html').write_text('altered')
  with self.assertRaises(ValueError):self.s.artifact()
  self.assertEqual(self.s.state()['active']['state'],'held')
 def test_wrong_source_and_unknown_version(self):
  copy=self.p/'source';shutil.copytree(SOURCE,copy);(copy/'prior-002/build.mjs').write_text('throw Error("untrusted")')
  s=Shed(self.p/'other',copy,NODE)
  with self.assertRaisesRegex(ValueError,'Source differs'):s.prepare('002')
  with self.assertRaises(ValueError):s.prepare('999')
  self.assertIsNone(s.state()['active'])
 def test_unactivated_rollback_held(self):
  a=self.s.prepare('002');b=self.s.prepare('003');self.s.activate(a['id'],None,True)
  with self.assertRaises(ValueError):self.s.activate(b['id'],a['id'],True,rollback=True)
if __name__=='__main__':unittest.main()
