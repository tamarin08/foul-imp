"""Reusable cabinet surround, illuminated nameplate and mechanical keys."""
import tkinter as tk
from tkinter import ttk
from math import sin,pi
from random import Random
from functools import lru_cache

PAPER='#fff1cf'
INK='#35251d'
GREEN='#204e40'
PLUM='#543959'
BLACK='#1b1514'
MINT='#b8ffbf'
LILAC='#e4bfff'

@lru_cache(maxsize=1)
def veneer():
    rng=Random(82)
    # A repeating walnut grain. The phase wraps at both seams.
    w,h=512,128
    lines=[rng.gauss(0,4) for _ in range(h)]
    data=bytearray()
    for j in range(h):
        for i in range(w):
            u=i*2*pi/w
            v=j+1.7*sin(u+0.049*j)+.45*sin(3*u+.098*j)
            tone=lines[int(v)%h]+6*sin(v*pi/8)+4*sin(v*pi/32)+rng.uniform(-2,2)
            data.extend((int(98+tone),int(49+tone*.67),int(33+tone*.53)))
    return b'P6 512 128 255\n'+data

def cabinet(parent,title):
    c=tk.Canvas(parent,bg='#592d20',bd=0,highlightthickness=0)
    c.pack(fill='both',expand=True)
    c.tile=tk.PhotoImage(master=c,data=veneer(),format='PPM')
    def paint(event):
        c.delete('grain')
        w,h=event.width,event.height
        for x in range(0,w,512):
            for y in range(0,h,128):
                c.create_image(x,y,image=c.tile,anchor='nw',tags='grain')
        for i,col in enumerate(('#241111','#cf9870','#8a5033','#693720')):
            c.create_line(i,h-i,i,i,w-i,i,fill=col,tags='grain')
            c.create_line(i,h-i-1,w-i-1,h-i-1,w-i-1,i,fill='#321815',tags='grain')
        for x in (16,w-16):
            for y in (16,h-16):
                c.create_oval(x-5,y-5,x+5,y+5,fill='#c3af8b',outline='#231816',tags='grain')
                c.create_line(x-3,y+2,x+3,y-2,width=2,fill='#5b4e3f',tags='grain')
        # Smoked glass with a grinning trace and angled horns.
        def polygon(coords,col):
            c.create_polygon(*coords,fill=col,tags='grain')
        polygon((35,12,55,25,77,25,97,12,92,38,40,38),LILAC)
        for d,col in enumerate(('#251418','#f5dfbc','#92826e','#171421','#25202b')):
            c.create_rectangle(34+d,24+d,98-d,67-d,outline=col,fill=col,tags='grain')
        for coords in ((47,36,57,41),(85,36,75,41),(55,49,66,57,77,49)):
            c.create_line(*coords,fill=MINT,width=3,smooth=True,capstyle='round',tags='grain')
        for dy,col in ((3,'#28130e'),(1,'#985933'),(0,PAPER)):
            c.create_text(114,42+dy,text=title,font=('Georgia',-37,'bold italic'),fill=col,anchor='w',tags='grain')
        if w>935:
            for n in range(11):
                x=400+n*8
                c.create_line(x,29,x,60,width=4,fill='#9e6341',capstyle='round',tags='grain')
                c.create_line(x,27,x,58,width=4,fill='#261610',capstyle='round',tags='grain')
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
    c=tk.Canvas(parent,bg=PAPER,height=24,highlightthickness=0)
    c.pack(fill='x')
    def draw(event):
        c.delete('all')
        c.create_rectangle(0,0,event.width,10,fill=BLACK,outline='')
        for x in range(26,event.width-10,32):
            c.create_oval(x-5,11,x+5,21,fill='#392f28',outline='#c3a781')
            for dx,col in enumerate(('#31251e','#776658','#dbc9b0','#fff6e2','#bca994','#6b5948')):
                c.create_line(x-3+dx,2,x-3+dx,16,fill=col)
    c.bind('<Configure>',draw)
