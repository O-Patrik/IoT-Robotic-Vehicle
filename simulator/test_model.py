import unittest
from model import Simulation
class Tests(unittest.TestCase):
 def run_route(self,steps):
  s=Simulation();s.start(dict(name='test',lc=7.5,tc=1,steps=steps))
  for _ in range(10000):
   if s.state!='În execuție':break
   s.tick(.04)
  return s
 def test_demo(self):
  s=self.run_route([[1,350],[9,180],[4,90],[1,400],[1,60],[9,0]])
  self.assertEqual(s.state,'Finalizat');self.assertEqual(s.delivered,1);self.assertAlmostEqual(s.x,530,places=4)
 def test_obstacle(self):
  s=Simulation();s.obstacles=[(50,300,40,30)];s.start(dict(name='test',lc=7.5,tc=1,steps=[[1,200]]))
  for _ in range(1000):s.tick(.04)
  self.assertEqual(s.state,'Obstacol');self.assertEqual(s.v,0)
 def test_stop(self):
  s=Simulation();s.start(dict(name='test',lc=7.5,tc=1,steps=[[1,100]]));s.tick(.1);s.stop();x=s.y;s.tick(1);self.assertEqual(s.y,x)
if __name__=='__main__':unittest.main()
