import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json,csv,math,time
from tkinter.simpledialog import askinteger
from pathlib import Path
from calibration import calculate
from rounded import install
from timed_cal import TimedRun
from iot import IoTWindow
from live import LiveView
from model import Simulation,NAMES,validate
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
def now_fresh(t):return t is not None and time.monotonic()-t<1.5
BG='#101820'; PANEL='#18232d'; FG='#a8bac9'; ACC='#45cbb5'
class App:
    def __init__(self,root):
        self.root=root;root.title('BITMI / Industrial Simulator');root.geometry('1440x850');root.minsize(1100,700);root.configure(bg=BG)
        style=ttk.Style();style.theme_use('clam');style.configure('.',background=PANEL,foreground=FG,fieldbackground='#223852',font=('Segoe UI',10));style.configure('TButton',padding=7,borderwidth=0,relief='flat',background='#243440');style.configure('TEntry',borderwidth=0,relief='flat',insertcolor=FG);style.configure('TCombobox',borderwidth=0,relief='flat',arrowcolor=FG);style.configure('TPanedwindow',background=BG);style.map('TButton',background=[('active','#087e72')]);style.configure('TNotebook',background=BG);style.configure('TNotebook.Tab',padding=10)
        style.configure('TCombobox',lightcolor='#223852',darkcolor='#223852',bordercolor='#223852',background='#223852',fieldbackground='#223852',foreground=FG,arrowsize=14);style.map('TCombobox',fieldbackground=[('readonly','#223852')],foreground=[('readonly',FG)],selectbackground=[('readonly','#223852')],selectforeground=[('readonly',FG)],bordercolor=[('focus','#223852')],lightcolor=[('focus','#223852')],darkcolor=[('focus','#223852')]);style.configure('TEntry',lightcolor='#223852',darkcolor='#223852',bordercolor='#223852');style.configure('Treeview',borderwidth=0,lightcolor=PANEL,darkcolor=PANEL,bordercolor=PANEL);style.configure('Treeview.Heading',relief='flat',borderwidth=0,background='#243440');root.option_add('*TCombobox*Listbox.background','#223852');root.option_add('*TCombobox*Listbox.foreground',FG);root.option_add('*TCombobox*Listbox.selectBackground','#087e72');root.option_add('*TCombobox*Listbox.selectForeground','#b8e9df');root.option_add('*TCombobox*Listbox.borderWidth',0);root.option_add('*TCombobox*Listbox.highlightThickness',0)
        install(root,style)
        self.live=None;self.live_clock=None;self.last_sample=None;self.last_graph=0;self.graph_key=None;self.sim=Simulation();self.steps=[];self.paused=False;self.lc=tk.StringVar(value='7.5');self.tc=tk.StringVar(value='1.0');self.speed=tk.StringVar(value='4');self.name=tk.StringVar(value='Transport A – B');self.kind=tk.StringVar(value=NAMES[1]);self.amount=tk.StringVar(value='100')
        tk.Label(root,text='BITMI / INDUSTRIAL SIMULATOR',bg=BG,fg=ACC,font=('Segoe UI',22,'bold')).pack(anchor='w',padx=20,pady=(12,0));tk.Label(root,text='Model cinematic 2D  •  Transport industrial  •  Simulare offline',bg=BG,fg=FG).pack(anchor='w',padx=22,pady=(0,12))
        nav=ttk.Frame(root);nav.pack(fill='x',padx=16)
        self.nav_mode=tk.StringVar(value='Simulare')
        self.nav_buttons=[]
        for name in ('Simulare','Execuție robot'):
            b=ttk.Button(nav,text=name,command=lambda n=name:self.switch_mode(n));b.pack(side='left',padx=4);self.nav_buttons.append(b)
        ttk.Button(nav,text='Calibrare',command=self.calibrate).pack(side='right',padx=4)
        body=ttk.Frame(root);body.pack(fill='both',expand=True,padx=16,pady=8);left=ttk.Frame(body,width=340);left.pack(side='left',fill='y',padx=(0,12));right=ttk.Frame(body);right.pack(side='left',fill='both',expand=True)
        def label(t):ttk.Label(left,text=t).pack(anchor='w',padx=10,pady=(8,2))
        def entry(var):ttk.Entry(left,textvariable=var).pack(fill='x',padx=10)
        label('Denumire misiune');entry(self.name);label('Calibrare (s/metru)');entry(self.lc);label('Calibrare (s/90°)');entry(self.tc);label('Acțiune');ttk.Combobox(left,textvariable=self.kind,values=list(NAMES.values()),state='readonly').pack(fill='x',padx=10);label('Valoare (cm / grade / secunde)');entry(self.amount)
        ttk.Button(left,text='+ Adaugă pas',command=self.add).pack(fill='x',padx=10,pady=5);self.list=tk.Listbox(left,bg=BG,fg=FG,selectbackground='#087e72',height=8,width=35,borderwidth=0,highlightthickness=0,relief='flat',selectforeground='#b8e9df');self.list.pack(fill='both',expand=True,padx=10)
        for text,cmd in [('Șterge pasul selectat',self.remove),('Misiune demonstrativă A → B',self.demo),('Salvează JSON',self.save),('Importă JSON / bibliotecă V7',self.load)]:ttk.Button(left,text=text,command=cmd).pack(fill='x',padx=10,pady=2)
        label('Viteză simulare (1–20×)');entry(self.speed)
        self.iot_host=ttk.Frame(right)
        bar=ttk.Frame(right);bar.pack(fill='x');self.sim_bar=bar
        for text,cmd in [('▶ Execută',self.start),('Pauză / Continuă',self.pause),('■ STOP',self.stop),('Reset',self.reset),('Export CSV',self.export)]:ttk.Button(bar,text=text,command=cmd,style="Danger.TButton" if "STOP" in text else "TButton").pack(side='left',padx=2)
        self.status=tk.StringVar();self.status_label=ttk.Label(right,textvariable=self.status,font=('Segoe UI',10,'bold'),wraplength=900);self.status_label.pack(fill='x',pady=6)
        metrics=ttk.Frame(right);metrics.pack(fill='x',pady=(0,8));self.metrics=[]
        for i,title in enumerate(('STARE','TIMP SIMULAT','VITEZĂ','SENZOR','LIVRĂRI')):
            metrics.columnconfigure(i,weight=1);card=tk.Frame(metrics,bg='#1c3047',padx=9,pady=7);card.grid(row=0,column=i,sticky='nsew',padx=3)
            tk.Label(card,text=title,bg='#1c3047',fg='#a6b8cf',font=('Segoe UI',9)).pack(anchor='w');v=tk.StringVar(value='—');self.metrics.append(v);tk.Label(card,textvariable=v,bg='#1c3047',fg=ACC,font=('Segoe UI',13,'bold')).pack(anchor='w')
        split=ttk.Panedwindow(right,orient='horizontal');split.pack(fill='both',expand=True)
        maptab=ttk.Frame(split);plot=ttk.Frame(split);split.add(maptab,weight=5);split.add(plot,weight=5)
        ttk.Label(maptab,text='01 / HALĂ INDUSTRIALĂ',font=('Segoe UI',12,'bold')).pack(anchor='w',padx=8,pady=8)
        self.canvas=tk.Canvas(maptab,bg=BG,highlightthickness=0);self.canvas.pack(fill='both',expand=True);self.canvas.bind('<Button-1>',self.obstacle);self.canvas.bind('<Button-3>',self.place_obstacle);self.canvas.bind('<Configure>',lambda e:self.draw())
        tools=ttk.Frame(maptab);tools.pack(fill='x');ttk.Button(tools,text='■ STOP',command=self.stop,style='Danger.TButton').pack(side='right',padx=4);ttk.Button(tools,text='Dimensiuni',command=self.resize_hall).pack(side='left');ttk.Button(tools,text='Golește',command=self.clear_obstacles).pack(side='left');ttk.Button(tools,text='Rafturi',command=self.restore_obstacles).pack(side='left');ttk.Label(maptab,text='Click: adaugă / elimină • Click dreapta: dimensiuni',wraplength=360).pack(pady=5)
        ttk.Label(plot,text='02 / ANALIZĂ LIVE',font=('Segoe UI',12,'bold')).pack(anchor='w',padx=8,pady=8)
        self.fig=Figure(figsize=(5,6),facecolor=BG,layout='constrained');self.axes=self.fig.subplots(2,2);self.plot=FigureCanvasTkAgg(self.fig,master=plot);self.plot.get_tk_widget().pack(fill='both',expand=True)
        self.lines=[]
        for ax,title,xl,yl,color in zip(self.axes.flat,('Traiectorie','Viteză liniară','Orientare','Senzor virtual'),('X (cm)','Timp (s)','Timp (s)','Timp (s)'),('Y (cm)','cm/s','grade','cm'),(ACC,'#60a5fa','#c4b5fd','#fbbf24')):
            ax.set_facecolor(PANEL);ax.tick_params(colors=FG,labelsize=8);ax.grid(color='#536779',alpha=.18);ax.tick_params(length=0);ax.set_title(title,color=FG,fontsize=10);ax.set_xlabel(xl,color=FG,fontsize=8);ax.set_ylabel(yl,color=FG,fontsize=8)
            for spine in ax.spines.values():spine.set_visible(False)
            line,=ax.plot([],[],color=color,lw=1.6);self.lines.append(line)
        self.axes[0,0].set_aspect('equal',adjustable='box');self.axes[1,1].axhline(15,color='#ef4444',linestyle='--',linewidth=1,label='Prag 15 cm');self.axes[1,1].legend(fontsize=7,facecolor=PANEL,labelcolor=FG,frameon=False)
        self.plot_note=tk.StringVar(value='Date simulate • actualizare automată');ttk.Label(plot,textvariable=self.plot_note,foreground=ACC).pack(pady=5)
        self.cal_rows=[];self.iot=IoTWindow(self);self.switch_mode('Simulare');self.demo();self.loop()
    def begin_live(self,p):
        self.live=LiveView(p,self.sim.width,self.sim.height,self.sim.obstacles);self.live_clock=None;self.last_sample=None;self.paused=True
        self.plot_note.set('LIVE • poziție, orientare și viteză estimate | senzor real');self.axes[0,0].set_title('Traiectorie estimată',color=FG);self.axes[0,1].set_title('Viteză estimată',color=FG);self.axes[1,0].set_title('Orientare estimată',color=FG);self.axes[1,1].set_title('Senzor real',color=FG);self.root.lift()
    def live_sample(self,t,s):
        if self.live is not None:self.live.sample(t,s);self.live_clock=time.monotonic()-t;self.last_sample=time.monotonic()
    def end_live(self):
        if self.live is not None:self.live.finish();self.live_clock=None
    def leave_live(self):
        self.live=None;self.live_clock=None;self.plot_note.set('Date simulate • actualizare automată')
        for ax,title in zip(self.axes.flat,('Traiectorie','Viteză liniară','Orientare','Senzor virtual')):ax.set_title(title,color=FG)
    def switch_mode(self,mode):
        if self.iot.worker and self.iot.worker.is_alive() and mode=='Simulare':
            messagebox.showinfo('Execuție robot','Oprește execuția sau monitorizarea înainte de a schimba fila.');return
        if mode=='Execuție robot' and self.sim.state=='În execuție' and self.live is None:
            messagebox.showinfo('Simulare','Oprește simularea înainte de execuția fizică.');return
        self.nav_mode.set(mode)
        for b,n in zip(self.nav_buttons,('Simulare','Execuție robot')):b.configure(text=('●  ' if n==mode else '')+n)
        if mode=='Simulare':
            self.iot_host.pack_forget();self.sim_bar.pack(fill='x',before=self.status_label);self.leave_live()
        else:
            self.sim_bar.pack_forget();self.iot_host.pack(fill='x',before=self.status_label)
    def open_iot(self):self.switch_mode('Execuție robot')
    def calibrate(self):
        if hasattr(self,'iot') and self.iot.worker and self.iot.worker.is_alive():return
        if self.sim.state=='În execuție':return
        win=tk.Toplevel(self.root);win.grab_set();win.title('Calibrare experimentală');win.geometry('760x650');win.configure(bg=BG)
        ttk.Label(win,text='Calibrare experimentală',font=('Segoe UI',18,'bold'),foreground=ACC).pack(anchor='w',padx=18,pady=12)
        ttk.Label(win,text='Execută mișcarea fizică la PWM 200. Introdu durata și distanța sau unghiul măsurat.',wraplength=620).pack(anchor='w',padx=18)
        form=ttk.Frame(win);form.pack(fill='x',padx=18,pady=12)
        kind=tk.StringVar(value='Deplasare (cm)');duration=tk.StringVar(value='7.5');actual=tk.StringVar(value='');nominal=tk.StringVar(value='100')
        ttk.Combobox(form,textvariable=kind,values=['Deplasare (cm)','Rotație (°)'],state='readonly',width=18).grid(row=0,column=0,padx=3)
        for i,(label,var) in enumerate([('Durată (s)',duration),('Măsurat',actual),('Țintă',nominal)],1):
            ttk.Label(form,text=label).grid(row=0,column=i);ttk.Entry(form,textvariable=var,width=12).grid(row=1,column=i,padx=3)
        tree=ttk.Treeview(win,columns=('kind','t','a','target','error'),show='headings',height=9)
        for key,label in zip(('kind','t','a','target','error'),('Tip','Durată (s)','Măsurat','Referință','Diferență față de ref.')):tree.heading(key,text=label);tree.column(key,width=110)
        tree.pack(fill='both',expand=True,padx=18)
        result=tk.StringVar();ttk.Label(win,textvariable=result,foreground=ACC,wraplength=620).pack(pady=8)
        def refresh():
            tree.delete(*tree.get_children())
            for i,(k,t,a,n) in enumerate(self.cal_rows):tree.insert('', 'end',iid=str(i),values=('cm' if k=='linear' else 'grade',t,a,n,round(abs(n-a),3)))
            r=calculate([x[:3] for x in self.cal_rows]);result.set('   |   '.join(f'{"s/m" if k=="linear" else "s/90°"}: {v[0]:.4f} ({v[2]} teste)' for k,v in r.items()) or 'Adaugă măsurători reale.')
        def add():
            if busy():return
            try:
                k='linear' if kind.get().startswith('Deplasare') else 'angular';t,a,n=map(float,(duration.get(),actual.get(),nominal.get()))
                if not math.isfinite(n) or n<=0:raise ValueError('Țintă invalidă')
                calculate([(k,t,a)]);self.cal_rows.append((k,t,a,n));refresh()
            except ValueError as e:messagebox.showerror('Măsurătoare invalidă',str(e),parent=win)
        def apply():
            if busy():return
            if self.sim.state=='În execuție':messagebox.showwarning('Calibrare','Oprește simularea înainte.',parent=win);return
            r=calculate([x[:3] for x in self.cal_rows]);
            if any(not .1<=v[0]<=30 for v in r.values()):messagebox.showerror('Calibrare','Valoare în afara limitelor simulatorului.',parent=win);return
            if 'linear' in r:self.lc.set(f'{r["linear"][0]:.5f}')
            if 'angular' in r:self.tc.set(f'{r["angular"][0]:.5f}')
            win.destroy()
        def export():
            f=filedialog.asksaveasfilename(parent=win,defaultextension='.csv',filetypes=[('CSV','*.csv')])
            if f:
                with open(f,'w',newline='',encoding='utf-8') as out:
                    w=csv.writer(out);w.writerow(['type','duration_s','measured','target','absolute_error']);w.writerows([(*r,abs(r[2]-r[3])) for r in self.cal_rows])
        def remove():
            for i in sorted(map(int,tree.selection()),reverse=True):self.cal_rows.pop(i)
            refresh()
        buttons=ttk.Frame(win);buttons.pack(fill='x',padx=18,pady=12)
        for text,cmd in [('Adaugă test',add),('Șterge',remove),('Export CSV',export),('Aplică în simulator',apply)]:ttk.Button(buttons,text=text,command=cmd).pack(side='left',padx=3)
        timed=TimedRun();clock=tk.StringVar(value='0.00 s');direction=tk.StringVar(value='Înainte');started=[None];valid=[False];closing=[False];measured_time=[None]
        panel=ttk.Frame(win);panel.pack(fill='x',padx=18,pady=8)
        ttk.Label(panel,text='Calibrare fizică • PWM 200 • max. 30 s').pack(anchor='w')
        controls=ttk.Frame(panel);controls.pack(fill='x')
        selector=ttk.Combobox(controls,textvariable=direction,values=['Înainte','Înapoi','Stânga','Dreapta'],state='readonly',width=12);selector.pack(side='left')
        ttk.Label(controls,textvariable=clock,font=('Segoe UI',18,'bold'),foreground=ACC).pack(side='left',padx=12)
        def busy():return timed.worker and timed.worker.is_alive()
        def run():
            if busy():return
            if not messagebox.askyesno('Calibrare fizică','Eliberează zona și închide controlul din browser. Robotul va porni. Continui?',parent=win):return
            valid[0]=False;actual.set('');clock.set('Conectare…');selector.configure(state='disabled');run_btn.configure(state='disabled');timed.start(['Înainte','Înapoi','Stânga','Dreapta'].index(direction.get())+1)
        def save_timed():
            if busy() or not valid[0]:return
            try:
                k='linear' if direction.get() in ('Înainte','Înapoi') else 'angular';t=measured_time[0];a=float(actual.get());r=calculate([(k,t,a)])[k][0]
                if not .1<=r<=30:raise ValueError('Calibrare în afara limitelor .1–30 s')
                candidate=self.cal_rows+[(k,t,a,100 if k=='linear' else 90)];r=calculate([x[:3] for x in candidate])[k][0]
                if not .1<=r<=30:raise ValueError('Media calibrării în afara limitelor')
                self.cal_rows[:]=candidate;refresh();(self.lc if k=='linear' else self.tc).set(f'{r:.5f}');valid[0]=False;selector.configure(state='readonly');clock.set('Calibrare aplicată')
            except ValueError as e:messagebox.showerror('Calibrare',str(e),parent=win)
        run_btn=ttk.Button(controls,text='▶ RUN',command=run);run_btn.pack(side='left',padx=4)
        ttk.Button(controls,text='■ STOP',command=timed.stop,style='Danger.TButton').pack(side='left',padx=4)
        ttk.Button(panel,text='Aplică măsurătoarea cronometrată',command=save_timed).pack(anchor='w',pady=4)
        def close():
            closing[0]=True;timed.stop()
        def poll():
            import queue
            while True:
                try:k,v=timed.events.get_nowait()
                except queue.Empty:break
                if k=='start':started[0]=v
                else:
                    started[0]=None;t,err=v;run_btn.configure(state='normal');valid[0]=t is not None
                    if t is not None:measured_time[0]=t;duration.set(f'{t:.3f}');kind.set('Deplasare (cm)' if direction.get() in ('Înainte','Înapoi') else 'Rotație (°)');clock.set(f'{t:.2f} s • introdu măsurarea')
                    else:clock.set(err or 'Anulat');selector.configure(state='readonly')
            if started[0] is not None:clock.set(f'{time.monotonic()-started[0]:.2f} s')
            if closing[0] and not busy():win.destroy();return
            win.after(60,poll)
        win.protocol('WM_DELETE_WINDOW',close);win.after(60,poll)
        refresh()
    def preset(self):return validate(dict(name=self.name.get(),lc=float(self.lc.get()),tc=float(self.tc.get()),steps=self.steps))
    def refresh(self):
        self.list.delete(0,'end')
        for i,(k,v) in enumerate(self.steps):self.list.insert('end',f'{i+1:02}  {NAMES[k]} · {v:g}')
    def add(self):
        try:
            k=next(k for k,v in NAMES.items() if v==self.kind.get());s=[k,float(self.amount.get())];validate(dict(name='test',lc=1,tc=1,steps=self.steps+[s]));self.steps.append(s);self.refresh()
        except Exception as e:messagebox.showerror('Pas invalid',str(e))
    def remove(self):
        for i in reversed(self.list.curselection()):self.steps.pop(i)
        self.refresh()
    def demo(self):
        self.steps=[[1,350],[9,180],[4,90],[1,460-60],[1,60],[9,0]];self.refresh()
    def save(self):
        try:
            p=self.preset();f=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('JSON','*.json')]);
            if f:Path(f).write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
        except Exception as e:messagebox.showerror('Salvare',str(e))
    def load(self):
        try:
            f=filedialog.askopenfilename(filetypes=[('JSON','*.json')]);
            if not f:return
            p=json.loads(Path(f).read_text(encoding='utf-8'))
            if isinstance(p,list):
                if p and isinstance(p[0],dict):
                    from tkinter.simpledialog import askinteger
                    i=askinteger('Bibliotecă','Alege numărul misiunii:\n'+'\n'.join(f'{i+1}. {x.get("name")}' for i,x in enumerate(p)),minvalue=1,maxvalue=len(p));
                    if i is None:return
                    p=p[i-1]
                else:p=dict(name='Import V7',lc=float(self.lc.get()),tc=float(self.tc.get()),steps=p)
            validate(p);self.name.set(p['name']);self.lc.set(str(p['lc']));self.tc.set(str(p['tc']));self.steps=p['steps'];self.refresh()
        except Exception as e:messagebox.showerror('Import',str(e))
    def start(self):
        if hasattr(self,"iot") and self.iot.worker and self.iot.worker.is_alive():return
        self.leave_live()
        try:self.sim.start(self.preset());self.paused=False
        except Exception as e:messagebox.showerror('Misiune',str(e))
    def pause(self):self.paused=not self.paused
    def stop(self):
        if hasattr(self,"iot") and self.iot.worker and self.iot.worker.is_alive():self.iot.stop();return
        self.sim.stop();self.graph()
    def reset(self):
        if hasattr(self,"iot") and self.iot.worker and self.iot.worker.is_alive():return
        self.leave_live();self.sim.reset();self.paused=False
    def obstacle(self,e):
        if self.sim.state=='În execuție':return
        x=(e.x-self.ox)/self.scale;y=(e.y-self.oy)/self.scale
        for o in self.sim.obstacles[:]:
            a,b,w,h=o
            if a<=x<=a+w and b<=y<=b+h:self.sim.obstacles.remove(o);self.draw();return
        if 20<x<self.sim.width-20 and 20<y<self.sim.height-20:self.sim.obstacles.append((x-15,y-15,30,30));self.draw()
    def resize_hall(self):
        if self.sim.state=='În execuție':return
        w=askinteger('Hală','Lățime (cm)',initialvalue=self.sim.width,minvalue=600,maxvalue=1500)
        if w is None:return
        h=askinteger('Hală','Lungime (cm)',initialvalue=self.sim.height,minvalue=500,maxvalue=1500)
        if h is None:return
        self.sim.width,self.sim.height=w,h
        self.sim.obstacles=[o for o in self.sim.obstacles if o[0]+o[2]<=w and o[1]+o[3]<=h]
        self.reset();self.draw()
    def clear_obstacles(self):
        if self.sim.state!='În execuție':self.sim.obstacles.clear();self.draw()
    def restore_obstacles(self):
        if self.sim.state!='În execuție':self.sim.obstacles=[(245,110,65,100),(245,270,65,100)];self.draw()
    def place_obstacle(self,e):
        if self.sim.state=='În execuție':return
        x=(e.x-self.ox)/self.scale;y=(e.y-self.oy)/self.scale
        w=askinteger('Obstacol','Lățime (cm)',initialvalue=60,minvalue=10,maxvalue=300)
        if w is None:return
        h=askinteger('Obstacol','Lungime (cm)',initialvalue=60,minvalue=10,maxvalue=300)
        if h is None:return
        if 0<=x-w/2 and x+w/2<=self.sim.width and 0<=y-h/2 and y+h/2<=self.sim.height:
            self.sim.obstacles.append((x-w/2,y-h/2,w,h));self.draw()
    def loop(self):
        try:s=max(1,min(20,float(self.speed.get())))
        except ValueError:s=1
        if self.live is not None and self.live_clock is not None and now_fresh(self.last_sample):self.live.advance(time.monotonic()-self.live_clock)
        elif self.live is not None and self.live_clock is not None:self.live.active=False;self.live.v=self.live.w=0.;self.live.state="Telemetrie întârziată"
        if not self.paused and self.live is None:
            for _ in range(round(s)):self.sim.tick(.04)
        self.draw()
        now=time.monotonic();view=self.live or self.sim;key=(id(view.history),len(view.history),view.state,view.width,view.height)
        if key!=self.graph_key and (now-self.last_graph>=.25 or (self.live is None and self.sim.state!='În execuție')):
            self.graph();self.graph_key=key;self.last_graph=now
        self.root.after(40,self.loop)
    def draw(self):
        view=self.live or self.sim
        c=self.canvas;c.delete('all');W,H=view.width,view.height;self.scale=max(.1,min((c.winfo_width()-20)/W,(c.winfo_height()-20)/H));z=self.scale;self.ox=(c.winfo_width()-W*z)/2;self.oy=(c.winfo_height()-H*z)/2;ox,oy=self.ox,self.oy
        def coords(*a):return [v*z+(ox if i%2==0 else oy) for i,v in enumerate(a)]
        def rect(x,y,w,h,**kw):c.create_rectangle(*coords(x,y,x+w,y+h),**kw)
        rect(0,0,W,H,fill='#111c2c',outline='')
        for x in range(0,W+1,25):c.create_line(*coords(x,0,x,H),fill='#26364a')
        for y in range(0,H+1,25):c.create_line(*coords(0,y,W,y),fill='#26364a')
        for x,y,t in [(70,70,'DEPOZIT A'),(530,70,'STAȚIA B'),(70,420,'BAZĂ')]:rect(x-45,y-28,90,56,fill='#164e63',outline='');c.create_text(*coords(x,y-20),text=t,fill=FG,font=('Segoe UI',9,'bold'))
        for x,y,w,h in view.obstacles:rect(x,y,w,h,fill='#475569',outline='')
        h=view.history
        if len(h)>1:c.create_line(*coords(*[v for r in h[::max(1,len(h)//1500)] for v in (r[1],H-r[2])]),fill=ACC,width=2) if len(h[::max(1,len(h)//1500)])>1 else None
        s=view;x,y=s.x,s.y;dx,dy=math.cos(s.theta),-math.sin(s.theta);
        if math.isfinite(s.distance()):c.create_line(*coords(x,y,x+dx*(s.distance()+18),y+dy*(s.distance()+18)),fill='#fbbf24',dash=(4,4))
        def local(a,b):return (x+a*dx-b*dy,y+a*dy+b*dx)
        def poly(points,**kw):c.create_polygon(*coords(*[v for a,b in points for v in local(a,b)]),**kw)
        poly([(-15,-12),(15,-12),(15,12),(-15,12)],fill='#38bdf8',outline='')
        for a in (-10,10):
            for b in (-14,14):poly([(a-5,b-3),(a+5,b-3),(a+5,b+3),(a-5,b+3)],fill='#64748b',outline='')
        c.create_oval(*coords(x-5,y-5,x+5,y+5),fill='#fbbf24',outline='');c.create_line(*coords(x,y,x+dx*25,y+dy*25),fill=FG,width=2,arrow='last')
        if s.payload:c.create_rectangle(*coords(x-7,y-7,x+7,y+7),fill='#fbbf24')
        for var,value in zip(self.metrics,('Pauză' if self.paused and self.live is None else s.state,f'{s.t:.1f} s',f'{0 if self.paused and self.live is None else s.v:.1f} cm/s',f'{s.distance():.0f} cm' if math.isfinite(s.distance()) else "—",str(s.delivered))):var.set(value)
        self.status.set(('LIVE • estimare cinematică | ' if self.live else '')+f'X={s.x:.1f} cm  |  Y={H-s.y:.1f} cm  |  θ={math.degrees(s.theta)%360:.1f}°  |  v={s.v:.1f} cm/s\n{"Pauză" if self.paused and self.live is None else s.state}  |  t={s.t:.1f} s  |  Pas {s.step if self.live else min(s.index+1,len(s.route))}/{len(s.route)}  |  Senzor {s.distance():.0f} cm  |  Livrări {s.delivered}\nD9 / D10 / D11: '+ ' / '.join(f'{v:.0f}°' if math.isfinite(v) else '—' for v in s.servos))
    def graph(self):
        view=self.live or self.sim
        history=view.history;stride=max(1,math.ceil(len(history)/2000));h=history[::stride]
        if h and h[-1]!=history[-1]:h.append(history[-1])
        t=[r[0] for r in h]
        for ax,line,x,y in zip(self.axes.flat,self.lines,([r[1] for r in h],t,t,t),([r[2] for r in h],[r[4] for r in h],[r[3] for r in h],[r[6] for r in h])):
            line.set_data(x,y);ax.relim();ax.autoscale_view()
        self.axes[0,0].set_xlim(0,view.width);self.axes[0,0].set_ylim(0,view.height)
        self.plot.draw_idle()
    def export(self):
        if self.live is not None:
            if hasattr(self,"iot"):self.iot.export()
            return
        f=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')]);
        if f:
            with open(f,'w',newline='',encoding='utf-8') as out:w=csv.writer(out);w.writerow(['t_s','x_cm','y_cm','theta_deg','v_cm_s','omega_deg_s','distance_cm','step']);w.writerows(self.sim.history)
if __name__=='__main__':root=tk.Tk();App(root);root.mainloop()
