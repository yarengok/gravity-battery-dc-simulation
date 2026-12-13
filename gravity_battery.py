"""Gravity Battery | Electromechanical Energy Conversion
Run with Python 3: python gravity_battery.py
Standard library only (Tkinter). Educational constant-speed model, not a hardware controller.
Reference: Fitzgerald & Kingsley's Electric Machinery, 7th ed., problems 7.5–7.8.
"""
import math
import time
import tkinter as tk
from tkinter import ttk
from collections import deque

BG='#eae8e3'; PANEL='#faf9f6'; INNER='#eeece7'; BORDER='#c7c4bc'
FG='#282925'; MUTED='#63635c'; CHARGE='#9b593a'; GREEN='#4d6945'; AMBER='#936d26'; RED='#a3332c'
G=9.81; RA=.095; RATED_V=250.; RATED_I=140.; RATED_RPM=1500.; RATED_P=35000.
RADIUS=.2; GEAR=60.; GEAR_EFF=.95; FIELD_R=50.; CONVERTER_EFF=.96; TRANSFORMER_EFF=.98


def machine(mass, speed, field, mode, transformer=True):
    """Positive magnitudes; mode sets energy flow. Constant speed, fixed gear.
    Linear no-load curve of Problem 7.7: 150 V/A at 1500 rpm.
    Field resistance and transfer efficiencies are illustrative assumptions.
    """
    omega=speed/RADIUS*GEAR
    rpm=omega*60/(2*math.pi)
    k=150*field/(RATED_RPM*2*math.pi/60)
    emf=k*omega
    pgrav=mass*G*speed
    drum_torque=mass*G*RADIUS
    torque=drum_torque/GEAR*(1/GEAR_EFF if mode=='charge' else GEAR_EFF)
    current=torque/k
    voltage=emf+current*RA if mode=='charge' else emf-current*RA
    arm_power=voltage*current
    field_power=FIELD_R*field**2
    path_eff=CONVERTER_EFF*(TRANSFORMER_EFF if transformer else 1.)
    # Field supply is accounted for at the system boundary in both directions.
    net=(arm_power+field_power)/path_eff if mode=='charge' else arm_power*path_eff-field_power/path_eff
    mech_power=torque*omega
    loss=net-pgrav if mode=='charge' else pgrav-net
    limits=[]
    if rpm>RATED_RPM+1e-6: limits.append('Speed exceeds 1500 rpm')
    if current>RATED_I+1e-6: limits.append('Armature current exceeds 140 A')
    if voltage>RATED_V+1e-6: limits.append('Terminal voltage exceeds 250 V')
    if voltage<=0: limits.append('Non-positive terminal voltage')
    if mech_power>RATED_P+1e-6 or arm_power>RATED_P+1e-6: limits.append('Machine power exceeds 35 kW')
    if mode=='discharge' and net<=0: limits.append('No positive net electrical output')
    return dict(rpm=rpm,emf=emf,torque=torque,current=current,voltage=voltage,net=net,
                pgrav=pgrav,loss=loss,copper=current**2*RA,field_power=field_power,limits=limits)


class App:
    def __init__(self,root):
        self.root=root; root.title('Gravity Battery Simulation'); root.configure(bg=BG)
        root.geometry('1240x820'); root.minsize(1100,740)
        style=ttk.Style(root); style.theme_use('clam')
        style.configure('TCombobox',fieldbackground=INNER,background=INNER,foreground=FG,arrowcolor=FG)
        style.map('TCombobox',fieldbackground=[('readonly',INNER)],foreground=[('readonly',FG)],selectbackground=[('readonly',INNER)],selectforeground=[('readonly',FG)])
        root.option_add('*Listbox.selectBackground', '#d7d1c5'); root.option_add('*Listbox.selectForeground', FG)
        self.mass=tk.StringVar(value='3000'); self.height=tk.StringVar(value='30')
        self.speed=tk.DoubleVar(value=.5); self.field=tk.DoubleVar(value=1.67)
        self.transformer=tk.BooleanVar(value=True); self.rate=tk.StringVar(value='5x')
        self.m=3000.; self.H=30.; self.h=0.; self.t=0.; self.ein=0.; self.eout=0.; self.loss=0.
        self.running=False; self.external=False; self.mode='charge'; self.history=deque(maxlen=700); self.last=time.monotonic()
        self.last_sample=-1.; self.status='READY  |  Start charging or set the weight at the top.'
        self.metrics={}; self.entries=[]
        self._mass_job=None
        self.build(); self.mass.trace_add('write',self.schedule_mass); self.refresh(); self.root.after(45,self.tick)

    def label(self,parent,text='',size=10,color=FG,bold=False,**kw):
        return tk.Label(parent,text=text,font=('Segoe UI',size,'bold' if bold else 'normal'),fg=color,bg=kw.pop('bg',PANEL),**kw)
    def panel(self,parent): return tk.Frame(parent,bg=PANEL,highlightbackground=BORDER,highlightthickness=1)
    def button(self,parent,text,command,color=INNER,fg=FG):
        return tk.Button(parent,text=text,command=command,bg=color,fg=fg,activebackground=BORDER,activeforeground=FG,
                         relief='solid',bd=1,pady=5,font=('Segoe UI',10),cursor='hand2',highlightthickness=0)
    def build(self):
        head=tk.Frame(self.root,bg=BG); head.pack(fill='x',padx=18,pady=(14,10))
        self.label(head,'Gravity Battery Simulation',21,FG,True,bg=BG).pack(side='left')
        self.label(head,'Irem TEZCAN  ·  Yaren GÖK',11,FG,bg=BG).pack(side='right',pady=8)
        self.status_label=self.label(self.root,'',10,MUTED,bg=BG,anchor='w'); self.status_label.pack(side='bottom',fill='x',padx=20,pady=(0,8))
        body=tk.Frame(self.root,bg=BG); body.pack(fill='both',expand=True,padx=18,pady=(0,12))
        body.grid_columnconfigure(0,weight=0,minsize=268); body.grid_columnconfigure(1,weight=1,minsize=360); body.grid_columnconfigure(2,weight=1,minsize=310)
        body.grid_rowconfigure(0,weight=3); body.grid_rowconfigure(1,weight=2)
        bottom=self.panel(body); bottom.grid(row=0,column=2,rowspan=2,sticky='nsew')
        center=self.panel(body); center.grid(row=0,column=1,sticky='nsew',padx=(0,9),pady=(0,9))
        right=self.panel(body); right.grid(row=1,column=1,sticky='nsew',padx=(0,9))
        left=self.panel(body); left.grid(row=0,column=0,rowspan=2,sticky='nsew',padx=(0,9))
        self.label(left,'System inputs',12,FG,True).pack(anchor='w',padx=13,pady=(14,10))
        for label,var,unit in [('Mass',self.mass,'kg'),('Shaft height',self.height,'m')]:
            f=tk.Frame(left,bg=PANEL); f.pack(fill='x',padx=13,pady=4)
            self.label(f,label,10,MUTED).pack(side='left')
            self.label(f,unit,9,MUTED).pack(side='right')
            e=tk.Entry(f,textvariable=var,width=9,bg=INNER,fg=FG,insertbackground=FG,selectbackground='#d7d1c5',selectforeground=FG,relief='solid',bd=1,font=('Segoe UI',11),justify='center'); e.pack(side='right',padx=7,ipady=4); self.entries.append(e)
            if var is self.mass:
                e.bind('<Return>', lambda event:self.commit_mass()); e.bind('<FocusOut>', lambda event:self.commit_mass())
        self.button(left,'Apply height / reset',self.apply).pack(fill='x',padx=13,pady=(7,12))
        for label,var,lo,hi,res,unit in [('Weight speed',self.speed,.1,.52,.01,'m/s'),('Field current  Ie',self.field,.5,1.67,.01,'A')]:
            f=tk.Frame(left,bg=PANEL); f.pack(fill='x',padx=13,pady=(4,0))
            self.label(f,label,10,MUTED).pack(side='left'); value=self.label(f,'',10,FG,True); value.pack(side='right')
            def change(*_,v=var,vl=value,u=unit): vl.config(text=f'{v.get():.2f} {u}')
            var.trace_add('write',change); change()
            tk.Scale(left,variable=var,from_=lo,to=hi,resolution=res,orient='horizontal',showvalue=False,bg=PANEL,fg=FG,troughcolor=INNER,activebackground=CHARGE,highlightthickness=0,bd=0,sliderlength=18).pack(fill='x',padx=11)
        tk.Checkbutton(left,text='Include AC transformer',variable=self.transformer,bg=PANEL,fg=FG,activebackground=PANEL,activeforeground=FG,selectcolor=INNER,font=('Segoe UI',10),command=self.refresh).pack(anchor='w',padx=11,pady=(8,7))
        f=tk.Frame(left,bg=PANEL); f.pack(fill='x',padx=13,pady=(3,8))
        self.label(f,'Simulation speed',10,MUTED).pack(side='left'); ttk.Combobox(f,textvariable=self.rate,values=['1x','2x','5x','10x'],state='readonly',width=5).pack(side='right')
        tk.Frame(left,bg=BORDER,height=1).pack(fill='x',padx=13,pady=6)
        self.label(left,'Operation',12,FG,True).pack(anchor='w',padx=13,pady=(6,6))
        self.button(left,'Charge (motor)',lambda:self.start('charge'),CHARGE,'#ffffff').pack(fill='x',padx=13,pady=4)
        self.button(left,'Discharge (generator)',lambda:self.start('discharge'),GREEN,'#ffffff').pack(fill='x',padx=13,pady=4)
        f=tk.Frame(left,bg=PANEL); f.pack(fill='x',padx=13,pady=4)
        self.button(f,'Pause',self.pause).pack(side='left',fill='x',expand=True,padx=(0,3)); self.button(f,'Set full',self.full).pack(side='left',fill='x',expand=True,padx=(3,0))
        self.label(left,'Reference machine',9,MUTED,True).pack(anchor='w',padx=13,pady=(12,3))
        self.label(left,'35 kW  /  250 V  /  1500 rpm\nRa = 0.095 Ω  /  140 A limit\n60:1 gearbox  /  0.20 m drum',9,MUTED,justify='left').pack(anchor='w',padx=13)
        self.button(left,'Model & assumptions',self.about).pack(fill='x',padx=13,pady=(8,10))
        self.label(center,'Storage shaft',12,FG,True).pack(anchor='w',padx=13,pady=(12,4))
        self.shaft=tk.Canvas(center,bg=PANEL,highlightthickness=0,height=220); self.shaft.pack(fill='both',expand=True,padx=10,pady=(0,8))
        self.label(right,'Machine measurements',12,FG,True).pack(anchor='w',padx=13,pady=(12,7))
        grid=tk.Frame(right,bg=PANEL); grid.pack(fill='both',expand=True,padx=10,pady=(0,10)); grid.grid_columnconfigure(0,weight=1); grid.grid_columnconfigure(1,weight=1)
        for i,(key,title,unit,color) in enumerate([('net','Grid power','kW',GREEN),('voltage','Terminal voltage','V',FG),('current','Armature current','A',FG),('rpm','Machine speed','rpm',FG),('emf','Induced EMF','V',FG),('torque','Machine torque','Nm',FG),('copper','Copper loss','W',AMBER),('eff','Mode efficiency','%',GREEN)]):
            r,c=divmod(i,2); grid.grid_rowconfigure(r,weight=1)
            box=tk.Frame(grid,bg=PANEL); box.grid(row=r,column=c,sticky='nsew',padx=3,pady=3)
            self.label(box,title,9,MUTED,bg=PANEL).pack(anchor='w',padx=8,pady=(2,0))
            f=tk.Frame(box,bg=PANEL); f.pack(anchor='w',padx=8,pady=(0,5)); val=self.label(f,'—',14,color,True,bg=PANEL); val.pack(side='left'); self.label(f,unit,9,MUTED,bg=PANEL).pack(side='left',padx=(4,0),pady=(5,0)); self.metrics[key]=val
        bar=tk.Frame(bottom,bg=PANEL); bar.pack(fill='x',padx=13,pady=(12,4))
        self.label(bar,'Measurements over time',12,FG,True).pack(side='left')
        self.time_label=self.label(bar,'0.0 s',9,MUTED); self.time_label.pack(side='right')
        self.plot=tk.Canvas(bottom,bg=PANEL,highlightthickness=0,height=280); self.plot.pack(fill='both',expand=True,padx=10,pady=(2,8))
        tk.Frame(bottom,bg=BORDER,height=1).pack(fill='x',padx=13,pady=(0,5))
        self.label(bottom,'Energy flow',12,FG,True).pack(anchor='w',padx=13,pady=(3,2))
        self.energy=tk.Canvas(bottom,bg=PANEL,highlightthickness=0,height=168); self.energy.pack(fill='x',padx=10,pady=(0,7))

    def schedule_mass(self,*_):
        if self._mass_job is not None: self.root.after_cancel(self._mass_job)
        self._mass_job=self.root.after(350,self.commit_mass)

    def commit_mass(self):
        if self._mass_job is not None:
            self.root.after_cancel(self._mass_job); self._mass_job=None
        try:
            m=float(self.mass.get())
            if not(math.isfinite(m) and 100<=m<=20000): return False
        except ValueError: return False
        if m!=self.m:
            self.m=m; self.reset()
            self.status='Mass updated. Cycle reset to empty to preserve the energy balance.'; self.refresh()
        return True

    def reset(self,full=False):
        self.running=False; self.h=self.H if full else 0.; self.t=self.ein=self.eout=self.loss=0.; self.history.clear(); self.last_sample=-1.; self.mode='discharge' if full else 'charge'; self.external=full
        self.status='READY  |  '+('Initial stored energy supplied externally; cycle ratio unavailable.' if full else 'Storage empty. Start charging.')
        self.refresh()
    def apply(self):
        try:
            m,H=float(self.mass.get()),float(self.height.get())
            if not(math.isfinite(m) and math.isfinite(H) and 100<=m<=20000 and 1<=H<=500): raise ValueError
        except ValueError:
            self.status='INPUT ERROR  |  Mass: 100–20000 kg; height: 1–500 m.'; self.refresh(); return
        self.m,self.H=m,H; self.reset()
    def full(self):
        if self.commit_mass(): self.reset(True)
    def point(self,mode=None): return machine(self.m,self.speed.get(),self.field.get(),mode or self.mode,self.transformer.get())
    def start(self,mode):
        if not self.commit_mass():
            self.running=False; self.status='INPUT ERROR  |  Enter a mass from 100 to 20000 kg.'; self.refresh(); return
        self.mode=mode; p=self.point()
        if p['limits']:
            self.running=False; self.status='PROTECTION  |  '+'; '.join(p['limits']); self.refresh(); return
        if (mode=='charge' and self.h>=self.H-1e-9) or (mode=='discharge' and self.h<=1e-9):
            self.running=False; self.status='LIMIT  |  Storage '+('full.' if mode=='charge' else 'empty. Charge first or select Set full.'); self.refresh(); return
        self.running=True; self.last=time.monotonic(); self.status='RUNNING  |  '+('Motor lifts the mass.' if mode=='charge' else 'Generator controls descent.'); self.refresh()
    def pause(self): self.running=False; self.status='PAUSED  |  Ideal mechanical holding brake engaged.'; self.refresh()
    def tick(self):
        now=time.monotonic(); dt=min(now-self.last,.2)*int(self.rate.get().rstrip('x')); self.last=now
        if self.running:
            p=self.point(); v=self.speed.get()
            if p['limits']:
                self.running=False; self.status='PROTECTION  |  '+'; '.join(p['limits'])
            else:
                remain=self.H-self.h if self.mode=='charge' else self.h
                dt=min(dt,max(0.,remain/v)); sign=1 if self.mode=='charge' else -1
                self.h=max(0.,min(self.H,self.h+sign*v*dt)); self.t+=dt
                if sign==1: self.ein+=p['net']*dt/3.6e6
                else: self.eout+=p['net']*dt/3.6e6
                self.loss+=p['loss']*dt/3.6e6
                if self.t-self.last_sample>=.35 or not self.history:
                    self.history.append((self.t,-sign*p['net']/1000,p['voltage'],p['current'])); self.last_sample=self.t
                if remain-v*dt<=1e-8:
                    self.running=False; self.status='COMPLETE  |  '+('Storage full.' if sign==1 else 'Storage empty.')+' Holding brake engaged.'
        self.refresh(); self.root.after(60,self.tick)
    def refresh(self):
        p=self.point(); active=self.running
        eff=(p['pgrav']/p['net'] if self.mode=='charge' else p['net']/p['pgrav'])*100 if p['net']>0 and not p['limits'] else 0.
        vals={'net':f"{(-1 if self.mode=='charge' else 1)*p['net']/1000:+.2f}",'voltage':f"{p['voltage']:.1f}",'current':f"{p['current']:.1f}",'rpm':f"{p['rpm']:.0f}",'emf':f"{p['emf']:.1f}",'torque':f"{p['torque']:.1f}",'copper':f"{p['copper']:.0f}",'eff':f'{eff:.1f}'}
        for key,val in vals.items(): self.metrics[key].config(text=val if active else '—')
        self.status_label.config(text=self.status,fg=RED if self.status.startswith(('PROTECTION','INPUT ERROR')) else GREEN if active else MUTED)
        self.time_label.config(text=f'{self.t:.1f} s')
        self.draw_shaft(); self.draw_energy(); self.draw_plot()
    def draw_shaft(self):
        c=self.shaft; c.delete('all'); w=max(c.winfo_width(),270); h=max(c.winfo_height(),220); cx=w*.43; top=48; base=h-32; width=min(w*.52,200); x0=cx-width/2; x1=cx+width/2
        color=CHARGE if self.mode=='charge' else GREEN
        c.create_rectangle(x0,top,x1,base,fill=BG,outline=BORDER,width=2)
        for i in range(6):
            y=top+10+(base-top-20)*i/5; c.create_line(x0,y,x1,y,fill=BORDER,dash=(3,5)); c.create_text(x1+9,y,text=f'{self.H*(1-i/5):.0f} m',fill=MUTED,font=('Segoe UI',8),anchor='w')
        c.create_rectangle(cx-52,5,cx+52,29,fill=INNER,outline=color); c.create_text(cx,17,text='DC MOTOR' if self.mode=='charge' else 'DC GENERATOR',fill=color,font=('Segoe UI',9,'bold'))
        c.create_line(cx,29,cx,36,fill=MUTED,width=3); c.create_oval(cx-12,32,cx+12,56,fill=BORDER,outline=MUTED); c.create_oval(cx-4,40,cx+4,48,fill=BG,outline='')
        # Similar-shaped weights scale approximately with the cube root of mass.
        # Clamp the drawing to the shaft; keep the bottom/top clearance consistent.
        scale=(self.m**(1/3)-100**(1/3))/(20000**(1/3)-100**(1/3))
        block_w=min(width-16,52+scale*125); block_h=28+scale*53
        y=top+13+max(0,base-top-23-block_h)*(1-self.h/self.H)
        c.create_line(cx,55,cx,y,fill=FG,width=2)
        c.create_rectangle(cx-block_w/2,y,cx+block_w/2,y+block_h,fill='#d0cbc0',outline=color,width=2)
        c.create_text(cx,y+block_h/2,text=f'{self.m:,.0f} kg',fill=FG,font=('Segoe UI',10,'bold'))
        bx=w-30; c.create_rectangle(bx-7,top,bx+7,base,fill=BG,outline=BORDER); c.create_rectangle(bx-6,base-(base-top)*self.h/self.H,bx+6,base,fill=GREEN,outline='')
        c.create_text(bx,top-12,text=f'{self.h/self.H*100:.0f}%',fill=GREEN,font=('Segoe UI',10,'bold'))
        c.create_text(w/2,h-13,text=f'{self.h:.2f} / {self.H:g} m   •   '+('MOVING' if self.running else 'HOLDING'),fill=MUTED,font=('Segoe UI',10))
    def draw_energy(self):
        c=self.energy; c.delete('all'); w=max(c.winfo_width(),270)
        stored=self.m*G*self.h/3.6e6
        initial=self.m*G*self.H/3.6e6 if self.external else 0.
        total=initial+self.ein
        ratio=f'{100*self.eout/self.ein:.2f}%' if not self.external and self.ein>0 and self.h<1e-7 and self.eout>0 else '—'
        # The left-hand total splits into the three destinations on the right.
        x=12; split=w*.43; right=split+20
        c.create_text(x,34,text='Energy supplied',fill=MUTED,font=('Segoe UI',9),anchor='w')
        c.create_text(x,55,text=f'{total:.4f}',fill=FG,font=('Consolas',16,'bold'),anchor='w')
        c.create_text(x,73,text='kWh',fill=MUTED,font=('Segoe UI',9),anchor='w')
        if initial>0:
            c.create_text(x,91,text=f'Initial: {initial:.4f}',fill=MUTED,font=('Segoe UI',8),anchor='w')
            c.create_text(x,104,text=f'Input: {self.ein:.4f}',fill=MUTED,font=('Segoe UI',8),anchor='w')
        c.create_line(split-15,55,split,55,fill=MUTED,width=1)
        c.create_line(split,18,split,94,fill=BORDER,width=1)
        for y,label,value,color in [(18,'Stored',stored,FG),(56,'Recovered',self.eout,GREEN),(94,'Lost',self.loss,CHARGE)]:
            c.create_line(split,y,right-5,y,fill=color,width=1,arrow='last',arrowshape=(5,6,2))
            c.create_text(right,y-8,text=label,fill=MUTED,font=('Segoe UI',9),anchor='w')
            c.create_text(right,y+8,text=f'{value:.4f} kWh',fill=color,font=('Consolas',11,'bold'),anchor='w')
        c.create_line(8,118,w-8,118,fill=BORDER)
        c.create_text(12,135,text='Round-trip efficiency',fill=FG,font=('Segoe UI',10),anchor='w')
        c.create_text(w-12,135,text=ratio,fill=GREEN,font=('Consolas',13,'bold'),anchor='e')
        note='Includes initial stored energy.' if self.external else 'Calculated after a complete cycle.' if ratio=='—' else 'Recovered energy / electrical input.'
        c.create_text(12,154,text=note,fill=MUTED,font=('Segoe UI',8),anchor='w')
    def draw_plot(self):
        c=self.plot; c.delete('all'); w=max(c.winfo_width(),270); h=max(c.winfo_height(),250); half=h/2
        data=list(self.history); end=max(10.,self.t); start=max(0.,end-120.); data=[p for p in data if p[0]>=start]
        for j,(name,idx,col) in enumerate([('Grid power (kW)',1,GREEN),('Terminal voltage (V)',2,CHARGE)]):
            x0=43; x1=w-13; y0=j*half+27; y1=(j+1)*half-28
            c.create_text(8,j*half+4,text=name,fill=FG,font=('Segoe UI',10,'bold'),anchor='nw')
            mx=max([abs(p[idx]) for p in data]+([10] if j==0 else [250])); mx=math.ceil(mx/(10 if j==0 else 50))*(10 if j==0 else 50)
            lo=-mx if j==0 else 0.; hi=mx
            for i in range(5):
                y=y0+(y1-y0)*i/4; val=hi-(hi-lo)*i/4
                c.create_line(x0,y,x1,y,fill=BORDER,dash=(2,4)); c.create_text(x0-5,y,text=f'{val:g}',fill=MUTED,font=('Segoe UI',8),anchor='e')
            c.create_line(x0,y0,x0,y1,x1,y1,fill=MUTED)
            for i in range(3):
                x=x0+(x1-x0)*i/2
                c.create_text(x,y1+12,text=f'{start+(end-start)*i/2:.0f}s',fill=MUTED,font=('Segoe UI',8))
            pts=[]
            for p in data: pts.extend((x0+(p[0]-start)/(end-start)*(x1-x0),y1-(p[idx]-lo)/(hi-lo)*(y1-y0)))
            if len(pts)>=4: c.create_line(*pts,fill=col,width=2)
            elif len(pts)==2: c.create_oval(pts[0]-2,pts[1]-2,pts[0]+2,pts[1]+2,fill=col,outline='')
            if not data: c.create_text((x0+x1)/2,(y0+y1)/2,text='No measurements yet',fill=MUTED,font=('Segoe UI',9))
            if j==0: c.create_text(x1,j*half+5,text='− charge / + return',fill=MUTED,font=('Segoe UI',8),anchor='ne')
    def about(self):
        win=tk.Toplevel(self.root); win.title('Model & assumptions'); win.configure(bg=PANEL); win.geometry('610x450')
        msg=('BOOK REFERENCE\nFitzgerald & Kingsley, 7th ed., Problems 7.5–7.8 (pp. 451–452).\n35 kW / 250 V / 1500 rpm / Ra = 0.095 Ω.\nLinear field model (7.7): E = 150 × Ie × rpm/1500.\n\nMODEL\nEp = mgh; Pg = mgv; Tdrum = mgr.\nEa = kω; Te = kIa; Vmotor = Ea + IaRa; Vgen = Ea − IaRa.\nCopper loss = Ia²Ra. Field loss = Ie²Rf.\n\nASSUMPTIONS (not measured)\nGear ratio 60:1; drum radius 0.20 m; gearbox efficiency 95%;\nconverter efficiency 96%; optional transformer efficiency 98%;\nfield resistance 50 Ω. Field supply consumption included.\n\nLIMITATIONS\nConstant speed; no acceleration or switching transients.\nNo magnetic saturation, residual flux, separate iron/rotational loss,\nor thermal model. Idle assumes an ideal holding brake.\nEducational simulation only; not suitable for physical equipment.')
        self.label(win,msg,10,FG,justify='left',anchor='nw',wraplength=570).pack(fill='both',expand=True,padx=19,pady=16)
        self.button(win,'Close',win.destroy).pack(pady=(0,12),ipadx=25)


if __name__=='__main__':
    root=tk.Tk(); App(root); root.mainloop()
