"""Workshop launcher for the exact local native Toaster Longwave organ."""
import hashlib
import json
import os
from pathlib import Path
import queue
import shutil
import signal
import subprocess
import tempfile
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'longwave'/'toaster'
CLI=SOURCE/'src/full-measure/scripts/longwave.cjs'

def verify_source():
    manifest=json.loads((ROOT/'longwave/source-manifest.json').read_text(encoding='utf-8'))
    for item in manifest['sourceFiles']:
        p=(SOURCE/item['path']).resolve()
        if not p.is_relative_to(SOURCE.resolve()) or not p.is_file():
            raise ValueError('Native source file missing: '+item['path'])
        data=p.read_bytes()
        if len(data)!=item['bytes'] or hashlib.sha256(data).hexdigest()!=item['sha256']:
            raise ValueError('Native source changed: '+item['path']+'. Use a fresh Workshop 029 copy.')
    return len(manifest['sourceFiles'])

class Desk:
    def __init__(self,win):
        self.win=win;win.title('Static Workshop 029 · Longwave')
        win.geometry('760x590')
        frame=ttk.Frame(win,padding=18);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='Toast the whole tape.',font=('Segoe UI',22,'bold')).pack(anchor='w')
        ttk.Label(frame,text='One continuous file. Your running order, your masters.').pack(anchor='w',pady=(0,12))
        self.mode=tk.StringVar(value='audio');self.profile=tk.StringVar(value='daily-toast');self.cadence=tk.StringVar(value='30')
        modes=ttk.Frame(frame);modes.pack(fill='x')
        self.mode_buttons=[]
        for text,value in [('Songs → FLAC master','audio'),('Finished toasts → chaptered MP4','video')]:
            radio=ttk.Radiobutton(modes,text=text,variable=self.mode,value=value,command=self.reset);radio.pack(side='left',padx=5);self.mode_buttons.append(radio)
        options=ttk.Frame(frame);options.pack(fill='x',pady=8)
        ttk.Label(options,text='Video quality:').pack(side='left')
        self.profile_box=ttk.Combobox(options,textvariable=self.profile,values=['daily-toast','slow-burn','delivery'],state='readonly',width=14);self.profile_box.pack(side='left')
        ttk.Label(options,text='Frame rate:').pack(side='left',padx=8)
        self.cadence_box=ttk.Combobox(options,textvariable=self.cadence,values=['30','24000/1001'],state='readonly',width=12);self.cadence_box.pack(side='left')
        for box in (self.profile_box,self.cadence_box):box.bind('<<ComboboxSelected>>',lambda _:self.invalidate())
        self.tracks=[];self.plan=None;self.result=None;self.proc=None;self.busy=False
        self.tmp=tempfile.TemporaryDirectory(prefix='longwave-workshop-')
        self.events=queue.Queue();self.env=os.environ.copy()
        ttk.Label(frame,text='Choose chapters. Select a row to move it or remove it.').pack(anchor='w')
        self.rows=tk.Listbox(frame,height=11);self.rows.pack(fill='both',expand=True,pady=5)
        bar=ttk.Frame(frame);bar.pack(fill='x')
        self.buttons=[]
        for caption,fn in [('Choose files',self.choose),('↑',lambda:self.move(-1)),('↓',lambda:self.move(1)),('Remove',self.remove),('FFmpeg folder',self.ffmpeg_folder)]:
            b=ttk.Button(bar,text=caption,command=fn);b.pack(side='left',padx=3);self.buttons.append(b)
        bar2=ttk.Frame(frame);bar2.pack(fill='x',pady=10)
        self.check=ttk.Button(bar2,text='Check order & sources',command=self.inspect);self.check.pack(side='left')
        self.make=ttk.Button(bar2,text='Make one file',command=self.render);self.make.pack(side='left',padx=6)
        self.cancel=ttk.Button(bar2,text='Cancel',command=self.cancel_work);self.cancel.pack(side='left')
        self.status=tk.StringVar(value='Ready. Choose two or more local files. No uploads.')
        ttk.Label(frame,textvariable=self.status,wraplength=690).pack(anchor='w',pady=6)
        ttk.Label(frame,text='Needs Node 22+ and FFmpeg/ffprobe. Keep receipt with FLAC for chapter-aware visuals.',wraplength=690).pack(anchor='w')
        self.refresh();win.after(100,self.pump);win.protocol('WM_DELETE_WINDOW',self.close)
    def invalidate(self):
        self.plan=None;self.result=None;self.status.set('Check the running order & sources before making the master.');self.refresh()
    def reset(self):
        if self.busy:return
        self.tracks=[];self.invalidate()
    def refresh(self):
        old=self.rows.curselection()
        self.rows.delete(0,'end')
        for i,p in enumerate(self.tracks):self.rows.insert('end',f'{i+1:02d}  {Path(p).name}')
        if old and self.tracks:self.rows.selection_set(min(old[0],len(self.tracks)-1))
        for b in self.buttons+self.mode_buttons:b.configure(state='disabled' if self.busy else 'normal')
        self.profile_box.configure(state='disabled' if self.busy else 'readonly')
        self.cadence_box.configure(state='disabled' if self.busy else 'readonly')
        self.check.configure(state='normal' if not self.busy and len(self.tracks)>=2 else 'disabled')
        self.make.configure(state='normal' if not self.busy and self.plan else 'disabled')
        self.cancel.configure(state='normal' if self.busy else 'disabled')
    def choose(self):
        if self.busy:return
        kinds='*.mp3 *.wav *.m4a *.aac *.flac' if self.mode.get()=='audio' else '*.mp4 *.webm *.mkv'
        result=filedialog.askopenfilenames(filetypes=[('Chapters',kinds)])
        if result:
            import re
            def key(p):
                name=Path(p).name;m=re.match(r'^\d+',name)
                return (0,int(m[0]),name.lower(),name) if m else (1,0,name.lower(),name)
            self.tracks=sorted(result,key=key);self.invalidate()
    def move(self,n):
        i=self.rows.curselection()
        if self.busy or not i or not 0<=i[0]+n<len(self.tracks):return
        a=i[0];b=a+n;self.tracks[a],self.tracks[b]=self.tracks[b],self.tracks[a]
        self.invalidate();self.rows.selection_clear(0,'end');self.rows.selection_set(b)
    def remove(self):
        i=self.rows.curselection()
        if not self.busy and i:self.tracks.pop(i[0]);self.invalidate()
    def ffmpeg_folder(self):
        directory=filedialog.askdirectory(title='Select folder containing ffmpeg and ffprobe')
        if not directory:return
        suffix='.exe' if os.name=='nt' else ''
        for name in ('ffmpeg','ffprobe'):
            binary=Path(directory)/(name+suffix)
            if not binary.is_file():messagebox.showerror('Missing binary',str(binary));return
        for name in ('ffmpeg','ffprobe'):self.env['FULL_MEASURE_'+name.upper()]=str(Path(directory)/(name+suffix))
        self.status.set('Local FFmpeg tools selected.')
    def inspect(self):
        if self.busy:return
        self.plan=None;dest=Path(self.tmp.name)/'plan.json';dest.unlink(missing_ok=True)
        self.run(['plan',self.mode.get(),self.cadence.get(),self.profile.get(),str(dest),*self.tracks],'plan')
    def render(self):
        if self.busy or not self.plan:return
        ext='.flac' if self.mode.get()=='audio' else '.mp4'
        dest=filedialog.asksaveasfilename(defaultextension=ext,initialfile='Longwave'+ext,filetypes=[(ext, '*'+ext)])
        if dest:self.run(['render',str(Path(self.tmp.name)/'plan.json'),dest,'--confirm'],'render')
    def run(self,args,kind):
        self.busy=True;self.status.set('Checking pinned native source…');self.refresh()
        def worker():
            try:
                verify_source()
                node=shutil.which('node')
                if not node:raise ValueError('Node 22+ is not installed or not on PATH.')
                for name in ('ffmpeg','ffprobe'):
                    if not self.env.get('FULL_MEASURE_'+name.upper()) and not shutil.which(name):raise ValueError('Choose the FFmpeg folder containing both tools.')
                flags={'creationflags':subprocess.CREATE_NEW_PROCESS_GROUP} if os.name=='nt' else {'start_new_session':True}
                with tempfile.TemporaryFile(mode='w+',encoding='utf-8') as stdout:
                    self.proc=subprocess.Popen([node,str(CLI),*args],stdout=stdout,stderr=subprocess.PIPE,text=True,encoding='utf-8',errors='replace',env=self.env,**flags)
                    errors=[]
                    for line in self.proc.stderr:
                        try:
                            p=json.loads(line);self.events.put(('status',p['message']))
                        except (ValueError,KeyError):errors.append(line.strip())
                    code=self.proc.wait();stdout.seek(0);out=stdout.read()
                if code:raise RuntimeError('\n'.join(errors[-5:]) or 'The native process stopped.')
                self.events.put((kind,json.loads(out)))
            except Exception as exc:self.events.put(('error',str(exc)))
            finally:self.proc=None
        threading.Thread(target=worker,daemon=True).start()
    def cancel_work(self):
        if not self.proc:return
        try:self.proc.send_signal(signal.CTRL_BREAK_EVENT if os.name=='nt' else signal.SIGINT)
        except OSError:pass
        self.status.set('Cancelling native job…')
    def pump(self):
        while not self.events.empty():
            kind,data=self.events.get_nowait()
            if kind=='status':self.status.set(data);continue
            self.busy=False
            if kind=='plan':
                self.plan=data;self.status.set(f"Ready: {len(data['tracks'])} chapters · {data['estimatedSeconds']/60:.2f} minutes. Choose a NEW output filename.")
            elif kind=='render':
                self.result=data;self.status.set(f"Finished and checked: {data['outputPath']} · receipt and chapter text saved beside it.")
            else:self.status.set(data)
            self.refresh()
        self.win.after(100,self.pump)
    def close(self):
        if self.busy:messagebox.showinfo('Job running','Cancel or finish the current native job first.');return
        self.tmp.cleanup();self.win.destroy()

if __name__=='__main__':
    import sys
    if '--verify-source' in sys.argv:print(f'{verify_source()} pinned source files verified')
    else:
        win=tk.Tk();Desk(win);win.mainloop()
