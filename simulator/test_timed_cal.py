import unittest
from timed_cal import TimedRun
class Fake:
    def __init__(self):self.sent=[];self.n=0
    def status(self):
        self.n+=1
        if self.n==2:self.run.stop()
        return dict(connected=True,state=0 if self.n==1 else 1,step=0 if self.n==1 else 1)
    def send(self,c):self.sent.append(c)
class TimedTests(unittest.TestCase):
    def test_mission_stop(self):
        f=Fake();r=TimedRun(f);f.run=r;r.run(4)
        self.assertEqual(f.sent[:3],['B,1','P,0,4,30000','GO']);self.assertIn('K',f.sent);self.assertEqual(f.sent[-1],'STOP')
        self.assertEqual(r.events.get()[0],'start');k,(t,e)=r.events.get();self.assertEqual(k,'done');self.assertIsNone(e);self.assertGreater(t,0)
