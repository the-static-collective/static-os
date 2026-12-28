import unittest,tempfile,pathlib,json,zipfile,io,sys,subprocess,os
from recording import *
class TestRoom(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.room=Room(P(self.tmp.name)/'room')
 def tearDown(self):self.tmp.cleanup()
 def params(self):return {'schema':'static.recording.dream/v1','caption':'Original miniature','seed':4,'lm_seed':8,'duration':10,'bpm':96,'keyscale':'C major','steps':8,'wall_seconds':60,'rss_mib':128}
 def test_typed(self):
  p=self.params();self.assertEqual(valid(p),p)
  for k,v in [('duration',999),('rss_mib',0),('steps',999),('keyscale','unknown')]:
   with self.assertRaises(ValueError):valid({**p,k:v})
  with self.assertRaises(ValueError):valid({**p,'shell':'not accepted'})
 def test_no_custody(self):
  j=self.room.submit(self.params(),True)['id'];s=self.room.run(j,True);self.assertEqual(s['state'],'HOLD_CUSTODY');self.assertFalse('meters' in s)
 def test_cancel(self):
  j=self.room.submit(self.params(),True)['id'];self.assertEqual(self.room.cancel(j)['state'],'CANCELLED')
  with self.assertRaises(ValueError):self.room.run(j,True)
 def test_unknown(self):
  j=self.room.submit(self.params(),True)['id'];s=self.room.job(j);s['state']='PLANNING';self.room.save(j,s);self.assertEqual(self.room.reconcile(j,True)['state'],'HOLD_UNKNOWN')
 def test_network(self):
  r=subprocess.run([sys.executable,'-c','import socket; socket.socket()'],preexec_fn=network_denial,capture_output=True);self.assertNotEqual(r.returncode,0);self.assertIn(b'Operation not permitted',r.stderr)
 def test_recorded_symbolic_mix(self):
  score={'schema':'haunted-phonograph/resolved-performance/v1','tempoBpm':96,'ppq':480,'events':[{'tick':0,'durationTicks':240,'note':62,'velocity':80}]}
  b=synth_score(score);tracks=[{'id':'play','kind':'PLAY_SYMBOLIC','asset':'play.wav','offset_frames':0,'gain_milli':500,'muted':False},{'id':'rec','kind':'PLAY_RECORDING','asset':'recording.wav','offset_frames':120,'gain_milli':400,'muted':False}]
  m,f,r=new_session('Synthetic test',tracks,{'play.wav':b,'play-score.json':canonical(score),'recording.wav':b},{'synthetic':True})
  z=P(self.tmp.name)/'work.zip';self.assertEqual(export_session(m,f,z),r)
  restored=restore_session(z,self.room,True);self.assertEqual(restored,r)
  arr=[dict(x) for x in tracks];arr[0]['muted']=True;s=arrange_session(self.room,r['session_sha256'],arr,True);self.assertNotEqual(s['mix']['sha256'],r['mix']['sha256']);self.assertEqual(load_session(self.room,r['session_sha256'])[2],r)
  # Independent mix verification rejects rehashed changed mix, and score-to-stem mismatch.
  altered=dict(f);altered['mix.wav']=b
  with self.assertRaises(ValueError):session_check(m,altered)
  altered=dict(f);score['events'][0]['note']=65;altered['play-score.json']=canonical(score);mm={**m,'assets':{**m['assets'],'play-score.json':sha(altered['play-score.json'])}}
  with self.assertRaises(ValueError):session_check(mm,altered)
 def test_traversal(self):
  z=P(self.tmp.name)/'bad.zip'
  with zipfile.ZipFile(z,'x') as f:
   f.writestr('manifest.json','{}');f.writestr('session.json','{}');f.writestr('../evil.wav',b'no')
  with self.assertRaises(ValueError):restore_session(z,self.room,True)
if __name__=='__main__':unittest.main()
