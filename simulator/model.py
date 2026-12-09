import math
NAMES={0:'Pauză',1:'Înainte (cm)',2:'Înapoi (cm)',3:'Stânga (°)',4:'Dreapta (°)',5:'Înainte (s)',6:'Înapoi (s)',9:'Gheară D9',10:'Înălțime D10',11:'Direcție D11'}
LIMITS={0:30,1:400,2:400,3:360,4:360,5:30,6:30,9:180,10:180,11:180}
def validate(p):
    if not isinstance(p,dict) or not isinstance(p.get('name'),str) or not p['name'].strip(): raise ValueError('Nume invalid')
    for key in ('lc','tc'):
        if not isinstance(p.get(key),(int,float)) or not .1<=p[key]<=30: raise ValueError('Calibrare invalidă')
    steps=p.get('steps')
    if not isinstance(steps,list) or not 1<=len(steps)<=50: raise ValueError('Sunt necesari 1–50 pași')
    for k,v in steps:
        if k not in LIMITS or not isinstance(v,(int,float)) or not (0 if k>=9 else .1)<=v<=LIMITS[k] or (k>=9 and int(v)!=v): raise ValueError('Pas invalid')
    return p
class Simulation:
    def __init__(self):
        self.width,self.height=600,500
        self.obstacles=[(245,110,65,100),(245,270,65,100)]
        self.reset()
    def reset(self):
        self.x,self.y,self.theta=70.,420.,math.pi/2
        self.servos=[0.,0.,100.]; self.t=0.; self.index=0; self.elapsed=0.; self.state='Pregătit'; self.history=[]; self.route=[]; self.payload=False; self.delivered=0; self.v=self.w=0.; self.record()
    def distance(self):
        dx,dy=math.cos(self.theta),-math.sin(self.theta)
        best=200.
        for x,y,w,h in self.obstacles+[(0,0,self.width,1),(0,self.height-1,self.width,1),(0,0,1,self.height),(self.width-1,0,1,self.height)]:
            lo,hi=0.,200.
            for origin,d,a,b in ((self.x,dx,x,x+w),(self.y,dy,y,y+h)):
                if abs(d)<1e-9:
                    if not a<=origin<=b: lo,hi=1,0;break
                else:
                    u,v=sorted(((a-origin)/d,(b-origin)/d));lo=max(lo,u);hi=min(hi,v)
            if lo<=hi: best=min(best,lo)
        return max(0,best-18)
    def collision(self,x,y):
        return not(18<=x<=self.width-18 and 18<=y<=self.height-18) or any((x-max(a,min(x,a+w)))**2+(y-max(b,min(y,b+h)))**2<18**2 for a,b,w,h in self.obstacles)
    def record(self): self.history.append((self.t,self.x,self.height-self.y,math.degrees(self.theta),self.v,self.w,self.distance(),self.index+1))
    def start(self,p):
        validate(p);self.reset();self.route=[tuple(s) for s in p['steps']];self.lc=p['lc'];self.tc=p['tc'];self.state='În execuție'
    def stop(self,state='Oprit manual'):
        self.state=state;self.v=self.w=0.;self.record()
    def tick(self,dt):
        if self.state!='În execuție':return
        while dt>1e-9 and self.index<len(self.route):
            k,a=self.route[self.index];v=w=0.
            if k in (1,2): duration=a*self.lc/100;v=(1 if k==1 else -1)*100/self.lc
            elif k in (3,4): duration=a*self.tc/90;w=(1 if k==3 else -1)*math.pi/2/self.tc
            elif k in (5,6): duration=a;v=(1 if k==5 else -1)*100/self.lc
            elif k>=9: duration=abs(a-self.servos[k-9])/50+self.elapsed
            else: duration=a
            h=min(dt,max(0,duration-self.elapsed));self.v=v;self.w=math.degrees(w)
            if v>0 and self.distance()<=15:self.stop('Obstacol');return
            nx=self.x+v*math.cos(self.theta)*h;ny=self.y-v*math.sin(self.theta)*h
            if self.collision(nx,ny):self.stop('Coliziune virtuală');return
            self.x,self.y=nx,ny;self.theta+=w*h
            if k>=9:
                i=k-9;delta=a-self.servos[i];self.servos[i]+=math.copysign(min(abs(delta),50*h),delta)
            self.t+=h;self.elapsed+=h;dt-=h;self.record()
            if self.elapsed>=duration-1e-8:
                if k==9 and a>=150 and math.hypot(self.x-70,self.y-70)<45:self.payload=True
                if k==9 and a<=20 and self.payload and math.hypot(self.x-530,self.y-70)<45:self.payload=False;self.delivered+=1
                self.index+=1;self.elapsed=0.
        if self.index>=len(self.route):self.stop('Finalizat')
