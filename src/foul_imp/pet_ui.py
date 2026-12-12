"""Cancellable pet invitations and a local reaction sound cabinet."""
import tkinter as tk
from tkinter import ttk
from .theme import BG,PHOSPHOR,PURPLE,TEXT,MAHOGANY,SCREEN,MONO,RIM,GlassButton,title_strip
from .sound_rules import EVENT_SOUNDS


class TimedFocusNotice(tk.Toplevel):
    def __init__(self,parent,title,cutoff,blocked,on_done,on_pause,on_dismiss):
        super().__init__(parent)
        self.title('Foul Imp — Focus cutoff' if blocked else 'Foul Imp — 30-minute warning')
        self.configure(bg=BG)
        self.attributes('-topmost',True)
        body=tk.Frame(self,bg=BG,padx=30,pady=24)
        body.pack(expand=True)
        title_strip(body,'Focus cutoff' if blocked else 'Time to start',size=17,warning=blocked)
        tk.Label(body,text=title,bg=BG,fg=TEXT,font=('Segoe UI Semibold',22),wraplength=550,
                 pady=18).pack(fill='x')
        time=cutoff.astimezone().strftime('%I:%M %p').lstrip('0')
        copy=('Finish the task, then mark it done. Press Esc if you need 15 more minutes.'
              if blocked else f'Focus cutoff at {time}. You have up to 30 minutes to get started.')
        tk.Label(body,text=copy,bg=BG,fg=PURPLE,font=('Segoe UI',12),wraplength=510).pack(pady=(0,18))
        actions=tk.Frame(body,bg=BG)
        actions.pack()
        GlassButton(actions,'Mark task done',on_done,variant='primary').pack(side='left',padx=6)
        exit_action=on_pause if blocked else on_dismiss
        GlassButton(actions,'Pause 15 min' if blocked else 'Dismiss',exit_action).pack(side='left',padx=6)
        self.protocol('WM_DELETE_WINDOW',exit_action)
        self.bind('<Escape>',lambda event:(exit_action(),'break')[1])
        if blocked:
            self.attributes('-fullscreen',True)
        else:
            self.resizable(False,False)


class FocusNotice(tk.Toplevel):
    def __init__(self,parent,app_name,reason,restricted,credits,position,on_tasks,on_break,on_pause,on_close):
        super().__init__(parent)
        self.withdraw()
        self.overrideredirect(True)
        self.attributes('-topmost',True)
        self.configure(bg=MAHOGANY,padx=1,pady=1)
        self.on_close=on_close
        body=tk.Frame(self,bg=BG,padx=12,pady=10)
        body.pack(fill='both',expand=True)
        title_strip(body,'Selected app minimized' if restricted else 'Focus reminder',size=12,warning=restricted)
        tk.Label(body,text=f'{app_name}\n{reason}',bg=BG,fg=TEXT,justify='left',anchor='w',
                 wraplength=290,font=('Segoe UI',10)).pack(fill='x',pady=(0,6))
        actions=tk.Frame(body,bg=BG)
        actions.pack(fill='x')
        for label,command in [('Tasks',on_tasks),('Take 5 min',on_break),('Pause 15 min',on_pause),('Dismiss',self.close)]:
            button=ttk.Button(actions,text=label,command=command,width=len(label)+1)
            button.pack(side='left',padx=(0,3))
            if command==on_break:
                self.break_button=button
        self.update_credits(credits)
        self.bind('<Escape>',lambda event:(self.close(),'break')[1])
        self.update_idletasks()
        x,y=position(self.winfo_reqwidth(),self.winfo_reqheight())
        self.geometry(f'+{x}+{y}')
        self.deiconify()
        self.expiry=self.after(14_000,self.close)

    def update_credits(self,credits):
        self.break_button.state(['!disabled' if credits>=5 else 'disabled'])

    def close(self):
        self.after_cancel(self.expiry)
        self.destroy()
        self.on_close()


class HazardPrompt(tk.Toplevel):
    def __init__(self,parent,name,on_accept,on_defer,icon):
        super().__init__(parent);self.closed=False
        self.on_accept=on_accept;self.on_defer=on_defer
        self.title('Foul Imp — CONTAINMENT FAILURE');self.configure(bg=BG);self.iconbitmap(str(icon))
        self.resizable(False,False)
        title_strip(self,'Catastrophic ego pressure',warning=True)
        tk.Label(self,text='Bragging rights are at immediate risk.\n\nYou compressed me. I demand '+name+'.',bg=BG,fg=TEXT,font=('Segoe UI',11),padx=24,pady=20,wraplength=520).pack()
        row=tk.Frame(self,bg=BG);row.pack(padx=24,pady=10)
        GlassButton(row,'Accept challenge',self.accept,variant='warning').pack(side='left',padx=8)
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
        title_strip(self,'Sound cabinet')
        body=tk.Frame(self,bg=BG,padx=18,pady=12);body.pack(fill='both',expand=True)
        tk.Label(body,text='Preview any clip. Choose a reaction, then give it a sound.\nClips over two seconds are for previews; short reactions leave room for dialogue.',bg=BG,fg=TEXT,justify='left').pack(anchor='w',pady=8)
        self.event=tk.StringVar(value='squish_proud')
        events=ttk.Combobox(body,textvariable=self.event,values=list(EVENT_SOUNDS),state='readonly');events.pack(fill='x',pady=6)
        events.bind('<<ComboboxSelected>>',lambda event:self.refresh())
        row=tk.Frame(body,bg=BG);row.pack(fill='both',expand=True,pady=6)
        self.catalog=tk.Listbox(row,bg=SCREEN,fg=PHOSPHOR,selectbackground=MAHOGANY,exportselection=False,height=10,font=(MONO,11),borderwidth=0,highlightthickness=1,highlightbackground=RIM,highlightcolor=PHOSPHOR)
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
