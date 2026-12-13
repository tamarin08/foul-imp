"""Reusable cabinet surround, illuminated nameplate and mechanical keys."""
import tkinter as tk
from tkinter import ttk
from pathlib import Path
import sys

PAPER='#fff1cf'
INK='#35251d'
GREEN='#204e40'
PLUM='#543959'
BLACK='#1b1514'
MINT='#b8ffbf'
LILAC='#e4bfff'

def material(widget,name):
    root=widget._root()
    cache=root.__dict__.setdefault('_materials',{})
    if name not in cache:
        base=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parents[2]))
        if name.startswith('pet:'):
            cache[name]=tk.PhotoImage(master=root,file=str(base/'assets/sprites'/(name[4:]+'-256.png')))
        else:
            folder='assets/materials' if name in ('pine','plum') else 'site'
            cache[name]=tk.PhotoImage(master=root,file=str(base/folder/(name+'.png')))
    return cache[name]

def tiles(c,name,w,h,tag='grain'):
    tile=material(c,name)
    for x in range(0,w,tile.width()):
        for y in range(0,h,tile.height()):
            c.create_image(x,y,image=tile,anchor='nw',tags=tag)

def screw(c,x,y):
    for r,col in enumerate(('#29130f','#e6cea2','#625039','#bca581','#d5c5ac')):
        a=7-r
        c.create_oval(x-a,y-a,x+a,y+a,outline=col,fill=col,tags='grain')
    c.create_line(x-4,y+3,x+4,y-1,width=2,fill='#ffebcc',tags='grain')
    c.create_line(x-4,y+2,x+4,y-2,width=2,fill='#42332a',tags='grain')

def plaque(parent,title):
    c=tk.Canvas(parent,height=42,width=120,bg=BLACK,highlightthickness=0)
    def paint(e):
        c.delete('all')
        tiles(c,'alloy',e.width,e.height)
        c.create_line(0,41,0,0,e.width,0,fill='#fff3d6',width=3)
        c.create_line(0,40,e.width-1,40,e.width-1,0,fill='#584739',width=3)
        for x in (15,e.width-16):screw(c,x,20)
        for y,colour in ((21,'#ecdbbb'),(20,'#281a13')):
            c.create_text(32,y,text=title,anchor='w',font=('Georgia',-22,'bold italic'),fill=colour)
    c.bind('<Configure>',paint)
    return c

def cabinet(parent,title):
    c=tk.Canvas(parent,bg='#592d20',bd=0,highlightthickness=0)
    c.pack(fill='both',expand=True)
    def paint(event):
        c.delete('grain')
        w,h=event.width,event.height
        tiles(c,'mahogany',w,h)
        for i,col in enumerate(('#241111','#cf9870','#8a5033','#693720')):
            c.create_line(i,h-i,i,i,w-i,i,fill=col,tags='grain')
            c.create_line(i,h-i-1,w-i-1,h-i-1,w-i-1,i,fill='#321815',tags='grain')
        for x in (16,w-16):
            for y in (16,h-16):
                screw(c,x,y)
        # A miniature of the real pet set into a metal-trimmed enamel badge.
        for d,col in enumerate(('#220f0a','#d0ae80','#fff0c9','#644a37','#271a16','#151519')):
            c.create_rectangle(30+d,4+d,104-d,74-d,outline=col,fill=col,tags='grain')
        if not hasattr(c,'badge'):c.badge=material(c,'pet:smug').subsample(4)
        c.create_image(67,39,image=c.badge,tags='grain')
        for dy,col in ((3,'#28130e'),(1,'#985933'),(0,PAPER)):
            c.create_text(114,42+dy,text=title,font=('Georgia',-37,'bold italic'),fill=col,anchor='w',tags='grain')
        if w>935:
            # Stamped faceplate beneath the speaker perforations.
            if not hasattr(c,'plate'):
                c.plate=tk.PhotoImage(master=c,width=170,height=48)
                c.plate.tk.call(c.plate,'copy',material(c,'alloy'),'-from',0,0,170,48)
            c.create_rectangle(397,16,572,69,fill='#231713',outline='#ad7858',tags='grain')
            c.create_image(399,18,image=c.plate,anchor='nw',tags='grain')
            c.create_line(399,65,399,18,568,18,fill='#ffebc8',tags='grain')
            c.create_line(399,66,569,66,569,18,fill='#5e4c38',width=2,tags='grain')
            for x in (412,555):screw(c,x,42)
            for n in range(13):
                x=430+n*9
                for y,col in ((29,'#fbe7c9'),(27,'#514139'),(29,'#20191a')):
                    c.create_line(x,y,x,57 if col=='#20191a' else y+30,width=5,fill=col,capstyle='round',tags='grain')
        # Polished metal edging reflecting the dark glass and the wood case.
        for i,colour in enumerate(('#301917','#b29176','#fff1d5','#7d6450','#473327')):
            c.create_line(12+i,h-13+i,12+i,77+i,w-12-i,77+i,w-12-i,h-13+i,fill=colour,tags='grain')
            c.create_line(12+i,h-13-i,w-12-i,h-13-i,fill=colour,tags='grain')
        c.tag_lower('grain')
    c.bind('<Configure>',paint)
    metal=tk.Frame(c,bg='#d5c3a1',highlightthickness=2,highlightbackground='#281812')
    metal.pack(fill='both',expand=True,padx=16,pady=(82,17))
    body=tk.Frame(metal,bg=BLACK,bd=3,relief='sunken')
    body.pack(fill='both',expand=True,padx=3,pady=3)
    return c,body

def nav_keys(parent,tabs):
    from .theme import GlassButton
    keys=[]
    def update(event=None):
        for n,key in enumerate(keys):
            key.variant='lit' if tabs.index('current')==n else 'dark'
            key.draw()
    for n,page in enumerate(tabs.tabs()):
        key=GlassButton(parent,tabs.tab(page,'text'),lambda p=page:tabs.select(p),variant='dark')
        key.pack(side='left',padx=2)
        keys.append(key)
    tabs.bind('<<NotebookTabChanged>>',update,add='+')
    update()

def deck(parent):
    st=ttk.Style(parent)
    st.layout('Deck.TNotebook.Tab',[])
    st.layout('Deck.TNotebook',[('Notebook.client',{'sticky':'nswe'})])
    st.configure('Deck.TNotebook',background=BLACK,borderwidth=0,tabmargins=0)
    return ttk.Notebook(parent,style='Deck.TNotebook')

def binding(parent):
    c=tk.Canvas(parent,bg=PAPER,height=30,highlightthickness=0)
    c.pack(fill='x')
    def draw(event):
        c.delete('all')
        tiles(c,'stock',event.width,30)
        c.create_rectangle(0,0,event.width,10,fill=BLACK,outline='')
        for x in range(26,event.width-10,32):
            c.create_oval(x-6,12,x+7,26,fill='#aa8055',outline='#fffcdd')
            c.create_oval(x-5,13,x+5,24,fill='#392f28',outline='#c3a781')
            for dx,col in enumerate(('#31251e','#776658','#dbc9b0','#fff6e2','#bca994','#6b5948')):
                c.create_line(x-3+dx,4,x-3+dx,20,fill=col,capstyle='round')
            for y,colour in ((6,'#fffaeb'),(8,'#ead4b8'),(15,'#766252'),(16,'#4e4032')):
                c.create_line(x-3,y,x+3,y,fill=colour)
    c.bind('<Configure>',draw)

class DayBand(tk.Canvas):
    """Cloth spine, split date drum and a recessed open-task counter."""
    def __init__(self,parent,offset):
        super().__init__(parent,height=82,width=1,highlightthickness=0,bg=(GREEN,PLUM)[offset])
        self.offset=offset
        self.day=None
        self.bind('<Configure>',self.draw)

    def refresh(self,day,count):
        self.day,self.count=day,count
        self.draw()

    def draw(self,event=None):
        w=self.winfo_width()
        if not self.day or w<100:return
        self.delete('all')
        tiles(self,('pine','plum')[self.offset],w,82)
        for y,col in ((0,'#bfa581'),(1,'#806454'),(2,'#382927'),(79,'#302123'),(80,'#1c1612'),(81,'#ebce9c')):
            self.create_line(0,y,w,y,fill=col)
        for y in (8,73):
            for d,col in ((1,'#211418'),(0,'#d0b490')):
                self.create_line(6,y+d,w-6,y+d,dash=(5,4),fill=col)
        for d,col in enumerate(('#100e0b','#efd6a7','#998168','#544533','#13110f')):
            self.create_rectangle(12+d,12+d,82-d,69-d,outline=col,fill=col)
        self.create_rectangle(17,17,77,40,fill='#342f2b',outline='')
        self.create_text(47,39,text=self.day.strftime('%d'),fill=PAPER,font=('Georgia',-36,'bold'))
        self.create_line(16,40,78,40,fill='#090706')
        for x in (16,73):self.create_rectangle(x,37,x+5,44,fill='#c6b391',outline='#4d4234')
        for dy,col in ((2,'#151310'),(0,PAPER)):
            self.create_text(94,26+dy,text=('Today','Tomorrow')[self.offset],font=('Georgia',-26,'bold italic'),anchor='w',fill=col)
        self.create_text(95,56,text=self.day.strftime('%A  /  %B' if w>410 else '%a  /  %b'),font=('Segoe UI Semibold',-16),anchor='w',fill=PAPER)
        if w>=325:
            x=w-50
            self.create_rectangle(x-38,17,x+38,63,fill='#151314',outline='#b79875')
            self.create_rectangle(x-37,18,x+37,61,fill='#0b1513',outline='#050606',width=2)
            self.create_text(x,33,text=str(self.count).zfill(2),font=('Consolas',-22,'bold'),fill=(MINT,LILAC)[self.offset])
            self.create_text(x,52,text='O P E N',font=('Consolas',-12,'bold'),fill='#f0dcb7')

def clock_strip(parent):
    from datetime import datetime
    c=tk.Canvas(parent,bg='#110e0d',height=38,width=1,highlightthickness=0)
    c.pack(side='left',expand=True,fill='x',padx=7)
    def paint(event=None):
        now=datetime.now()
        w=c.winfo_width()
        c.delete('all')
        if w<112:return
        c.create_rectangle(0,0,w-1,37,fill='#121b18',outline='#816d58')
        c.create_line(1,1,w-1,1,fill='#040706',width=3)
        c.create_text(w-10,19,text=now.strftime('%I:%M %p'),anchor='e',font=('Consolas',-19,'bold'),fill=MINT)
        if w<360:return
        length=w-142
        for n in range(49):
            x=16+length*n/48
            c.create_line(x,6,x,16 if n%6==0 else 11,fill='#e5cc9e')
            if n%6==0:c.create_text(x,26,text=str(n//2),fill='#dfc8ae',font=('Consolas',-12))
        x=16+length*(60*now.hour+now.minute)/1440
        c.create_line(x,4,x,33,width=3,fill='#ff875e')
        c.create_polygon(x-5,4,x+5,4,x,11,fill='#ffb576')
    def tick():
        paint()
        c.after(60000-datetime.now().second*1000,tick)
    c.bind('<Configure>',paint)
    tick()


class Ledger(tk.Canvas):
    """A ruled day sheet with actual check targets and a keyboard selection."""
    def __init__(self,parent,edit,finish):
        super().__init__(parent,bg=PAPER,highlightthickness=0,width=80,height=80,takefocus=True)
        self.rows=[]
        self.offset=0
        self.index=0
        self.edit=edit
        self.finish=finish
        self.line=51
        self.bind('<Configure>',self.paint)
        self.bind('<FocusIn>',self.paint)
        self.bind('<FocusOut>',self.paint)
        self.bind('<Button-1>',self.click)
        self.bind('<B1-Motion>',self.drag)
        self.bind('<ButtonRelease-1>',lambda e:setattr(self,'scrolling',False))
        self.scrolling=False
        self.bind('<Double-1>',lambda e:'break')
        self.bind('<MouseWheel>',lambda e:self.move(-1 if e.delta>0 else 1))
        self.bind('<Up>',lambda e:self.move(-1))
        self.bind('<Down>',lambda e:self.move(1))
        self.bind('<space>',lambda e:self.finish(self) if self.rows else None)
        self.bind('<Return>',lambda e:self.edit(None,self) if self.rows else None)

    def selection(self):
        return (self.rows[self.index].id,) if self.rows else ()

    def get_children(self):
        return tuple(r.id for r in self.rows)

    def show(self,rows):
        old=self.selection()
        self.rows=rows
        self.index=next((n for n,row in enumerate(rows) if (row.id,)==old),0)
        self.move(0)

    def move(self,delta):
        count=max(1,self.winfo_height()//self.line)
        self.index=max(0,min(len(self.rows)-1,self.index+delta))
        self.offset=max(0,min(max(0,len(self.rows)-count),self.index,max(self.index-count+1,self.offset)))
        self.paint()

    def drag(self,event):
        if self.scrolling:
            count=max(1,self.winfo_height()//self.line)
            self.offset=max(0,min(len(self.rows)-count,round(event.y*len(self.rows)/self.winfo_height()-count/2)))
            self.index=self.offset
            self.paint()

    def click(self,event):
        self.focus_set()
        if event.x>self.winfo_width()-12 and len(self.rows)*self.line>self.winfo_height():
            self.scrolling=True
            self.drag(event)
            return
        i=self.offset+event.y//self.line
        if i>=len(self.rows):return
        self.index=i
        self.paint()
        row=self.rows[i]
        if event.x>=self.winfo_width()-56 and row.task:
            if not row.done:self.finish(self)
        else:self.edit(None,self)
        return 'break'

    def paint(self,event=None):
        from tkinter.font import Font
        self.delete('all')
        w,h=self.winfo_width(),self.winfo_height()
        if w<50:return
        pen=Font(self,family='Segoe UI Semibold',size=-18)
        tiles(self,'stock',w,h)
        for y,col in enumerate(('#ac8966','#c7a67c','#ddbf94','#e5cda8','#f3deba')):
            self.create_line(0,y,w,y,fill=col)
        # Thin layers along the bottom of the tear-off pad.
        for y in range(0,h,self.line):
            n=self.offset+y//self.line
            if n==self.index and self.focus_get()==self and self.rows:
                self.create_rectangle(0,y,w,y+self.line,fill='#e7dfb5',outline='')
            self.create_line(0,y+self.line-1,w,y+self.line-1,fill='#c8bda3')
            if n>=len(self.rows):continue
            item=self.rows[n]
            cy=y+self.line//2
            ink='#786955' if item.done else '#9e281f' if item.vital else INK
            clock='Any time'
            if item.clock:
                hour,minute=map(int,item.clock.split(':'))
                clock=f'{hour%12 or 12}:{minute:02} '+('am' if hour<12 else 'pm')
            self.create_text(95,cy,anchor='e',text=clock,font=('Segoe UI Semibold',-16),fill=GREEN)
            title=('↻ ' if item.repeat!='Once' else '')+('! ' if item.vital else '')+item.title
            if pen.measure(title)>w-177:
                while title and pen.measure(title+'…')>w-177:title=title[:-1]
                title+='…'
            self.create_text(120,cy,anchor='w',text=title,font=pen,fill=ink)
            if item.task:
                x=w-31
                self.create_rectangle(x-9,cy-9,x+9,cy+9,outline='#806f56',width=2)
                if item.done:
                    self.create_line(x-6,cy,x-1,cy+5,x+11,cy-10,width=3,fill=GREEN)
                    self.create_line(118,cy,122+pen.measure(title),cy-1,fill=ink)
        for i,shade in enumerate(('#c1a779','#ddc496','#eedeb9','#f7e8c4')):
            self.create_line(i,0,i,h,fill=shade)
            self.create_line(w-i-1,0,w-i-1,h,fill=shade)
        for x in (106,109):self.create_line(x,0,x,h,fill='#dbaa8f')
        for i,colour in enumerate(('#70533c','#f8dfad','#bfa77e','#fdf0ce','#c6af85')):
            self.create_line(0,h-i-1,w,h-i-1,fill=colour)
        if len(self.rows)*self.line>h:
            size=max(15,h*h/(len(self.rows)*self.line))
            y=(h-size)*self.offset/max(1,len(self.rows)-h//self.line)
            self.create_line(w-5,y,w-5,y+size,width=5,fill='#a78c65')
