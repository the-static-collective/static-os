import unittest,copy,json
from quarry import *
from witness import check
class Genesis(unittest.TestCase):
 def setUp(self):self.g=read(R/'garage.json')
 def run_case(self,g,route):
  p=compile_garage(g);self.assertEqual(p['selected'],route);check(g,p);return p
 def alter(self,g,i,**changes):next(x for x in g['lots'] if x['id']==i).update(changes)
 def test_clean(self):self.run_case(self.g,'wood-reuse')
 def test_wood_missing(self):
  g=self.g;g['lots']=[l for l in g['lots'] if l['id']!='wood'];self.run_case(g,'hdpe-reuse')
 def test_scarcity(self):
  g=self.g;g['lots']=[l for l in g['lots'] if l['id'] not in ('wood','hdpe')];p=self.run_case(g,'card-fallback');self.assertEqual(check(g,p)['card-fallback']['waste_grams'],4)
 def test_unidentified(self):
  for b in ('wood','hdpe','paper'):self.alter(self.g,b,identity='unknown')
  p=self.run_case(self.g,None);self.assertIn('STOP_UNKNOWN_CHEMICAL',p['custody']['paper']['assessment']['reason_codes'])
 def test_missing_permission(self):
  self.alter(self.g,'clips',permission=False);p=self.run_case(self.g,None);self.assertIn('NO_SCOPED_AUTHORITY_REVIEW',p['custody']['clips']['assessment']['reason_codes'])
 def test_incompatible_clips(self):
  self.alter(self.g,'clips',dimensions_mm=[40,8,4]);self.run_case(self.g,None)
 def test_resource_shortfall(self):
  self.alter(self.g,'paper',grams=1);self.run_case(self.g,None)
 def test_failed_inspection(self):
  self.alter(self.g,'clips',inspection='hold');self.run_case(self.g,None);self.assertEqual(inspection(pgm(120,80,True))['status'],'HOLD_FAILED_INSPECTION')
 def test_time_shortfall(self):
  self.g['energy_minutes']=2;self.run_case(self.g,None)
 def test_witness_refuses_mutation(self):
  p=compile_garage(self.g);p['alternatives'][0]['receipt']['remaining_stock']['allocated:wood']+=1
  with self.assertRaises(ValueError):check(self.g,p)
 def test_reversed_order(self):
  p=compile_garage(self.g);p['alternatives'][0]['receipt']['plan'].reverse()
  with self.assertRaises(ValueError):check(self.g,p)
 def test_unknown_unused(self):
  p=self.run_case(self.g,'wood-reuse')
  for a in p['alternatives']:
   self.assertEqual(a['receipt']['remaining_stock']['lot:unknown'],90)
 def test_no_physical_intake(self):
  self.g['synthetic']=False
  with self.assertRaises(ValueError):compile_garage(self.g)
if __name__=='__main__':unittest.main()
