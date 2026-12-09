import unittest
from iot import commands
class IoTTests(unittest.TestCase):
    def test_protocol(self):
        self.assertEqual(commands(dict(name='test',lc=7.5,tc=1,steps=[[1,100],[4,90],[5,2],[9,180]])),['B,4','P,0,1,7500','P,1,4,1000','P,2,1,2000','P,3,9,180','GO'])
    def test_invalid(self):
        with self.assertRaises(ValueError):commands(dict(name='test',lc=7.5,tc=1,steps=[[9,181]]))
