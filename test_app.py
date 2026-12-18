import unittest
from unittest.mock import patch
from app import samples,train,investigate,evaluate

class Tests(unittest.TestCase):
    def setUp(self):
        self.model=train(list(samples(17,1000)))
        self.row=dict(account='DEMO',flags=[0,0,0,0],failures=4,success=True)
    def test_threshold(self):
        for count,success,expected in [(3,True,False),(4,True,True),(5,False,False)]:
            self.assertEqual(investigate(dict(self.row,failures=count,success=success),self.model)['alert'],expected)
    def test_ml_only(self):
        self.assertTrue(investigate(dict(self.row,flags=[1]*4,failures=0),self.model)['alert'])
    @patch('app.choose',side_effect=['Context','finish'])
    def test_coverage(self,mock):
        case=investigate(self.row,self.model,'mock')
        self.assertEqual(case['trace'][-1],'Coverage check → Authentication')
    @patch('app.choose',side_effect=TimeoutError)
    def test_fallback(self,mock):
        self.assertTrue(investigate(self.row,self.model,'mock')['notes'])
    def test_counts(self):
        rows=list(samples(29,200))
        result=evaluate(rows,[investigate(r,self.model) for r in rows])
        self.assertEqual(result[-1][1:5],[31,15,1,153])
