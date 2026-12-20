"""One local workshop window connected to Living Ark's archive."""
from pathlib import Path
import tkinter as tk
import queue
import threading
from tkinter import ttk, filedialog, simpledialog, messagebox
import ark_workshop as shop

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
        for title,cmd in [('Gather',self.gather),('Add shard folder',self.peer),('Prepare source',self.prepare),('Build',self.build),('New project',self.new)]:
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
    def new(self):
        name=simpledialog.askstring('New local project','Project name:',parent=self.win)
        if not name:return
        def created(path):
            messagebox.showinfo('New project','Created '+str(path)+'. Gather, select it, prepare HEAD, then build python-zipapp.',parent=self.win)
            self.gather()
        self.perform(lambda:shop.new_project(self.archive,name),created)
