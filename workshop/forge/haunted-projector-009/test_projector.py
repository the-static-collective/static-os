import unittest,tempfile,pathlib,json,zipfile
from projector import *
class TestProjector(unittest.TestCase):
 def setUp(self):self.t=tempfile.TemporaryDirectory();self.root=P(self.t.name)
 def tearDown(self):self.t.cleanup()
 def test_queue_refuses_untyped_and_wrong_manifest(self):
  s=Studio(self.root/'studio');p={'schema':'static.projector.screening-job/v1','project':'proof','generation':0,'source_manifest_sha256':sha(canonical({'x':1}))}
  r=s.submit(p,True);self.assertEqual(r['execution'],'NONE')
  with self.assertRaises(ValueError):s.submit({**p,'command':'arbitrary shell'},True)
  with self.assertRaises(ValueError):s.run(r['id'],{'x':2},lambda:self.fail('render called'),True)
 def test_path_traversal(self):
  q=self.root/'bad.zip'
  with zipfile.ZipFile(q,'x') as z:z.writestr('manifest.json','{}');z.writestr('../escape.mp4',b'abc');z.writestr('gen-000.json','{}')
  with self.assertRaises(ValueError):restore_screenings(q,self.root/'dest',True)
 def test_modified_payload_refused(self):
  q=self.root/'bad.zip'
  m={'schema':SCREEN,'project':'the-window-remembers','authority':'NONE','files':{'gen-000.mp4':'0'*64,'gen-000.json':'0'*64}}
  with zipfile.ZipFile(q,'x') as z:z.writestr('manifest.json',json.dumps(m));z.writestr('gen-000.mp4',b'fake');z.writestr('gen-000.json','{}')
  with self.assertRaises(ValueError):restore_screenings(q,self.root/'dest',True)
 def test_field_bound(self):
  q=self.root/'field.json';q.write_text(json.dumps({'schema':'static.projector.field/v1','frames':1440,'fps':24,'visualSamples':[.5]*1440}))
  with self.assertRaises(ValueError):field_file(q)
if __name__=='__main__':unittest.main()
