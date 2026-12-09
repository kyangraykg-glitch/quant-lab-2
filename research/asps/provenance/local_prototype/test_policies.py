import unittest
from policies import *
class Tests(unittest.TestCase):
 def test_risk(self):
  self.assertFalse(risk_allowed(100,99,1,1,'V5_A'))
  self.assertTrue(risk_allowed(100,98.5,1,1,'V5_B'))
  self.assertFalse(risk_allowed(100,98.49,1,1,'V5_B'))
  self.assertTrue(risk_allowed(100,101.2,1,-1,'V5_A'))
  self.assertFalse(risk_allowed(100,99,0,1,'V5_A'))
 def test_retest(self):
  self.assertEqual(penetration([99.5],[101],100,1,1),.5)
  self.assertEqual(penetration([99],[100.5],100,1,-1),.5)
  self.assertTrue(retest_allowed('retest',.5))
  self.assertFalse(retest_allowed('retest',.51))
  self.assertTrue(retest_allowed('immediate',2))
 def test_next_bar(self):
  self.assertEqual(protect_scan([(100,100.6,99.5),(100.3,100.4,99.9),(100,100,100)],100,99,101,1), (100,1,'stop'))
 def test_stop_first(self):
  self.assertEqual(protect_scan([(100,101.1,98.9),(100,100,100)],100,99,101,1),(99,0,'stop'))
 def test_gap(self):
  self.assertEqual(protect_scan([(100,100.6,99.5),(99.5,100,99),(100,100,100)],100,99,101,1),(99.5,1,'stop_gap'))
 def test_structure(self):
  self.assertEqual(protect_scan([(100,100.6,99.5),(100.3,100.4,99.9),(100,100,100)],100,99,101,1,confirmed={0:99.8}),(100,2,'time'))
 def test_no_loosen(self):
  self.assertEqual(protect_scan([(100,100.6,99.5),(100,100.2,98.9),(100,100,100)],100,99,101,1,confirmed={0:98}),(99,1,'stop'))
if __name__=='__main__': unittest.main()
