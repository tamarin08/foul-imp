from __future__ import annotations

import argparse
from collections import deque
import ctypes
from datetime import datetime,timedelta
from dataclasses import asdict
import json
import logging
import os
from pathlib import Path
import queue
import sqlite3
import subprocess
import sys
import time
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from tkinter import font as tkfont
import uuid
import threading

from .core import DIALOGUE_SIZES,Engine,State,REWARDS,utcnow,stamp,instant,protected,exact_path
from .storage import StateStore,archive_and_reset
from .reactions import Reactions
from .windows import WindowsAdapter,SingleInstance,activate_existing,quit_existing,instance_key
from .tray import Tray
from .voice import Voice,AUDITION
from .pet_window import NativePet,resize_release_speed
from .hardware import Fader
from .theme import station_header,broadcast_bands,tuner_style,GlassButton,PortraitButton,PetScreen,BG,PANEL,PHOSPHOR,TEXT,DIM,PURPLE,MAHOGANY,BEZEL,RIM,SCREEN,AMBER,MONO,readable_controls,title_strip
from .calendar_sync import FeedSecret,fetch_calendar,parse_calendar
from .sfx import SoundEffects
from .audio_duck import NotificationMixer
from .curse import static_wav
from .pcm_player import play_pcm
from .neural_voice import install_pack,pack_ready,voice_pack_path
from . import __version__
from .behaviors import BehaviorScheduler,mood_label,mood_expression
from .minigames import make_game,record_result,GAME_NAMES
from .arcade_ui import ArcadeWindow
from .pet_ui import FocusNotice,HazardPrompt,SoundCabinet,TimedFocusNotice
from .adoption_ui import AdoptionGuide,Farewell
from .identity import TUTORIAL_STEPS,validate_name
from .pet_life import PetCare,disposition
from .activity import TASK_TEMPLATES, recent_activity
from .browser_control import BrowserPublisher, site_from_input, valid_sites, setup_browser, disconnect_browser, browser_folder
from .ban_manager import BanManager
from .imp_calendar import CalendarStore,SOURCE_PREFIX,sync_tasks as sync_imp_calendar_tasks

ROOT=Path(sys._MEIPASS) if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[2]
MINT=PHOSPHOR
DIALOGUE_BACKGROUND='#0b1410'
DIALOGUE_FOREGROUND='#effff1'


class App:
    def __init__(self,profile:Path):
        self.browser_policy=BrowserPublisher(profile)
        self.browser_window=None
        self.agent_window=None
        self.ban_manager=None
        self.store=StateStore(profile);self.state=self.store.load();self.engine=Engine(self.state);self.pet_care=PetCare(self.state.pet);self.last_pet_tick=time.monotonic()
        self.imp_calendar_store=None
        self.calendar_process=None
        self.calendar_open_pending=False
        self.next_imp_calendar_sync=0.
        self.calendar_alarms=[]
        self.warned_calendar_alarms=set()
        self.timed_focus_notice=None
        self.timed_focus_key=None
        self.engine.calendar_vital_ids=set()
        self.adapter=WindowsAdapter();self.commands=queue.Queue();self.tray=Tray(ROOT/'assets/icon/foul-imp.ico',self.commands)
        self.voice=Voice(ROOT,self.state.settings,self.state.imp)
        self.sfx=SoundEffects(ROOT,self.state.settings);self.audio_preview_until=0.
        self.reactions=Reactions(ROOT/'assets/dialogue/en.json')
        self.preview_reactions=Reactions(ROOT/'assets/dialogue/en.json');self.preview_reaction=None;self.preview_kind=None
        self.audio_save_id=None
        self.behaviors=BehaviorScheduler(time.monotonic(),interval=self.state.settings.challenge_interval_minutes);self.behavior_expression=None;self.behavior_until=0.
        self.arcade_window=None;self.pending_challenge=None;self.recorded_games=set();self.runtime_resting=False
        self.challenge_until=0.
        self.challenge_prompt=None;self.sound_cabinet=None
        self.tutorial=None;self.quick_window=None;self.welcome_job=None;self.quick_menu=None
        self.farewell=None
        self.curse_cancel=None
        self.voice_pack_busy=False
        self.feed_secret=FeedSecret(profile/'calendar-feed.dpapi');self.sync_items=[];self.sync_busy=False;self.next_sync=0;self.sync_generation=0
        self.root=tk.Tk();self.root.title('Foul Imp — desktop pet');self.root.withdraw()
        self.notification_mix=NotificationMixer(ROOT)
        self.notification_job=None
        self.notification_active=False
        self.notification_idle=False
        self.root.configure(bg=BG)
        self.root.iconbitmap(str(ROOT/'assets/icon/foul-imp.ico'))
        self.images={};self.thumbs={};self.expression='neutral';self.manual_until=0
        self.size_slider_samples=None
        self.load_images()
        self.bubble_window=tk.Toplevel(self.root);self.bubble_window.withdraw();self.bubble_window.overrideredirect(True)
        self.bubble_window.configure(bg=DIALOGUE_BACKGROUND);self.bubble_window.attributes('-topmost',True)
        self.bubble=tk.Label(self.bubble_window,bg=DIALOGUE_BACKGROUND,fg=DIALOGUE_FOREGROUND,justify='center',highlightthickness=1,highlightbackground='#557a65')
        self.bubble.pack(fill='x')
        self.bubble_line=''
        self.bubble_style=None
        self.bubble_bounds=None
        self.bubble_alpha=None
        self.bubble_job=None
        self.pet_layer=NativePet(self.root,ROOT/'assets/sprites',self.commands,activation_name(profile))
        self.pet_layer.level_provider=lambda:self.voice.speech_level
        self.pet_layer.on_layout=self.queue_bubble_layout
        self.menu=tk.Menu(self.root,tearoff=False,bg=PANEL,fg=TEXT)
        self.menu.add_command(label='Mute',command=self.toggle_all_audio)
        self.menu.add_separator()
        self.state.settings.dialogue_follows_opacity=True
        self.opacity=tk.IntVar(value=self.state.settings.pet_opacity)
        self.menu.add_command(label='PET TRANSPARENCY',state='disabled')
        for value,label in [(100,'Solid'),(85,'15% transparent'),(70,'30% transparent'),(50,'50% transparent'),(35,'65% transparent'),(20,'80% transparent')]:
            self.menu.add_radiobutton(label=label,value=value,variable=self.opacity,command=self.apply_opacity)
        self.dialogue_size=tk.StringVar(value=self.state.settings.dialogue_size)
        dialogue_menu=tk.Menu(self.menu,tearoff=False,bg=PANEL,fg=TEXT)
        for label in DIALOGUE_SIZES:
            dialogue_menu.add_radiobutton(label=label,value=label,variable=self.dialogue_size,command=self.apply_dialogue_appearance)
        dialogue_menu.add_separator()
        dialogue_menu.add_command(label='Preview dialogue',command=self.preview_dialogue_appearance)
        self.menu.add_cascade(label='Dialogue text',menu=dialogue_menu)
        self.panel=tk.Toplevel(self.root);self.panel.title('Foul Imp — Control Room');self.panel.configure(bg=BG)
        dpi_scale=max(1.0,self.root.winfo_fpixels('1i')/96)
        width=min(int(1060*dpi_scale),self.root.winfo_screenwidth()-80)
        height=min(int(770*dpi_scale),self.root.winfo_screenheight()-120)
        self.panel.geometry(f'{width}x{height}')
        self.panel.minsize(min(int(920*dpi_scale),width),min(int(700*dpi_scale),height))
        self.panel.protocol('WM_DELETE_WINDOW',self.hide_panel)
        self.panel.iconbitmap(str(ROOT/'assets/icon/foul-imp.ico'))
        self.panel.withdraw()
        self.root.bind_all('<Escape>',lambda e:self.pause())
        self.root.bind_all('<Control-q>',lambda e:self.quit())
        self.configure_style();self.build_panel()
        self.pending_denial=None;self.last_tick=time.monotonic();self.last_save=self.last_tick
        self.focus_notice=None;self.notice_path=None;self.notice_action=None;self.next_focus_warning=0.
        self.status_text=self.store.status;self.last_policy=None;self.shutting_down=False
        self.place_pet()
        self.update_browser_policy(force_allow=True)
        if self.state.imp.adopted:self.react('startup')
        else:self.pet_layer.set_visible(False)
        self.refresh();self.root.after(500,self.tick)
        self.persist()
        if self.state.imp.tutorial_step<TUTORIAL_STEPS:self.welcome_job=self.root.after(1200,self.open_tutorial)

    def configure_style(self):
        style=ttk.Style(self.root);style.theme_use('clam')
        style.configure('.',background=BG,foreground=TEXT,font=('Segoe UI',-17))
        readable_controls(self.root)
        style.configure('TFrame',background=BG)
        style.configure('Card.TFrame',background=PANEL)
        style.configure('TLabel',background=BG,foreground=TEXT)
        style.configure('TButton',background=MAHOGANY,foreground=MINT,borderwidth=0,padding=(12,8))
        style.map('TButton',background=[('active','#475440'),('disabled','#272b25')],foreground=[('disabled','#777c72')])
        style.configure('TEntry',fieldbackground='#322b34',foreground=TEXT,insertcolor=MINT,padding=7)
        style.configure('TSpinbox',fieldbackground='#322b34',foreground=TEXT,background=MAHOGANY,arrowcolor=MINT,insertcolor=MINT,padding=5,bordercolor='#77637c',lightcolor='#77637c',darkcolor='#21191f')
        style.configure('TCombobox',fieldbackground='#322b34',background=MAHOGANY,foreground=TEXT,padding=5)
        style.map('TCombobox',fieldbackground=[('readonly','#322b34')],foreground=[('readonly',TEXT)])
        style.configure('TCheckbutton',background=BG,foreground=TEXT,padding=5)
        style.map('TCheckbutton',background=[('active',BG)])
        style.configure('TNotebook',background=BG,borderwidth=1,bordercolor=RIM,lightcolor=RIM,darkcolor=BG,tabmargins=(0,0,0,4))
        style.configure('TNotebook.Tab',background=PANEL,foreground=TEXT,padding=(14,8))
        style.map('TNotebook.Tab',background=[('selected','#263c30'),('active','#382d3b')],foreground=[('selected',MINT)])
        row_height=tkfont.Font(root=self.root,family='Segoe UI',size=10).metrics('linespace')+12
        style.configure('Treeview',background=PANEL,fieldbackground=PANEL,foreground=TEXT,rowheight=row_height,borderwidth=1,bordercolor=RIM,lightcolor=RIM,darkcolor=BG)
        style.configure('Treeview.Heading',background='#352b38',foreground=PURPLE,padding=(8,6),font=('Segoe UI Semibold',-16))
        style.map('Treeview',background=[('selected','#344a3b')],foreground=[('selected',MINT)])
        style.configure('Horizontal.TProgressbar',background=MINT,troughcolor='#383d32',borderwidth=0)

    def label(self,parent,text,size=11,color=TEXT,**kw):
        background=parent.cget('background') if 'background' in parent.keys() else BG
        return tk.Label(parent,text=text,bg=background,fg=color,font=('Georgia',-22,'bold italic') if size>=15 else ('Segoe UI',-18 if size>=11 else -16),**kw)

    def button(self,parent,text,command,**kw):
        return GlassButton(parent,text,lambda:self.guard(command),**kw)

    def build_panel(self):
        from .cabinet import cabinet,deck,nav_keys,BLACK
        tuner_style(ttk.Style(self.panel))
        surround,shell=cabinet(self.panel,'Control Room')
        header=tk.Frame(surround,bg=BLACK,padx=5,pady=5)
        header.place(relx=1,x=-32,y=41,anchor='e')
        self.button(header,'Calendar',self.open_imp_calendar,variant='primary').pack(side='right')
        self.header_audio=self.button(header,'Mute',self.toggle_all_audio,variant='dark')
        self.header_audio.pack(side='left',padx=(0,3))
        self.button(header,'Pause 15 min',self.pause,variant='dark').pack(side='left',padx=(0,3))
        nav=tk.Frame(shell,bg=BLACK)
        nav.pack(fill='x',padx=12,pady=(10,4))
        self.notebook=deck(shell)
        self.notebook.pack(fill='both',expand=True,padx=10)
        self.home=ttk.Frame(self.notebook);self.settings_page=ttk.Frame(self.notebook);self.preview_page=ttk.Frame(self.notebook)
        self.calendar_page=ttk.Frame(self.notebook)
        self.notebook.add(self.home,text='Dashboard');self.notebook.add(self.settings_page,text='Settings');self.notebook.add(self.calendar_page,text='Feeds')
        if not getattr(sys,'frozen',False):self.notebook.add(self.preview_page,text='Character lab')
        self.build_home();self.build_settings();self.build_preview();self.build_calendar()
        self.activity_page=ttk.Frame(self.notebook)
        self.notebook.insert(1,self.activity_page,text='Activity')
        self.notebook.enable_traversal()
        self.build_activity()
        self.notebook.bind('<<NotebookTabChanged>>',lambda event:self.refresh_activity())
        nav_keys(nav,self.notebook)
        self.footer=self.label(shell,'',9,DIM,anchor='w',justify='left',padx=16,pady=6,wraplength=1100)
        self.footer.pack(side='bottom',before=self.notebook,fill='x')

    def build_home(self):
        from .cabinet import BLACK,INK,PAPER,GREEN,PLUM
        console=tk.Frame(self.home,bg='#44362e',borderwidth=2,relief='raised')
        console.pack(side='bottom',fill='x',padx=8,pady=6)
        policy=tk.Frame(self.home,bg=BLACK)
        policy.pack(side='bottom',fill='x',padx=10)
        self.button(policy,'App groups',self.open_ban_manager,variant='dark').pack(side='right')
        self.block_off=self.button(policy,'Disable blocking',self.disable,variant='dark')
        self.policy_label=self.label(policy,'',11,MINT,anchor='w');self.policy_label.pack(fill='x')
        self.coverage_label=self.label(policy,'',9,DIM,anchor='w');self.coverage_label.pack(fill='x')
        content=tk.Frame(self.home,bg=BG);content.pack(fill='both',expand=True,padx=8,pady=8)
        right=tk.Frame(content,bg=SCREEN,width=264,padx=10,pady=8,bd=5,relief='sunken')
        right.pack(side='right',fill='y')
        right.pack_propagate(False)
        self.brand_label=tk.Label(right,text=self.state.imp.name[:18],font=('Georgia',-25,'bold italic'),bg=SCREEN,fg=MINT)
        self.brand_label.pack()
        self.home_image=PetScreen(right)
        self.home_image.pack(fill='x')
        self.pet_status=self.label(right,'',10,PURPLE,wraplength=235,justify='center')
        self.pet_status.pack(pady=5)
        self.subtitle=self.label(right,'',11,TEXT,wraplength=220,justify='center')
        self.subtitle.pack()
        left=tk.Frame(content,bg=PAPER,padx=14,pady=10)
        left.pack(side='left',fill='both',expand=True,padx=(0,12))
        row=tk.Frame(left,bg=PAPER);row.pack(fill='x',pady=(0,7))
        tk.Label(row,text='Task list',font=('Georgia',-28,'bold italic'),bg=PAPER,fg=GREEN).pack(side='left')
        self.button(row,'More options',lambda:self.task_dialog(initial_title=self.home_task_title.get()),variant='paper').pack(side='right')
        capture=tk.Frame(left,bg=PAPER);capture.pack(fill='x',pady=(0,8))
        self.home_task_title=tk.StringVar()
        field=tk.Entry(capture,textvariable=self.home_task_title,bg='#fffaf0',fg=INK,font=('Segoe UI',-19),relief='sunken',bd=2)
        field.pack(side='left',fill='both',expand=True,padx=(0,6))
        def add_inline():
            from .calendar_ui import capture_entry
            from datetime import date
            entry=capture_entry(self.home_task_title.get(),date.today())
            if self.imp_calendar_store is None:self.imp_calendar_store=CalendarStore(self.store.directory)
            self.imp_calendar_store.save(entry)
            self.sync_imp_calendar(utcnow())
            self.refresh()
            self.home_task_title.set('')
            field.focus_set()
        field.bind('<Return>',lambda event:self.guard(add_inline))
        self.button(capture,'Add task',add_inline,variant='primary').pack(side='right')
        style=ttk.Style(left)
        style.configure('Ledger.Treeview',background=PAPER,fieldbackground=PAPER,foreground=INK,font=('Segoe UI Semibold',-18),rowheight=42,borderwidth=0)
        style.map('Ledger.Treeview',background=[('selected','#cedec5')],foreground=[('selected',INK)])
        style.configure('Ledger.Treeview.Heading',background=GREEN,foreground=PAPER,font=('Segoe UI Semibold',-16),padding=6,lightcolor=GREEN,darkcolor=GREEN,bordercolor=GREEN)
        table=tk.Frame(left,bg=PAPER)
        self.tree=ttk.Treeview(table,columns=('title','difficulty','status'),show='headings',selectmode='browse',height=6,
                               style='Ledger.Treeview')
        for col,title,width in [('title','Task',260),('difficulty','Size',108),('status','Status',120)]:
            self.tree.heading(col,text=title);self.tree.column(col,width=width,minwidth=60,stretch=col=='title')
        task_scroll=ttk.Scrollbar(table,orient='vertical',command=self.tree.yview)
        self.tree.configure(yscrollcommand=task_scroll.set)
        self.tree.tag_configure('overdue',foreground='#952d1e')
        self.tree.tag_configure('active',foreground=GREEN)
        self.tree.tag_configure('completed',foreground='#706452')
        table.pack(fill='both',expand=True)
        def show_scroll(first,last):
            task_scroll.set(first,last)
            if float(first)<=0 and float(last)>=1:task_scroll.pack_forget()
            elif not task_scroll.winfo_manager():task_scroll.pack(before=self.tree,side='right',fill='y')
        self.tree.configure(yscrollcommand=show_scroll)
        self.tree.pack(in_=table,side='left',fill='both',expand=True)
        self.tree.bind('<Double-1>',lambda e:self.guard(lambda:self.task_dialog(self.selected())))
        self.empty_label=self.label(left,'Add your first task. Unscheduled backlog never blocks access.',10,DIM,wraplength=510)
        self.empty_label.configure(bg=PAPER,fg=INK)
        self.empty_label.pack(side='bottom',before=table,fill='x',pady=4)
        buttons=tk.Frame(left,bg=PAPER);buttons.pack(side='bottom',before=table,fill='x',pady=(5,0))
        for label,command in [('Complete',self.complete),('Edit',lambda:self.task_dialog(self.selected())),('Defer 1 hr',self.defer),('Skip',self.skip)]:
            self.button(buttons,label,command,variant='primary' if label=='Complete' else 'paper').pack(side='left',padx=(0,6))
        summary=tk.Frame(console,bg=SCREEN,padx=10,pady=8)
        summary.pack(side='right',fill='both',padx=8,pady=7)
        self.cards={}
        for index,(key,title) in enumerate([('satisfaction','Mood'),('credits','Break'),('focus','Timer')]):
            tk.Label(summary,text=title,font=(MONO,-16),fg=PURPLE,bg=SCREEN).grid(row=index,column=0,sticky='w',padx=(0,18))
            self.cards[key]=tk.Label(summary,text='',font=(MONO,-17,'bold'),fg=MINT,bg=SCREEN)
            self.cards[key].grid(row=index,column=1,sticky='e')
        bottom=tk.Frame(console,bg='#44362e',padx=10,pady=7)
        bottom.pack(side='left',fill='both',expand=True)
        self.label(bottom,'FOCUS',9,PURPLE).grid(row=0,column=0,sticky='w')
        self.focus_minutes=tk.StringVar(value='25');ttk.Spinbox(bottom,from_=1,to=480,textvariable=self.focus_minutes,width=5).grid(row=1,column=0,padx=(0,8))
        self.button(bottom,'Focus',self.focus,variant='primary').grid(row=1,column=1,padx=5)
        self.button(bottom,'Stop',self.stop_focus).grid(row=1,column=2,padx=5)
        self.label(bottom,'BREAK',9,PURPLE).grid(row=0,column=3,sticky='w',padx=(30,0))
        self.redeem_minutes=tk.StringVar(value='5');ttk.Spinbox(bottom,from_=5,to=30,textvariable=self.redeem_minutes,width=5).grid(row=1,column=3,padx=(30,8))
        self.button(bottom,'Take break',self.redeem).grid(row=1,column=4,padx=5)
        self.break_label=self.label(bottom,'',9,DIM);self.break_label.grid(row=2,column=0,columnspan=5,sticky='w',pady=(8,0))

    def build_activity(self):
        body=tk.Frame(self.activity_page,bg=BG,padx=20,pady=16)
        body.pack(fill='both',expand=True)
        self.label(body,'Last 7 days',17,MINT).pack(anchor='w')
        self.activity_summary=self.label(body,'',12,TEXT,anchor='w',pady=12)
        self.activity_summary.pack(fill='x')
        self.activity_table=ttk.Treeview(body,columns=('day','focus','tasks'),show='headings',height=7,selectmode='none',style='Readable.Treeview')
        self.activity_table.tag_configure('today',background=SCREEN,foreground=MINT)
        self.activity_table.tag_configure('alternate',background='#211b24')
        for key,label,width in (('day','Day',230),('focus','Focus time',150),('tasks','Tasks completed',150)):
            self.activity_table.heading(key,text=label)
            self.activity_table.column(key,width=width,anchor='w')
        for offset in range(7):
            tags=('today',) if offset==0 else ('alternate',) if offset%2 else ()
            self.activity_table.insert('','end',iid=str(offset),tags=tags)
        self.activity_table.pack(fill='x')
        self.label(body,'Focus history starts with this update. Completed tasks use your saved history.',9,DIM).pack(anchor='w',pady=10)

    def refresh_activity(self):
        if self.notebook.select()!=str(self.activity_page):
            return
        today=datetime.now().astimezone().date()
        completed=(instant(task.completed).astimezone().date() for task in self.state.tasks if task.status=='completed' and task.completed)
        rows=recent_activity(self.state.focus_history,completed,today)

        def duration(seconds):
            hours,minutes=divmod(int(seconds)//60,60)
            if hours:
                return f'{hours} h {minutes} min'
            return f'{minutes} min' if minutes or not seconds else '<1 min'

        self.activity_summary.configure(text=f'{duration(sum(row[1] for row in rows))} focused  ·  {sum(row[2] for row in rows)} tasks completed')
        for offset,(day,seconds,count) in enumerate(rows):
            label='Today' if offset==0 else day.strftime('%a, %b %d')
            self.activity_table.item(str(offset),values=(label,duration(seconds),count))

    def task_template_picker(self,parent,title,difficulty,repeat):
        choice=tk.StringVar(value='Choose a template…')
        picker=ttk.Combobox(parent,textvariable=choice,values=list(TASK_TEMPLATES),state='readonly')
        picker.pack(fill='x',pady=(0,10))
        last_suggestion=None

        def apply(event):
            nonlocal last_suggestion
            suggested,size,schedule=TASK_TEMPLATES[choice.get()]
            if not title.get().strip() or title.get()==last_suggestion:
                title.set(suggested)
            last_suggestion=suggested
            difficulty.set(size)
            repeat.set(schedule)

        picker.bind('<<ComboboxSelected>>',apply)
        return picker

    def build_settings(self):
        footer=tk.Frame(self.settings_page,bg=BG,padx=16,pady=10)
        footer.pack(side='bottom',fill='x')
        self.button(footer,'Save settings',self.apply_settings,variant='primary').pack(side='right')
        tabs=self.settings_tabs=ttk.Notebook(self.settings_page)
        tabs.pack(fill='both',expand=True,padx=12,pady=(10,0))
        pages=[]

        def settings_page(name):
            page=ttk.Frame(tabs)
            tabs.add(page,text=name)
            canvas=tk.Canvas(page,bg=BG,highlightthickness=0)
            scroll=ttk.Scrollbar(page,orient='vertical',command=canvas.yview)
            scroll.pack(side='right',fill='y')
            canvas.pack(side='left',fill='both',expand=True)
            canvas.configure(yscrollcommand=scroll.set)
            content=tk.Frame(canvas,bg=BG,padx=16,pady=18)
            item=canvas.create_window(0,0,window=content,anchor='nw')
            content.bind('<Configure>',lambda event:canvas.configure(scrollregion=canvas.bbox('all')))
            canvas.bind('<Configure>',lambda event:canvas.itemconfigure(item,width=event.width))
            pages.append((canvas,content))
            return content

        def side_by_side(page):
            columns=[]
            for index in range(2):
                page.columnconfigure(index,weight=1,uniform='settings')
                section=tk.Frame(page,bg=BG,bd=3,relief="ridge",padx=12,pady=10)
                section.grid(row=0,column=index,sticky='new',padx=(0,16) if index==0 else (16,0))
                columns.append(section)
            return columns

        a=settings_page('Focus')
        b,effects=side_by_side(settings_page('Audio'))
        pet,dialogue=side_by_side(settings_page('Pet'))
        app_page=settings_page('App')
        s=self.state.settings
        from .cabinet import plaque
        plaque(a,'Focus controls').pack(fill='x',pady=(0,8))
        self.enabled=tk.BooleanVar(value=s.enabled);self.preview=tk.BooleanVar(value=s.preview_only)
        ttk.Checkbutton(a,text='Enable enforcement for my selected apps',variable=self.enabled,command=self.apply_settings).pack(anchor='w')
        ttk.Checkbutton(a,text='Preview only (detect, never minimize)',variable=self.preview,command=self.apply_settings).pack(anchor='w')
        self.block_now=tk.BooleanVar(value=s.block_apps_now)
        ttk.Checkbutton(a,text='Block selected apps even outside focus',variable=self.block_now,command=self.apply_settings).pack(anchor='w')
        row=tk.Frame(a,bg=BG);row.pack(fill='x',pady=8)
        self.label(row,'Mode').pack(side='left',padx=(0,12));self.mode=tk.StringVar(value=s.mode)
        ttk.Combobox(row,textvariable=self.mode,values=['gentle','balanced','strict'],state='readonly',width=14).pack(side='left')
        self.label(a,'Strict: restrict selected apps and sites during focus.\nBalanced: restrict below the satisfaction threshold.',9,DIM,justify='left').pack(anchor='w')
        self.button(a,'Chrome site controls…',self.open_browser_controls).pack(anchor='w',pady=(6,10))
        row=tk.Frame(a,bg=BG);row.pack(fill='x',pady=8)
        self.threshold_vars=[]
        for label,value in [('Warn',s.warn_below),('Restrict',s.restrict_below),('Release',s.release_at)]:
            self.label(row,label).pack(side='left',padx=(0,5));var=tk.StringVar(value=str(value));self.threshold_vars.append(var)
            ttk.Spinbox(row,from_=0,to=100,textvariable=var,width=3).pack(side='left',padx=(0,10))
        self.button(a,'EZ Ban Manager…',self.open_ban_manager,variant='primary').pack(anchor='w',pady=(14,6))
        self.label(a,'Choose apps and Steam games, then organize them into groups.',9,DIM,justify='left',wraplength=440).pack(anchor='w')
        plaque(b,'Voice').pack(fill='x',pady=(0,8))
        self.sound=tk.BooleanVar(value=s.sound)
        ttk.Checkbutton(b,text='Enable character speech',variable=self.sound,command=self.apply_settings).pack(anchor='w')
        row=tk.Frame(b,bg=BG);row.pack(fill='x',pady=8)
        self.voice_engine=tk.StringVar(value=s.voice_engine)
        ttk.Combobox(row,textvariable=self.voice_engine,values=['bundled','kokoro','windows','espeak'],state='readonly',width=12).pack(side='left',padx=(0,10))
        self.voice_preset=tk.StringVar(value=s.voice_preset)
        ttk.Combobox(row,textvariable=self.voice_preset,values=['A','B','C'],state='readonly',width=5).pack(side='left')
        self.label(b,'A: Smug   ·   B: Gremlin   ·   C: Deadpan',10,MINT).pack(anchor='w')
        self.tv_voice=tk.BooleanVar(value=s.tv_voice)
        ttk.Checkbutton(b,text='CRT speaker coloration (bundled / eSpeak)',variable=self.tv_voice,command=self.apply_settings).pack(anchor='w')
        self.label(b,'The bundled voice works offline.',11,DIM).pack(anchor='w',pady=5)
        self.neural_status=tk.StringVar(value='Optional neural voice · 148 MB download')
        ttk.Label(b,textvariable=self.neural_status,wraplength=320).pack(anchor='w')
        self.button(b,'Get or use Kokoro voice…',self.choose_neural_voice).pack(anchor='w',pady=5)
        self.espeak_path=tk.StringVar(value=s.espeak_path)
        path_box=ttk.Entry(b,textvariable=self.espeak_path)
        if s.espeak_path:path_box.pack(fill='x',pady=5)
        self.button(b,'Choose installed eSpeak NG…',self.choose_espeak).pack(anchor='w')
        self.volume=tk.IntVar(value=s.volume)
        self.label(b,'Voice volume (0–100)').pack(anchor='w',pady=(10,0))
        Fader(b,self.volume,lambda v:self.change_volume('voice',v)).pack(fill='x')
        self.audition_line=tk.StringVar(value=AUDITION[0])
        ttk.Combobox(b,textvariable=self.audition_line,values=AUDITION,state='readonly',width=40).pack(fill='x',pady=6)
        row=tk.Frame(b,bg=BG);row.pack(fill='x',pady=5)
        self.button(row,'Audition preset',self.audition).pack(side='left',padx=(0,8))
        self.button(row,'Stop audio',self.stop_audio).pack(side='left')
        self.voice_label=self.label(b,'',9,DIM,wraplength=440,justify='left');self.voice_label.pack(anchor='w',pady=8)
        plaque(effects,'Sound effects').pack(fill='x',pady=(0,8))
        self.sfx_enabled=tk.BooleanVar(value=s.sfx_enabled)
        ttk.Checkbutton(effects,text='Enable sound effects',variable=self.sfx_enabled,command=self.apply_settings).pack(anchor='w')
        self.cartoon_sfx=tk.BooleanVar(value=s.cartoon_sfx)
        ttk.Checkbutton(effects,text='Use supplied cartoon clips for reactions',variable=self.cartoon_sfx,command=self.apply_settings).pack(anchor='w')
        self.sfx_volume=tk.IntVar(value=s.sfx_volume)
        self.label(effects,'Effects volume (independent of speech)').pack(anchor='w')
        Fader(effects,self.sfx_volume,lambda v:self.change_volume('effects',v)).pack(fill='x')
        self.sfx_choice=tk.StringVar(value='squish')
        self.button(effects,'Open sound cabinet',self.open_sound_cabinet).pack(anchor='w',pady=6)
        self.label(effects,'Preview clips and assign sounds to individual reactions.',9,DIM).pack(anchor='w')
        plaque(pet,'On the desktop').pack(fill='x',pady=(12,4))
        self.topmost=tk.BooleanVar(value=s.topmost);self.reduced=tk.BooleanVar(value=s.reduce_motion)
        ttk.Checkbutton(pet,text='Keep the pet on top',variable=self.topmost,command=self.apply_settings).pack(anchor='w')
        ttk.Checkbutton(pet,text='Reduce motion (no spring animation)',variable=self.reduced,command=self.apply_settings).pack(anchor='w')
        row=tk.Frame(pet,bg=BG);row.pack(fill='x',pady=5)
        self.label(row,'Pet size').pack(side='left',padx=(0,10));self.sprite_size=tk.IntVar(value=s.sprite_size)
        Fader(row,self.sprite_size,self.preview_size,128,768,8,self.begin_size_slider,self.finish_size_slider).pack(side='left')
        self.pet_behaviors=tk.BooleanVar(value=s.pet_behaviors);self.arcade_invites=tk.BooleanVar(value=s.arcade_invites)
        self.idle_chatter=tk.BooleanVar(value=s.idle_chatter)
        ttk.Checkbutton(pet,text='Occasional idle chatter (every 3–6 minutes)',variable=self.idle_chatter,command=self.apply_settings).pack(anchor='w')
        ttk.Checkbutton(pet,text='Idle gestures, dozing and wake-up reactions',variable=self.pet_behaviors,command=self.apply_settings).pack(anchor='w',pady=(16,0))
        ttk.Checkbutton(pet,text='Let the Imp invite me to ASCII minigames',variable=self.arcade_invites,command=self.apply_settings).pack(anchor='w')
        row=tk.Frame(pet,bg=BG);row.pack(fill='x',pady=6)
        self.label(row,'Challenge interval (minutes)').pack(side='left',padx=(0,8))
        self.arcade_stats_label=self.label(pet,'',10,MINT,justify='left')
        self.arcade_stats_label.pack(anchor='w')
        self.refresh_arcade_stats()
        self.challenge_interval=tk.StringVar(value=str(s.challenge_interval_minutes))
        ttk.Spinbox(row,from_=10,to=120,textvariable=self.challenge_interval,width=5).pack(side='left')
        self.label(pet,'Invitations wait for free time or earned leisure.\nThey never open a game window by themselves.',9,DIM,justify='left').pack(anchor='w')
        plaque(dialogue,'Dialogue').pack(fill='x',pady=(16,4))
        row=tk.Frame(dialogue,bg=BG);row.pack(fill='x',pady=(0,6))
        self.label(row,'Text size').pack(side='left',padx=(0,8))
        sizes=ttk.Combobox(row,textvariable=self.dialogue_size,values=tuple(DIALOGUE_SIZES),state='readonly',width=12)
        sizes.pack(side='left')
        sizes.bind('<<ComboboxSelected>>',lambda event:self.apply_dialogue_appearance())
        preview_dialogue=self.button(dialogue,'Preview dialogue',self.preview_dialogue_appearance)
        preview_dialogue.pack(anchor='w',pady=6)
        plaque(app_page,'App and files').pack(fill='x',pady=(0,8))
        for caption,command in (
            ('AI agents…',self.open_agents),
            ('Return pet to screen',lambda:self.place_pet(reset=True)),
            ('Export local data…',self.export),
            ('Add app shortcuts',self.install_shortcuts),
            ('Install update from file…',self.install_update),
            ('Rename Imp…',self.rename_imp),
        ):
            self.button(app_page,caption,command).pack(anchor='w',pady=4)
        self.button(app_page,'Abandon Imp…',self.abandon_imp,variant='warning').pack(anchor='w',pady=(16,4))

        for canvas,content in pages:
            def scroll_page(event,view=canvas):
                view.yview_scroll(-int(event.delta/120),'units')
                return 'break'

            def show_focused(event,view=canvas,page=content):
                start=view.canvasy(0)
                y=event.widget.winfo_rooty()-view.winfo_rooty()+start
                height=event.widget.winfo_height()
                bottom=start+view.winfo_height()
                if y<start:
                    view.yview_moveto(max(0,y-10)/max(1,page.winfo_height()))
                elif y+height>bottom:
                    view.yview_moveto((y+height-view.winfo_height()+10)/max(1,page.winfo_height()))

            widgets=[canvas,content]
            while widgets:
                widget=widgets.pop()
                widget.bind('<MouseWheel>',scroll_page,add='+')
                widget.bind('<FocusIn>',show_focused,add='+')
                widgets.extend(widget.winfo_children())

    def refresh_arcade_stats(self):
        stats=self.state.arcade
        self.arcade_stats_label.configure(text=f'All-time scores   You: {stats.wins}   Imp: {stats.losses}   Draws: {stats.draws}')

    def start_arcade(self,kind):
        if kind != self.pending_challenge or self.challenge_prompt is None or self.arcade_window is not None:
            return
        self.close_challenge_prompt()
        self.challenge_until=0.;self.pet_layer.gesture_until=0.
        self.pending_challenge=None;self.behaviors.defer_challenge(time.monotonic(),self.state.settings.challenge_interval_minutes)
        game=make_game(kind,satisfaction=self.state.satisfaction)
        self.arcade_window=ArcadeWindow(self.panel,game,self.arcade_finished,self.arcade_closed,ROOT/'assets/icon/foul-imp.ico')
        self.react('game_start')

    def arcade_closed(self,window):
        if self.arcade_window is window:
            self.arcade_window=None;self.behaviors.defer_challenge(time.monotonic(),self.state.settings.challenge_interval_minutes)

    def arcade_finished(self,game):
        if not record_result(self.state.arcade,game,self.recorded_games):return
        if len(self.recorded_games)>128:self.recorded_games={game.id}
        self.refresh_arcade_stats();self.persist();self.react({'won':'game_user_win','lost':'game_imp_win','draw':'game_draw'}[game.status])


    def defer_challenge(self):
        self.close_challenge_prompt()
        self.challenge_until=0.;self.pet_layer.gesture_until=0.
        self.pending_challenge=None;self.behaviors.defer_challenge(time.monotonic(),self.state.settings.challenge_interval_minutes)

    def pet_tick(self,mono,now,local,awake):
        settings=self.state.settings
        elapsed=mono-self.last_pet_tick;self.last_pet_tick=mono
        busy=(self.voice.priority>=0 or self.farewell is not None or self.welcome_job is not None or self.challenge_prompt is not None or (self.quick_window is not None and self.quick_window.winfo_exists()) or self.arcade_window is not None or self.tutorial is not None or self.pet_layer.pressed or mono<self.manual_until or
              (self.reactions.current is not None and mono<self.reactions.current.expires))
        self.runtime_resting=not awake or self.engine.paused(now)
        self.pet_care.tick(elapsed,self.runtime_resting)
        preview_awake=mono<max(self.manual_until,self.audio_preview_until) and not self.engine.paused(now)
        self.pet_layer.set_resting(self.runtime_resting and settings.pet_behaviors and not preview_awake)
        events=self.behaviors.tick(mono,awake=awake,paused=self.engine.paused(now),
            focus=self.state.focus_task is not None,obligations=bool(self.engine.obligations(now)),leisure=self.engine.leisure(now),busy=busy,
            enabled=settings.pet_behaviors,invites=settings.arcade_invites,interval=settings.challenge_interval_minutes,chatter=settings.idle_chatter)
        for event in events:
            if event.kind=='challenge':
                self.pending_challenge=self.behaviors.rng.choice(tuple(GAME_NAMES))
                self.react('game_offer')
                self.challenge_until=mono+20
                if self.reactions.current:
                    from dataclasses import replace
                    self.reactions.current=replace(self.reactions.current,expires=self.challenge_until)
                self.pet_layer.play_gesture('tippy',20)
            elif event.kind=='chatter':
                self.react('idle_proud' if self.state.satisfaction>=70 else 'idle_peeved' if self.state.satisfaction>=40 else 'idle_furious')
            elif event.kind in {'wake','preen','inspect','stretch','yawn'}:
                self.behavior_expression='disappointed' if event.kind=='yawn' or self.state.pet.energy<30 else 'jovial' if self.state.pet.bond>=35 and event.kind in {'preen','wake'} else event.expression;self.behavior_until=mono+4
                self.pet_layer.play_gesture('boast' if event.kind=='preen' else event.kind)

    def install_shortcuts(self):
        if not getattr(sys,'frozen',False):
            raise ValueError('Use the standalone Foul Imp.exe to add Desktop and Start menu shortcuts.')
        from .install import install_application
        result=install_application(Path(sys.executable),ROOT)
        self.status_text='App installed for your Windows account. Desktop and Start menu shortcuts are ready.'
        self.refresh()

    def install_update(self):
        from .update import read_update,version_parts

        chosen=filedialog.askopenfilename(parent=self.panel,title='Choose a Foul Imp update ZIP',
                                          filetypes=[('Foul Imp update ZIP','*.zip')])
        if not chosen:return
        try:
            with read_update(Path(chosen)) as update:
                if version_parts(update.version)<=version_parts(__version__):
                    raise ValueError('Choose a release newer than the running version.')
                confirmed=messagebox.askyesno('Install Foul Imp update',
                    f'Install Foul Imp {update.version} from this file? Only continue if you trust its source.\n\n'
                    'Foul Imp will close after installation. Reopen it from your usual shortcut.',
                    parent=self.panel,default=messagebox.NO)
                if not confirmed:return
                update.install(ROOT)
        except (OSError,ValueError,subprocess.SubprocessError) as error:
            messagebox.showerror('Foul Imp update',str(error),parent=self.panel)
            return
        self.quit()

    def build_preview(self):
        self.label(self.preview_page,'CHARACTER LAB',14,PURPLE).pack(anchor='w',pady=(16,4))
        self.label(self.preview_page,'Preview art and reactions. These buttons never change satisfaction, credits, or access.',10,DIM).pack(anchor='w',pady=(0,14))
        grid=tk.Frame(self.preview_page,bg=BG);grid.pack(fill='x')
        self.preview_buttons=[]
        for i,key in enumerate(self.images):
            thumb=tk.PhotoImage(file=str(ROOT/f'assets/sprites/{key}-256.png')).subsample(2)
            self.thumbs[key]=thumb
            btn=PortraitButton(grid,thumb,key.replace('_',' '),lambda k=key:self.preview_expression(k))
            btn.grid(row=i//5,column=i%5,padx=6,pady=6,sticky='ew');self.preview_buttons.append(btn)
        for col in range(5):grid.columnconfigure(col,weight=1)
        row=tk.Frame(self.preview_page,bg=BG);row.pack(fill='x',pady=20)
        for label,event in [('Task completed','complete'),('Last task completed','last_complete'),('Confirmed denial','denial'),('Imp error','error')]:
            self.button(row,label,lambda e=event:self.react(e,confirmed=True,preview=True)).pack(side='left',padx=(0,8))
        self.label(self.preview_page,'Visual previews are silent. Use Speak this line to audition the current line and its sound cue.\nPreviews never alter tasks, credits, or enforcement.',10,DIM,justify='left').pack(anchor='w')
        row=tk.Frame(self.preview_page,bg=BG);row.pack(fill='x',pady=10)
        self.dialogue_event=tk.StringVar(value='squish_outraged')
        ttk.Combobox(row,textvariable=self.dialogue_event,values=list(self.reactions.rules),state='readonly',width=22).pack(side='left',padx=(0,10))
        self.button(row,'Preview another line',lambda:self.react(self.dialogue_event.get(),confirmed=True,preview=True)).pack(side='left')
        count=sum(len(rule['lines']) for rule in self.reactions.rules.values())
        self.label(row,f'{count} original lines / macabre, petty, insufferable',9,DIM).pack(side='left',padx=12)
        row=tk.Frame(self.preview_page,bg=BG);row.pack(fill='x',pady=6)
        self.button(row,'Speak this line',self.audition_dialogue).pack(side='left',padx=(0,8))
        self.button(row,'Stop audio',self.stop_audio).pack(side='left')
        self.preview_line_label=self.label(row,'Choose a preview to see its line ID.',9,DIM)
        self.preview_line_label.pack(side='left',padx=12)

    def load_images(self):
        manifest=json.loads((ROOT/'assets/sprites/manifest.json').read_text(encoding='utf-8-sig'))
        self.images={entry['id']:tk.PhotoImage(file=str(ROOT/f"assets/sprites/{entry['id']}-256.png")) for entry in manifest['expressions']}

    def build_calendar(self):
        body=tk.Frame(self.calendar_page,bg=BG,padx=16,pady=16);body.pack(fill='both',expand=True)
        self.label(body,'CANVAS / READ-ONLY ASSIGNMENT INBOX',14,PURPLE).pack(anchor='w')
        self.label(body,'No extension required. Add a permitted calendar feed, or import an exported .ics file.\nA calendar feed provides dates and titles; it does not prove that work was submitted.',10,DIM,justify='left').pack(anchor='w',pady=8)
        row=tk.Frame(body,bg=BG);row.pack(fill='x',pady=5)
        self.label(row,'School Canvas URL (optional)').pack(side='left',padx=(0,12))
        self.canvas_url=tk.StringVar(value=self.state.settings.canvas_base_url)
        ttk.Entry(row,textvariable=self.canvas_url,width=42).pack(side='left',fill='x',expand=True)
        self.button(row,'Save school URL',self.save_canvas_url).pack(side='left',padx=10)
        self.label(body,'Leave blank until you choose a school. This address alone does not connect an account.',9,DIM).pack(anchor='w')
        row=tk.Frame(body,bg=BG);row.pack(fill='x',pady=(14,6))
        self.label(row,'Private calendar-feed URL').pack(side='left',padx=(0,12))
        self.feed_url=tk.StringVar();ttk.Entry(row,textvariable=self.feed_url,show='•',width=42).pack(side='left',fill='x',expand=True)
        self.button(row,'Save feed & scan',self.connect_feed).pack(side='left',padx=10)
        self.label(body,'The private feed is encrypted with your Windows user account and excluded from data exports.',9,DIM).pack(anchor='w')
        row=tk.Frame(body,bg=BG);row.pack(fill='x',pady=8)
        self.calendar_auto=tk.BooleanVar(value=self.state.settings.calendar_auto_sync)
        ttk.Checkbutton(row,text='Refresh saved feed every 15 minutes while Foul Imp is running',variable=self.calendar_auto,command=self.save_calendar_auto).pack(side='left')
        self.button(row,'Scan now',self.scan_feed).pack(side='right')
        self.sync_status=self.label(body,'Not connected. School URL and feed are blank by default.',10,MINT,anchor='w');self.sync_status.pack(fill='x',pady=6)
        self.calendar_tree=ttk.Treeview(body,columns=('title','due'),show='headings',height=6,selectmode='extended')
        self.calendar_tree.heading('title',text='Discovered item');self.calendar_tree.column('title',width=550)
        self.calendar_tree.heading('due',text='Due (Windows local time)');self.calendar_tree.column('due',width=220)
        self.calendar_tree.pack(fill='both',expand=True,pady=8)
        row=tk.Frame(body,bg=BG);row.pack(fill='x',pady=8)
        self.button(row,'Adopt selected as tasks',self.adopt_calendar).pack(side='left',padx=(0,10))
        self.button(row,'Import local .ics…',self.import_calendar).pack(side='left',padx=(0,10))
        self.button(row,'Forget saved feed',self.forget_feed).pack(side='left')
        self.label(body,'Scans only fill this inbox. Adopting a dated item explicitly creates an obligation.\nExisting tasks and completed work are never overwritten or rewarded by a scan.',9,DIM,justify='left').pack(anchor='w',pady=5)

    def save_canvas_url(self):
        value=self.canvas_url.get().strip()
        if value and '://' not in value:value='https://'+value
        raw=self.state.to_dict();raw['settings']['canvas_base_url']=value;State.from_dict(raw)
        self.state.settings.canvas_base_url=value;self.canvas_url.set(value);self.persist()

    def save_calendar_auto(self):
        self.state.settings.calendar_auto_sync=self.calendar_auto.get();self.next_sync=0;self.persist()

    def connect_feed(self):
        self.feed_secret.save(self.feed_url.get().strip());self.feed_url.set('')
        self.sync_generation+=1;self.sync_busy=False
        self.save_canvas_url();self.scan_feed()

    def scan_feed(self):
        if self.sync_busy:return
        url=self.feed_secret.load()
        if not url:raise ValueError('Add your permitted calendar feed, or import a local .ics file')
        self.sync_busy=True;self.next_sync=time.monotonic()+900;self.sync_status.configure(text='Reading your saved calendar feed…')
        generation=self.sync_generation
        def work():
            try:self.commands.put(('calendar_result',fetch_calendar(url),generation))
            except Exception:self.commands.put(('calendar_error','Could not read the calendar. Check the saved feed, network access, and school permissions.',generation))
        threading.Thread(target=work,daemon=True).start()

    def show_calendar(self,items):
        known={t.source_id for t in self.state.tasks if t.source_id}
        self.sync_items=[x for x in items if x.source_id not in known]
        self.calendar_tree.delete(*self.calendar_tree.get_children())
        for i,item in enumerate(self.sync_items):
            self.calendar_tree.insert('','end',iid=str(i),values=(item.title,instant(item.due).astimezone().strftime('%Y-%m-%d %H:%M')))
        self.sync_status.configure(text=f'{len(self.sync_items)} unadopted items found. Select the ones you want the Imp to track.')

    def adopt_calendar(self):
        selected=self.calendar_tree.selection()
        if not selected:raise ValueError('Select one or more inbox entries first')
        known={t.source_id for t in self.state.tasks}
        for index in selected:
            item=self.sync_items[int(index)]
            if item.source_id in known:continue
            task=self.engine.add_task(item.title,due=item.due);task.source_id=item.source_id;known.add(item.source_id)
        self.persist();self.refresh();self.show_calendar(list(self.sync_items))

    def import_calendar(self):
        path=filedialog.askopenfilename(parent=self.panel,title='Read an exported calendar',filetypes=[('iCalendar','*.ics')])
        if not path:return
        source=Path(path)
        if source.stat().st_size>4*1024*1024:raise ValueError('Calendar export exceeds 4 MB')
        self.show_calendar(parse_calendar(source.read_text(encoding='utf-8-sig')))

    def forget_feed(self):
        self.feed_secret.clear();self.sync_generation+=1;self.sync_busy=False;self.calendar_auto.set(False);self.save_calendar_auto()
        self.sync_status.configure(text='Saved feed removed. Local tasks are unchanged.')

    def apply_opacity(self):
        self.state.settings.pet_opacity=self.opacity.get();self.place_pet();self.persist()

    def apply_dialogue_appearance(self):
        settings=self.state.settings
        settings.dialogue_size=self.dialogue_size.get()
        self.layout_bubble()
        self.persist()

    def preview_dialogue_appearance(self):
        self.manual_expression=self.expression
        self.manual_line='I can read that from here.'
        self.manual_until=time.monotonic()+8
        self.present()

    def squish_reaction(self):
        score=self.state.satisfaction
        self.react('squish_proud' if score>=70 else 'squish_peeved' if score>=40 else 'squish_outraged')

    def selected(self):
        ids=self.tree.selection()
        if not ids:raise ValueError('Select a task first')
        return self.engine.task(ids[0])

    def task_dialog(self,task=None,*,initial_title=''):
        if task and task.status in {'completed','skipped'}:raise ValueError('Completed and skipped tasks are kept as history')
        win=tk.Toplevel(self.panel);win.title('Edit task' if task else 'Give the Imp an obligation');win.configure(bg=BG);win.resizable(False,False);win.transient(self.panel)
        title_strip(win,'Edit task' if task else 'New task',size=14)
        body=tk.Frame(win,bg=BG,padx=24,pady=20);body.pack(fill='both',expand=True)
        title=tk.StringVar(value=task.title if task else initial_title);difficulty=tk.StringVar(value=task.difficulty if task else 'medium')
        repeat=tk.StringVar(value=task.repeat if task else 'none')
        if not task:
            self.task_template_picker(body,title,difficulty,repeat)
        self.label(body,'TASK TITLE',10,PURPLE).pack(anchor='w');entry=ttk.Entry(body,textvariable=title,width=50);entry.pack(fill='x',pady=(4,12))
        self.label(body,'SIZE  /  SATISFACTION + LEISURE',10,PURPLE).pack(anchor='w')
        ttk.Combobox(body,textvariable=difficulty,values=list(REWARDS),state='readonly').pack(fill='x',pady=5)
        self.label(body,'Small: +10 / 5 min   ·   Medium: +20 / 15 min   ·   Large: +30 / 30 min',9,DIM).pack(anchor='w',pady=(0,12))
        self.label(body,'REPEAT',10,PURPLE).pack(anchor='w')
        ttk.Combobox(body,textvariable=repeat,values=['none','daily','weekdays','weekly'],state='readonly').pack(fill='x',pady=5)
        self.label(body,'Next occurrence is scheduled after completion or skip.\nThe same wall-clock time is preserved; missed days are not backfilled.',9,DIM,justify='left').pack(anchor='w',pady=(0,12))
        def local_text(value):return instant(value).astimezone().strftime('%Y-%m-%d %H:%M') if value else ''
        start=tk.StringVar(value=local_text(task.start) if task else '');due=tk.StringVar(value=local_text(task.due) if task else '')
        for text,var in [('Scheduled start (optional)',start),('Due time (optional)',due)]:
            self.label(body,text,10,PURPLE).pack(anchor='w');ttk.Entry(body,textvariable=var).pack(fill='x',pady=(4,10))
        self.label(body,'Windows local time: YYYY-MM-DD HH:MM\nBlank dates keep the task in an unrestricted backlog.',9,DIM,justify='left').pack(anchor='w')
        def save():
            def parse(text):return stamp(datetime.strptime(text.strip(),'%Y-%m-%d %H:%M').astimezone()) if text.strip() else None
            a,b=parse(start.get()),parse(due.get())
            if a and b and instant(b)<instant(a):raise ValueError('Due time must follow start time')
            if task:
                if not title.get().strip() or len(title.get().strip())>160:raise ValueError('Use a title of 1–160 characters')
                task.title=title.get().strip();task.difficulty=difficulty.get();task.start=a;task.due=b;task.repeat=repeat.get()
                if task.repeat!='none' and not task.series_id:task.series_id=task.id
            else:self.engine.add_task(title.get(),difficulty.get(),a,b,repeat=repeat.get())
            self.persist();self.refresh()
            if not task and initial_title and self.home_task_title.get()==initial_title:
                self.home_task_title.set('')
            win.destroy()
        self.button(body,'Save task',save).pack(anchor='e',pady=(16,0))
        win.bind('<Return>',lambda e:self.guard(save))
        win.bind('<Escape>',lambda e:(win.destroy(),'break')[1])
        entry.focus_set()

    def complete(self):
        t=self.selected();points,minutes=self.engine.complete(t.id,utcnow())
        if points:
            self.status_text=f'Completed: +{points} satisfaction, +{minutes} leisure minutes (bank capped at 120).'
            self.react('complete' if self.engine.obligations(utcnow()) else 'last_complete')
            self.persist();self.refresh()

    def focus(self):
        self.engine.start_focus(self.selected().id,int(self.focus_minutes.get()));self.react('focus');self.persist();self.refresh()

    def stop_focus(self):
        self.engine.stop_focus();self.persist();self.refresh()

    def defer(self):
        self.engine.defer(self.selected().id,utcnow());self.persist();self.refresh()

    def skip(self):
        t=self.selected()
        if t.status in {'completed','skipped'}:return
        if messagebox.askyesno('Skip task?',f'Skip “{t.title}” without a reward?',parent=self.panel):
            self.engine.skip(t.id,utcnow());self.persist();self.refresh()

    def redeem(self):
        self.engine.redeem(int(self.redeem_minutes.get()),utcnow());self.voice.stop();self.react('leisure');self.persist();self.refresh()

    def pause(self):
        self.cancel_performance()
        self.close_focus_notice()
        self.close_timed_focus()
        self.state.pause_until=stamp(utcnow()+timedelta(minutes=15));self.pending_denial=None;self.stop_audio();self.reactions.current=None
        self.status_text='Paused for 15 minutes. Focus time and decay are suspended.';self.persist();self.refresh()

    def disable(self):
        self.close_focus_notice()
        self.state.settings.enabled=False;self.enabled.set(False);self.pending_denial=None;self.stop_audio();self.reactions.current=None
        self.status_text='Enforcement disabled.';self.persist();self.refresh()

    def apply_settings(self):
        if not hasattr(self,'sprite_size'):return
        def apply():
            s=self.state.settings
            changes=dict(enabled=self.enabled.get(),preview_only=self.preview.get(),block_apps_now=self.block_now.get(),mode=self.mode.get(),warn_below=int(self.threshold_vars[0].get()),restrict_below=int(self.threshold_vars[1].get()),release_at=int(self.threshold_vars[2].get()),sound=self.sound.get(),voice_preset=self.voice_preset.get(),voice_engine=self.voice_engine.get(),espeak_path=self.espeak_path.get().strip(),volume=self.volume.get(),topmost=self.topmost.get(),sprite_size=int(self.sprite_size.get()),reduce_motion=self.reduced.get())
            changes.update(sfx_enabled=self.sfx_enabled.get(),sfx_volume=self.sfx_volume.get(),cartoon_sfx=self.cartoon_sfx.get(),tv_voice=self.tv_voice.get())
            changes.update(pet_behaviors=self.pet_behaviors.get(),arcade_invites=self.arcade_invites.get(),idle_chatter=self.idle_chatter.get(),challenge_interval_minutes=int(self.challenge_interval.get()))
            raw=self.state.to_dict();raw['settings'].update(changes);State.from_dict(raw)
            old_size=s.sprite_size
            old_interval=s.challenge_interval_minutes
            for k,v in changes.items():setattr(s,k,v)
            if not s.arcade_invites:self.close_challenge_prompt();self.challenge_until=0.;self.pending_challenge=None;self.pet_layer.gesture_until=0.
            if old_interval!=s.challenge_interval_minutes:self.behaviors.defer_challenge(time.monotonic(),s.challenge_interval_minutes)
            self.engine.update_latch()
            if not s.sound or s.volume==0:
                if self.notification_active:self.stop_audio()
                else:self.voice.stop()
            if not s.sfx_enabled or s.sfx_volume==0:
                self.sfx.stop()
                if self.curse_cancel is not None:self.curse_cancel.set()
            self.root.attributes('-topmost',s.topmost)
            if old_size!=s.sprite_size:
                self.place_pet()
            self.persist();self.status_text='Settings saved locally.';self.refresh()
        self.guard(apply)

    def open_ban_manager(self):
        if self.ban_manager is not None and self.ban_manager.winfo_exists():
            dialog=self.ban_manager
            if dialog.picker is not None and dialog.picker.winfo_exists():dialog=dialog.picker
            dialog.deiconify()
            dialog.lift()
            dialog.focus_force()
            return
        self.ban_manager=BanManager(self.root,self.state.settings,self.save_app_groups,self.adapter.foreground,ROOT/'assets/icon/foul-imp.ico',websites=self.open_browser_controls)

    def save_app_groups(self,paths,groups,rule=None):
        raw=self.state.to_dict()
        raw['settings'].update(targets=list(paths),app_groups=[asdict(group) for group in groups])
        if rule is not None:
            raw['settings'].update(enabled=rule!='Off',preview_only=rule in ('Off','Preview'),
                                   block_apps_now=rule=='Block now')
        candidate=State.from_dict(raw)
        if rule=='Block now' and not candidate.settings.selected_apps():
            raise ValueError('Add an app to Ungrouped or enable a group first.')
        self.store.save(candidate)
        settings=self.state.settings
        if rule is not None:
            settings.enabled=candidate.settings.enabled
            settings.preview_only=candidate.settings.preview_only
            settings.block_apps_now=candidate.settings.block_apps_now
            self.enabled.set(settings.enabled)
            self.preview.set(settings.preview_only)
            self.block_now.set(settings.block_apps_now)
        self.state.settings.targets=candidate.settings.targets
        self.state.settings.app_groups=candidate.settings.app_groups
        self.status_text='App groups saved.'
        self.refresh()

    def choose_neural_voice(self):
        if self.voice_pack_busy:return
        if pack_ready(voice_pack_path()):
            self.activate_neural_voice()
            return
        if not messagebox.askyesno('Get Kokoro voice','Download the 148 MB Kokoro voice pack? Speech runs offline after setup.',
                                   parent=self.panel):
            return
        self.voice_pack_busy=True
        self.neural_status.set('Downloading and verifying Kokoro…')
        def install():
            try:
                install_pack()
                self.commands.put(('voice_pack',True))
            except (OSError,ValueError):
                logging.exception('Could not install Kokoro voice pack')
                self.commands.put(('voice_pack',False))
        threading.Thread(target=install,daemon=True).start()

    def activate_neural_voice(self):
        self.voice_engine.set('kokoro')
        self.apply_settings()
        self.voice.warm_neural_voice()
        self.neural_status.set('Kokoro ready · offline')

    def choose_espeak(self):
        path=filedialog.askopenfilename(parent=self.panel,title='Choose your installed eSpeak NG',filetypes=[('Executable','*.exe')])
        if path:self.espeak_path.set(path)

    def preview_size(self,value):
        if not hasattr(self,'sprite_size'):return
        old_size=self.state.settings.sprite_size
        self.state.settings.sprite_size=max(128,min(768,int(float(value))))
        size=self.state.settings.sprite_size
        if size!=old_size:
            if self.size_slider_samples is not None:self.size_slider_samples.append((time.monotonic(),size))
            self.size_feedback(size>old_size)
        self.place_pet()

    def begin_size_slider(self,event):
        self.size_slider_start=self.state.settings.sprite_size
        self.size_slider_samples=deque([(time.monotonic(),self.size_slider_start)],maxlen=32)

    def finish_size_slider(self,event):
        samples=self.size_slider_samples
        self.size_slider_samples=None
        size=self.sprite_size.get()
        released_at=time.monotonic()
        if samples and samples[-1][1]!=size:
            samples.append((released_at,size))
        if samples:
            if self.state.settings.sprite_size!=size:
                self.preview_size(size)
            self.pet_layer.finish_resize(size-self.size_slider_start,resize_release_speed(samples,released_at))
        self.apply_settings()

    def size_feedback(self,growing):
        reaction=self.preview_reactions.sample('size_up' if growing else 'size_down',time.monotonic())
        if reaction:
            self.manual_expression=reaction.expression;self.manual_line=reaction.line;self.manual_until=time.monotonic()+4
            self.present()

    def audition(self):
        self.apply_settings()
        if self.engine.paused(utcnow()):raise ValueError('Speech audition is silent while paused')
        self.manual_until=time.monotonic()+5;self.manual_expression='smug';self.manual_line='VOICE AUDITION: '+self.audition_line.get()
        self.audio_preview_until=time.monotonic()+25
        self.voice.speak(self.audition_line.get(),audition=True)

    def audition_sfx(self):
        self.apply_settings()
        self.audition_named_sfx(self.sfx_choice.get())

    def audition_named_sfx(self,name):
        if self.engine.paused(utcnow()):raise ValueError('Audio audition is silent while paused')
        self.audio_preview_until=time.monotonic()+self.sfx.manifest[name]['seconds']+1
        self.sfx.play(name,audition=True)

    def open_sound_cabinet(self):
        if self.sound_cabinet is not None and self.sound_cabinet.winfo_exists():self.sound_cabinet.lift();return
        self.sound_cabinet=SoundCabinet(self.panel,self.sfx,self.persist,lambda name:self.guard(lambda:self.audition_named_sfx(name)),self.stop_audio,ROOT/'assets/icon/foul-imp.ico')

    def change_volume(self,kind,value):
        volume=max(0,min(100,int(float(value))))
        if kind=='voice':
            self.state.settings.volume=volume
            if volume==0:
                if self.notification_active:self.stop_audio()
                else:self.voice.stop()
        else:
            self.state.settings.sfx_volume=volume
            if volume==0:
                self.sfx.stop()
                if self.curse_cancel is not None:self.curse_cancel.set()
        if self.audio_save_id:self.root.after_cancel(self.audio_save_id)
        self.audio_save_id=self.root.after(250,self.save_audio_volume)

    def save_audio_volume(self):
        self.audio_save_id=None;self.persist()

    def audition_dialogue(self):
        if self.preview_reaction is None:raise ValueError('Preview a dialogue line first')
        if self.engine.paused(utcnow()):raise ValueError('Audio audition is silent while paused')
        self.apply_settings()
        reaction=self.preview_reaction;now=time.monotonic()
        name=self.sfx.resolve(self.preview_kind)
        cue=self.sfx.cue(name,priority=90,audition=True) if name else None
        self.manual_until=now+min(25,2+len(reaction.line.split())*60/155+(cue.seconds if cue else 0))
        self.manual_expression=reaction.expression;self.manual_line='PREVIEW: '+reaction.line
        self.audio_preview_until=self.manual_until
        self.voice.speak(reaction.line,90,audition=True,delay=.04,ready=cue.finished if cue else None)
        self.present()

    def stop_audio(self):
        if self.curse_cancel is not None:self.curse_cancel.set()
        self.finish_task_announcement()
        self.voice.stop();self.sfx.stop();self.audio_preview_until=0.

    def finish_task_announcement(self):
        if self.notification_job is not None:
            self.root.after_cancel(self.notification_job)
            self.notification_job=None
        if self.notification_active:
            self.pet_layer.set_notification_loading(False)
            self.notification_active=False
            self.notification_idle=False
        if self.notification_mix.target!=1.:
            self.notification_mix.fade()

    def announce_task(self,line,expression='smug',*,allow_idle=False):
        self.stop_audio()
        self.manual_line=line
        self.manual_expression=expression
        self.manual_until=time.monotonic()+max(5.,len(line.split())*.33+2)
        self.notification_active=True
        self.notification_idle=allow_idle
        self.pet_layer.set_notification_loading(True)
        settings=self.state.settings
        if (settings.sound and settings.volume) or (settings.sfx_enabled and settings.sfx_volume):
            self.notification_mix.start()

        def play():
            cue=self.sfx.cue('dial',100,gain=1.66,original=True)
            generation=self.voice.speak(line,100,delay=.04,ready=cue.finished if cue else None,
                                        expression=expression,gain=1.66,urgent=True)
            def poll():
                self.notification_job=None
                with self.voice.lock:
                    speaking=generation is not None and generation==self.voice.generation and self.voice.priority>=0
                if speaking or (cue and not cue.finished.is_set()):
                    self.notification_job=self.root.after(50,poll)
                else:
                    self.finish_task_announcement()
            self.notification_job=self.root.after(50,poll)

        self.notification_job=self.root.after(900,play)
        self.present()

    def audio_playable(self):
        s=self.state.settings
        return (s.sound and s.volume>0) or (s.sfx_enabled and s.sfx_volume>0)

    def toggle_all_audio(self):
        if self.audio_playable():self.mute_all()
        else:self.unmute_all()

    def mute_all(self):
        self.state.settings.sound=False;self.state.settings.sfx_enabled=False
        self.sound.set(False);self.sfx_enabled.set(False);self.stop_audio();self.persist()
        self.status_text='All character audio muted. Subtitles remain on.';self.refresh()

    def unmute_all(self):
        s=self.state.settings;s.sound=True;s.sfx_enabled=True
        if s.volume==0:s.volume=35
        if s.sfx_volume==0:s.sfx_volume=25
        self.sound.set(True);self.sfx_enabled.set(True);self.volume.set(s.volume);self.sfx_volume.set(s.sfx_volume)
        self.persist();self.status_text='Speech and sound effects enabled.';self.refresh()

    def update_audio_menu(self):
        s=self.state.settings
        audible_voice=s.sound and s.volume>0;audible_effects=s.sfx_enabled and s.sfx_volume>0
        self.menu.entryconfigure(0,label='Mute' if audible_voice or audible_effects else 'Unmute')

    def show_pet_context_menu(self,x,y):
        if getattr(self,'blabbing',False):return
        self.tutorial_event('rightclick')
        self.update_audio_menu();self.menu.tk_popup(x,y)

    def export(self):
        path=filedialog.asksaveasfilename(parent=self.panel,title='Export Foul Imp data',defaultextension='.json',initialfile='foul-imp-export.json',filetypes=[('JSON','*.json')])
        if path:Path(path).write_text(json.dumps(self.state.to_dict(),ensure_ascii=False,indent=2),encoding='utf-8');self.status_text='Local profile exported.'

    def preview_expression(self,key):
        self.preview_reaction=None;self.preview_kind=None
        self.preview_line_label.configure(text='Expression preview — choose an event to audition dialogue.')
        self.manual_until=time.monotonic()+5;self.manual_expression=key;self.manual_line='PREVIEW: '+key.replace('_',' ');self.present()

    def react(self,kind,confirmed=False,preview=False,task_title=None):
        now=time.monotonic()
        if preview:
            reaction=self.preview_reactions.sample(kind,now)
            if reaction:
                self.preview_reaction=reaction;self.preview_kind=kind
                self.preview_line_label.configure(text=reaction.line_id)
                self.manual_until=now+5;self.manual_expression=reaction.expression;self.manual_line='PREVIEW: '+reaction.line
                self.present()
        elif self.farewell is None and not self.engine.paused(utcnow()) and not self.runtime_resting:
            if self.notification_active and not task_title:
                return
            reaction=self.reactions.emit(kind,str(uuid.uuid4()),now,confirmed=confirmed)
            if reaction:
                if task_title:
                    self.announce_task(f'{task_title}. {reaction.line}',reaction.expression)
                    return
                cue=self.sfx.cue(kind,reaction.priority,duck=self.voice.priority>=0)
                if cue:
                    from dataclasses import replace
                    self.reactions.current=replace(reaction,expires=reaction.expires+cue.seconds+.1)
                self.voice.speak(reaction.line,reaction.priority,delay=.04 if cue else 0.,ready=cue.finished if cue else None,expression=reaction.expression)
                self.pet_layer.play_gesture('boast' if reaction.expression in {'smug','gloating','jovial'} else 'sulk')

    def present(self):
        now=time.monotonic();s=self.state.settings
        baseline='neutral' if self.runtime_resting else mood_expression(self.state.satisfaction)
        if now<self.behavior_until and self.behavior_expression:baseline=self.behavior_expression
        if now<self.manual_until:key,line=self.manual_expression,self.manual_line
        else:key,line=self.reactions.presentation(now,baseline)
        self.expression=key
        self.pet_layer.update(key,s.sprite_size,s.pet_x or 0,s.pet_y or 0,s.topmost,s.reduce_motion,s.pet_opacity)
        awake_visual=not self.runtime_resting or now<max(self.manual_until,self.audio_preview_until)
        self.pet_layer.set_talking(awake_visual and not self.engine.paused(utcnow()) and (self.voice.is_speaking or (bool(line) and not s.sound)))
        # Panel preview always stays 256 px regardless of pet scale.
        if not hasattr(self,'panel_images'):
            self.panel_images={k:image.subsample(2) for k,image in self.images.items()}
        self.home_image.show(self.panel_images[key])
        self.subtitle.configure(text=line)
        self.bubble_line=line
        self.layout_bubble()

    def queue_bubble_layout(self):
        if self.bubble_line and self.bubble_job is None:
            self.bubble_job=self.root.after_idle(self.flush_bubble_layout)

    def flush_bubble_layout(self):
        self.bubble_job=None
        self.layout_bubble()

    def layout_bubble(self):
        window=self.bubble_window
        if not self.bubble_line or self.pet_layer.cinema:
            if self.bubble_alpha is not None:
                window.withdraw()
                self.bubble_alpha=None
            return
        pet=self.pet_layer
        size=pet.size
        center=pet.x+pet.dimension/2
        left,top,right,bottom=self.adapter.work_area(round(center),pet.y+pet.dimension//2)
        dpi=self.adapter.window_dpi(pet.hwnd)/96
        settings=self.state.settings
        text_scale=DIALOGUE_SIZES[settings.dialogue_size]
        font_px=round(max(9,round(size*.05))*text_scale)+1
        padx=max(6,round(size*.04))
        pady=max(4,round(size*.025))
        wrap=max(1,round(min(max(150,size*1.45)*text_scale,right-left-2*padx-4)))
        style=(self.bubble_line,font_px,wrap,padx,pady)
        if style!=self.bubble_style:
            self.bubble.configure(text=self.bubble_line,font=('Segoe UI',-font_px,'bold'),
                                  wraplength=wrap,padx=padx,pady=pady)
            self.bubble_style=style
        width=self.bubble.winfo_reqwidth()
        height=self.bubble.winfo_reqheight()
        x=round(max(left,min(center-width/2,right-width)))
        gap=round(max(6*dpi,size*.025))
        y=pet.y+pet.dimension-size-8-height-gap
        if y<top:
            y=pet.y+pet.dimension+gap
        y=max(top,min(y,bottom-height))
        bounds=(width,height,x,y)
        if bounds!=self.bubble_bounds:
            # "+-N" means an absolute negative desktop coordinate to Tk.
            window.geometry(f'{width}x{height}+{x}+{y}')
            self.bubble_bounds=bounds
        hidden=self.bubble_alpha is None
        alpha=pet.rendered_alpha
        if self.bubble_alpha!=alpha:
            window.attributes('-alpha',alpha/255)
            self.bubble_alpha=alpha
        if hidden:window.deiconify()

    def refresh(self):
        s=self.state;now=utcnow();local=datetime.now().astimezone()
        audio_label='Mute' if self.audio_playable() else 'Unmute'
        if self.header_audio.caption!=audio_label:self.header_audio.set_text(audio_label)
        self.cards['satisfaction'].configure(text=f'{s.satisfaction} / 100')
        self.cards['credits'].configure(text=f'{s.credits} min')
        self.pet_status.configure(text=f'{mood_label(s.satisfaction).capitalize()}  ·  {disposition(s.pet)}\nBond {s.pet.bond} / 100  ·  Energy {round(s.pet.energy)}%')
        self.refresh_activity()
        remaining=int(s.focus_remaining);self.cards['focus'].configure(text=f'{remaining//60:02d}:{remaining%60:02d}' if s.focus_task else 'Ready')
        decision=self.engine.policy(now,local,available=self.adapter.available)
        prefix='PREVIEW' if s.settings.enabled and s.settings.preview_only else 'LIVE' if s.settings.enabled else 'OFF'
        if s.settings.enabled:self.block_off.pack(side='right',padx=5)
        else:self.block_off.pack_forget()
        if s.settings.block_apps_now and s.settings.selected_apps():
            decision=self.engine.policy(now,local,next(iter(s.settings.selected_apps())),self.adapter.available)
        self.policy_label.configure(text=f'{prefix}  ·  {decision.reason}' if s.settings.enabled else 'App blocking is off',fg=AMBER if decision.action in {'restrict','warn'} else MINT)
        self.coverage_label.configure(text=f'{len(s.settings.selected_apps())} selected apps  ·  {sum(group.enabled for group in s.settings.app_groups)} enabled groups  ·  {len(s.settings.browser_targets)} site patterns')
        selection=self.tree.selection();existing=set(self.tree.get_children());wanted=set()
        for t in s.tasks:
            wanted.add(t.id)
            status=t.status.replace('_',' ')
            if t.status not in {'completed','skipped'}:
                if t.due and instant(t.due)<=now:status='overdue'
                elif t.active(now,s.focus_task):status='active'
                elif t.start:status='scheduled'
                else:status='backlog'
            prefix='ULTRA VITAL · ' if t.ultra_vital else '↻ ' if t.repeat!='none' else ''
            values=(prefix+t.title,t.difficulty,status)
            if t.id in existing:self.tree.item(t.id,values=values,tags=(status,))
            else:self.tree.insert('','end',iid=t.id,values=values,tags=(status,))
        for key in existing-wanted:self.tree.delete(key)
        if selection and selection[0] in wanted:self.tree.selection_set(selection)
        self.empty_label.configure(text='Double-click an unfinished task to edit it.' if s.tasks else 'Add a task or pick a template to get started.')
        if self.engine.leisure(now):
            seconds=max(0,int((instant(s.leisure_until)-now).total_seconds()));text=f'Earned leisure active: {seconds//60:02d}:{seconds%60:02d}. Access is allowed.'
        elif self.engine.paused(now):text='Paused until '+instant(s.pause_until).astimezone().strftime('%I:%M %p')
        elif s.focus_task:
            title=self.engine.task(s.focus_task).title
            text=f'Focusing on {title[:64]}'
        else:text='Select a task to start a focus timer.'
        self.break_label.configure(text=text)
        self.voice_label.configure(text=self.voice.status)
        self.footer.configure(text=self.status_text if self.status_text!='Local profile loaded.' else 'Flames silence speech    •    Right-click for sound and opacity')
        self.present()

    def desktop_command(self,command):
        actions={
            'open':self.open_panel,
            'new_task':self.open_imp_calendar,
            'ban_manager':self.open_ban_manager,
            'mute':self.mute_all,
            'unmute':self.unmute_all,
            'pause':self.pause,
            'disable':self.disable,
            'quit':self.quit,
            'pet_squish':self.challenge_squish,
            'pet_flame':self.cancel_performance,
            'pet_dial':self.open_pet_menu,
            'imp_calendar':self.open_imp_calendar,
            'tutorial':self.rename_imp,
        }
        actions[command]()

    def tick(self):
        if self.shutting_down:return
        try:
            while not self.commands.empty():
                command=self.commands.get_nowait()
                if isinstance(command,tuple):
                    if command[0]=='pet_move':
                        self.state.settings.pet_x=command[1];self.state.settings.pet_y=command[2];self.place_pet();self.persist()
                    elif command[0]=='pet_resize':self.commit_pet_resize(*command[1:])
                    elif command[0]=='pet_menu':self.show_pet_context_menu(command[1],command[2])
                    elif command[0]=='voice_pack':
                        self.voice_pack_busy=False
                        if command[1]:self.activate_neural_voice()
                        else:self.neural_status.set('Could not install Kokoro. Try again.')
                    elif command[0]=='calendar_result' and command[2]==self.sync_generation:self.sync_busy=False;self.show_calendar(command[1])
                    elif command[0]=='calendar_error' and command[2]==self.sync_generation:self.sync_busy=False;self.sync_status.configure(text=command[1])
                    continue
                self.desktop_command(command)
                if self.shutting_down:return
            mono=time.monotonic();elapsed=mono-self.last_tick;self.last_tick=mono
            now=utcnow();local=datetime.now().astimezone();awake=self.adapter.awake(self.state.settings.idle_seconds)
            if mono>=self.next_imp_calendar_sync:
                self.next_imp_calendar_sync=mono+2
                self.sync_imp_calendar(now)
            can_announce=self.notification_idle and self.adapter.awake(2147483647)
            if (not awake and not can_announce) or elapsed>5 or self.engine.paused(now):self.stop_audio()
            self.update_timed_focus(now)
            task_titles={}
            if awake and 0<elapsed<=5 and not self.engine.paused(now):
                missed=[task.title for task in self.state.tasks if task.due and not task.deadline_penalty
                        and task.status not in {'completed','skipped'} and instant(task.due)<=now]
                if missed:
                    task_titles['missed_deadline']='; '.join(missed[:3])+(f' and {len(missed)-3} more' if len(missed)>3 else '')
                if self.state.focus_task and self.state.focus_remaining<=elapsed:
                    task_titles['focus_finished']=self.engine.task(self.state.focus_task).title
            for event in dict.fromkeys(self.engine.tick(elapsed,now,local,awake)):
                if event in task_titles:self.react(event,task_title=task_titles[event])
                else:self.react(event)
            self.pet_tick(mono,now,local,awake)
            self.enforce(now,local,awake)
            self.update_browser_policy(now,local,awake)
            if mono-self.last_save>=30:self.persist();self.last_save=mono
            if self.state.settings.calendar_auto_sync and mono>=self.next_sync and not self.sync_busy:
                self.next_sync=mono+900
                try:self.scan_feed()
                except (OSError,ValueError):self.sync_status.configure(text='Calendar refresh needs a permitted saved feed.')
            if mono>=getattr(self,'next_pet_placement',0):
                self.next_pet_placement=mono+5
                self.place_pet()
            if self.panel.winfo_viewable():self.refresh()
            else:self.present()
        except Exception:
            logging.exception('Runtime tick failed')
            self.state.settings.enabled=False;self.enabled.set(False);self.stop_audio()
            self.update_browser_policy(force_allow=True)
            self.status_text='Runtime error: enforcement disabled. See the local log.'
        self.root.after(500,self.tick)

    def close_focus_notice(self):
        notice=self.focus_notice
        if notice is not None:
            notice.close()

    def show_focus_notice(self,expected,decision):
        self.close_focus_notice()
        pet=self.pet_layer
        left,top,right,bottom=self.adapter.work_area(pet.x+pet.dimension//2,pet.y+pet.dimension//2)
        def position(width,height):
            return max(left,right-width-16),max(top,bottom-height-16)
        def tasks():
            self.close_focus_notice()
            self.open_panel()
            self.notebook.select(self.home)
        def earned_break():
            self.close_focus_notice()
            self.guard(self.quick_break)
        self.focus_notice=FocusNotice(self.root,Path(expected.path).name,decision.reason,decision.action=='restrict',
                                      self.state.credits,position,tasks,earned_break,self.pause,
                                      lambda:setattr(self,'focus_notice',None))
        self.notice_path=expected.path
        self.notice_action=decision.action

    def enforce(self,now,local,awake):
        s=self.state.settings
        live=awake and s.enabled and not s.preview_only
        if self.focus_notice is not None:
            decision=self.engine.policy(now,local,self.notice_path,self.adapter.available)
            if not live or decision.action!=self.notice_action:
                self.close_focus_notice()
            else:
                self.focus_notice.update_credits(self.state.credits)
        mono=time.monotonic()
        if self.pending_denial:
            expected,deadline=self.pending_denial
            decision=self.engine.policy(now,local,expected.path,self.adapter.available)
            if not live or decision.action!='restrict':
                self.pending_denial=None
            elif mono>deadline:
                self.pending_denial=None
                self.status_text='Minimization was not confirmed.'
                return
            elif self.adapter.minimized(expected):
                self.pending_denial=None
                self.status_text='Selected app minimized: '+Path(expected.path).name
                self.react('denial',confirmed=True)
                self.show_focus_notice(expected,decision)
                return
            else:
                return
        if not awake or not s.enabled or not (s.targets or s.app_groups):return
        current=self.adapter.foreground()
        if not current:return
        decision=self.engine.policy(now,local,current.path,self.adapter.available)
        if exact_path(current.path) not in s.selected_apps():return
        self.status_text=f'{"Preview" if s.preview_only else "Detected"}: {Path(current.path).name} · {decision.action} · {decision.reason}'
        if live and decision.action=='warn' and self.focus_notice is None and mono>=self.next_focus_warning:
            self.next_focus_warning=mono+30
            self.show_focus_notice(current,decision)
        if decision.action!='restrict' or s.preview_only or current.elevated:return
        def permitted():
            return (self.state.settings.enabled and not self.state.settings.preview_only and
                    self.adapter.awake(self.state.settings.idle_seconds) and
                    self.engine.policy(utcnow(),datetime.now().astimezone(),current.path,self.adapter.available).action=='restrict')
        if self.adapter.minimize(current,permitted):self.pending_denial=(current,time.monotonic()+2)

    def commit_pet_resize(self,size,x,y):
        self.tutorial_event('resize')
        old_size=self.state.settings.sprite_size
        s=self.state.settings;s.sprite_size=max(128,min(768,int(size)));s.pet_x=int(x);s.pet_y=int(y)
        self.sprite_size.set(s.sprite_size);self.place_pet();self.persist()
        if s.sprite_size!=old_size:self.size_feedback(s.sprite_size>old_size)

    def start_calendar(self,warm=False):
        arguments=[sys.executable]
        environment=os.environ.copy()
        if getattr(sys,'frozen',False):
            environment['PYINSTALLER_RESET_ENVIRONMENT']='1'
        else:
            arguments.append(str(ROOT/'run.py'))
        try:
            if warm:arguments.extend(('--calendar-warm-parent',str(os.getpid())))
            self.calendar_process=subprocess.Popen([*arguments,'--calendar','--profile',str(self.store.directory)],
                                                   env=environment,creationflags=subprocess.CREATE_NO_WINDOW)
            return True
        except OSError as error:
            if not warm:self.status_text=f'Could not open Imp Calendar: {error}'
            return False

    def warm_calendar(self):
        if self.calendar_process is None:self.start_calendar(warm=True)

    def open_imp_calendar(self):
        if getattr(self,"blabbing",False):return
        from .calendar_ui import show_running_calendar
        if self.calendar_open_pending:return
        self.calendar_open_pending=True
        def reveal():
            if show_running_calendar(self.store.directory):
                self.calendar_open_pending=False
                self.tutorial_event('calendar')
            elif self.calendar_process is not None and self.calendar_process.poll() is None:
                self.root.after(60,reveal)
            else:
                self.calendar_open_pending=False
                if self.start_calendar():self.tutorial_event('calendar')
        reveal()

    def sync_imp_calendar(self,now):
        if not (self.store.directory/'imp-calendar.sqlite3').is_file():
            self.engine.calendar_vital_ids=set()
            self.calendar_alarms=[]
            return
        try:
            if self.imp_calendar_store is None:
                self.imp_calendar_store=CalendarStore(self.store.directory)
            before=self.state.completed_count
            if sync_imp_calendar_tasks(self.engine,self.imp_calendar_store,now):
                self.persist()
                if self.state.completed_count>before:
                    self.react('complete' if self.engine.obligations(now) else 'last_complete')
            self.calendar_alarms=self.imp_calendar_store.focus_alarms()
        except (OSError,sqlite3.Error,ValueError) as error:
            self.engine.calendar_vital_ids=set()
            self.calendar_alarms=[]
            self.status_text=f'Imp Calendar sync unavailable: {error}'

    def close_timed_focus(self):
        if self.timed_focus_notice is not None and self.timed_focus_notice.winfo_exists():
            self.timed_focus_notice.destroy()
        self.timed_focus_notice=None
        self.timed_focus_key=None

    def update_timed_focus(self,now):
        if self.farewell is not None or not self.calendar_alarms or self.engine.paused(now) or self.engine.leisure(now):
            self.close_timed_focus()
            return
        pending={task.source_id:task for task in self.state.tasks
                 if task.status not in {'completed','skipped'} and task.source_id}
        candidate=None
        for entry in self.calendar_alarms:
            task=pending.get(SOURCE_PREFIX+entry.id)
            if task is None or (task.status=='deferred' and not task.active(now)):
                continue
            warning,cutoff=entry.alarm_window()
            if now<warning:
                continue
            key=(entry.id,cutoff)
            blocked=now>=cutoff
            if blocked or key not in self.warned_calendar_alarms or self.timed_focus_key==(key,False):
                candidate=(key,blocked,task,cutoff)
                break
        if candidate is None:
            self.close_timed_focus()
            return
        key,blocked,task,cutoff=candidate
        if self.timed_focus_key==(key,blocked) or not self.adapter.awake(2147483647):
            return
        self.close_timed_focus()
        self.timed_focus_key=(key,blocked)
        self.warned_calendar_alarms.add(key)
        def finish():
            self.imp_calendar_store.complete([key[0]])
            self.close_timed_focus()
            self.sync_imp_calendar(utcnow())
            self.refresh()
        self.timed_focus_notice=TimedFocusNotice(
            self.root,task.title,cutoff,blocked,lambda:self.guard(finish),self.pause,self.close_timed_focus)
        line=(f'Focus time. Finish {task.title}. I’ll keep you company.' if blocked
              else f'Time to start: {task.title}. You have thirty minutes. I’ll watch the clock.')
        self.announce_task(line,allow_idle=True)

    def cancel_performance(self):
        if self.farewell is not None:
            self.farewell.cancel()
        practiced=self.tutorial_event('flames')
        if not practiced and self.tutorial is not None:self.tutorial.finish_tour()
        if self.quick_window is not None and self.quick_window.winfo_exists():self.quick_window.destroy()
        self.close_challenge_prompt()
        self.stop_audio();self.manual_until=0.;self.manual_line='';self.reactions.current=None
        self.challenge_until=0.;self.pending_challenge=None;self.behavior_until=0.
        self.pet_layer.gesture_until=0.;self.pet_layer.release_at=None;self.pet_layer.set_talking(False)
        self.pet_layer.resize_settle_at=None
        self.pet_layer.render_current()
        self.behaviors.next_gesture=time.monotonic()+60
        self.behaviors.next_chatter=time.monotonic()+self.behaviors.rng.uniform(180,360)
        self.behaviors.defer_challenge(time.monotonic(),self.state.settings.challenge_interval_minutes)
        if self.arcade_window is not None:self.arcade_window.close()
        self.present()

    def challenge_squish(self):
        if self.tutorial is not None:
            self.tutorial_event('squish');return
        if self.challenge_prompt is not None:return
        if self.engine.paused(utcnow()) or self.runtime_resting:self.squish_reaction();return
        if time.monotonic()>=self.challenge_until:self.squish_reaction();return
        if not self.pending_challenge:return
        kind=self.pending_challenge;self.challenge_until=0.;self.pet_layer.gesture_until=0.
        self.stop_audio()
        self.challenge_prompt=HazardPrompt(self.root,GAME_NAMES[kind],lambda:self.start_arcade(kind),self.defer_challenge,ROOT/'assets/icon/foul-imp.ico')

    def close_challenge_prompt(self):
        if self.challenge_prompt is not None:self.challenge_prompt.dismiss();self.challenge_prompt=None

    def set_imp_name(self,value,voice_seed=None):
        if voice_seed is not None:self.state.imp.voice_seed=voice_seed
        self.state.imp.name=validate_name(value);self.state.imp.adopted=True;self.persist()
        self.panel.title(self.state.imp.name+' — Foul Imp')
        self.brand_label.configure(text=self.state.imp.name[:18]);self.present()

    def tutorial_progress(self,step):
        if step>self.state.imp.tutorial_step:
            self.state.imp.tutorial_step=step
            self.persist()

    def tutorial_event(self,event):
        if self.tutorial is not None and not self.tutorial.closed:
            return self.tutorial.observe(event)
        return False

    def rename_imp(self):
        from tkinter.simpledialog import askstring
        name=askstring('Rename Imp','Name',initialvalue=self.state.imp.name,parent=self.panel if self.panel.winfo_viewable() else self.root)
        if name is not None:self.guard(lambda:self.set_imp_name(name))

    def open_tutorial(self):
        if self.welcome_job:self.root.after_cancel(self.welcome_job);self.welcome_job=None
        if self.tutorial is not None:
            self.tutorial.lift()
            return
        step=self.state.imp.tutorial_step
        if step>=TUTORIAL_STEPS:return
        arrival=self.land_imp if step==0 else None
        self.tutorial=AdoptionGuide(self.root,self.state.imp,self.set_imp_name,self.tutorial_progress,
            self.close_tutorial,lambda:(self.state.settings.pet_x or 0,self.state.settings.pet_y or 0),
            ROOT/'assets/icon/foul-imp.ico',lambda name,seed:self.guard(lambda:self.hear_introduction(name,seed)),
            self.open_imp_calendar,on_arrival=arrival,on_target=self.tutorial_target,
            reduce_motion=self.state.settings.reduce_motion,start_step=step)

    def close_tutorial(self):
        self.end_lesson_speech()
        self.tutorial=None
        if self.pet_layer.cinema and self.pet_layer.cinema[0]=='arrival':self.pet_layer.play_cinema()
        self.pet_layer.set_guide_target(None)
        self.pet_layer.set_visible(True)

    def lesson_speech(self,index=0):
        if not getattr(self,'blabbing',False):return
        lines=("I shall begin with my childhood. There were six of us in the showroom.",
               "I was the only one facing the street. People missed their buses.",
               "On Thursdays they turned me round so the staff could have a look.",
               "I remember every face. I shall describe them in order.")
        self.manual_line=lines[index]
        self.manual_until=time.monotonic()+5
        self.manual_expression=('smug','gloating','jovial','questioning')[index]
        self.present()
        self.voice.speak(self.manual_line,70,expression=self.manual_expression)
        if index+1<len(lines):self.blab_job=self.root.after(4600,lambda:self.lesson_speech(index+1))

    def end_lesson_speech(self):
        if getattr(self,'blabbing',False):
            self.blabbing=False
            if getattr(self,'blab_job',None):self.root.after_cancel(self.blab_job)
            self.blab_job=None
            self.voice.stop();self.manual_line='';self.manual_until=0.

    def tutorial_target(self,action):
        self.end_lesson_speech()
        self.pet_layer.set_guide_target(action)
        if action:
            face,movement={
                'squish':('smug','boast'),'resize':('questioning','stretch'),
                'dial':('jovial','tippy'),'flames':('frustrated','sulk'),
                'calendar':('smug','nuzzle'),'rightclick':('jovial','boast'),
            }[action]
            self.manual_expression=face
            self.manual_line=''
            self.manual_until=time.monotonic()+3.
            self.pet_layer.play_gesture(movement,1.5)
            if action=="flames":
                self.blabbing=True
                self.lesson_speech()
            self.present()

    def land_imp(self,perform):
        self.pet_layer.set_visible(True)
        if not perform:
            self.pet_layer.play_cinema()
            return
        self.manual_line=''
        self.manual_expression='at_a_loss'
        self.manual_until=time.monotonic()+3.
        self.present()
        self.pet_layer.play_cinema('arrival')
        self.sfx.cue('startup',90,original=True)
        def impact():
            if self.pet_layer.cinema and self.pet_layer.cinema[0]=='arrival':
                self.manual_expression='frustrated'
                self.sfx.cue('error',95,original=True)
                self.present()
        self.root.after(1500,impact)

    def abandon_imp(self):
        if self.tutorial is not None:return
        if self.farewell is not None:
            self.farewell.lift()
            return
        if not messagebox.askyesno('Abandon Imp',
                f'Abandon {self.state.imp.name} and start with a fresh profile?\n\n'
                'Your current pet, tasks, calendar, scores, and settings will move into a local archive. '
                'After the farewell, up to 60 seconds of static plays before the fresh start.',
                default=messagebox.NO,parent=self.panel):
            return
        self.cancel_performance()
        self.close_timed_focus()
        self.farewell=Farewell(self.root,self.state.imp.name,self.farewell_frame,
                              self.cancel_farewell,self.finish_farewell,ROOT/'assets/icon/foul-imp.ico',
                              on_curse=self.start_curse)
        self.panel.withdraw()
        self.farewell.update_idletasks()
        width,height=self.farewell.winfo_reqwidth(),self.farewell.winfo_reqheight()
        pet=self.pet_layer
        left,top,right,bottom=self.adapter.work_area(pet.x+pet.dimension//2,pet.y+pet.dimension//2)
        x=max(left,min(right-width,pet.x-width-18))
        y=max(top,min(bottom-height,pet.y-12))
        self.farewell.geometry(f'{x:+d}{y:+d}')
        self.pet_layer.play_cinema('farewell')
        self.farewell.start()

    def farewell_frame(self,line,expression,cue_name,gain):
        self.manual_expression=expression
        self.manual_line=''
        self.manual_until=time.monotonic()+4.
        if not self.engine.paused(utcnow()):
            cue=self.sfx.cue(cue_name,95,gain=gain,original=True)
            if line:
                self.voice.speak(line,95,urgent=True,gain=gain,expression=expression,
                                 ready=cue.finished if cue else None)
        self.present()

    def cancel_farewell(self,reopen=True):
        self.farewell=None
        self.stop_audio()
        self.curse_cancel=None
        self.pet_layer.play_cinema()
        self.manual_until=0.
        self.manual_line=''
        self.present()
        if reopen:
            self.pet_layer.set_visible(True)
            self.open_panel()

    def start_curse(self):
        self.stop_audio()
        self.pet_layer.set_visible(False)
        settings=self.state.settings
        if not settings.sfx_enabled or not settings.sfx_volume or self.engine.paused(utcnow()):return
        volume=settings.sfx_volume
        cancel=self.curse_cancel=threading.Event()
        def broadcast():
            try:play_pcm(static_wav(volume=volume),cancel)
            except (OSError,ValueError):logging.exception('Could not play the farewell curse')
        threading.Thread(target=broadcast,daemon=True).start()

    def finish_farewell(self):
        self.pet_layer.set_visible(False)
        self.cancel_farewell(reopen=False)
        try:
            launch_imp('--profile',str(self.store.directory.resolve()),'--abandon-profile',self.state.imp.id)
        except OSError as error:
            self.pet_layer.set_visible(True)
            self.open_panel()
            messagebox.showerror('Abandon Imp',f'Could not restart Foul Imp. Your profile was kept.\n\n{error}',parent=self.panel)
            return
        self.quit()

    def hear_introduction(self,name,voice_seed=None):
        name=validate_name(name)
        if self.engine.paused(utcnow()):return
        self.audio_preview_until=time.monotonic()+20
        self.voice.speak('My name is '+name+'. Can you hear me?',audition=True,voice_seed=voice_seed)

    def open_pet_menu(self):
        if self.tutorial is not None:
            self.tutorial_event('dial')
            return
        if self.quick_menu is not None:self.quick_menu.destroy()
        menu=tk.Menu(self.root,tearoff=False,bg=PANEL,fg=MINT)
        self.quick_menu=menu
        menu.add_command(label=self.state.imp.name.upper()+' / YOUR DESK TYRANT',state='disabled')
        menu.add_command(label='Mood: '+mood_label(self.state.satisfaction)+' / '+disposition(self.state.pet),state='disabled')
        menu.add_command(label='Control room…',command=self.open_panel)
        menu.add_command(label='Calendar & new task…',command=self.open_imp_calendar)
        care=tk.Menu(menu,tearoff=False,bg=PANEL,fg=MINT)
        for label,kind in [('Scratch his antenna','scratch'),('Offer a static snack','snack')]:care.add_command(label=label,command=lambda k=kind:self.guard(lambda:self.care_for_pet(k)))
        active=self.state.focus_task
        if active:
            menu.add_command(label='Done: '+self.engine.task(active).title[:36],command=lambda:self.guard(self.quick_complete))
            menu.add_command(label='Stop focus timer',command=self.stop_focus)
        backlog=[t for t in self.state.tasks if t.status not in {'completed','skipped'}]
        focus_menu=tk.Menu(menu,tearoff=False,bg=PANEL,fg=MINT)
        for task in backlog[:12]:focus_menu.add_command(label=task.title[:45],command=lambda key=task.id:self.guard(lambda:self.quick_focus(key)))
        if not backlog:focus_menu.add_command(label='Give him a task first',state='disabled')
        menu.add_cascade(label='Focus 25 minutes on…',menu=focus_menu)
        menu.add_command(label=f'Take 5 minutes ({self.state.credits} banked)',state='normal' if self.state.credits>=5 else 'disabled',command=lambda:self.guard(self.quick_break))
        menu.add_separator()
        menu.add_cascade(label='Look after him…',menu=care)
        menu.add_separator()
        menu.add_command(label='EZ Ban Manager…',command=self.open_ban_manager)
        menu.add_command(label='Block websites…',command=self.open_browser_controls)
        menu.add_command(label='AI agents…',command=self.open_agents)
        menu.add_command(label='View activity…',command=self.open_activity)
        menu.add_command(label='Pause 15 minutes',command=self.pause);menu.add_command(label='Quit',command=self.quit)
        x=(self.state.settings.pet_x or 0)+self.state.settings.sprite_size//2;y=(self.state.settings.pet_y or 0)+self.state.settings.sprite_size//2
        try:menu.tk_popup(x,y)
        finally:
            try:menu.grab_release()
            except tk.TclError:pass

    def toggle_pet_speech(self):
        s=self.state.settings;s.sound=not s.sound;self.sound.set(s.sound)
        if not s.sound:
            if self.notification_active:self.stop_audio()
            else:self.voice.stop()
        else:self.voice.speak('I am '+self.state.imp.name+'. I shall have the usual corner.',audition=True)
        self.persist()

    def care_for_pet(self,kind):
        if self.engine.paused(utcnow()) or self.runtime_resting:return
        if not self.pet_care.care(kind,time.monotonic()):return
        self.stop_audio();self.reactions.current=None
        self.manual_until=0.;self.behavior_expression={'scratch':'smug','snack':'jovial','play':'gloating'}[kind];self.behavior_until=time.monotonic()+4
        self.pet_layer.play_gesture('nuzzle' if kind=='scratch' else 'boast',2)
        self.behaviors.next_chatter=time.monotonic()+180
        self.persist();self.present()

    def quick_task(self):
        if self.quick_window is not None and self.quick_window.winfo_exists():self.quick_window.lift();return
        win=tk.Toplevel(self.root);self.quick_window=win;win.title('A job for '+self.state.imp.name);win.configure(bg=BG);win.iconbitmap(str(ROOT/'assets/icon/foul-imp.ico'))
        title_strip(win,'New task',size=14)
        body=tk.Frame(win,bg=BG,padx=20,pady=16);body.pack(fill='both',expand=True)
        title=tk.StringVar();repeat=tk.StringVar(value='none');difficulty=tk.StringVar(value='medium')
        self.task_template_picker(body,title,difficulty,repeat)
        entry=ttk.Entry(body,textvariable=title,width=42);entry.pack(fill='x',pady=8)
        row=tk.Frame(body,bg=BG);row.pack(fill='x',pady=5)
        self.label(row,'Size').pack(side='left',padx=(0,8))
        ttk.Combobox(row,textvariable=difficulty,values=list(REWARDS),state='readonly',width=9).pack(side='left',padx=(0,12))
        self.label(row,'Repeat').pack(side='left',padx=(0,10));ttk.Combobox(row,textvariable=repeat,values=['none','daily','weekdays','weekly'],state='readonly',width=12).pack(side='left')
        actions=tk.Frame(body,bg=BG);actions.pack(fill='x',pady=12)
        def save(focus):
            self.quick_add_task(title.get(),repeat.get(),focus,difficulty.get());win.destroy()
        self.button(actions,'Add task',lambda:save(False),variant='primary').pack(side='left',padx=(0,8))
        self.button(actions,'Add + focus 25 min',lambda:save(True)).pack(side='left')
        def keyboard_save(focus):
            self.guard(lambda:save(focus))
            return 'break'
        entry.bind('<Return>',lambda event:keyboard_save(False))
        entry.bind('<Control-Return>',lambda event:keyboard_save(True))
        win.bind('<Escape>',lambda event:(win.destroy(),'break')[1]);entry.focus_set()

    def open_activity(self):
        self.open_panel()
        self.notebook.select(self.activity_page)
        self.refresh_activity()

    def update_browser_policy(self,now=None,local=None,awake=None,*,force_allow=False):
        try:
            now=now or utcnow()
            local=local or now.astimezone()
            if awake is None:
                awake=self.adapter.awake(self.state.settings.idle_seconds)
            self.browser_policy.update(self.engine,now,local,awake,force_allow=force_allow)
        except OSError:
            self.status_text='Chrome policy could not be updated. Existing site rules expire.'

    def open_agents(self):
        if self.agent_window is not None and self.agent_window.winfo_exists():
            self.agent_window.deiconify()
            self.agent_window.lift()
            return
        from .agent_ui import AgentPanel
        self.agent_window=AgentPanel(self,ROOT)

    def open_browser_controls(self):
        if self.browser_window is not None and self.browser_window.winfo_exists():
            self.browser_window.deiconify()
            self.browser_window.lift()
            self.browser_window.focus_force()
            return
        window=tk.Toplevel(self.root)
        self.browser_window=window
        window.title('Foul Imp · Chrome site controls')
        window.configure(bg=BG)
        title_strip(window,'Chrome site controls')
        body=tk.Frame(window,bg=BG,padx=18,pady=14)
        body.pack(fill='both',expand=True)
        settings=self.state.settings
        sites=list(settings.browser_targets)
        self.label(body,'Add a website or paste its URL',12,MINT).pack(anchor='w')
        row=tk.Frame(body,bg=BG);row.pack(fill='x',pady=5)
        entry=ttk.Entry(row,width=36);entry.pack(side='left',fill='x',expand=True)
        subs=tk.BooleanVar(window,True)
        ttk.Checkbutton(body,text='Include subdomains (such as www)',variable=subs).pack(anchor='w')
        listing=tk.Listbox(body,height=6,selectmode='extended',exportselection=False,
                           bg=SCREEN,fg=TEXT,font=('Segoe UI',-17),selectbackground='#32634f')
        listing.pack(fill='x',pady=5)
        listing.insert('end',*sites)
        note=self.label(body,'',10,PURPLE,wraplength=520,justify='left')
        def add():
            try:
                host=site_from_input(entry.get())
                additions=[host]
                if subs.get() and not host.startswith('*.'):additions.append('*.'+host)
                new=[x for x in additions if x not in sites]
                if not valid_sites(sites+new):raise ValueError('Keep up to 100 valid domain patterns.')
                for x in new:listing.insert('end',x)
                sites.extend(new)
                listing.see('end')
                entry.delete(0,'end')
                note.configure(text='Added. Save sites to apply.' if new else 'Already on the list.')
                return True
            except ValueError as error:
                note.configure(text=str(error))
                return False
        def remove():
            for i in reversed(listing.curselection()):
                sites.pop(i);listing.delete(i)
            note.configure(text='Save sites to apply changes.')
        entry.bind('<Return>',lambda e:add())
        self.button(row,'Add',add).pack(side='left',padx=5)
        self.button(row,'Remove',remove).pack(side='left')
        immediate=tk.BooleanVar(window,settings.browser_now)
        ttk.Checkbutton(body,text='Block these sites even outside focus',variable=immediate).pack(anchor='w')
        mode_label=self.label(body,'',10,MINT)
        mode_label.pack(anchor='w')
        def show_mode(event=None):
            mode='Off' if not settings.enabled else 'Preview' if settings.preview_only else 'Live'
            mode_label.configure(text='Enforcement: '+mode+'  ·  Change in EZ Ban Manager or Settings → Focus.')
        window.bind('<FocusIn>',show_mode)
        show_mode()
        def save():
            if entry.get().strip() and not add():return
            raw=self.state.to_dict()
            raw['settings'].update(browser_targets=sites.copy(),browser_now=immediate.get())
            try:self.store.save(State.from_dict(raw))
            except (OSError,ValueError) as error:
                note.configure(text=f'Could not save websites. {error}')
                return
            settings.browser_targets=sites.copy()
            settings.browser_now=immediate.get()
            self.update_browser_policy()
            self.refresh()
            note.configure(text='Sites saved. Turn on Foul Imp Focus in Chrome and grant access.' if settings.enabled and not settings.preview_only else 'Saved. Enable enforcement and turn off Preview in Settings → Focus.')
        entry.focus_set()

        def setup():
            if self.store.directory.resolve()!=browser_folder().parent.resolve():
                raise ValueError('Chrome setup is available from the main desktop profile.')
            try:extension=setup_browser(ROOT)
            except (OSError,ValueError) as error:
                note.configure(text=str(error));return
            window.clipboard_clear()
            window.clipboard_append(str(extension))
            note.configure(text='Extension folder copied. In chrome://extensions enable Developer mode and choose Load unpacked. Turn on Foul Imp Focus and grant access. If already installed, click Reload.')

        def disconnect():
            self.state.settings.browser_targets=[]
            sites.clear();listing.delete(0,'end');settings.browser_now=False;immediate.set(False)
            self.persist()
            self.update_browser_policy(force_allow=True)
            disconnect_browser()
            self.refresh()
            note.configure(text='Bridge registration removed. Turn off or remove Foul Imp Focus in Chrome to clear access immediately.')

        actions=tk.Frame(body,bg=BG)
        actions.pack(fill='x',pady=10)
        self.button(actions,'Save sites',save,variant='primary').pack(side='left')
        self.button(actions,'Set up Chrome',setup).pack(side='left',padx=6)
        self.button(actions,'Disconnect',disconnect).pack(side='left')
        self.label(body,'Requires the Chrome extension. Only new page loads are blocked.',9,DIM,wraplength=480,justify='left').pack(anchor='w')
        note.pack(anchor='w',pady=8)

    def quick_add_task(self,title,repeat='none',focus=False,difficulty='medium'):
        task=self.engine.add_task(title,difficulty,repeat=repeat)
        if focus:self.engine.start_focus(task.id,25);self.react('focus')
        self.persist();self.refresh();return task

    def quick_focus(self,key):self.engine.start_focus(key,25);self.react('focus');self.persist();self.refresh()

    def quick_complete(self):
        key=self.state.focus_task
        if key:
            points,_=self.engine.complete(key,utcnow())
            if points:self.react('complete' if self.engine.obligations(utcnow()) else 'last_complete')
            self.persist();self.refresh()

    def quick_break(self):self.engine.redeem(5,utcnow());self.react('leisure');self.persist();self.refresh()

    def place_pet(self,reset=False):
        s=self.state.settings;size=int(s.sprite_size*1.26)
        x=s.pet_x if s.pet_x is not None and not reset else self.root.winfo_screenwidth()-size-35
        y=s.pet_y if s.pet_y is not None and not reset else self.root.winfo_screenheight()-size-120
        left,top,right,bottom=self.adapter.work_area(x+size//2,y+size//2)
        x=max(left,min(x,right-size));y=max(top,min(y,bottom-size))
        s.pet_x=x;s.pet_y=y
        # Signed coordinates are necessary for monitors left of the primary display.
        self.pet_layer.update(self.expression,s.sprite_size,x,y,s.topmost,s.reduce_motion,s.pet_opacity)

    def drag_start(self,e):
        self.drag=(e.x_root,e.y_root,self.root.winfo_x(),self.root.winfo_y());self.dragged=False

    def drag_move(self,e):
        dx=e.x_root-self.drag[0];dy=e.y_root-self.drag[1]
        if abs(dx)+abs(dy)>5:self.dragged=True
        if self.dragged:
            self.state.settings.pet_x=self.drag[2]+dx;self.state.settings.pet_y=self.drag[3]+dy;self.place_pet()

    def drag_end(self,e):
        if self.dragged:self.persist()
        else:self.pet_layer.squish()

    def open_panel(self):
        if not self.engine.paused(utcnow()) and not self.runtime_resting:self.sfx.play('dial',10)
        self.refresh()
        self.panel.deiconify();self.panel.lift();self.panel.focus_set()

    def hide_panel(self):
        self.panel.withdraw()

    def persist(self):
        try:self.store.save(self.state)
        except (OSError,ValueError,TypeError):
            logging.exception('Save failed');self.state.settings.enabled=False;self.enabled.set(False)
            self.status_text='Could not save. Enforcement disabled; export your data.'

    def guard(self,command):
        try:command()
        except (ValueError,TypeError,StopIteration) as exc:
            messagebox.showinfo('Foul Imp',str(exc) or 'Select an available task.',parent=self.panel)
        except Exception:
            logging.exception('Action failed');self.disable();messagebox.showerror('Foul Imp','The action failed; enforcement is disabled. See the local log.',parent=self.panel)

    def quit(self):
        if self.shutting_down:return
        if self.farewell is not None:
            self.farewell.close()
            self.farewell=None
        self.close_focus_notice()
        self.update_browser_policy(force_allow=True)
        if self.arcade_window is not None:self.arcade_window.close()
        if self.welcome_job:self.root.after_cancel(self.welcome_job);self.welcome_job=None
        self.shutting_down=True;self.stop_audio();self.notification_mix.close();self.sfx.close();self.tray.close();self.pet_layer.close();self.persist();self.root.destroy()

    def run(self):
        self.notification_mix.warm()
        self.voice.warm_neural_voice()
        self.root.after(1200,self.warm_calendar)
        self.root.mainloop()


def activation_name(profile):
    import hashlib
    return 'FoulImp.Activate.'+hashlib.sha256(str(profile.resolve()).casefold().encode()).hexdigest()[:20]


def launch_imp(*args,executable=None):
    environment=os.environ.copy()
    environment['PYINSTALLER_RESET_ENVIRONMENT']='1'
    if executable is not None:
        command=[str(executable)]
    elif getattr(sys,'frozen',False):
        command=[sys.executable]
    else:
        command=[sys.executable,str(ROOT/'run.py')]
    return subprocess.Popen([*command,*args],env=environment,creationflags=subprocess.CREATE_NO_WINDOW)


def main():
    parser=argparse.ArgumentParser(description='Foul Imp desktop companion')
    parser.add_argument('--profile',type=Path,help='Use a separate local data folder')
    parser.add_argument('--self-test',type=Path,metavar='REPORT.json',help='Validate bundled runtime using disposable data and no audio playback')
    parser.add_argument('--install',action='store_true',help='Install a per-user app copy and Desktop/Start-menu shortcuts')
    parser.add_argument('--calendar',action='store_true',help='Open the bundled Imp Calendar companion')
    parser.add_argument('--calendar-warm-parent',type=int,help=argparse.SUPPRESS)
    parser.add_argument('--uninstall',action='store_true',help='Confirm removal of the per-user Foul Imp installation')
    parser.add_argument('--quit',action='store_true',help='Save and close the pet running under this profile')
    parser.add_argument('--install-report',type=Path,help='Write the one-time shortcut installation result as JSON')
    parser.add_argument('--notification-mixer',type=int,help=argparse.SUPPRESS)
    parser.add_argument('--abandon-profile',help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.notification_mixer is not None:
        from .audio_duck import run_mixer
        run_mixer(args.notification_mixer)
        return
    if args.uninstall:
        from .install import install_folders,start_uninstall,uninstall_plan
        message=ctypes.windll.user32.MessageBoxW
        try:
            folders=install_folders()
            plan=uninstall_plan(folders)
            if message(None,'Remove the installed Foul Imp copies and shortcuts? Your pet, tasks and settings will be kept.',
                       'Uninstall Foul Imp',0x124)==6:
                quit_existing(activation_name(folders['local']/'FoulImp'))
                disconnect_browser()
                start_uninstall(ROOT,plan)
        except (OSError,ValueError) as error:
            message(None,str(error),'Uninstall Foul Imp',0x10)
        return
    if args.quit:
        profile=args.profile or Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'FoulImp'
        if not quit_existing(activation_name(profile)):raise SystemExit('The pet did not acknowledge shutdown. Use its tray Quit action.')
        return
    if args.self_test:
        from .selftest import run
        run(args.self_test);return
    profile=args.profile or Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'FoulImp'
    if args.install:
        from .install import install_application
        if getattr(sys,'frozen',False):exe=Path(sys.executable)
        else:
            latest=json.loads((ROOT/'dist/latest.json').read_text(encoding='utf-8'))
            exe=(ROOT/'dist'/latest['executable']).resolve()
            if not exe.is_relative_to((ROOT/'dist').resolve()):raise ValueError('Invalid release path')
        result=install_application(exe,ROOT)
        if args.install_report:
            args.install_report.parent.mkdir(parents=True,exist_ok=True)
            args.install_report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
        elif not StateStore(profile).path.exists() and not StateStore(profile).backup.exists():
            launch_imp('--profile',str(profile),executable=result['executable'])
        return
    if args.calendar:
        from .calendar_ui import run
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('FoulImp.Calendar')
        try:ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except (OSError,AttributeError):pass
        run(profile,ROOT/'assets/icon/foul-imp.ico',args.calendar_warm_parent)
        return
    if os.name!='nt':raise SystemExit('This prototype requires Windows and Python with Tk.')
    try:ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('FoulImp.Desktop')
    except (OSError,AttributeError):pass
    try:ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (OSError,AttributeError):pass
    # One writer per profile. Test profiles can run independently.
    import hashlib
    key='Local\\FoulImp-'+hashlib.sha256(str(profile.resolve()).casefold().encode()).hexdigest()[:20]
    mutex=SingleInstance(key)
    if args.abandon_profile:
        deadline=time.monotonic()+8
        while mutex.already_running and time.monotonic()<deadline:
            mutex.close()
            time.sleep(.10)
            mutex=SingleInstance(key)
    if mutex.already_running:
        if args.abandon_profile:
            ctypes.windll.user32.MessageBoxW(None,'Foul Imp is still closing. Your profile was kept.','Abandon Imp',0x10)
        elif not activate_existing(activation_name(profile)):
            ctypes.windll.user32.MessageBoxW(None,'Foul Imp is already running. Open it from its tray icon. If this is an older prototype, quit that copy before opening the updated app.','Foul Imp',0)
        mutex.close();return
    try:
        archive=None
        if args.abandon_profile:
            from .calendar_ui import close_calendar_for_reset
            gate=SingleInstance(instance_key(profile,'ProfileChange'))
            try:
                if gate.already_running:
                    raise OSError('Imp Calendar is starting. Try the reset again.')
                close_calendar_for_reset(profile)
                archive=archive_and_reset(profile,args.abandon_profile)
            except (OSError,ValueError) as error:
                ctypes.windll.user32.MessageBoxW(None,f'Could not archive the profile.\n\n{error}','Abandon Imp',0x10)
            finally:
                gate.close()
        profile.mkdir(parents=True,exist_ok=True)
        from logging.handlers import RotatingFileHandler
        logging.basicConfig(level=logging.WARNING,handlers=[RotatingFileHandler(profile/'foul-imp.log',maxBytes=256000,backupCount=2,encoding='utf-8')])
        app=App(profile)
        if archive is not None:
            app.status_text=f'Previous profile archived at {archive}'
            app.refresh()
        app.run()
    except Exception:
        logging.exception('Startup failed')
        ctypes.windll.user32.MessageBoxW(None,'Foul Imp could not start. See foul-imp.log in the profile folder.','Foul Imp',0x10)
        raise
    finally:
        logging.shutdown()
        mutex.close()


if __name__=='__main__':main()
