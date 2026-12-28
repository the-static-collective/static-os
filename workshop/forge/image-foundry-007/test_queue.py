import tempfile,pathlib,unittest,subprocess,sys,json
from image_foundry import Store,validate,SCHEMA,MODEL_ID,network_denial,witness
P=pathlib.Path
def spec(**kw):
 return dict(schema=SCHEMA,prompt='A fictional wooden moon',seed=42,width=256,height=256,steps=6,model=MODEL_ID,threads=4,wall_seconds=60,rss_mib=1024,**kw)
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.s=Store(P(self.tmp.name)/'home')
 def tearDown(self):self.tmp.cleanup()
 def test_typed(self):
  d=spec();validate(d)
  for change in ({'width':257},{'threads':0},{'seed':-1},{'model':'unapproved'},{'extra':'shell'}):
   with self.assertRaises(ValueError):validate({**d,**change})
 def test_queue_cancellation(self):
  q=self.s.submit(spec(),True);self.assertEqual(q['execution'],'NONE');self.assertEqual(self.s.cancel(q['id'])['state'],'CANCELLED')
  with self.assertRaises(ValueError):self.s.run(q['id'],True)
 def test_held_engine(self):
  q=self.s.submit(spec(),True);self.assertEqual(self.s.run(q['id'],True)['state'],'HOLD_ENGINE')
  with self.assertRaises(ValueError):self.s.run(q['id'],True)
 def test_interrupted_work(self):
  q=self.s.submit(spec(),True);self.s.update(q['id'],'RUNNING','fixture interrupted')
  self.assertEqual(self.s.reconcile(q['id'],True)['state'],'HOLD_UNKNOWN')
 def test_network(self):
  cp=subprocess.run([sys.executable,'-B','-c','import socket,errno\ntry: socket.socket(); raise SystemExit(5)\nexcept OSError as e: raise SystemExit(0 if e.errno==errno.EPERM else 6)'],preexec_fn=network_denial)
  self.assertEqual(cp.returncode,0)
if __name__=='__main__':unittest.main(verbosity=2)
