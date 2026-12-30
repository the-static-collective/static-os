import unittest,copy,tempfile
from pathlib import Path
import growth as g
import audit_growth as w
import continuation as c
from audit_continuation import check_return
from register_capability import registry_for,validate_registry
class GrowthTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.prior=g.read(g.R/'evidence/growth.json');cls.arr=g.read(g.R/'fixtures/arrivals.json');cls.second=g.read(g.R/'fixtures/second-arrivals.json');cls.ret=g.read(g.R/'evidence/continuation.json')
 def test_baseline(self):
  r=w.audit(self.prior)['checks']['full'];self.assertEqual(r['independent_expected_pairs'],2);self.assertEqual(r['fixed']['final_stock_g'].get('matched-kit',0),0)
 def test_preserve_tools(self):
  r=w.audit(self.prior)['checks']['full']['grown'];self.assertEqual(r['final_stock_g']['sorting-board'],68);self.assertEqual(r['final_stock_g']['reference-gauge'],2);self.assertEqual(r['total_grams'],674)
 def test_preserve_distinct_lots(self):
  r=w.audit(self.prior)['checks']['full']['grown'];a=r['lot_provenance']['matched-kit'];self.assertEqual(a,{'tab:A':1,'tab:B':1,'tab:C':1,'tab:D':1})
 def test_no_double_allocation(self):
  q=copy.deepcopy(self.prior);q['full']['grown']['plan'][-1]='pair-A-C'
  with self.assertRaises(ValueError):w.audit(q)
 def test_bad_parent(self):
  with tempfile.TemporaryDirectory() as d:
   a=Path(d)/'copy.zip';a.write_bytes((g.R/'ancestry/Genesis-Quarry-001.zip').read_bytes()+b'bad')
   with self.assertRaises(ValueError):g.restore_parent(a,Path(d)/'extract')
 def test_stock_scarcity(self):self.assertEqual(w.audit(self.prior)['checks']['scarce_stock']['independent_expected_pairs'],1)
 def test_missing_board_or_calibration(self):
  r=w.audit(self.prior)['checks'];self.assertEqual(r['failed_board']['independent_expected_pairs'],0);self.assertEqual(r['failed_calibration']['independent_expected_pairs'],0)
 def test_time(self):self.assertEqual(w.audit(self.prior)['checks']['time_shortfall']['independent_expected_pairs'],0)
 def test_visual_similarity_not_permission(self):
  o={v['id']:v for v in self.prior['full']['evidence']['arrivals']}
  for k in 'GHI':
   self.assertEqual(o[k]['xy_mm'],[30,20]);self.assertEqual(o[k]['status'],'HOLD')
  self.assertEqual(o['F']['xy_mm'],[32,20])
 def test_wrong_gate(self):
  q=copy.deepcopy(self.prior);q['full']['fixture']['recipes'][-1]['tool_min_g']=1
  with self.assertRaises(ValueError):w.audit(q)
 def test_tampered_material(self):
  q=copy.deepcopy(self.prior);q['full']['grown']['stock_g']['reference-gauge']=70
  with self.assertRaises(ValueError):w.audit(q)
 def test_registry_tamper(self):
  reg=registry_for(self.prior);reg['operation']['minutes']=0
  with self.assertRaises(ValueError):validate_registry(self.prior,reg)
 def test_no_board_stage(self):
  r=w.audit(self.prior)['checks']['board'];self.assertEqual(r['grown']['final_stock_g'].get('matched-kit',0),0)
 def test_new_batch(self):
  r=check_return(self.prior,self.second,self.ret['retained']);self.assertEqual(r['new_pairs'],1);self.assertEqual(r['total_grams'],677)
 def test_withdrawal(self):
  r=check_return(self.prior,self.second,self.ret['withdrawn'],withdraw=True);self.assertEqual(r['new_pairs'],0)
 def test_bad_later_calibration(self):self.assertEqual(check_return(self.prior,self.second,self.ret['bad_calibration'],cal=False)['new_pairs'],0)
 def test_bad_geometry(self):
  q=copy.deepcopy(self.prior);q['full']['evidence']['arrivals'][5]['xy_mm']=[30,20]
  with self.assertRaises(ValueError):w.audit(q)
 def test_unapproved_actual(self):
  a=copy.deepcopy(self.arr);a['synthetic']=False
  with self.assertRaises(ValueError):g.run_case(a)
if __name__=='__main__':unittest.main()
