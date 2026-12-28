import os,pathlib,shutil,tempfile,unittest
from room_shed import Rooms
P=pathlib.Path
SOURCE=P(os.environ.get('ROOM_SOURCE','/opt/static-os/source/workshop/offline'))
NODE=P(os.environ.get('ROOM_NODE',shutil.which('node') or '/usr/local/bin/node'))
class RoomsGate(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();p=P(self.t.name)
  self.r=Rooms(p/'shed',SOURCE,p/'memory',p/'archive.sqlite3',p/'fleet.db',node=NODE)
 def tearDown(self):self.r.close();self.t.cleanup()
 def test_all_native_proofs_no_activation(self):
  for app in self.r.apps:
   b=self.r.prepare(app,True);self.assertEqual(self.r.read()['active'],{});self.assertEqual(self.r.check(b['id'],app)['proof']['app'],app)
  self.assertEqual(len(list(self.r.objects.iterdir())),3)
 def test_no_automatic_action(self):
  with self.assertRaises(ValueError):self.r.prepare('first-light',False)
  with self.assertRaises(ValueError):self.r.prepare('unknown',True)
  self.assertEqual(self.r.read()['active'],{})
 def test_cross_app_stale_and_tamper(self):
  a=self.r.prepare('first-light',True);b=self.r.prepare('folder-check',True)
  with self.assertRaises(ValueError):self.r.activate('research',a['id'],None,True)
  with self.assertRaises(ValueError):self.r.activate('folder-check',b['id'],'stale',True)
  (self.r.objects/a['id']/'room_runtime.py').write_text('changed')
  with self.assertRaises(ValueError):self.r.activate('first-light',a['id'],None,True)
  self.assertEqual(self.r.read()['active'],{})
if __name__=='__main__':unittest.main()
