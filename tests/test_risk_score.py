import unittest
from scripts.risk_score import score
class RiskScore(unittest.TestCase):
    def test_explicit_scale(self):
        self.assertEqual(score(3,4,[1,2,3],[1,2,3,4]),12)
    def test_missing(self):
        self.assertIsNone(score(None,2,[1,2],[1,2]))
    def test_invalid(self):
        for p,i,ps,ins in [(True,1,[1],[1]),(2,1,[1],[1]),(1,1,[],[1]),(None,3,[1],[1]),(1,1,[1,1],[1])]:
            with self.assertRaises(ValueError): score(p,i,ps,ins)
