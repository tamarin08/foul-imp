"""Original mahogany / smoky purple / phosphor glass controls."""
import tkinter as tk
from tkinter import ttk
from tkinter import font as tkfont

BG='#191714'
PANEL='#252d29'
MAHOGANY='#542c24'
PHOSPHOR='#adffbd'
PURPLE='#c9a6ed'
TEXT='#fff1d4'
DIM='#d5cbb8'
BEZEL='#925544'
RIM='#716453'
SCREEN='#111b19'
SCANLINE='#15221b'
AMBER='#ffd0a0'
MONO='Consolas'


def imp_tv(parent,size=48,color=PURPLE,*,sleeping=False):
    """Horned station mascot, drawn in a 64-unit square."""
    scale=size/64
    background=ttk.Style(parent).lookup(parent.cget('style'),'background') if isinstance(parent,ttk.Frame) else parent.cget('bg')
    canvas=tk.Canvas(parent,width=size,height=size,bg=background or BG,highlightthickness=0)
    def shape(points,fill):
        canvas.create_polygon([v*scale for v in points],fill=fill)
    def stroke(points,ink,width=3):
        canvas.create_line([v*scale for v in points],fill=ink,width=width*scale,capstyle='round')
    stroke([21,3,32,16,43,3],color)
    shape([5,4,20,16,44,16,59,4,56,19,8,19],color)
    shape([3,19,7,15,57,15,61,19,61,53,57,57,7,57,3,53],color)
    shape([8,24,12,20,44,20,48,24,48,48,44,52,12,52,8,48],BG)
    for y in (27,38):
        canvas.create_oval(51*scale,(y-3)*scale,57*scale,(y+3)*scale,fill=BG,outline='')
    for x in (14,50):
        stroke([x,56,x,60],color,5)
    tilt=0 if sleeping else 5
    stroke([15,28,23,28+tilt],PHOSPHOR,4)
    stroke([41,28,33,28+tilt],PHOSPHOR,4)
    stroke([19,39,25,44,31,44,37,39],PHOSPHOR)
    return canvas


def station_header(parent):
    header=tk.Frame(parent,bg=BG)
    header.pack(fill='x',padx=14,pady=(9,8))
    imp_tv(header,round(parent.winfo_fpixels('1i')*.51)).pack(side='left',padx=(0,12))
    return header


def broadcast_bands(parent):
    # A continuous wood fascia with a brushed metal lower lip.
    rail=tk.Canvas(parent,height=16,highlightthickness=0,bg=MAHOGANY)
    rail.pack(fill='x',pady=(0,8))
    def draw(event):
        rail.delete('all')
        for y,colour in enumerate(('#aa7151','#703823','#663222','#542c24','#603122','#52291e','#693621','#602d22','#582b20','#442117','#321911','#201813','#d7c9ac','#938e81','#514f4a','#100e0d')):
            rail.create_line(0,y,event.width,y,fill=colour)
        for x in (10,event.width-16):
            rail.create_oval(x,3,x+6,9,fill='#b8ac95',outline='#251810')
            rail.create_line(x+1,6,x+6,6,fill='#493529')
    rail.bind('<Configure>',draw)


def tuner_style(style):
    style.configure('TNotebook',background=BG,borderwidth=0,tabmargins=(0,0,0,6))
    style.configure('TNotebook.Tab',bordercolor=BG,lightcolor=BG,darkcolor=BG)
    style.configure('TNotebook.Tab',padding=(14,8),font=('Segoe UI Semibold',12),
                    background=BG,foreground=DIM)
    style.map('TNotebook.Tab',foreground=[('selected',SCREEN),('active',TEXT)],
              background=[('selected',PHOSPHOR),('active',PANEL)])
    for control in ('TEntry','TCombobox','TSpinbox'):
        style.configure(control,fieldbackground=SCREEN,foreground=TEXT,insertcolor=PHOSPHOR,
                        bordercolor='#847662',lightcolor=SCREEN,darkcolor=SCREEN)
        style.map(control,bordercolor=[('focus',PHOSPHOR)])
    style.configure('TButton',background='#534136',foreground=TEXT,lightcolor='#534136',
                    darkcolor='#534136',bordercolor='#534136',padding=(10,6))
    style.configure('TCheckbutton',background=BG,foreground=TEXT,indicatorbackground=SCREEN)
    style.map('TCheckbutton',background=[('active',PANEL)],indicatorbackground=[('selected',PHOSPHOR)])
    style.configure('Vertical.TScrollbar',background=RIM,troughcolor=BG,arrowcolor=TEXT,
                    bordercolor=BG,lightcolor=RIM,darkcolor=BG)
    style.configure('Readable.Treeview',borderwidth=0,bordercolor=BG,lightcolor=BG,darkcolor=BG)
    style.configure('Readable.Treeview.Heading',borderwidth=0,lightcolor=PANEL,darkcolor=PANEL,bordercolor=PANEL)


def readable_controls(window):
    """High contrast surfaces for calendar and app-management forms."""
    style=ttk.Style(window)
    style.configure('Readable.TButton',font=('Segoe UI Semibold',11),padding=(12,7),
                    background='#47362c',foreground='#fff5ff',bordercolor='#655264')
    style.map('Readable.TButton',background=[('active','#614936')],
              foreground=[('disabled','#a79aa9')],bordercolor=[('focus',PHOSPHOR)])
    style.configure('Action.Readable.TButton',background=PHOSPHOR,foreground=SCREEN,lightcolor=PHOSPHOR,darkcolor='#528343')
    style.map('Action.Readable.TButton',background=[('active','#d1ffc2')])
    style.configure('Readable.Treeview',font=('Segoe UI',12),foreground='#fcf4fc',
                    background='#111b19',fieldbackground='#111b19',
                    rowheight=round(window.winfo_fpixels('1i')/3))
    style.configure('Readable.Treeview.Heading',font=('Segoe UI Semibold',11),
                    foreground='#f5eaf7',background='#45362d',padding=(7,7))
    style.map('Readable.Treeview',background=[('selected','#3d604b')],
              foreground=[('selected','#ffffff')])


def title_strip(parent, text, *, warning=False, size=16):
    """Give small windows the same cabinet trim and title treatment."""
    frame=tk.Frame(parent,bg=MAHOGANY,highlightthickness=1,highlightbackground=BEZEL)
    tk.Frame(frame,bg=AMBER if warning else '#ba82ec',height=3).pack(fill='x')
    tk.Label(frame,text=text,bg=MAHOGANY,fg=AMBER if warning else TEXT,
             font=('Georgia',size,'bold'),anchor='w',padx=16,pady=10).pack(fill='x')
    frame.pack(fill='x')
    return frame


class PetScreen(tk.Canvas):
    """A recessed portrait display with a static scanline texture."""
    def __init__(self,parent):
        super().__init__(parent,width=190,height=146,bg=PANEL,highlightthickness=0)
        self.photo=None
        self.bind('<Configure>',lambda event:self.draw())

    def show(self,photo):
        if photo is not self.photo:
            self.photo=photo
            self.draw()

    def draw(self):
        self.delete('all')
        width=self.winfo_width()
        height=self.winfo_height()
        if min(width,height)<16:
            return
        self.create_rectangle(2,2,width-2,height-2,fill='#100e12',outline=RIM)
        self.create_rectangle(6,6,width-6,height-6,fill=SCREEN,outline='#304b38')
        for row in range(9,height-7,4):
            self.create_line(8,row,width-8,row,fill=SCANLINE)
        if self.photo:
            self.create_image(width/2,height/2,image=self.photo)


class GlassButton(tk.Canvas):
    def __init__(self,parent,text,command,variant='standard',**kw):
        self.font=tkfont.Font(family='Segoe UI Semibold',size=-18)
        self.variant=variant
        self.caption=text;self.command=command;self.hover=False;self.down=False
        width=self.font.measure(text)+30;height=self.font.metrics('linespace')+18
        background=parent.cget('background') if 'background' in parent.keys() else BG
        super().__init__(parent,width=width,height=height,bg=background,highlightthickness=0,takefocus=True,cursor='hand2',**kw)
        self.bind('<Configure>',lambda e:self.draw())
        self.bind('<Enter>',lambda e:self._state(hover=True));self.bind('<Leave>',lambda e:self._state(hover=False,down=False))
        self.bind('<ButtonPress-1>',lambda e:self._state(down=True))
        self.bind('<ButtonRelease-1>',self._release)
        self.bind('<space>',lambda e:self.activate());self.bind('<Return>',lambda e:self.activate())
        self.bind('<FocusIn>',lambda e:self.draw());self.bind('<FocusOut>',lambda e:self.draw())
        self.draw()

    def _state(self,**values):
        for key,value in values.items():setattr(self,key,value)
        self.draw()

    def _release(self,event):
        inside=0<=event.x<self.winfo_width() and 0<=event.y<self.winfo_height()
        was_down=self.down;self.down=False;self.draw()
        if was_down and inside:self.invoke()

    def invoke(self):self.command()

    def activate(self):
        self.invoke()
        return 'break'

    def set_text(self,text):
        if self.caption==text:return
        self.caption=text;self.configure(width=self.font.measure(text)+30);self.draw()

    def draw(self):
        self.delete('all');w=max(int(self.cget('width')),self.winfo_width());h=max(int(self.cget('height')),self.winfo_height());r=7
        focused=self.focus_get()==self
        face,top,edge,ink={
            'standard':('#dfc9a4','#fffae8','#907958',SCREEN),
            'primary':('#74d695','#dbffde','#357456','#10291d'),
            'warning':('#78402d','#a65d43','#462117',TEXT),
            'lit':('#315344','#406854','#12231e',PHOSPHOR),
            'dark':('#342e2c','#554944','#181210',TEXT),
            'paper':('#eddbb8','#fff5df','#bba684','#453327'),
            'violet':('#b399c9','#eddbff','#826098','#26162d'),
        }[self.variant]
        def rgb(col):return bytes.fromhex(col[1:])
        def blend(a,b,k):
            return '#%02x%02x%02x'%tuple(int(x+(y-x)*k) for x,y in zip(rgb(a),rgb(b)))
        rim=PURPLE if focused else top if self.hover else edge
        for y in range(h):
            inset=(6,3,2,1,1,0)[min(y,h-y-1,5)]
            t=y/h
            if y in (0,h-1):colour=rim
            elif self.down:colour=blend(edge,face,min(1,t*4))
            elif y>=h-4:colour=edge
            else:colour=blend(top,face,min(1,t*1.7))
            self.create_line(inset,y,w-inset,y,fill=colour)
        self.create_line(1,5,1,h-6,fill=rim)
        self.create_line(w-2,5,w-2,h-6,fill=edge)
        self.create_text(w//2,h//2+(1 if self.down else -1),text=self.caption,fill=ink,font=self.font)


class PortraitButton(tk.Canvas):
    def __init__(self,parent,image,text,command):
        self.photo=image;self.caption=text;self.command=command;self.hover=False
        self.font=tkfont.Font(family='Segoe UI',size=10)
        super().__init__(parent,width=image.width()+22,height=image.height()+self.font.metrics('linespace')+24,bg=BG,highlightthickness=0,takefocus=True,cursor='hand2')
        self.bind('<Configure>',lambda e:self.draw())
        self.bind('<Enter>',lambda e:self.highlight(True));self.bind('<Leave>',lambda e:self.highlight(False))
        self.bind('<ButtonRelease-1>',lambda e:self.command())
        self.bind('<space>',lambda e:self.command());self.bind('<Return>',lambda e:self.command())
        self.draw()

    def highlight(self,value):self.hover=value;self.draw()

    def draw(self):
        self.delete('all');w=max(self.winfo_width(),int(self.cget('width')));h=max(self.winfo_height(),int(self.cget('height')));r=8
        self.create_polygon(r,1,w-r,1,w-1,1,w-1,r,w-1,h-r,w-1,h-1,w-r,h-1,r,h-1,1,h-1,1,h-r,1,r,1,1,smooth=True,fill='#40313e' if self.hover else PANEL,outline=PHOSPHOR if self.hover else '#625265',splinesteps=16)
        self.create_image(w//2,8+self.photo.height()//2,image=self.photo)
        self.create_text(w//2,h-self.font.metrics('linespace')//2-7,text=self.caption,fill=PHOSPHOR,font=self.font)
