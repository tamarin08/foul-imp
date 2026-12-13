"""Pet-side adoption and lessons; no modal grabs or gameplay mutations."""
import tkinter as tk
import random
from .theme import AMBER,BG,MONO,PHOSPHOR,PURPLE,TEXT,SCREEN,GlassButton,title_strip
from .identity import TUTORIAL_STEPS,generate_name

LESSONS=[
    ('Name the Imp','',None),
    ('Interrupt','Tap the purple flames to silence me.', 'flames'),
    ('Squish','Press the glass to squish me.', 'squish'),
    ('Resize','Drag a corner to change my size.', 'resize'),
    ('Sound','Right-click for sound and opacity.', 'rightclick'),
    ('Control','Tap the dial to see Control.', 'dial'),
    ('Calendar','Tap the brown panel above the dial.', 'calendar'),
]

class AdoptionGuide(tk.Toplevel):
    def __init__(self,parent,identity,on_name,on_progress,on_close,position,icon,on_voice=None,on_calendar=None,
                 *,on_arrival=None,on_target=None,reduce_motion=False,start_step=0):
        super().__init__(parent);self.identity=identity;self.on_name=on_name;self.on_progress=on_progress;self.on_close=on_close;self.closed=False
        self.position=position;self.title('Meet your Foul Imp');self.configure(bg=BG);self.iconbitmap(str(icon))
        self.on_voice=on_voice
        self.on_calendar=on_calendar
        self.on_arrival=on_arrival
        self.on_target=on_target
        self.reduce_motion=reduce_motion
        self.step=start_step
        self.attributes("-topmost",True)
        self.arrival_job=None
        self.arrival_step=0
        self.arrival_started=False
        self.protocol('WM_DELETE_WINDOW',self.close);self.bind('<Escape>',lambda event:self.close())
        self.voice_seed=identity.voice_seed
        self.name=tk.StringVar(value=identity.name);self.note=tk.StringVar()
        self.body=tk.Frame(self,bg=BG,padx=18,pady=16);self.body.pack(fill='both',expand=True)
        if self.on_arrival:
            self.incoming_signal()
        else:
            self.render()

    def incoming_signal(self):
        self.title('Foul Imp — Incoming signal')
        title_strip(self.body,'Incoming signal',warning=True)
        self.signal=tk.StringVar(self,value='[ NO SIGNAL ]')
        tk.Label(self.body,textvariable=self.signal,bg=SCREEN,fg=PHOSPHOR,font=(MONO,14),
                 height=3,padx=12).pack(fill='x',pady=(12,4))
        actions=tk.Frame(self.body,bg=BG)
        actions.pack(fill='x',pady=(10,0))
        GlassButton(actions,'Skip intro',lambda:self.finish_arrival(False)).pack(side='left')
        GlassButton(actions,'Later',self.close).pack(side='right')
        self.update_idletasks()
        self.reposition()
        self.arrival_job=self.after_idle(self.start_signal)

    def start_signal(self):
        self.arrival_job=None
        self.tune_in()

    def tune_in(self):
        if self.closed or not self.on_arrival or self.arrival_job is not None:
            return
        self.arrival_step=0
        if self.reduce_motion:
            self.finish_arrival()
        else:
            self.arrival_started=True
            self.on_arrival(True)
            self.signal_frame()

    def signal_frame(self):
        frames=('· · ┆ · ·','░▒▓▒░░▓░','[ SIGNAL LOST ]','▓▒░▓▓░░▒','[ SIGNAL LOCKED ]')
        self.arrival_job=None
        if self.arrival_step==len(frames):
            self.finish_arrival()
            return
        self.signal.set(frames[self.arrival_step])
        self.arrival_step+=1
        self.arrival_job=self.after(550,self.signal_frame)

    def finish_arrival(self,perform=True):
        if not self.on_arrival:
            return
        self.cancel_arrival()
        arrival,self.on_arrival=self.on_arrival,None
        self.title('Meet your Foul Imp')
        if not self.arrival_started or not perform:
            arrival(perform)
        self.render()

    def cancel_arrival(self):
        if self.arrival_job is not None:
            self.after_cancel(self.arrival_job)
            self.arrival_job=None

    def render(self):
        for child in self.body.winfo_children():child.destroy()
        step=self.step
        _,description,action=LESSONS[step]
        name_prompt='Squish to keep this name' if self.identity.adopted else 'Squish the TV to adopt'
        title_strip(self.body,description or name_prompt,size=14)
        if self.on_target:self.on_target(action or 'squish')
        if step==0:
            name_entry=tk.Entry(self.body,textvariable=self.name,bg=SCREEN,fg=PHOSPHOR,insertbackground=PHOSPHOR,font=('Segoe UI',13))
            name_entry.pack(fill='x',pady=6)
            name_entry.bind('<Return>',lambda event:self.advance())
            choices=tk.Frame(self.body,bg=BG);choices.pack(anchor='w')
            GlassButton(choices,'Reroll',self.reroll).pack(side='left',padx=(0,6))
            if self.on_voice:GlassButton(choices,'Hear voice',lambda:self.on_voice(self.name.get(),self.voice_seed)).pack(side='left')
            tk.Label(self.body,textvariable=self.note,bg=BG,fg=PURPLE,wraplength=380).pack(anchor='w')
        row=tk.Frame(self.body,bg=BG);row.pack(fill='x',pady=10)
        if action=='calendar':
            tk.Label(self.body,text='Try “Call Sam tomorrow at 2 pm” and press Enter.',bg=BG,fg=TEXT,wraplength=330).pack()
        if action=='dial':
            tk.Label(self.body,text='Control → Settings → App → Abandon Imp archives your profile and starts afresh.',bg=BG,fg=TEXT,wraplength=310).pack()
        if action=='calendar' and self.on_calendar:
            GlassButton(row,'Open Imp Calendar',self.on_calendar,variant='primary').pack(side='left',padx=(0,8))
        label='Save name' if self.identity.adopted else 'Adopt'
        if step>0:label='Done' if action=='calendar' else 'Skip'
        GlassButton(row,label,self.advance,variant='primary' if not action else 'standard').pack(side='left',padx=(0,8))
        if step and action!='calendar':
            GlassButton(row,'Finish tour',self.finish_tour).pack(side='right')
        self.update_idletasks();self.reposition()

    def reroll(self):
        self.name.set(generate_name());self.voice_seed=random.SystemRandom().randrange(1,2147483647)
        self.note.set('Name and voice changed.')

    def reposition(self):
        x,y=self.position();width=self.winfo_reqwidth();height=self.winfo_reqheight()
        x=max(0,min(x-width-12,self.winfo_screenwidth()-width));y=max(0,min(y,self.winfo_screenheight()-height-50))
        self.geometry(f'+{x}+{y}')

    def finish_tour(self):
        self.on_progress(TUTORIAL_STEPS)
        self.close()

    def advance(self,*,adopt_by_squish=False):
        if self.closed or self.on_arrival:return 'break'
        if self.step==0:
            try:self.on_name(self.name.get(),self.voice_seed)
            except ValueError as exc:self.note.set(str(exc));return 'break'
        self.step+=1
        self.on_progress(self.step)
        if self.step>=TUTORIAL_STEPS:self.close()
        else:self.note.set('');self.render()
        return 'break'

    def observe(self,event):
        if self.closed:return False
        if self.step==0 and event=='squish':
            if self.on_arrival:self.finish_arrival(False)
            self.advance(adopt_by_squish=True)
            return True
        if self.on_arrival or LESSONS[self.step][2]!=event:return False
        self.advance()
        return True

    def close(self):
        if not self.closed:
            self.closed=True
            self.cancel_arrival()
            self.destroy()
            self.on_close()
        return 'break'


class Farewell(tk.Toplevel):
    def __init__(self,parent,name,on_frame,on_cancel,on_reset,icon,*,on_curse=None):
        super().__init__(parent)
        self.on_frame=on_frame
        self.on_cancel=on_cancel
        self.on_reset=on_reset
        self.on_curse=on_curse
        self.job=None
        self.title(f'Farewell, {name}')
        self.configure(bg=BG,padx=18,pady=16)
        self.iconbitmap(str(icon))
        self.resizable(False,False)
        title_strip(self,'Farewell',warning=True)
        self.caption=tk.StringVar(self)
        tk.Label(self,textvariable=self.caption,bg=SCREEN,fg=AMBER,font=('Segoe UI Semibold',15),
                 width=27,height=2,wraplength=300).pack(fill='x',pady=8)
        buttons=tk.Frame(self,bg=BG)
        buttons.pack(fill='x')
        keep=GlassButton(buttons,'Keep my Imp',self.cancel,variant='primary')
        keep.pack(side='left',padx=(0,8))
        GlassButton(buttons,'Skip farewell & reset',self.reset,variant='warning').pack(side='right')
        self.protocol('WM_DELETE_WINDOW',self.cancel)
        self.bind('<Escape>',lambda event:self.cancel())
        keep.focus_set()

    def start(self):
        self.frame(0)

    def frame(self,index):
        self.job=None
        scenes=(
            ('Wait.',2450,'sobbing','focus_finished',.65),
            ('NO!',1150,'frustrated','error',1.55),
            ('Stay haunted.',1750,'at_a_loss','dial',1.55),
        )
        if index==len(scenes):
            if self.on_curse:
                self.withdraw()
                self.on_curse()
                self.job=self.after(60_000,self.reset)
            else:
                self.reset()
            return
        line,delay,expression,cue,gain=scenes[index]
        self.caption.set(line)
        self.on_frame(line,expression,cue,gain)
        self.job=self.after(delay,lambda:self.frame(index+1))

    def close(self):
        if self.job is not None:
            self.after_cancel(self.job)
            self.job=None
        self.destroy()

    def cancel(self):
        self.close()
        self.on_cancel()
        return 'break'

    def reset(self):
        self.close()
        self.on_reset()
        return 'break'
