"""Living Ark 3 desktop window; operates on an existing recovery archive."""
import datetime as dt
from pathlib import Path
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
import importlib.util
import ark_shards as shards
import ark_registry
import json
from workshop_gui import Workshop

SCRIPT = Path(__file__).with_name('living-ark.py')
spec = importlib.util.spec_from_file_location('living_ark_core', SCRIPT)
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)
core.setup_tools()

class Window:
    def __init__(self):
        self.win = tk.Tk()
        self.win.title('Living Ark 3.4 | Static OS')
        self.win.geometry('850x550')
        self.root = tk.StringVar()
        try: self.root.set(str(core.recovery_root(None)))
        except RuntimeError: pass
        self.status = tk.StringVar(value='Ready')
        self.events = queue.Queue()
        self.busy = False
        self.workshops=[]
        self.win.protocol('WM_DELETE_WINDOW', self.close)
        panel = ttk.Frame(self.win, padding=16); panel.pack(fill='both', expand=True)
        ttk.Label(panel, text='LIVING ARK', font=('Arial', 22, 'bold')).pack(anchor='w')
        ttk.Label(panel, text='GitHub + GitLab local source preservation').pack(anchor='w')
        bar = ttk.Frame(panel); bar.pack(fill='x', pady=12)
        ttk.Entry(bar, textvariable=self.root).pack(side='left', fill='x', expand=True)
        ttk.Button(bar, text='Choose archive', command=self.choose).pack(side='left', padx=4)
        actions = ttk.Frame(panel); actions.pack(fill='x')
        self.update_btn = ttk.Button(actions, text='Update Ark', command=self.update); self.update_btn.pack(side='left')
        self.verify_btn = ttk.Button(actions, text='Verify local mirrors', command=self.verify); self.verify_btn.pack(side='left', padx=6)
        self.recover_btn = ttk.Button(actions, text='Recover old lock', command=self.recover); self.recover_btn.pack(side='left')
        self.check_btn = ttk.Button(actions, text='Check connections', command=self.check_connections); self.check_btn.pack(side='left', padx=6)
        shardbar=ttk.Frame(panel); shardbar.pack(fill='x', pady=(8,0))
        ttk.Label(shardbar,text='This computer keeps slice').pack(side='left')
        self.slice_index=tk.StringVar(value='1'); self.slice_total=tk.StringVar(value='1')
        ttk.Spinbox(shardbar,from_=1,to=64,width=3,textvariable=self.slice_index).pack(side='left',padx=4)
        ttk.Label(shardbar,text='of').pack(side='left')
        ttk.Spinbox(shardbar,from_=1,to=64,width=3,textvariable=self.slice_total).pack(side='left',padx=4)
        self.passport_buttons=[]
        for title,callback in [('Export passport',self.export_passport),('Join / import',self.import_passport),('Coverage',self.coverage),('App / updates',self.app_info),('Workshop',self.workshop)]:
            button=ttk.Button(shardbar,text=title,command=callback); button.pack(side='left',padx=3); self.passport_buttons.append(button)
        self.load_slice()
        self.log = scrolledtext.ScrolledText(panel, height=22, bg='#13221d', fg='#e7f4e9', insertbackground='white')
        self.log.pack(fill='both', expand=True, pady=12)
        ttk.Label(panel, textvariable=self.status).pack(anchor='w')
        self.win.after(100, self.poll)
    def choose(self):
        choice = filedialog.askdirectory(title='Choose existing Static Collective recovery snapshot', initialdir=self.root.get() or str(Path.home()))
        if choice:
            self.root.set(choice)
            self.load_slice()
    def load_slice(self):
        try:
            import json
            p=Path(self.root.get())/'.ark'/'slice.json'
            spec=json.loads(p.read_text())['slice'] if p.is_file() else '1/1'
            index,total=shards.slice_numbers(spec)
            self.slice_index.set(str(index)); self.slice_total.set(str(total))
        except (OSError,ValueError,KeyError): pass
    def export_passport(self):
        if self.busy: return
        destination=filedialog.asksaveasfilename(title='Export Ark identity and copy observations',defaultextension='.json',initialfile='ark-passport.json')
        if not destination: return
        try:
            archive=self.archive()
            with core.update_lock(archive): identifier=shards.export_passport(archive,Path(destination))
            self.write('Passport exported: '+identifier+'. Contains metadata, not backups or credentials.')
        except Exception as e: messagebox.showerror('Passport',str(e))
    def import_passport(self):
        if self.busy: return
        source=filedialog.askopenfilename(title='Join an existing Ark, or import peer observations',filetypes=[('Ark passport','*.json')])
        if not source: return
        try:
            archive=self.archive()
            with core.update_lock(archive): identifier=shards.import_passport(archive,Path(source))
            self.write('Shared Ark identity: '+identifier+'. Peer observations remain reported, not independently verified.')
        except Exception as e: messagebox.showerror('Passport',str(e))
    def coverage(self):
        if self.busy: return
        try: self.write(shards.coverage(self.archive()))
        except Exception as e: messagebox.showerror('Coverage',str(e))
    def workshop(self):
        if self.busy:return
        try: self.workshops.append(Workshop(self.win,self.archive(),core))
        except Exception as e:messagebox.showerror('Workshop',str(e))
    def app_info(self):
        if self.busy: return
        info=tk.Toplevel(self.win);info.title('Living Ark — app and updates')
        about=json.loads(Path(__file__).with_name('ABOUT.json').read_text())
        text=about['name']+' '+about['version']+'\n'+about['home']+'\n\n'+'\n'.join(about['instructions'])
        ttk.Label(info,text=text,wraplength=580,padding=16).pack()
        def update_app():
            info.destroy()
            def task(archive):
                proc=subprocess.Popen([sys.executable,'-u',str(Path(__file__).with_name('ark_install.py'))],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace')
                for line in proc.stdout:self.events.put(('line',line))
                self.events.put(('line','Installer exit: '+str(proc.wait())))
            self.start(task,'Installing app update')
        def sync_receipts():
            info.destroy()
            def task(archive):
                with core.update_lock(archive):
                    sent=ark_registry.sync(archive)
                    self.events.put(('line',f'Synced {sent} queued receipts.'))
                    self.events.put(('line','Shared node reports: '+json.dumps(ark_registry.status(archive),indent=2)))
            self.start(task,'Syncing receipts')
        ttk.Button(info,text='Install repository update',command=update_app).pack(pady=6)
        ttk.Button(info,text='Sync private receipts',command=sync_receipts).pack(pady=6)
    def close(self):
        if self.busy or any(w.busy for w in self.workshops):
            messagebox.showinfo('Backup running', 'Wait until this operation finishes before closing Living Ark.')
            return
        self.win.destroy()
    def archive(self):
        p = Path(self.root.get()).expanduser()
        if not p.is_dir(): raise RuntimeError('Choose an existing recovery folder.')
        return p.resolve()
    def write(self, line):
        self.log.insert('end', str(line).rstrip()+'\n'); self.log.see('end')
    def start(self, task, label):
        if self.busy: return
        try: archive = self.archive()
        except RuntimeError as e: messagebox.showerror('Archive', str(e)); return
        self.busy = True; self.update_btn['state']='disabled'; self.verify_btn['state']='disabled'; self.recover_btn['state']='disabled'; self.check_btn['state']='disabled'
        self.status.set(label); self.write(f'{label}: {archive}')
        for button in self.passport_buttons: button['state']='disabled'
        def worker():
            try: task(archive)
            except Exception as e: self.events.put(('error', str(e)))
            finally: self.events.put(('done', None))
        threading.Thread(target=worker, daemon=True).start()
    def check_connections(self):
        def task(archive):
            proc = subprocess.Popen([sys.executable, '-u', str(SCRIPT), '--check'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
            for line in proc.stdout: self.events.put(('line', line))
            code = proc.wait()
            self.events.put(('line', 'Connection check ' + ('passed.' if code == 0 else 'incomplete; see details above.')))
        self.start(task, 'Checking connections')
    def update(self):
        spec=self.slice_index.get()+'/'+self.slice_total.get()
        try: shards.slice_numbers(spec)
        except ValueError as e: messagebox.showerror('Slice',str(e)); return
        def task(archive):
            cmd = [sys.executable, '-u', str(SCRIPT), str(archive), '--slice',spec]
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True, errors='replace', bufsize=1)
            for line in proc.stdout: self.events.put(('line', line))
            code = proc.wait()
            self.events.put(('line', f'Backup {"complete" if code==0 else "incomplete"} (exit {code}). See dated CSV/JSON in the archive.'))
        self.start(task, 'Updating')
    def verify(self):
        def task(archive):
            mirrors = sorted(p for p in archive.glob('*.git') if p.is_dir())
            gl = archive/'GitLab'
            if gl.exists(): mirrors += sorted(p for p in gl.rglob('*.git') if p.is_dir())
            if not mirrors: self.events.put(('line','No local Git mirrors found.')); return
            ok = 0
            for p in mirrors:
                result = subprocess.run(['git','-C',str(p),'fsck','--connectivity-only','--no-dangling'],capture_output=True,text=True)
                passed = result.returncode == 0
                ok += passed
                self.events.put(('line', f'{"OK" if passed else "FAILED"} {p.relative_to(archive)} {result.stderr.strip() if not passed else ""}'))
            self.events.put(('line',f'Local verification: {ok}/{len(mirrors)} passed. Remote coverage requires Update Ark.'))
        self.start(task, 'Verifying')
    def recover(self):
        if self.busy: return
        try: archive = self.archive()
        except RuntimeError as e: messagebox.showerror('Archive',str(e)); return
        locks = [p for p in (archive/'living-ark.lock',archive/'GitLab'/'living-ark-gitlab.lock') if p.is_dir()]
        if not locks:
            messagebox.showinfo('Old locks','No old directory locks found.'); return
        if not messagebox.askyesno('Recover old lock', 'Close the original Living Ark and any backup terminal first.\n\nHave you checked that no original backup is still running?\n\nThe old lock folder will be renamed and kept for inspection.'):
            return
        for p in locks:
            target = p.with_name(p.name + '.stale-' + dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
            p.rename(target); self.write(f'Renamed {p} to {target.name}')
        self.status.set('Old lock recovered. Ready to update.')
    def poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == 'line': self.write(value)
                elif kind == 'error': self.write('ERROR: '+value); self.status.set('Failed: '+value)
                elif kind == 'done':
                    self.busy = False
                    for button in self.passport_buttons: button['state']='normal'
                    for b in (self.update_btn,self.verify_btn,self.recover_btn,self.check_btn): b['state']='normal'
                    if self.status.get() in ('Updating','Verifying','Checking connections','Installing app update','Syncing receipts'): self.status.set('Finished; read the log above.')
        except queue.Empty: pass
        self.win.after(100, self.poll)

if __name__ == '__main__': Window().win.mainloop()
