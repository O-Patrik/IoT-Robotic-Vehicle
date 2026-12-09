import math
from model import Simulation

class LiveView(Simulation):
    """Command-based pose estimate; sensor and step are received telemetry."""
    def __init__(self,p,width,height,obstacles):
        super().__init__();self.width=width;self.height=height;self.obstacles=list(obstacles);self.start(p);self.history=[];self.state='Aștept telemetrie';self.measured=float('nan');self.active=False;self.last=None;self.step=0;self.elapsed=0;self.delivered='—';self.servos=[float('nan')]*3
    def distance(self):return getattr(self,'measured',float('nan'))
    def sample(self,t,s):
        self.advance(t)
        step=s['step'];self.measured=s['distance'] if s['distance']>0 else float('nan');self.state={0:'Staționare / servo',1:'Deplasare comandată',2:'Obstacol',3:'Timeout',4:'Finalizat'}.get(s['state'],'Offline')
        if step!=self.step:self.elapsed=0
        self.step=step;self.index=max(0,step-1);self.active=s['connected'] and s['state']==1 and 1<=step<=len(self.route);self.last=max(t,self.last or t);self.record()
    def advance(self,t):
        if self.last is None:return
        dt=max(0,min(t-self.last,1.3));self.last=t;self.t=max(self.t,t);self.v=self.w=0.
        if self.active:
            k,a=self.route[self.step-1];duration=a*self.lc/100 if k in (1,2) else a*self.tc/90 if k in (3,4) else a if k in (5,6) else 0
            h=min(dt,max(0,duration-self.elapsed));self.elapsed+=h
            if h>0:
                self.v=(1 if k in (1,5) else -1)*100/self.lc if k in (1,2,5,6) else 0.;self.w=(1 if k==3 else -1)*90/self.tc if k in (3,4) else 0.
                self.x+=self.v*math.cos(self.theta)*h;self.y-=self.v*math.sin(self.theta)*h;self.theta+=math.radians(self.w)*h
        self.record()
    def finish(self):self.active=False;self.v=self.w=0.;self.record()
