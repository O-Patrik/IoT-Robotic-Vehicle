import csv, json, time, threading, queue, copy
from http.client import HTTPConnection
from urllib.parse import urlsplit
from urllib.parse import quote
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from model import validate


def commands(p):
    validate(p)
    result=[f'B,{len(p["steps"])}']
    for i,(k,v) in enumerate(p['steps']):
        d=k-4 if k in (5,6) else k
        t=int(v) if k>=9 else int(1000*(v*p['lc']/100 if k in (1,2) else v*p['tc']/90 if k in (3,4) else v)+.5)
        result.append(f'P,{i},{d},{t}')
    return result+['GO']

class Client:
    def __init__(self,base='http://192.168.4.1'): self.base=base
    def get(self,path):
        u=urlsplit(self.base)
        conn=HTTPConnection(u.hostname,u.port or 80,timeout=1.5)
        try:
            conn.request('GET',path,headers={'Connection':'close'})
            r=conn.getresponse();body=r.read().decode(errors='replace')
            if r.status!=200:raise RuntimeError(f'HTTP {r.status} {path}: {body}')
            return body
        finally:conn.close()
    def status(self): return json.loads(self.get('/status'))
    def send(self,c):
        if self.get('/cmd?c='+quote(c,safe=',')).strip()!='OK': raise RuntimeError('Comandă neconfirmată')

class IoTWindow:
    def __init__(self,app):
        self.app=app; self.client=Client(); self.events=queue.Queue(); self.cancel=threading.Event(); self.worker=None; self.rows=[]; self.closed=False
        self.win=app.root
        self.panel=ttk.Frame(app.iot_host)
        self.panel.pack(fill='x')
        ttk.Label(self.panel,text='EXECUȚIE ROBOT • Wi-Fi Bitmi-Control',foreground='#45cbb5',font=('Segoe UI',12,'bold')).pack(anchor='w',padx=8)
        self.status=tk.StringVar(value='Deconectat');ttk.Label(self.panel,textvariable=self.status,wraplength=900).pack(anchor='w',padx=8)
        self.data=tk.StringVar(value='—');ttk.Label(self.panel,textvariable=self.data).pack(anchor='w',padx=8)
        bar=ttk.Frame(self.panel);bar.pack(fill='x')
        for text,fn in [('Monitorizare',self.monitor),('▶ Execută fizic',self.start),('■ STOP',self.stop),('Export telemetrie CSV',self.export)]:ttk.Button(bar,text=text,command=fn,style='Danger.TButton' if 'STOP' in text else 'TButton').pack(side='left',padx=3)
        self.win.after(80,self.drain)
    def launch(self,route=None):
        if self.worker and self.worker.is_alive(): return
        self.cancel.clear();self.rows=[];self.worker=threading.Thread(target=self.work,args=(route,),daemon=True);self.worker.start()
    def monitor(self): self.launch()
    def start(self):
        if self.worker and self.worker.is_alive(): messagebox.showinfo('IoT','Oprește monitorizarea înainte.',parent=self.win);return
        try: p=self.app.preset(); route=commands(p)
        except Exception as e: messagebox.showerror('Misiune',str(e),parent=self.win);return
        if messagebox.askyesno('Pornire fizică','Robotul se va mișca. Eliberează zona, verifică misiunea și închide controlul activ din browser. Continui?',parent=self.win): self.app.begin_live(copy.deepcopy(p));self.launch(route)
    def work(self,route):
        owned=False; started=False; begin=time.monotonic(); seen=False
        try:
            s=self.client.status()
            if not s['connected']: raise RuntimeError('BLE indisponibil')
            if route:
                if s['state'] not in (0,2,3,4) or s['step']!=0: raise RuntimeError('Robot ocupat sau telemetrie indisponibilă')
                owned=True
                for c in route:
                    if self.cancel.is_set(): return
                    self.client.send(c)
                started=True;begin=time.monotonic()
            self.events.put(('status','Misiune fizică pornită' if route else 'Monitorizare pasivă'))
            next_poll=0
            while not self.cancel.is_set():
                if route: self.client.send('K')
                now=time.monotonic()
                if now>=next_poll:
                    s=self.client.status();self.events.put(('data',(now-begin,s,bool(route))));next_poll=now+1.0
                    if not s['connected'] or s['state']<0: raise RuntimeError('Telemetrie pierdută')
                    if route:
                        if s['step']>0: seen=True
                        if s['state'] in (2,3): raise RuntimeError('Obstacol / timeout')
                        if s['state']==4 and (seen or now-begin>=1.5): self.events.put(('status','Misiune finalizată raportată de robot'));owned=False;return
                        if seen and s['step']==0: raise RuntimeError('Misiune întreruptă extern')
                        if not seen and now-begin>4: raise RuntimeError('Progres neconfirmat')
                self.cancel.wait(.25 if route else .2)
        except Exception as e: self.events.put(('status',str(e)))
        finally:
            if owned:
                try:self.client.send('STOP')
                except Exception: self.events.put(('status','STOP neconfirmat; watchdog R3 activ.'))
            self.events.put(('done',None))
    def stop(self):
        self.cancel.set();self.status.set('Oprire monitorizare / misiune proprie...')
    def drain(self):
        while True:
            try:k,v=self.events.get_nowait()
            except queue.Empty:break
            if k=='done':
                self.app.end_live()

            elif k=='status':self.status.set(v)
            elif k=='data':
                t,s,owned=v
                if owned:self.app.live_sample(t,s)
                self.rows.append((round(t,3),s['state'],s['distance'],s['battery'],s['step'],s['count']))
                self.data.set(f"Stare: {s['state']}  |  Pas: {s['step']}/{s['count']}\nDistanță: {s['distance'] if s['distance']>0 else '—'} cm  |  Baterie: {s['battery']/1000 if s['battery']>0 else '—'} V")
        if self.closed and not (self.worker and self.worker.is_alive()):return
        self.win.after(80,self.drain)
    def close(self):self.closed=True;self.stop()
    def export(self):
        f=filedialog.asksaveasfilename(parent=self.win,defaultextension='.csv')
        if f:
            with open(f,'w',newline='',encoding='utf-8') as out:
                w=csv.writer(out);w.writerow(['elapsed_s','state','distance_cm','battery_mv','step','count']);w.writerows(self.rows)
