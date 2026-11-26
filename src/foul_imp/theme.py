"""Original mahogany / smoky purple / phosphor glass controls."""
import tkinter as tk
from tkinter import font as tkfont

BG='#181416'
PANEL='#292329'
MAHOGANY='#552c25'
PHOSPHOR='#b7f7c6'
PURPLE='#a79ab6'
TEXT='#e6dfe8'
DIM='#b3a7b8'


class GlassButton(tk.Canvas):
    def __init__(self,parent,text,command,**kw):
        self.font=tkfont.Font(family='Segoe UI',size=10)
        self.caption=text;self.command=command;self.hover=False;self.down=False
        width=self.font.measure(text)+30;height=self.font.metrics('linespace')+18
        background=parent.cget('background') if 'background' in parent.keys() else BG
        super().__init__(parent,width=width,height=height,bg=background,highlightthickness=0,takefocus=True,cursor='hand2',**kw)
        self.bind('<Configure>',lambda e:self.draw())
        self.bind('<Enter>',lambda e:self._state(hover=True));self.bind('<Leave>',lambda e:self._state(hover=False,down=False))
        self.bind('<ButtonPress-1>',lambda e:self._state(down=True))
        self.bind('<ButtonRelease-1>',self._release)
        self.bind('<space>',lambda e:self.invoke());self.bind('<Return>',lambda e:self.invoke())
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

    def set_text(self,text):
        self.caption=text;self.configure(width=self.font.measure(text)+30);self.draw()

    def draw(self):
        self.delete('all');w=max(int(self.cget('width')),self.winfo_width());h=max(int(self.cget('height')),self.winfo_height());r=7
        outline=PHOSPHOR if self.hover or self.focus_get()==self else '#796174'
        points=[r,1,w-r,1,w-1,1,w-1,r,w-1,h-r,w-1,h-1,w-r,h-1,r,h-1,1,h-1,1,h-r,1,r,1,1]
        self.create_polygon(points,smooth=True,splinesteps=16,fill='#422923' if self.down else '#5b342c' if self.hover else MAHOGANY,outline=outline,width=1)
        # Narrow beveled highlights and a glass shoulder, with a seven-pixel radius.
        self.create_line(r+1,3,w-r-1,3,fill='#9f8b9c' if self.hover else '#897481')
        self.create_rectangle(4,r,w-4,h//2,fill='#654d55' if self.hover else '#51414a',outline='')
        self.create_line(5,h//2,w-5,h//2,fill='#7b6270')
        self.create_text(w//2,h//2+1+(1 if self.down else 0),text=self.caption,fill=PHOSPHOR,font=self.font)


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
