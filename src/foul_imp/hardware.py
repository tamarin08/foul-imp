"""Small procedural Tk control surfaces. All artwork is drawn at native resolution."""
import tkinter as tk
from functools import lru_cache
from math import hypot
from struct import pack
from zlib import compress,crc32

COLOURS={
    'standard':('#f3e0bc','#33251e'),
    'paper':('#dcc9a4','#392417'),
    'lit':('#376b55','#cdffcf'),
    'primary':('#86dc99','#0b2a19'),
    'violet':('#c5a4da','#2d193a'),
    'dark':('#483e3b','#fff0d3'),
    'warning':('#863f2c','#fff0cb'),
    'field':('#19231e','#fcf1d9'),
    'silver':('#c6bba4','#36281a'),
    'ink':('#faf1d9','#36281a'),
}

def chunk(tag,data):
    return pack('>I',len(data))+tag+data+pack('>I',crc32(tag+data))

@lru_cache(maxsize=500)
def pixel(col,shine):
    channels=bytes.fromhex(col[1:])
    return bytes(max(0,min(255,round(value*(1+shine) if shine<0 else value+(255-value)*shine))) for value in channels)

@lru_cache(maxsize=256)
def surface(kind,w,h,pressed=False,light=False):
    base=COLOURS[kind][0]
    radius=7 if h>28 else 4
    data=bytearray()
    recessed=kind in ('field','ink')
    for y in range(h):
        data.append(0)
        t=y/(h-1)
        if recessed:
            tone=(-.78,-.48,-.28,-.14,-.07)[y] if y<5 else .01
            if y==h-1:tone=.38
        elif pressed:
            tone=-.44 if y<3 else -.12+.14*t
        else:
            # Rounded shoulder, specular horizon, concave centre and a bottom bevel.
            tone=.06+.21*(1-t*2) if t<.46 else -.12+.15*(t-.46)
            if y<4:tone=(-.68,.68,.38,.25)[y]
            if h-y<=5:tone=(-.8,-.55,-.39,-.28,.23)[h-y-1]
        if light:tone+=.1
        palette=[pixel(base,round(tone+delta,2)) for delta in (0,-.42,.18,-.22)]
        for x in range(w):
            dx=min(x,w-1-x)
            dy=min(y,h-y-1)
            distance=hypot(max(0,radius-dx),max(0,radius-dy))
            if distance>radius+1:
                data.extend(b'\0\0\0\0')
                continue
            k=1 if dx==0 or distance>radius-.5 else 2 if dx==1 else 3 if dx==2 and recessed else 0
            rgb=palette[k]
            if kind=='lit' and 7<=x<11 and 9<=y<h-9:rgb=b'\xb0\xff\xb3'
            if kind=='silver' and x in (w//2-4,w//2,w//2+4) and 5<=y<h-5:rgb=b'\x74\x67\x54'
            data.extend(rgb)
            data.append(round(255*min(1,radius+1-distance)))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',pack('>IIBBBBB',w,h,8,6,0,0,0))+chunk(b'IDAT',compress(data,1))+chunk(b'IEND',b'')

def cap(widget,kind,w,h,pressed=False,light=False):
    root=widget._root()
    cache=root.__dict__.setdefault('_caps',{})
    key=(kind,w,h,pressed,light)
    if key not in cache:
        if len(cache)>192:cache.pop(next(iter(cache)))
        cache[key]=tk.PhotoImage(master=root,data=surface(*key),format='png')
    return cache[key]

def controls(style):
    master=style.master
    if 'case.key' in style.element_names():return
    # Theme elements are held for the lifetime of this Tcl interpreter.
    images=master._root()._hardware=[]
    def pic(kind,w=32,h=36,down=False,hot=False):
        image=cap(master,kind,w,h,down,hot)
        images.append(image)
        return image
    def element(name,base,*states,border=0):
        style.element_create('case.'+name,'image',base,*states,border=border,padding=0,sticky='nswe')
    element('key',pic('dark'),('pressed',pic('dark',down=True)),('active',pic('dark',hot=True)),('focus',pic('lit')),border=(7,14,7,15))
    element('save',pic('primary'),('pressed',pic('primary',down=True)),('active',pic('primary',hot=True)),border=(7,14,7,15))
    element('selector',pic('dark'),('selected',pic('lit')),('active',pic('dark',hot=True)),border=(11,14,7,15))
    element('well',pic('field'),('focus',pic('field',hot=True)),border=6)
    def switch(on):
        image=tk.PhotoImage(master=master,width=62,height=27)
        image.tk.call(str(image),'copy',str(pic('field',53,27)))
        images.append(image)
        pos=27 if on else 3
        image.tk.call(str(image),'copy',str(pic('silver',23,21)),'-to',pos,3)
        led=6 if on else 32
        image.put('#73f798' if on else '#4a4640',to=(led,10,led+15,17))
        image.put('#ceffd1' if on else '#776e62',to=(led,10,led+15,12))
        return image
    element('indicator',switch(False),('selected',switch(True)))
    def arrow(direction):
        image=tk.PhotoImage(master=master,width=24,height=32 if direction=='down' else 16)
        image.tk.call(str(image),'copy',str(pic('standard',24,image.height())))
        images.append(image)
        for i in range(5):
            y=(14+i if direction=='down' else 5+i if direction=='lower' else 9-i)
            image.put('#32271d',to=(7+i,y,17-i,y+1))
        return image
    element('downarrow',arrow('down'),border=5)
    element('upper.uparrow',arrow('upper'),border=4)
    element('lower.downarrow',arrow('lower'),border=4)
    def box(name,children):
        return [(name,{'sticky':'nswe','children':children})]
    for name,key in [('TButton','key'),('Readable.TButton','key'),('Action.Readable.TButton','save'),('TNotebook.Tab','selector')]:
        prefix='Notebook' if name=='TNotebook.Tab' else 'Button'
        style.layout(name,box('case.'+key,box(prefix+'.padding',[(prefix+'.label',{'sticky':'nesw'})])))
        style.configure(name,font=('Segoe UI Semibold',-17),padding=(19,6,14,6))
        style.map(name,foreground=[('disabled','#ad9e92'),('selected','#bcffc6'),('active','#14281a' if key=='save' else '#fff2d7')])
    style.configure('TCheckbutton',font=('Segoe UI',-18))
    style.layout('TCheckbutton',box('Checkbutton.padding',[
        ('case.indicator',{'side':'left','sticky':'w'}),
        ('Checkbutton.focus',{'side':'left','children':[('Checkbutton.label',{'sticky':'w'})]})]))
    style.map('TCheckbutton',foreground=[('focus','#adffbd')])
    for name,prefix in [('TEntry','Entry'),('TCombobox','Combobox'),('TSpinbox','Spinbox')]:
        parts=[]
        if name=='TCombobox':parts.append(('case.downarrow',{'side':'right','sticky':'ns'}))
        if name=='TSpinbox':
            parts.append(('Spinbox.arrows',{'side':'right','sticky':'ns','children':[
                ('case.upper.uparrow',{'side':'top','sticky':'ew'}),
                ('case.lower.downarrow',{'side':'bottom','sticky':'ew'})]}))
        parts+=box(prefix+'.padding',[(prefix+'.textarea',{'sticky':'nswe'})])
        style.layout(name,box('case.well',parts))
        style.configure(name,padding=(8,5),font=('Segoe UI',-17),fieldbackground='#19231e')
        style.map(name,fieldbackground=[('readonly','#19231e')])
    element('plate',pic('dark'),('active',pic('lit')),border=(7,14,7,15))
    style.layout('Readable.Treeview.Heading',box('case.plate',box('Treeheading.padding',[('Treeheading.text',{'sticky':'nswe'})])))
    style.configure('Readable.Treeview.Heading',padding=(6,5),font=('Segoe UI Semibold',-17))
    element('thumb',pic('dark',16,30),border=(5,13,5,15))
    element('trough',pic('field',16,30),border=(5,13,5,15))
    style.layout('Vertical.TScrollbar',box('case.trough',[('case.thumb',{'expand':1,'sticky':'nswe'})]))

class Fader(tk.Canvas):
    """Notched level control with pointer drag and keyboard adjustments."""
    def __init__(self,parent,value,command,low=0,high=100,step=1,start=None,finish=None):
        super().__init__(parent,bg=parent.cget('bg'),height=60,width=250,highlightthickness=0,takefocus=True)
        self.value,self.command,self.low,self.high,self.step=value,command,low,high,step
        self.handle=cap(self,'silver',34,28)
        def move(event):
            fraction=(event.x-20)/max(1,self.winfo_width()-106)
            self.set(low+round(fraction*(high-low)/step)*step)
        def press(event):
            self.focus_set()
            if start:start(event)
            move(event)
        self.bind('<ButtonPress-1>',press)
        self.bind('<B1-Motion>',move)
        if finish:self.bind('<ButtonRelease-1>',finish)
        for key,d in [('Left',-1),('Right',1),('Down',-1),('Up',1)]:
            self.bind('<'+key+'>',lambda e,d=d:self.set(self.value.get()+d*self.step))
        for event in ('<Configure>','<FocusIn>','<FocusOut>'):self.bind(event,self.draw)
        trace=value.trace_add('write',self.draw)
        self.bind('<Destroy>',lambda e:value.trace_remove('write',trace))

    def set(self,v):
        v=max(self.low,min(self.high,v))
        if v!=self.value.get():
            self.value.set(v)
            self.command(str(v))

    def draw(self,*args):
        self.delete('all')
        width=self.winfo_width()
        if width<110:return
        f=(self.value.get()-self.low)/(self.high-self.low)
        length=width-106
        self.create_rectangle(5,28,width-71,39,fill='#090706',outline='#907b64' if self.focus_get()!=self else '#beffce')
        for i in range(31):
            x=20+length*i/30
            colour='#92ecad' if i/30<=f else '#706458'
            self.create_line(x,19,x,7 if i%5==0 else 13,fill=colour,width=2)
        x=20+length*f
        self.create_line(10,33,x,33,fill='#6ab581',width=3)
        self.create_image(x,33,image=self.handle)
        self.create_rectangle(width-61,13,width-2,49,fill='#0d1712',outline='#645b50')
        self.create_text(width-32,31,text=self.value.get(),font=('Consolas',-20,'bold'),fill='#baffcb')
