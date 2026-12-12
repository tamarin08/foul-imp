"""Original mahogany / smoky purple / phosphor glass controls."""
import tkinter as tk
from tkinter import ttk
from tkinter import font as tkfont

BG='#110f16'
PANEL='#251e30'
MAHOGANY='#48221e'
PHOSPHOR='#adff9b'
PURPLE='#dfbbff'
TEXT='#fff2db'
DIM='#d1c4d3'
BEZEL='#925544'
RIM='#554459'
SCREEN='#0b1915'
SCANLINE='#15221b'
AMBER='#ffd0a0'
MONO='Consolas'


class BroadcastHeader(tk.Canvas):
    """A cabinet fascia with a phosphor display and a bank of controls."""
    def __init__(self,parent,sprite):
        self.scale=parent.winfo_fpixels('1i')/96
        super().__init__(parent,height=round(88*self.scale),highlightthickness=0,bg=BG)
        self.controls=tk.Frame(self,bg=MAHOGANY)
        self.portrait=tk.PhotoImage(master=self,file=str(sprite)).subsample(max(1,round(3/self.scale)))
        self.bind('<Configure>',self.paint)

    def paint(self,event):
        self.delete('fascia')
        w,h=event.width,event.height
        for y in range(h):
            color=('#47221d','#542821','#50251f','#4a231e','#582b23')[y%5]
            self.create_line(0,y,w,y,fill=color,tags='fascia')
        for y,color in [(1,'#bf8062'),(4,'#281210'),(h-5,'#a66a53'),(h-2,'#2d1715')]:
            self.create_line(0,y,w,y,fill=color,tags='fascia')
        # Leave the foreground controls unobstructed at narrow window sizes.
        self.controls.place(x=h+6,y=h//2,anchor='w',width=max(1,w-h-22))
        self.create_rectangle(7,7,h, h-7,fill='#1b1026',outline='#ac806a',tags='fascia')
        self.create_image(h//2+3,h//2,image=self.portrait,tags='fascia')


def flame_trim(parent):
    """Layer curling violet flames above the tuner rail."""
    strip=tk.Canvas(parent,height=24,bg=BG,highlightthickness=0)
    strip.pack(fill='x')
    def draw(event):
        strip.delete('all')
        for layer,color in enumerate(('#432854','#754495','#b27be1')):
            for i,x in enumerate(range(-24,event.width+30,24)):
                top=(i*13+layer*7)%13+layer*5
                strip.create_polygon(x,24,x+10,18,x+5,top+4,x+20,top,
                                     x+12,top+6,x+25,15,x+31,24,
                                     smooth=True,fill=color)
        strip.create_line(0,23,event.width,23,fill='#e9beff')
    strip.bind('<Configure>',draw)


def tuner_style(style):
    style.configure('TNotebook',background=BG,borderwidth=0,tabmargins=(0,0,0,5))
    style.configure('TNotebook.Tab',padding=(14,9),font=('Segoe UI Semibold',12),
                    background='#302339',foreground=TEXT,bordercolor=BG,lightcolor=RIM,darkcolor=BG)
    style.map('TNotebook.Tab',background=[('selected',PHOSPHOR),('active','#56376a')],
              foreground=[('selected','#102416'),('active',TEXT)])
    for control in ('TEntry','TCombobox','TSpinbox'):
        style.configure(control,fieldbackground=SCREEN,foreground=TEXT,insertcolor=PHOSPHOR,
                        bordercolor='#665574',lightcolor=SCREEN,darkcolor=SCREEN)
        style.map(control,bordercolor=[('focus',PHOSPHOR)])
    style.configure('TButton',lightcolor='#584266',darkcolor='#1d1322',bordercolor=RIM)
    style.configure('TCheckbutton',background=BG,foreground=TEXT,indicatorbackground=SCREEN)
    style.map('TCheckbutton',background=[('active',PANEL)],indicatorbackground=[('selected',PHOSPHOR)])
    style.configure('Vertical.TScrollbar',background=RIM,troughcolor=BG,arrowcolor=TEXT,
                    bordercolor=BG,lightcolor=RIM,darkcolor=BG)


def readable_controls(window):
    """High contrast surfaces for calendar and app-management forms."""
    style=ttk.Style(window)
    style.configure('Readable.TButton',font=('Segoe UI Semibold',11),padding=(12,7),
                    background='#382d3a',foreground='#fff5ff',bordercolor='#655264')
    style.map('Readable.TButton',background=[('active','#504052')],
              foreground=[('disabled','#a79aa9')],bordercolor=[('focus',PHOSPHOR)])
    style.configure('Action.Readable.TButton',background=PHOSPHOR,foreground=SCREEN,lightcolor=PHOSPHOR,darkcolor='#528343')
    style.map('Action.Readable.TButton',background=[('active','#d1ffc2')])
    style.configure('Readable.Treeview',font=('Segoe UI',12),foreground='#fcf4fc',
                    background='#111b19',fieldbackground='#111b19',
                    rowheight=round(window.winfo_fpixels('1i')/3))
    style.configure('Readable.Treeview.Heading',font=('Segoe UI Semibold',11),
                    foreground='#f5eaf7',background='#3a2948',padding=(7,7))
    style.map('Readable.Treeview',background=[('selected','#3d604b')],
              foreground=[('selected','#ffffff')])


def title_strip(parent, text, *, warning=False, size=16):
    """Give small windows the same cabinet trim and title treatment."""
    frame=tk.Frame(parent,bg=MAHOGANY,highlightthickness=1,highlightbackground=BEZEL)
    tk.Frame(frame,bg=AMBER if warning else '#ba82ec',height=3).pack(fill='x')
    tk.Label(frame,text=text,bg=MAHOGANY,fg=AMBER if warning else TEXT,
             font=('Trebuchet MS',size,'bold'),anchor='w',padx=16,pady=10).pack(fill='x')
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
        self.font=tkfont.Font(family='Segoe UI Semibold',size=11)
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
        self.caption=text;self.configure(width=self.font.measure(text)+30);self.draw()

    def draw(self):
        self.delete('all');w=max(int(self.cget('width')),self.winfo_width());h=max(int(self.cget('height')),self.winfo_height());r=7
        focused=self.focus_get()==self
        surface,glass,edge,ink={
            'standard':('#362840','#493653','#83658d',TEXT),
            'primary':(PHOSPHOR,'#d1ffc2','#669c5a',SCREEN),
            'warning':('#452a22','#5b392c','#8c664c',AMBER),
        }[self.variant]
        outline=ink if self.hover or focused else edge
        points=[r,1,w-r,1,w-1,1,w-1,r,w-1,h-r,w-1,h-1,w-r,h-1,r,h-1,1,h-1,1,h-r,1,r,1,1]
        self.create_polygon(points,smooth=True,splinesteps=16,fill='#201b23' if self.down else glass if self.hover else surface,outline=outline,width=1)
        if not self.down:
            self.create_line(r+1,3,w-r-1,3,fill=edge)
            self.create_line(r,h-4,w-r,h-4,fill='#18121c',width=2)
        self.create_text(w//2,h//2+(1 if self.down else 0),text=self.caption,fill=ink,font=self.font)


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
