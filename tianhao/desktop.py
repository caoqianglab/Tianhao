"""Small Windows launcher. All research data live in the active browser tab."""
from . import VERSION
from .optics import ROOT
import threading,webbrowser

def launch(srv,link):
    import tkinter as tk
    from tkinter import messagebox
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:pass
    window=tk.Tk()
    window.withdraw()
    window.title('Tianhao')
    window.resizable(False,False)
    window.configure(bg='#f5f7f2')
    icon=tk.PhotoImage(file=str(ROOT/'web'/'mark.png'))
    window.iconphoto(True,icon)
    def line(text,size=10,**opts):
        return tk.Label(window,text=text,font=opts.pop('font',('Segoe UI',size)),bg='#f5f7f2',
                    fg='#143938',anchor='w',justify='left',**opts)
    window.columnconfigure(1,weight=1)
    line('',image=icon).grid(row=0,column=0,rowspan=2,padx=(24,12),pady=24)
    line('Tianhao',font=('Georgia',23)).grid(row=0,column=1,pady=(22,0),sticky='sw')
    line('Peptide imaging laboratory    /    v'+VERSION).grid(row=1,column=1,padx=(0,27),pady=(0,21),sticky='nw')
    line('Your local workspace is active.',font=('Segoe UI',12,'bold')).grid(row=2,column=0,columnspan=2,padx=24,sticky='w')
    line('Keep the original browser tab open while working.\nSave your project before ending the session.').grid(row=3,column=0,columnspan=2,padx=24,pady=(6,15),sticky='w')
    def open_browser():
        try:ok=webbrowser.open(link,new=2)
        except Exception:ok=False
        if not ok:messagebox.showwarning('Tianhao','Choose a default web browser in Windows Settings and try again.',parent=window)
    def reopen():
        if messagebox.askyesno('Tianhao','Open a fresh tab? Unsaved work stays in the previous tab.',parent=window):open_browser()
    def close():
        if messagebox.askokcancel('Tianhao','End this local service? Save your work in the browser first.',parent=window):
            srv.stop()
    strip=tk.Frame(window,bg='#f5f7f2')
    strip.grid(row=4,column=0,columnspan=2,padx=24,pady=(0,24),sticky='ew')
    for title,fn,color,side in [('Open new tab',reopen,'#155954','left'),('End session',close,'#dae9e2','right')]:
        tk.Button(strip,text=title,font=('Segoe UI',10,'bold'),cursor='hand2',relief='flat',borderwidth=0,
                  bg=color,fg='white' if side=='left' else '#133e3a',command=fn,padx=14,pady=8).pack(side=side)
    window.protocol('WM_DELETE_WINDOW',close)
    th=threading.Thread(target=srv.serve_forever,kwargs=dict(poll_interval=.22),daemon=True)
    th.start()
    def check():
        if th.is_alive():window.after(300,check)
        else:window.destroy()
    window.after(300,check)
    window.after(280,open_browser)
    window.deiconify()
    window.mainloop()
    if th.is_alive():srv.shutdown()
    th.join(3)

