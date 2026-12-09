import unittest
from live import LiveView
class LiveTest(unittest.TestCase):
    def test_motion_and_stop(self):
        a=LiveView(dict(name='test',lc=7.5,tc=1,steps=[[1,100]]),600,500,[])
        a.sample(0,dict(step=1,state=1,distance=80,connected=True));a.advance(.5)
        self.assertAlmostEqual(a.y,420-100/7.5*.5);self.assertEqual(a.distance(),80)
        a.sample(.5,dict(step=0,state=2,distance=14,connected=True));y=a.y;a.advance(1);self.assertEqual(a.y,y)
