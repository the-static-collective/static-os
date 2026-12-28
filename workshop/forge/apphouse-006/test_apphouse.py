import unittest,tempfile,pathlib,json,threading,http.server,base64,sys
from apphouse import Apphouse,sha,tower_ready
P=pathlib.Path
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=P(self.tmp.name);self.a=Apphouse(self.root/'home',platform='desktop')
 def tearDown(self):self.tmp.cleanup()
 def test_checked_lifecycle(self):
  a=self.a
  p=a.prepare('windowseed','002',True);self.assertIsNone(p['active_unchanged'])
  self.assertEqual(a.read()['active'],{});a.activate('windowseed',p['id'],None,True)
  q=a.prepare('windowseed','003',True,rebuild=True);self.assertEqual(q['active_unchanged'],p['id'])
  with self.assertRaises(ValueError):a.activate('windowseed',q['id'],None,True)
  a.activate('windowseed',q['id'],p['id'],True);a.activate('windowseed',p['id'],q['id'],True,True)
  self.assertEqual(Apphouse(a.home,platform='desktop').read()['active']['windowseed'],p['id'])
  with self.assertRaises(ValueError):a.activate('windowseed',q['id'],p['id'],False)
  (a.objects/p['id']/'index.html').write_bytes(b'altered')
  with self.assertRaises(ValueError):a.artifact('windowseed','/')
 def test_registration(self):
  f=self.root/'fictional.cmd';f.write_text('echo fixture')
  with self.assertRaises(ValueError):self.a.register('toaster',str(f),False)
  r=self.a.register('toaster',str(f),True);self.assertEqual(r['sha256'],sha(f.read_bytes()))
  f.write_text('different')
  with self.assertRaisesRegex(ValueError,'Launcher changed'):self.a.open_registered('toaster',True)
 def test_work_copy(self):
  raw=b'{"synthetic":true}';encoded=base64.b64encode(raw).decode()
  with self.assertRaises(ValueError):self.a.save_work('windowseed','../unsafe',encoded,True)
  with self.assertRaises(ValueError):self.a.save_work('windowseed','note.json',encoded,False)
  r=self.a.save_work('windowseed','note.json',encoded,True)
  self.assertEqual(base64.b64decode(self.a.work_file('windowseed',r['sha256'],'note.json')),raw)
  self.assertEqual(self.a.read()['active'],{})
 def test_tower_registry(self):
  class Handler(http.server.BaseHTTPRequestHandler):
   def log_message(self,*args):pass
   def do_GET(self):
    if self.path!='/state?summary=1' or self.headers.get('X-Station-Control')!='synthetic-test-key':self.send_error(403);return
    self.send_response(200);self.end_headers();self.wfile.write(b'{"running":true}')
  s=http.server.HTTPServer(('127.0.0.1',0),Handler);th=threading.Thread(target=s.serve_forever,daemon=True);th.start()
  try:
   path=self.root/'active';path.mkdir()
   (path/'station-one.json').write_text(json.dumps({'port':s.server_port,'token':'wrong'}))
   self.assertIsNone(tower_ready(path))
   (path/'station-one.json').write_text(json.dumps({'port':s.server_port,'token':'synthetic-test-key'}))
   r=tower_ready(path);self.assertEqual(r['station'],'station-one');self.assertNotIn('token',r)
  finally:s.shutdown();s.server_close()
 def test_android_no_desktop_capability(self):
  a=Apphouse(self.root/'android',platform='android');r=a.status();self.assertEqual(r['apps']['toaster']['kind'],'desktop-only')
  with self.assertRaises(ValueError):a.dispatch({'op':'prepare','app':'toaster','release':'anything','confirm':True})
  with self.assertRaises(ValueError):a.dispatch({'op':'prepare','app':'windowseed','release':'003','confirm':True})
if __name__=='__main__':unittest.main(verbosity=2)
