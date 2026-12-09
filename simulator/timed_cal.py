import time,threading,queue
from iot import Client

class TimedRun:
    def __init__(self,client=None):
        self.client=client or Client();self.cancel=threading.Event();self.events=queue.Queue();self.worker=None
    def start(self,d):
        if self.worker and self.worker.is_alive():return
        self.cancel.clear();self.worker=threading.Thread(target=self.run,args=(d,),daemon=True);self.worker.start()
    def stop(self):self.cancel.set()
    def run(self,d):
        owned=False;begin=None;elapsed=None;error=None
        try:
            s=self.client.status()
            if not s['connected'] or s['state'] not in (0,2,3,4) or s['step']!=0:raise RuntimeError('Robot indisponibil sau ocupat')
            if self.cancel.is_set():return
            if d not in (1,2,3,4):raise ValueError('Direcție invalidă')
            owned=True
            for cmd in ('B,1',f'P,0,{d},30000','GO'):
                if self.cancel.is_set():return
                self.client.send(cmd)
            begin=time.monotonic();self.events.put(('start',begin));next_poll=begin+.8;seen=False
            while not self.cancel.is_set():
                now=time.monotonic()
                if now-begin>=30:raise RuntimeError('Limită 30 s; test anulat')
                self.client.send('K')
                if now>=next_poll:
                    s=self.client.status();next_poll=now+.8
                    if not s['connected'] or s['state'] in (-1,2,3,4):raise RuntimeError('Mișcare întreruptă / obstacol / timeout')
                    if s['state']==1 and s['step']==1:seen=True
                    elif seen or now-begin>=3:raise RuntimeError('Mișcare neconfirmată')
                self.cancel.wait(.15)
            if not seen:raise RuntimeError('Mișcare neconfirmată; repetă testul')
            elapsed=time.monotonic()-begin
        except Exception as e:error=str(e)
        finally:
            if owned:
                try:self.client.send('STOP')
                except Exception:error='STOP neconfirmat; watchdog activ. Nu folosi măsurătoarea.'
            self.events.put(('done',(elapsed if not error else None,error)))
