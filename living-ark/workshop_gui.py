"""One local workshop window connected to Living Ark's archive."""
from pathlib import Path
import tkinter as tk
import queue
import threading
from tkinter import ttk, filedialog, simpledialog, messagebox
import ark_workshop as shop
import forge_bridge as forge
import crossforge

class Workshop:
    def __init__(self,parent,archive,core):
        self.archive=archive;self.core=core;self.rows=[];self.prepared=None;self.busy=False;self.events=queue.Queue();self.buttons=[]
        self.win=tk.Toplevel(parent);self.win.title('Living Ark workshop');self.win.geometry('900x450')
        ttk.Label(self.win,text='Gather → choose a source → prepare a revision → build',padding=10).pack(anchor='w')
        self.tree=ttk.Treeview(self.win,columns=('source','copies','commit'),show='headings',selectmode='browse')
        for name,title,width in [('source','Available source / mirror',480),('copies','Refs',60),('commit','HEAD commit',160)]:
            self.tree.heading(name,text=title);self.tree.column(name,width=width)
        self.tree.pack(fill='both',expand=True,padx=10)
        bar=ttk.Frame(self.win,padding=10);bar.pack(fill='x')
        for title,cmd in [('Gather',self.gather),('Add shard folder',self.peer),('Prepare source',self.prepare),('Build',self.build),('New project',self.new),('Forge',self.forge),('Cross to Rust',self.cross_rust)]:
            button=ttk.Button(bar,text=title,command=cmd);button.pack(side='left',padx=4);self.buttons.append(button)
        self.recipe=tk.StringVar(value='source-zip')
        ttk.Combobox(bar,textvariable=self.recipe,values=['source-zip','python-zipapp'],state='readonly',width=17).pack(side='left')
        self.status=tk.StringVar(value='Choose Gather to list local and attached sources. No source commands are run.')
        ttk.Label(self.win,textvariable=self.status,wraplength=870,padding=10).pack(anchor='w')
        self.win.protocol('WM_DELETE_WINDOW',self.close)
        self.win.after(100,self.poll)
        self.gather()
    def close(self):
        if self.busy:messagebox.showinfo('Workshop','Wait for this operation to finish.',parent=self.win)
        else:self.win.destroy()
    def poll(self):
        try:
            result,error,callback=self.events.get_nowait()
            self.busy=False
            for button in self.buttons:button['state']='normal'
            if error:messagebox.showerror('Workshop',error,parent=self.win);self.status.set('Operation failed; see the error details.')
            elif callback:callback(result)
        except queue.Empty:pass
        if self.win.winfo_exists():self.win.after(100,self.poll)
    def perform(self,action,callback=None):
        if self.busy:return
        self.busy=True
        for button in self.buttons:button['state']='disabled'
        self.status.set('Working…')
        def worker():
            try:
                with self.core.update_lock(self.archive):result=action()
                self.events.put((result,None,callback))
            except Exception as e:self.events.put((None,str(e),None))
        threading.Thread(target=worker,daemon=True).start()
    def gather(self):
        def show(result):
            self.rows=result['sources'];self.tree.delete(*self.tree.get_children())
            for i,row in enumerate(self.rows):
                self.tree.insert('', 'end', iid=str(i), values=(row['source']+' — '+row['mirror'],row['refs'],row['commit'][:12] if row['commit'] else 'choose ref'))
            self.status.set(f'{len(self.rows)} available source copies. '+('; '.join(result['errors']) or 'Sources stay in their shards until you prepare a revision.'))
        self.perform(lambda:shop.inventory(self.archive),show)
    def peer(self):
        path=filedialog.askdirectory(parent=self.win,title='Choose attached or mounted shard with the same Ark ID')
        if path:
            self.perform(lambda:shop.add_shard(self.archive,Path(path)),lambda _:self.gather())
    def prepare(self):
        selection=self.tree.selection()
        if not selection:messagebox.showinfo('Prepare','Select a source first.',parent=self.win);return
        ref=simpledialog.askstring('Revision','Branch, tag or commit to prepare:',initialvalue='HEAD',parent=self.win)
        if ref is None:return
        def ready(path):
            self.prepared=path;self.status.set('Prepared '+str(path)+'. You can edit this separate source folder before building.')
        mirror=Path(self.rows[int(selection[0])]['mirror'])
        self.perform(lambda:shop.prepare(self.archive,mirror,ref),ready)
    def build(self):
        if not self.prepared:messagebox.showinfo('Build','Prepare a source revision first.',parent=self.win);return
        recipe=self.recipe.get()
        self.perform(lambda:shop.build(self.archive,self.prepared,recipe),lambda path:self.status.set('Built '+str(path)+'; receipt saved beside it. Application has not been run.'))
    def forge(self):
        dialog=tk.Toplevel(self.win);dialog.title('Recover existing forge');dialog.geometry('570x220')
        ttk.Label(dialog,text='Recover pinned components from an accessible TROJAN CARP shard.\nNo cloud jobs or automatic code execution.',padding=10).pack()
        component=tk.StringVar(value='carpforge')
        ttk.Combobox(dialog,textvariable=component,values=list(forge.PINS),state='readonly').pack(pady=4)
        def recover():
            name=component.get();dialog.destroy()
            def ready(path):
                self.status.set('Recovered '+str(path)+'; receipt beside folder.')
                if name=='carpforge':
                    recipe=simpledialog.askstring('CARPFORGE','Generate Android project? Enter carpseed or mooncarp; Cancel only recovers source.',parent=self.win)
                    if recipe is not None:
                        self.perform(lambda:forge.generate_android(self.archive,path,recipe),lambda p:self.status.set('Generated '+str(p)+'; APK not compiled.'))
            self.perform(lambda:forge.recover(self.archive,name),ready)
        ttk.Button(dialog,text='Recover component',command=recover).pack(pady=6)
    def cross_rust(self):
        source=filedialog.askopenfilename(parent=self.win,title='Choose portable JavaScript to cross into Rust',filetypes=[('JavaScript','*.js *.mjs'),('All files','*.*')])
        if not source:return
        choice=messagebox.askyesnocancel('JavaScript → Rust','Create a dependency-free Rust Cargo project.\n\nYes: also compile it and compare its output with Node.js. This explicitly runs the selected JavaScript locally.\n\nNo: translate only; do not run or compile anything.',parent=self.win)
        if choice is None:return
        def ready(result):
            path,receipt=result
            self.status.set('Crossed into '+str(path)+'. Compile: '+receipt['compile']+'; behavior: '+receipt['behavior']+'.')
            messagebox.showinfo('Crossforge','Rust project: '+str(path)+'\nCompile: '+receipt['compile']+'\nBehavior: '+receipt['behavior']+'\nReceipt saved beside the project.',parent=self.win)
        self.perform(lambda:crossforge.cross_js_to_rust(self.archive,Path(source),choice),ready)
    def new(self):
        name=simpledialog.askstring('New local project','Project name:',parent=self.win)
        if not name:return
        def created(path):
            messagebox.showinfo('New project','Created '+str(path)+'. Gather, select it, prepare HEAD, then build python-zipapp.',parent=self.win)
            self.gather()
        self.perform(lambda:shop.new_project(self.archive,name),created)
