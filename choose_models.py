"""Select trusted, local tools for one session without saving the paths."""
import os
from tkinter import Tk, StringVar, filedialog, ttk
import dashboard

ROLES=("SERVER","WRITER","REVIEW")
def apply_selection(paths):
    selection={"MCC_CE_"+role:paths[role].strip() for role in ROLES}
    if not all(selection.values()):
        raise dashboard.Rejected("Choose all three files first.")
    dashboard.config(selection)
    os.environ.pop("MCC_CE_ALTERNATE",None)
    os.environ.update(selection)

def choose():
    root=Tk()
    root.title("Community Edition | Local model selection")
    root.resizable(True,False)
    root.columnconfigure(0,weight=1)
    panel=ttk.Frame(root,padding=20)
    panel.grid(sticky="ew")
    panel.columnconfigure(0,weight=1)
    ttk.Label(panel,text="Local model selection",font=("Segoe UI",15,"bold")).grid(sticky="w")
    ttk.Label(panel,text="Use a trusted local executable and two different GGUF models. Paths apply to this session only.").grid(sticky="w",pady=(3,10))
    values={k:StringVar(root) for k in ROLES}
    message=StringVar(root)
    accepted=False
    def browse(role,label):
        pattern=("llama-server.exe" if os.name=="nt" else "llama-server") if role=="SERVER" else "*.gguf"
        path=filedialog.askopenfilename(parent=root,title=label,filetypes=[(label,pattern)])
        if path: values[role].set(path)
    def confirm():
        nonlocal accepted
        try:apply_selection({k:v.get() for k,v in values.items()})
        except dashboard.Rejected as err:
            message.set(str(err))
            return
        except (OSError,ValueError,RuntimeError):
            message.set("Cannot read the selected files. Check the paths and permissions.")
            return
        accepted=True
        root.destroy()
    for i,(k,label) in enumerate(zip(ROLES,("Local llama-server executable","Writing model","Review model"))):
        row=2+i*2
        ttk.Label(panel,text=label).grid(row=row,column=0,sticky="w",pady=(6,2))
        field=ttk.Entry(panel,textvariable=values[k],width=84)
        field.grid(row=row+1,column=0,sticky="ew")
        ttk.Button(panel,text="Browse…",command=lambda key=k,title=label:browse(key,title)).grid(row=row+1,column=1,padx=(8,0))
        if not i:field.focus_set()
    ttk.Label(panel,textvariable=message,foreground="#982b22").grid(row=8,column=0,sticky="w",pady=10)
    ttk.Button(panel,text="Cancel",command=root.destroy).grid(row=9,column=0,sticky="e")
    ttk.Button(panel,text="Start",command=confirm).grid(row=9,column=1,padx=(8,0))
    root.bind("<Escape>",lambda event:root.destroy())
    root.deiconify()
    root.lift()
    root.mainloop()
    return accepted

if __name__=="__main__" and choose():dashboard.main()
