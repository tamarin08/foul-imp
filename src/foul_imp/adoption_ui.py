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
    ('Control','Tap the dial to practise.', 'dial'),
    ('Calendar','Tap the brown panel above the dial.', 'calendar'),
]

class AdoptionGuide(tk.Toplevel):
    def __init__(self,parent,identity,on_name,on_progress,on_close,position,icon,on_voice=None,on_calendar=None,
                 *,on_arrival=None,on_target=None,reduce_motion=False,start_step=0):
        super().__init__(parent);self.identity=identity;self.on_name=on_name;self.on_progress=on_progress;self.on_close=on_close;self.closed=False
        self.position=position;self.title('Meet your Foul Imp');self.configure(bg=BG);self.iconbitmap(str(icon))
        self.icon_path=icon
        self.stage=None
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
            name_entry=tk.Entry(self.body,textvariable=self.name,bg=SCREEN,fg=PHOSPHOR,insertbackground=PHOSPHOR,font=('Segoe UI',-18))
            name_entry.pack(fill='x',pady=6)
            name_entry.bind('<Return>',lambda event:self.advance())
            choices=tk.Frame(self.body,bg=BG);choices.pack(anchor='w')
            GlassButton(choices,'Reroll',self.reroll).pack(side='left',padx=(0,6))
            if self.on_voice:GlassButton(choices,'Hear voice',lambda:self.on_voice(self.name.get(),self.voice_seed)).pack(side='left')
            tk.Label(self.body,textvariable=self.note,bg=BG,fg=PURPLE,wraplength=380).pack(anchor='w')
        row=tk.Frame(self.body,bg=BG);row.pack(fill='x',pady=10)
        if action=='calendar':
            tk.Label(self.body,text='Today opens ready to type. Ctrl + 2 jumps to Tomorrow. Use Year planner for imports or the dial → Control Room → Feeds for Canvas.',font=('Segoe UI',-17),justify='left',bg=BG,fg=TEXT,wraplength=330).pack()
        if action=='dial':
            tk.Label(self.body,text='Control Room → Settings → App → Abandon Imp archives your profile and starts afresh.',font=('Segoe UI',-17),justify='left',bg=BG,fg=TEXT,wraplength=310).pack()
        if action=='calendar' and self.on_calendar:
            GlassButton(row,'Open Imp Calendar',self.on_calendar,variant='primary').pack(side='left',padx=(0,8))
        label='Save name' if self.identity.adopted else 'Adopt'
        if step>0:label='Done' if action=='calendar' else 'Skip'
        GlassButton(row,label,self.advance,variant='primary' if not action else 'standard').pack(side='left',padx=(0,8))
        if step and action!='calendar':
            GlassButton(row,'Finish tour',self.finish_tour).pack(side='right')
        self.update_idletasks();self.reposition()

    def practice(self,stage):
        """Short, disposable rehearsals. No writes to the calendar or focus engine."""
        if self.closed:return
        self.stage=stage
        if self.on_target:self.on_target(None)
        if stage==4:
            self.stage=None
            self.render()
            return
        for child in self.body.winfo_children():child.destroy()
        title_strip(self.body,('EZ Ban Manager','Focus and breaks','Repeating reminders','Ultra Vital')[stage],size=14)
        note=tk.Label(self.body,bg=BG,fg=TEXT,font=('Segoe UI',-17),wraplength=350,justify='left',anchor='w')
        note.pack(fill='x',pady=8)
        row=tk.Frame(self.body,bg=BG)
        row.pack(fill='x')
        def onward():self.practice(stage+1)
        def key(text,action):
            button=GlassButton(row,text,action,variant='primary')
            button.pack(side='left',padx=(0,5))
            return button
        if stage==0:
            note.configure(text='The dial opens my controls. Try grouping a game in EZ Ban Manager. No real apps will be blocked.')
            key('Practise grouping',self.try_groups)
        elif stage==1:
            note.configure(text='Dial → Focus 25 minutes on… starts a timer for a task. Try a short rehearsal.')
            def begin():
                button.destroy()
                note.configure(text='On air  •  Fix the aerial     25:00\nPreview leaves your apps alone. To change blocking, use Settings → Focus.')
                key('Complete task',complete)
            def complete():
                for widget in row.winfo_children():widget.destroy()
                note.configure(text='Task complete. You earn break time for finishing tasks. Use the dial to spend five minutes when you have enough.')
                key('Try reminders',onward)
            button=key('Focus on a sample task',begin)
        elif stage==2:
            from .calendar_ui import capture_entry,display_time
            from datetime import date
            note.configure(text='Type a weekly task or edit this one. Press Enter to check it without saving.')
            field=tk.Entry(self.body,font=('Segoe UI',-18),bg=SCREEN,fg=PHOSPHOR,insertbackground=TEXT,width=32)
            field.pack(before=row,fill='x',pady=6)
            field.insert(0,'Fix the aerial every Friday at 2 pm')
            def check(event=None):
                try:entry=capture_entry(field.get(),date.today())
                except ValueError as exc:
                    note.configure(text=str(exc))
                    return 'break'
                info='  ·  '.join((entry.day,display_time(entry.clock) or 'Any time',entry.repeat))
                note.configure(text=info+'\nIn Calendar, press Enter to save. Tick off a repeating task to schedule the next one.')
                field.configure(state='readonly')
                button.destroy()
                key('Try an alarm',onward)
                return 'break'
            field.bind('<Return>',check)
            button=key('Check time',check)
            field.focus_set()
        else:
            note.configure(text='In Year planner, choose Ultra Vital and set a focus cutoff. For a 3 pm cutoff, when will I warn you?')
            def correct():
                for widget in row.winfo_children():widget.destroy()
                note.configure(text='2:30 pm. At 3 pm the full-screen prompt appears. Mark it done or press Esc for a 15-minute pause.')
                key('Find Calendar',onward)
            key('2:30 pm',correct)
            key('3 pm',lambda:note.configure(text='That’s the cutoff. The warning comes half an hour earlier. Try again.'))
        end=tk.Frame(self.body,bg=BG)
        end.pack(fill='x',pady=(10,0))
        GlassButton(end,'Skip',onward,variant='dark').pack(side='left')
        GlassButton(end,'Finish tour',self.finish_tour,variant='dark').pack(side='right')
        self.update_idletasks()
        self.reposition()

    def try_groups(self):
        from .ban_manager import BanManager
        panel=BanManager(self,None,None,None,self.icon_path,practice=True)
        self.withdraw()
        def resume(event):
            if event.widget is panel and not self.closed:
                self.deiconify()
                self.practice(1)
        panel.bind('<Destroy>',resume,add='+')
        panel.lift()
        panel.focus_set()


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
        if self.closed or self.stage is not None:return False
        if self.step==0 and event=='squish':
            if self.on_arrival:self.finish_arrival(False)
            self.advance(adopt_by_squish=True)
            return True
        if self.on_arrival or LESSONS[self.step][2]!=event:return False
        if event=='dial':
            self.step+=1
            self.on_progress(self.step)
            self.practice(0)
            return True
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
