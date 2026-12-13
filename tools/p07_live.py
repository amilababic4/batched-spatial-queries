"""P07 · Windows prikaz uživo. Python 3.10+, Tk, bez dodatnih paketa."""
import ctypes as ct
from collections import deque
import os
from pathlib import Path
import subprocess
import time
import tkinter as tk
from tkinter import messagebox
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT/"build/psi_parallel.exe"
K = ct.WinDLL("kernel32", use_last_error=True)
DARK, PANEL, INK, SOFT = "#0d2031", "#17334b", "#f2f8fc", "#aec7db"
GREEN, YELLOW = "#45e0bc", "#ffc773"


def ticks(child):
    idle, kernel, user = ct.c_ulonglong(), ct.c_ulonglong(), ct.c_ulonglong()
    if not K.GetSystemTimes(ct.byref(idle),ct.byref(kernel),ct.byref(user)):
        raise ct.WinError(ct.get_last_error())
    total = kernel.value+user.value
    used = 0
    if child is not None:
        creation, end = ct.c_ulonglong(), ct.c_ulonglong()
        if not K.GetProcessTimes(ct.c_void_p(int(child._handle)),ct.byref(creation),
                                 ct.byref(end),ct.byref(kernel),ct.byref(user)):
            raise ct.WinError(ct.get_last_error())
        used = kernel.value+user.value
    return total,idle.value,used


class Live:
    def __init__(self, root):
        self.root = root
        root.title("P07   |   Opterećenje procesora uživo")
        root.configure(bg=DARK)
        root.geometry("940x660")
        root.minsize(820,610)
        root.protocol("WM_DELETE_WINDOW",self.close)
        self.child = None
        self.points = deque(maxlen=91)
        self.mode="omp-dynamic"
        self.p=0
        self.previous=ticks(None)
        self.deadline=0
        self.samples=[]
        def row():
            frame=tk.Frame(root,bg=DARK)
            frame.pack(fill="x",padx=24,pady=5)
            return frame
        def label(parent,s,size,color=INK):
            return tk.Label(parent,text=s,bg=DARK,fg=color,font=("Segoe UI",size,"bold"))
        def button(parent,s,cmd):
            b=tk.Button(parent,text=s,bg=PANEL,fg=INK,activebackground=GREEN,
                        activeforeground=DARK,font=("Segoe UI",11,"bold"),relief="flat",
                        cursor="hand2",command=cmd,padx=12,pady=5)
            b.pack(side="left",padx=(0,6))
            return b
        h=row()
        label(h,"P07   /   CPU uživo",20).pack(side="left")
        label(h,f"Windows    •    {os.cpu_count()} logičkih procesora    •    0,5 s",10,SOFT).pack(side="right")
        label(row(),"V5  ·  200.000 tačaka  ·  7 grupa po 2.000 upita  ·  ponavljanje istih upita",11,SOFT).pack(side="left")
        modes=row()
        self.buttons={}
        for name,title in [("omp-static","Static"),("omp-dynamic","Dynamic 16"),("omp-guided","Guided 1")]:
            self.buttons[name]=button(modes,title,lambda m=name:self.setmode(m))
        button(modes,"Upravitelj zadataka",lambda:subprocess.Popen(["taskmgr.exe"]))
        button(modes,"Rezultati po grupama",lambda:webbrowser.open((ROOT/"docs/odbrana/index.html").as_uri()+"#cpu"))
        controls=row()
        label(controls,"Pokreni",11).pack(side="left",padx=(0,12))
        for p in (1,2,4,8,16):
            self.buttons[p]=button(controls,f"{p} "+("nit" if p==1 else "niti"),lambda n=p:self.start(n))
        button(controls,"Zaustavi",self.stop).configure(bg="#843c48")
        self.status=label(row(),"",11,SOFT)
        self.status.pack(side="left")
        nums=row()
        self.system=label(nums,"Laptop   —",22,YELLOW)
        self.system.pack(side="left")
        self.process=label(nums,"psi_parallel   —",22,GREEN)
        self.process.pack(side="right")
        self.graph=tk.Canvas(root,bg=PANEL,highlightthickness=0)
        self.graph.pack(fill="both",expand=True,padx=24,pady=6)
        self.avg=label(row(),"",11)
        self.avg.pack(side="left")
        label(row(),"Obje linije koriste kapacitet cijelog CPU-a. Uključeno je aktivno čekanje. Automatsko zaustavljanje nakon 60 s.",10,SOFT).pack(side="left")
        self.stop()
        root.after(500,self.poll)
        root.bind("<Escape>",lambda e:self.stop())

    def paint(self):
        for key,b in self.buttons.items():
            selected=key in (self.mode,self.p)
            b.configure(bg=GREEN if selected else PANEL,fg=DARK if selected else INK)

    def setmode(self,mode):
        self.mode=mode
        if self.p:
            self.start(self.p)
        self.paint()

    def stop(self):
        if self.child is not None:
            if self.child.poll() is None:
                self.child.terminate()
            self.child.wait(timeout=5)
        self.child=None
        self.p=0
        self.status.configure(text="Spremno   /   Izaberi broj niti. Žuta linija prati cijeli laptop, zelena samo P07.")
        self.process.configure(text="psi_parallel   0,0%")
        self.previous=ticks(None)
        self.paint()

    def start(self,p):
        self.stop()
        env=dict(os.environ,OMP_NUM_THREADS=str(p),OMP_THREAD_LIMIT=str(p),OMP_DYNAMIC="FALSE",OMP_MAX_ACTIVE_LEVELS="1",PARLAY_NUM_THREADS="1")
        binpath=next((ROOT/"build").glob("llvm-mingw-*/bin"),None)
        if binpath:
            env["PATH"]=str(binpath)+os.pathsep+env["PATH"]
        cmd=[EXE,"--variant","bulk-local","--mode",self.mode,"--threads",str(p),
             "--chunk","1" if self.mode=="omp-guided" else "16","--n","200000","--m","2000",
             "--groups","7","--w","0.1","--dist","clustered","--seed","42",
             "--tree-life","reuse","--no-check","--profile-repeats","4000"]
        try:
            self.child=subprocess.Popen(cmd,env=env,creationflags=subprocess.CREATE_NO_WINDOW,
                                        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except OSError as exc:
            messagebox.showerror("P07",str(exc))
            return
        self.p=p
        self.samples=[]
        self.avg.configure(text="Pokretanje procesa…")
        self.previous=ticks(self.child)
        self.deadline=time.monotonic()+60
        self.paint()
        self.status.configure(text=f"Pokrenut psi_parallel.exe   /   PID {self.child.pid}   /   {self.mode}   /   zatraženo {p} niti")

    def poll(self):
        if self.child:
            rc=self.child.poll()
            if rc is not None or time.monotonic()>=self.deadline:
                self.stop()
                if rc:
                    self.status.configure(text=f"Program je prekinut (kod {rc}). Provjeri LLVM-MinGW i libomp.dll.")
        now=ticks(self.child)
        total,idle,cpu=[a-b for a,b in zip(now,self.previous)]
        self.previous=now
        if total>0:
            laptop=max(0,min(100,100*(total-idle)/total))
            app=max(0,min(100,100*cpu/total))
            self.system.configure(text=f"Laptop   {laptop:.1f}%".replace(".",","))
            self.process.configure(text=f"psi_parallel   {app:.1f}%".replace(".",","))
            if self.child:
                self.samples.append(app)
                self.avg.configure(text=(f"Prosjek P07 od pokretanja   {sum(self.samples)/len(self.samples):.1f}%     •     "
                                         f"Preostalo {max(0,int(self.deadline-time.monotonic()))} s    /    Esc za prekid").replace(".",","))
            elif self.samples:
                self.avg.configure(text=f"Prosjek posljednjeg pokretanja   {sum(self.samples)/len(self.samples):.1f}%".replace(".",","))
            self.points.append((time.monotonic(),laptop,app,self.p))
            self.draw()
        self.root.after(500,self.poll)

    def draw(self):
        g=self.graph
        g.delete("all")
        w,h=g.winfo_width()-16,g.winfo_height()-27
        def y(v):return h-(h-25)*v/100
        for v in (0,25,50,75,100):
            g.create_text(47,y(v),anchor="e",text=f"{v}%",fill=SOFT)
            g.create_line(55,y(v),w,y(v),fill="#35516b")
        for t in (40,30,20,10,0):
            g.create_text(w-(w-55)*t/40,h+13,text=f"−{t} s" if t else "sad",fill=SOFT)
        lines=[[],[]]
        last=None
        for t,a,b,p in self.points:
            x=w-(w-55)*(self.points[-1][0]-t)/40
            if x<55:continue
            if p!=last:
                g.create_line(x,23,x,h,dash=(3,4),fill=SOFT)
                g.create_text(min(x,w-28),12,text=("1 nit" if p==1 else f"{p} niti") if p else "pauza",fill=INK)
            last=p
            for line,v in zip(lines,[a,b]):line.extend([x,y(v)])
        for line,color in zip(lines,[YELLOW,GREEN]):
            if len(line)>=4:g.create_line(*line,width=3,fill=color)

    def close(self):
        self.stop()
        self.root.destroy()


if __name__=="__main__":
    root=tk.Tk()
    live=Live(root)
    root.mainloop()
