"""ASCII arcade in an ordinary local app window, with keyboard and button controls."""
import tkinter as tk
from .minigames import CasketStack,RockPaperScissors,SnakeVersus
from .theme import BG,PANEL,PHOSPHOR,PURPLE,TEXT,MAHOGANY,GlassButton


class ArcadeWindow(tk.Toplevel):
    def __init__(self,parent,game,on_result,on_close,on_rematch,icon):
        super().__init__(parent)
        self.game=game;self.on_result=on_result;self.on_close=on_close;self.reported=False;self.closed=False
        self.tick_job=None;self.focus_check_job=None;self.running=False
        self.title('Foul Imp — ASCII Arcade');self.configure(bg=BG);self.iconbitmap(str(icon))
        self.minsize(650,620);self.protocol('WM_DELETE_WINDOW',self.close)
        scale=max(1.,self.winfo_fpixels('1i')/96)
        width=min(round(750*scale),self.winfo_screenwidth()-80);height=min(round(760*scale),self.winfo_screenheight()-100)
        self.geometry(f'{width}x{height}');self.minsize(min(round(650*scale),width),min(round(620*scale),height))
        tk.Label(self,text=game.name,bg=MAHOGANY,fg=PHOSPHOR,font=('Segoe UI',18),padx=18,pady=12).pack(fill='x')
        tk.Label(self,text=game.instructions,bg=BG,fg=PURPLE,font=('Segoe UI',10),wraplength=650,padx=16,pady=8).pack(fill='x')
        self.screen=tk.Text(self,height=23,width=58,bg='#121413',fg=PHOSPHOR,font=('Consolas',12),borderwidth=1,relief='solid',padx=16,pady=12,wrap='none',takefocus=False)
        self.screen.pack(fill='both',expand=True,padx=16,pady=6)
        self.message=tk.Label(self,text='',bg=BG,fg=TEXT,font=('Segoe UI',10),wraplength=650,padx=16,pady=8)
        self.message.pack(fill='x')
        controls=tk.Frame(self,bg=BG);controls.pack(pady=10)
        self.game_buttons=[]
        if isinstance(game,CasketStack):
            for amount in (1,2,3):
                button=GlassButton(controls,f'Take {amount}',lambda n=amount:self.move(n));button.pack(side='left',padx=6);self.game_buttons.append(button)
                self.bind(str(amount),lambda event,n=amount:self.move(n))
            self.focus_job=self.after_idle(self.focus_set)
        elif isinstance(game,RockPaperScissors):
            for key,choice in zip('rps',game.choices):
                GlassButton(controls,choice.title(),lambda c=choice:self.throw(c)).pack(side='left',padx=6)
                self.bind(key,lambda event,c=choice:self.throw(c))
                self.bind(key.upper(),lambda event,c=choice:self.throw(c))
            self.focus_job=self.after_idle(self.focus_set)
        elif isinstance(game,SnakeVersus):
            self.pause_button=GlassButton(controls,'Start round',self.toggle_snake);self.pause_button.pack(side='left',padx=6)
            for direction in ('left','up','down','right'):
                GlassButton(controls,direction.title(),lambda d=direction:self.steer(d)).pack(side='left',padx=3)
            for key,direction in {'Up':'up','Down':'down','Left':'left','Right':'right','w':'up','s':'down','a':'left','d':'right','W':'up','S':'down','A':'left','D':'right'}.items():
                self.bind('<'+key+'>',lambda event,d=direction:self.steer(d))
            self.bind('<space>',lambda event:self.toggle_snake())
            self.bind('<FocusOut>',self.check_focus_later)
            self.focus_job=self.after_idle(self.focus_set)
        else:
            self.guess_value=tk.StringVar();self.entry=tk.Entry(controls,textvariable=self.guess_value,font=('Consolas',16),width=5,bg=PANEL,fg=PHOSPHOR,insertbackground=PHOSPHOR)
            self.entry.pack(side='left',padx=8);GlassButton(controls,'Tune channel',self.guess).pack(side='left',padx=8)
            self.entry.bind('<Return>',lambda event:self.guess());self.focus_job=self.after_idle(self.entry.focus_set)
        footer=tk.Frame(self,bg=BG);footer.pack(fill='x',padx=16,pady=(0,16))
        GlassButton(footer,'Rematch',on_rematch).pack(side='left')
        GlassButton(footer,'Close arcade',self.close).pack(side='right')
        self.bind('<Escape>',self.escape)
        self.render()

    def escape(self,event):self.close();return 'break'

    def throw(self,choice):
        if not self.closed and self.game.status=='playing':self.game.play(choice);self.render()
        return 'break'

    def steer(self,direction):
        if not self.closed and self.running:self.game.turn(direction)
        return 'break'

    def toggle_snake(self):
        if self.closed or self.game.status!='playing':return 'break'
        self.running=not self.running
        if self.running:
            self.pause_button.set_text('Pause');self.message.configure(text='Arrows / WASD steer. Space pauses.');self.focus_set()
            if self.tick_job is None:self.tick_job=self.after(160,self.snake_tick)
        else:self.pause_snake()
        return 'break'

    def pause_snake(self):
        self.running=False
        if self.tick_job is not None:self.after_cancel(self.tick_job);self.tick_job=None
        self.pause_button.set_text('Resume')
        if not self.closed:self.message.configure(text='Paused. Press Space or Resume when ready.')

    def check_focus_later(self,event):
        if self.focus_check_job is None:self.focus_check_job=self.after_idle(self.pause_if_unfocused)

    def pause_if_unfocused(self):
        self.focus_check_job=None
        if self.closed:return
        widget=self.focus_displayof()
        if self.running and (widget is None or widget.winfo_toplevel()!=self):self.pause_snake()

    def snake_tick(self):
        self.tick_job=None
        if self.closed or not self.running or self.game.status!='playing':return
        self.game.step();self.render()
        if self.game.status=='playing':self.tick_job=self.after(160,self.snake_tick)
        else:self.running=False;self.pause_button.set_text('Round over')

    def move(self,amount):
        if self.closed or self.game.status!='playing':return
        try:self.game.move(amount)
        except ValueError as exc:self.message.configure(text=str(exc));return
        self.render()

    def guess(self):
        if self.closed or self.game.status!='playing':return
        try:self.game.guess(self.guess_value.get())
        except ValueError as exc:self.message.configure(text=str(exc));return
        self.guess_value.set('');self.render()

    def render(self):
        self.screen.configure(state='normal');self.screen.delete('1.0','end');self.screen.insert('1.0',self.game.ascii());self.screen.configure(state='disabled')
        self.message.configure(text=self.game.message)
        if self.game.status!='playing' and not self.reported:
            self.reported=True;self.on_result(self.game)

    def close(self):
        if self.closed:return
        self.closed=True
        for field in ('focus_job','focus_check_job','tick_job'):
            job=getattr(self,field,None)
            if job is not None:self.after_cancel(job);setattr(self,field,None)
        self.running=False
        self.on_close(self);self.destroy()
