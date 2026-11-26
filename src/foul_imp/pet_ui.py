"""Cancellable pet invitations and a local reaction sound cabinet."""
import tkinter as tk
from tkinter import ttk
from .theme import BG,PHOSPHOR,PURPLE,TEXT,MAHOGANY,GlassButton
from .sound_rules import EVENT_SOUNDS


class HazardPrompt(tk.Toplevel):
    def __init__(self,parent,name,on_accept,on_defer,icon):
        super().__init__(parent);self.closed=False
        self.on_accept=on_accept;self.on_defer=on_defer
        self.title('Foul Imp — CONTAINMENT FAILURE');self.configure(bg=BG);self.iconbitmap(str(icon))
        self.resizable(False,False)
        tk.Label(self,text='!!! CATASTROPHIC EGO PRESSURE !!!',bg=MAHOGANY,fg=PHOSPHOR,font=('Segoe UI',16),padx=24,pady=18).pack(fill='x')
        tk.Label(self,text='You have compressed an armed little nuisance.\nBragging rights are at immediate risk.\n\nThe Imp demands '+name+'.',bg=BG,fg=TEXT,font=('Segoe UI',11),padx=24,pady=20,wraplength=520).pack()
        row=tk.Frame(self,bg=BG);row.pack(padx=24,pady=10)
        GlassButton(row,'ACCEPT THE CHALLENGE',self.accept).pack(side='left',padx=8)
        GlassButton(row,'Tell him to wait',self.defer).pack(side='left',padx=8)
        tk.Label(self,text='Click his flames to cancel the entire performance.',bg=BG,fg=PURPLE,pady=12).pack()
        self.protocol('WM_DELETE_WINDOW',self.defer);self.bind('<Escape>',lambda event:self.defer())

    def dismiss(self):
        if self.closed:return
        self.closed=True;self.destroy()

    def accept(self):
        if not self.closed:self.dismiss();self.on_accept()
        return 'break'

    def defer(self):
        if not self.closed:self.dismiss();self.on_defer()
        return 'break'


class SoundCabinet(tk.Toplevel):
    def __init__(self,parent,player,on_save,on_preview,on_stop,icon):
        super().__init__(parent);self.player=player;self.on_save=on_save;self.on_preview=on_preview;self.on_stop=on_stop
        self.title('Foul Imp — Sound cabinet');self.configure(bg=BG);self.iconbitmap(str(icon))
        scale=max(1,self.winfo_fpixels('1i')/96)
        self.geometry(f'{min(round(700*scale),self.winfo_screenwidth()-80)}x{min(round(680*scale),self.winfo_screenheight()-100)}')
        self.protocol('WM_DELETE_WINDOW',self.close)
        tk.Label(self,text='THE NOISE DEPARTMENT',bg=MAHOGANY,fg=PHOSPHOR,font=('Segoe UI',18),pady=14).pack(fill='x')
        body=tk.Frame(self,bg=BG,padx=18,pady=12);body.pack(fill='both',expand=True)
        tk.Label(body,text='Preview any clip. Choose a reaction, then give it a sound.\nClips over two seconds are for previews; short reactions leave room for dialogue.',bg=BG,fg=TEXT,justify='left').pack(anchor='w',pady=8)
        self.event=tk.StringVar(value='squish_proud')
        events=ttk.Combobox(body,textvariable=self.event,values=list(EVENT_SOUNDS),state='readonly');events.pack(fill='x',pady=6)
        events.bind('<<ComboboxSelected>>',lambda event:self.refresh())
        row=tk.Frame(body,bg=BG);row.pack(fill='both',expand=True,pady=6)
        self.catalog=tk.Listbox(row,bg='#171b18',fg=PHOSPHOR,selectbackground=MAHOGANY,exportselection=False,height=10,font=('Consolas',11))
        self.catalog.pack(side='left',fill='both',expand=True)
        scroll=ttk.Scrollbar(row,command=self.catalog.yview);scroll.pack(side='right',fill='y');self.catalog.configure(yscrollcommand=scroll.set)
        self.names=list(player.manifest)
        for name in self.names:
            seconds=player.manifest[name]['seconds'];self.catalog.insert('end',f'{name:20} {seconds:5.2f}s'+('  [preview only]' if seconds>2 else ''))
        self.catalog.selection_set(0)
        self.catalog.bind('<<ListboxSelect>>',lambda event:self.refresh())
        actions=tk.Frame(body,bg=BG);actions.pack(fill='x',pady=8)
        for text,action in [('Preview clip',self.preview),('Stop audio',on_stop),('Use clip',self.assign)]:GlassButton(actions,text,action).pack(side='left',padx=(0,8))
        actions=tk.Frame(body,bg=BG);actions.pack(fill='x',pady=4)
        GlassButton(actions,'Silence this reaction',lambda:self.save('silent')).pack(side='left',padx=(0,8))
        GlassButton(actions,'Restore its default',lambda:self.save(None)).pack(side='left')
        self.status=tk.Label(body,bg=BG,fg=PURPLE,justify='left',wraplength=580,pady=12);self.status.pack(anchor='w')
        self.refresh()

    def chosen(self):
        selection=self.catalog.curselection()
        return self.names[selection[0]] if selection else None

    def refresh(self):
        event=self.event.get();custom=self.player.settings.sound_overrides.get(event)
        self.status.configure(text=f'{event}: {self.player.resolve(event) or "silent"}'+(' (your choice)' if custom else ' (pack default)'))

    def preview(self):
        if self.chosen():self.on_preview(self.chosen())

    def assign(self):
        name=self.chosen()
        if name and self.player.manifest[name]['seconds']<=2:self.save(name)
        else:self.status.configure(text='This long clip is available for preview. Choose a clip of two seconds or less for reactions.')

    def save(self,name):
        if name is None:self.player.settings.sound_overrides.pop(self.event.get(),None)
        else:self.player.settings.sound_overrides[self.event.get()]=name
        self.on_save();self.refresh()

    def close(self):self.on_stop();self.destroy()
