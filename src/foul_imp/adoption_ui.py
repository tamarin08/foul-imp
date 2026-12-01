"""Pet-side adoption and lessons; no modal grabs or gameplay mutations."""
import tkinter as tk
import random
from .theme import BG,PHOSPHOR,PURPLE,TEXT,MAHOGANY,GlassButton
from .identity import generate_name

LESSONS=[
    ('A terrible little roommate','Every desk deserves its own tiny menace.\nName yours. He will act like it was his idea.',None),
    ('Apply gentle indignity','Press the wooden TV body to squish me.\nMy organs are decorative. My outrage is real.','squish'),
    ('An ego in adjustable packaging','Drag a corner of the wooden TV frame.\nMake me larger and witness tasteful megalomania.','resize'),
    ('One dial. Minimal bureaucracy.','Click my channel dial for tasks, focus, breaks and games.\nThe control room is there when you need the details.','dial'),
    ('Emergency ego extinguisher','Click the purple flames to silence my current performance.\nIt stops chatter and challenges, not my mood or your tasks.','flames')]

class AdoptionGuide(tk.Toplevel):
    def __init__(self,parent,identity,on_name,on_progress,on_close,position,icon,on_voice=None):
        super().__init__(parent);self.identity=identity;self.on_name=on_name;self.on_progress=on_progress;self.on_close=on_close;self.closed=False
        self.position=position;self.title('Meet your Foul Imp');self.configure(bg=BG);self.iconbitmap(str(icon))
        self.on_voice=on_voice
        self.protocol('WM_DELETE_WINDOW',self.close);self.bind('<Escape>',lambda event:self.close())
        self.voice_seed=identity.voice_seed
        self.name=tk.StringVar(value=identity.name);self.note=tk.StringVar()
        self.body=tk.Frame(self,bg=BG,padx=18,pady=16);self.body.pack(fill='both',expand=True)
        self.render()

    def render(self):
        for child in self.body.winfo_children():child.destroy()
        step=min(self.identity.tutorial_step,4);title,description,_=LESSONS[step]
        tk.Label(self.body,text=f'{step+1} / 5   {title}',bg=MAHOGANY,fg=PHOSPHOR,font=('Segoe UI',13),padx=12,pady=10,wraplength=380).pack(fill='x')
        tk.Label(self.body,text=description,bg=BG,fg=TEXT,justify='left',wraplength=380,pady=14,font=('Segoe UI',10)).pack(anchor='w')
        if step==0:
            tk.Entry(self.body,textvariable=self.name,bg='#302a32',fg=PHOSPHOR,insertbackground=PHOSPHOR,font=('Segoe UI',13)).pack(fill='x',pady=6)
            GlassButton(self.body,'Summon another imp (name + voice)',self.reroll).pack(anchor='w',pady=4)
            if self.on_voice:GlassButton(self.body,'Hear the little menace',lambda:self.on_voice(self.name.get(),self.voice_seed)).pack(anchor='w',pady=4)
        tk.Label(self.body,textvariable=self.note,bg=BG,fg=PURPLE,wraplength=380).pack(anchor='w')
        row=tk.Frame(self.body,bg=BG);row.pack(fill='x',pady=10)
        GlassButton(row,'Adopt this nuisance' if step==0 else 'Next / skip this trick',self.advance).pack(side='left',padx=(0,8))
        GlassButton(row,'Later',self.close).pack(side='left')
        self.update_idletasks();self.reposition()

    def reroll(self):
        self.name.set(generate_name());self.voice_seed=random.SystemRandom().randrange(1,2147483647)
        self.note.set('New name. New obnoxious little voice. Preview it before adopting.')

    def reposition(self):
        x,y=self.position();width=self.winfo_reqwidth();height=self.winfo_reqheight()
        x=max(0,min(x-width-12,self.winfo_screenwidth()-width));y=max(0,min(y,self.winfo_screenheight()-height-50))
        self.geometry(f'+{x}+{y}')

    def advance(self):
        if self.closed:return 'break'
        if self.identity.tutorial_step==0:
            try:self.on_name(self.name.get(),self.voice_seed)
            except ValueError as exc:self.note.set(str(exc));return 'break'
        self.on_progress(min(5,self.identity.tutorial_step+1))
        if self.identity.tutorial_step>=5:self.close()
        else:self.note.set('');self.render()
        return 'break'

    def observe(self,event):
        if not self.closed and LESSONS[min(self.identity.tutorial_step,4)][2]==event:self.advance()

    def close(self):
        if not self.closed:self.closed=True;self.destroy();self.on_close()
        return 'break'
