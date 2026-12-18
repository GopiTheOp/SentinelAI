import unittest
from unittest.mock import patch,MagicMock
import desk

class DeskTests(unittest.TestCase):
    def test_csv(self):
        text=(desk.root/'sample.csv').read_text()
        cases,metrics=desk.analyze(text)
        self.assertFalse(metrics)
        self.assertEqual(sum(c['alert'] for c in cases),3)
        for bad in ['<script>', 'AC-02']:
            with self.assertRaises(ValueError):
                desk.parse_csv(text.replace('AC-01',bad))
    def test_labels(self):
        cases,m=desk.analyze('')
        self.assertNotIn('label',cases[0]['row'])
        self.assertEqual(m[-1][1:5],[31,15,1,153])
    @patch('desk.urlopen')
    @patch('app.choose',side_effect=['Transfer','finish'])
    def test_summary(self,choose,request):
        request.return_value.__enter__.return_value.read.return_value=b'{"response":"Check transfer"}'
        c=desk.agent(desk.analyze('')[0][0]['row'],'Explain')
        self.assertEqual(c['answer'],'Check transfer')
        self.assertIn('Local model → Transfer',c['trace'])
