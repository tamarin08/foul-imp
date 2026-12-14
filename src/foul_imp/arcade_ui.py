"""ASCII arcade in an ordinary local app window, with keyboard and button controls."""
import tkinter as tk
from .duels import BossDuel, DialHunt
from .minigames import RockPaperScissors,SnakeVersus
from .theme import BG,PHOSPHOR,PURPLE,TEXT,SCREEN,RIM,MONO,GlassButton,title_strip


class ArcadeWindow(tk.Toplevel):
    def __init__(self,parent,game,on_result,on_close,icon):
        super().__init__(parent)
        self.game=game;self.on_result=on_result;self.on_close=on_close;self.reported=False;self.closed=False
        self.tick_job=None;self.focus_check_job=None;self.running=False
        self.title('Foul Imp — ASCII Arcade');self.configure(bg=BG);self.iconbitmap(str(icon))
        self.minsize(650,620);self.protocol('WM_DELETE_WINDOW',self.close)
        scale=max(1.,self.winfo_fpixels('1i')/96)
        width=min(round(750*scale),self.winfo_screenwidth()-80);height=min(round(760*scale),self.winfo_screenheight()-100)
        self.geometry(f'{width}x{height}');self.minsize(min(round(650*scale),width),min(round(620*scale),height))
        title_strip(self,game.name if isinstance(game,BossDuel) else game.name.title())
        tk.Label(self,text=game.instructions,bg=BG,fg=PURPLE,font=('Segoe UI',12),wraplength=650,padx=16,pady=8).pack(fill='x')
        self.screen=tk.Text(self,height=23,width=58,bg=SCREEN,fg=PHOSPHOR,font=(MONO,12),borderwidth=0,highlightthickness=1,highlightbackground=RIM,padx=16,pady=12,wrap='none',takefocus=False)
        if not isinstance(game,(RockPaperScissors,SnakeVersus)):
            self.screen.configure(height=1,width=1,font=(MONO,-17),pady=8)
            self.screen.bind('<Configure>',self.fit_text)
        self.screen.pack(fill='both',expand=True,padx=16,pady=6)
        self.message=tk.Label(self,text='',bg=BG,fg=TEXT,font=('Segoe UI',12),wraplength=650,padx=16,pady=8)
        self.message.pack(fill='x')
        controls=tk.Frame(self,bg=BG);controls.pack(pady=10)
        if not isinstance(game,(RockPaperScissors,SnakeVersus)):
            self.choice_buttons=[]
            for index,choice in enumerate(game.choices):
                key=GlassButton(controls,f'{index+1}  {choice}',lambda i=index:self.throw(i))
                key.pack(side='left',padx=4)
                self.choice_buttons.append(key)
                self.bind(str(index+1),lambda event,i=index:self.throw(i))
            self.focus_job=self.after_idle(self.focus_set)
        elif isinstance(game,RockPaperScissors):
            for key,choice in zip('rps',game.choices):
                GlassButton(controls,choice.title(),lambda c=choice:self.throw(c)).pack(side='left',padx=6)
                self.bind(key,lambda event,c=choice:self.throw(c))
                self.bind(key.upper(),lambda event,c=choice:self.throw(c))
            self.focus_job=self.after_idle(self.focus_set)
        elif isinstance(game,SnakeVersus):
            self.pause_button=GlassButton(controls,'Start round',self.toggle_snake,variant='primary');self.pause_button.pack(side='left',padx=6)
            for direction in ('left','up','down','right'):
                GlassButton(controls,direction.title(),lambda d=direction:self.steer(d)).pack(side='left',padx=3)
            for key,direction in {'Up':'up','Down':'down','Left':'left','Right':'right','w':'up','s':'down','a':'left','d':'right','W':'up','S':'down','A':'left','D':'right'}.items():
                self.bind('<'+key+'>',lambda event,d=direction:self.steer(d))
            self.bind('<space>',lambda event:self.toggle_snake())
            self.bind('<FocusOut>',self.check_focus_later)
            self.focus_job=self.after_idle(self.focus_set)
        footer=tk.Frame(self,bg=BG);footer.pack(fill='x',padx=16,pady=(0,16))
        if isinstance(game,BossDuel):
            GlassButton(footer,'Hint',lambda:self.message.configure(text=game.hint())).pack(side='left')
        GlassButton(footer,'Close arcade',self.close).pack(side='right')
        self.bind('<Escape>',self.escape)
        self.render()

    def fit_text(self,event):
        size=max(12,min(21,int((event.width-38)/34),int((event.height-20)/20)))
        if getattr(self,'text_size',None)!=size:
            self.text_size=size
            self.screen.configure(font=(MONO,-size))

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

    def render(self):
        if isinstance(self.game,DialHunt):
            for i,button in enumerate(self.choice_buttons):
                button.set_text(f'{i+1}  {self.game.choices[i]}')
        self.screen.configure(state='normal');self.screen.delete('1.0','end');self.screen.insert('1.0',self.game.ascii());self.screen.configure(state='disabled')
        if isinstance(self.game,BossDuel):
            self.screen.tag_configure('cue',foreground='#ffce80')
            line=4 if self.game.boss==2 else 7
            self.screen.tag_add('cue',f'{line}.0',f'{line}.end')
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
