"""Imp Calendar's standalone Windows window."""
import calendar
import ctypes as C
from ctypes import wintypes as W
from datetime import date, timedelta, datetime
import re
import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .imp_calendar import REPEATS, CalendarStore, import_entries, make_entry
from .theme import station_header,broadcast_bands,imp_tv,GlassButton,tuner_style,BG, MAHOGANY, PANEL, PHOSPHOR, PURPLE, TEXT, readable_controls
from .windows import SingleInstance,instance_key


def capture_entry(title,day,deadline='',*,vital=False,repeat='Once'):
    title=title.strip()
    for _ in range(3):
        when=re.fullmatch(r'(.+?)\s+(?:by|before|at|@)\s*(noon|midnight|\d{1,2}(?::?\d{2})?(?:\s*[ap]\.?m\.?)?)',title,re.I)
        if when:
            title,typed=when.groups()
            deadline=deadline.strip() or typed
            continue
        relative=re.fullmatch(r'(.+?)\s+(today|tomorrow|daily|weekdays|weekly|every (?:day|weekday|week|monday|tuesday|wednesday|thursday|friday|saturday|sunday))',title,re.I)
        if not relative:break
        title,word=relative.groups()
        word=word.lower()
        if word in ('today','tomorrow'):
            day=date.today()+timedelta(days=int(word=='tomorrow'))
        elif word.startswith('every ') and word[6:].title() in calendar.day_name:
            day+=timedelta(days=(list(calendar.day_name).index(word[6:].title())-day.weekday())%7)
            repeat='Weekly'
        else:
            repeat={'every day':'Daily','every weekday':'Weekdays','every week':'Weekly'}.get(word,word.title())
    if repeat=='Weekdays':
        while day.weekday()>=5:day+=timedelta(days=1)
    if re.fullmatch(r'[1-9]|1[0-2]',deadline.strip()):
        raise ValueError('Choose AM or PM, e.g. '+deadline.strip()+' pm')
    return make_entry(title,day.isoformat(),deadline,task=True,vital=vital,repeat=repeat)


def display_time(clock):
    return datetime.strptime(clock,'%H:%M').strftime('%I:%M %p').lstrip('0') if clock else ''


def time_picker(parent,value):
    hours=[f'{hour}:{minute} {period}' for period in ('AM','PM') for hour in (12,*range(1,12)) for minute in ('00','15','30','45')]
    return ttk.Combobox(parent,textvariable=value,values=hours,width=9,height=8)


class ImpCalendar:
    def __init__(self,root,store,icon):
        self.root=root
        self.store=store
        self.entries=[]
        self.day=date.today()
        self.tomorrow=date.today()+timedelta(days=1)
        self.edit_id=None
        self.drafts={}
        self.last_add=None
        root.title('Imp Calendar')
        root.iconbitmap(str(icon))
        root.configure(bg=BG)
        root.geometry(f'{min(1080,root.winfo_screenwidth()-60)}x{min(750,root.winfo_screenheight()-100)}')
        root.minsize(min(810,root.winfo_screenwidth()-60),min(620,root.winfo_screenheight()-100))
        style=ttk.Style(root)
        style.theme_use('clam')
        style.configure('.',background=BG,foreground=TEXT,font=('Segoe UI',12))
        style.configure('TButton',padding=(9,6),background='#392f3c',foreground=TEXT,bordercolor='#645167')
        style.configure('TCombobox',fieldbackground='#251c2b',foreground=TEXT,arrowcolor=PHOSPHOR,background=PANEL,padding=4)
        style.map('TCombobox',fieldbackground=[('readonly',PANEL)],foreground=[('readonly',TEXT)])
        style.configure('TEntry',fieldbackground='#2f2732',foreground='#fff7ff',insertcolor=TEXT,padding=7,bordercolor='#76627b')
        style.map('TEntry',bordercolor=[('focus',PHOSPHOR)])
        style.map('TButton',background=[('active','#504052')],foreground=[('disabled','#a79aa9')])
        style.configure('TNotebook.Tab',padding=(18,8),background='#332936')
        style.map('TNotebook.Tab',background=[('selected','#365444')],foreground=[('selected','#f0fff3')])
        style.configure('CalendarHeader.TFrame',background=MAHOGANY)
        style.configure('CalendarHeader.TLabel',background=MAHOGANY)
        style.configure('CalendarDay.TButton',padding=(4,4),font=('Segoe UI',11))
        style.configure('Selected.CalendarDay.TButton',background='#436a52',foreground='#fff')
        readable_controls(root)
        shell=ttk.Frame(root,padding=8)
        shell.pack(fill='both',expand=True)
        tuner_style(style)
        header=station_header(shell)
        tk.Label(header,text='Imp Calendar',font=('Georgia',21,'bold'),fg=TEXT,bg=BG).pack(side='left')
        broadcast_bands(shell)
        self.undo_button=GlassButton(header,'Undo add',self.undo_add)
        tk.Label(header,text='Find a date or task',bg=BG,fg=PURPLE,font=('Segoe UI',11)).pack(side='left',padx=(24,8))
        self.query=tk.StringVar(self.root)
        self.search_box=ttk.Entry(header,textvariable=self.query)
        self.search_box.pack(side='left',fill='x',expand=True,padx=(0,12))
        self.search_box.bind('<Return>',lambda event:self.go())
        self.search_box.bind('<Escape>',self.clear_search)
        self.search_box.bind('<Down>',lambda event:self.focus_results())
        self.tabs=ttk.Notebook(shell)
        self.tabs.pack(fill='both',expand=True)
        self.short=ttk.Frame(self.tabs,padding=5)
        self.full=ttk.Frame(self.tabs,padding=12)
        self.tabs.add(self.short,text='Today & Tomorrow')
        self.tabs.add(self.full,text='Year planner')
        self.message=tk.StringVar(root,value='Enter to add    ·    Click a title to edit    ·    Ctrl+F to search    ·    Ctrl+1 / 2 for today / tomorrow')
        ttk.Label(shell,textvariable=self.message,wraplength=960).pack(side='bottom',before=self.tabs,fill='x',pady=(8,0))
        self.build_short()
        self.build_full()
        self.tabs.bind('<<NotebookTabChanged>>',self.tab_changed)
        root.bind('<Control-f>',self.find)
        root.bind('<Control-z>',lambda e:self.undo_add() if self.last_add and self.tabs.index('current')==0 else None)
        root.bind('<Control-1>',lambda event:self.focus_short(0))
        root.bind('<Control-2>',lambda event:self.focus_short(1))
        self.refresh(force=True)
        self.poll=root.after(2000,self.check_updates)
        root.protocol('WM_DELETE_WINDOW',self.close)
        self.short_title_box.focus_set()

    def build_short(self):
        self.short.grid_rowconfigure(0,weight=1)
        self.short.grid_columnconfigure((0,1),weight=1,uniform='agenda')
        self.agendas=[]
        self.repeats=[]
        style=ttk.Style(self.root)
        style.configure('Agenda.TFrame',background=PANEL)
        style.configure('Agenda.TCheckbutton',background=PANEL)
        style.configure('Agenda.TLabel',background=PANEL,foreground=TEXT)
        style.configure('Agenda.Readable.Treeview',rowheight=round(self.root.winfo_fpixels('1i')*.36),
                        background=PANEL,fieldbackground=PANEL,borderwidth=0)
        self.dates=[]
        self.empty_states=[]
        for offset in (0,1):
            pane=ttk.Frame(self.short,padding=10,style='Agenda.TFrame')
            pane.grid(row=0,column=offset,sticky='nsew',padx=(0,8) if offset==0 else (8,0))
            accent=(PHOSPHOR,PURPLE)[offset]
            heading=ttk.Label(pane,font=('Georgia',20,'bold'),foreground=TEXT,style='Agenda.TLabel')
            heading.pack(anchor='w')
            date_line=ttk.Label(pane,font=('Segoe UI Semibold',12),foreground=accent,style='Agenda.TLabel')
            date_line.pack(anchor='w',pady=(1,10))
            self.dates.append(date_line)
            row=tk.Frame(pane,bg=PANEL)
            row.pack(fill='x',pady=(0,5))
            title=tk.StringVar(self.root)
            clock=tk.StringVar(self.root)
            vital=tk.BooleanVar(self.root)
            entry=ttk.Entry(row,textvariable=title,width=10)
            entry.pack(side='left',fill='x',expand=True,padx=(0,6))
            GlassButton(row,'+ Add',lambda day=offset:self.add_short(day),variant='primary').pack(side='right')
            options=ttk.Frame(pane,style="Agenda.TFrame")
            options.pack(fill='x',pady=4)
            repeat=tk.StringVar(self.root,value='Once')
            self.repeats.append(repeat)
            ttk.Combobox(options,textvariable=repeat,values=REPEATS,state='readonly',width=9).pack(side='left',padx=(0,6))
            time_box=time_picker(options,clock)
            time_box.pack(side='left',padx=(0,10))
            time_box.configure(width=8)
            time_box.bind('<FocusIn>',lambda e:e.widget.selection_range(0,'end'))
            ttk.Checkbutton(options,text='Vital',variable=vital,style='Agenda.TCheckbutton').pack(side='left')
            preview=ttk.Label(pane,text='Repeat   ·   Time   ·   Priority',wraplength=345,foreground=PHOSPHOR,style='Agenda.TLabel')
            preview.pack(fill='x')
            def update_preview(*args,label=preview,text=title,deadline=clock,day=offset,priority=vital,cadence=repeat):
                self.preview_capture(label,text.get(),deadline.get(),day,cadence.get())
                if priority.get():
                    label.configure(text=label.cget('text')+' · Ultra Vital')
            for value in (title,clock,vital,repeat):
                value.trace_add('write',update_preview)
            agenda=self.entry_list(pane)
            agenda.configure(style='Agenda.Readable.Treeview',show='')
            empty=tk.Frame(agenda,bg=PANEL)
            imp_tv(empty,45,('#9482ac','#9582a6')[offset],sleeping=bool(offset)).pack()
            tk.Label(empty,text=('Try “Book dentist at 2 pm”','Try “Walk at 8 am daily”')[offset],
                     font=('Segoe UI',11),fg=PURPLE,bg=PANEL).pack(pady=5)
            self.empty_states.append(empty)
            agenda.heading('status',text='Action')
            agenda.heading('name',text='Task or event')
            agenda.bind('<Double-1>',lambda event:'break')
            agenda.bind('<Button-1>',lambda event,tree=agenda:self.click_completion(event,tree))
            agenda.bind('<space>',lambda event,tree=agenda:self.mark_done(tree))
            agenda.bind('<Return>',lambda event,tree=agenda:self.open_agenda_item(None,tree))
            for field in (entry,time_box):
                field.bind('<Return>',lambda event,day=offset:self.add_short(day))
            self.agendas.append((heading,entry,title,clock,vital,agenda))
        self.short_title_box=self.agendas[0][1]

    def build_full(self):
        search=ttk.Frame(self.full)
        search.pack(fill='x',pady=(0,8))
        ttk.Button(search,text='Import ICS / CSV…',command=self.import_file).pack(side='right')
        self.full_repeat=tk.StringVar(self.root,value='Once')
        ttk.Label(search,text='Repeat task').pack(side='left',padx=(0,6))
        ttk.Combobox(search,textvariable=self.full_repeat,values=REPEATS,state='readonly',width=12).pack(side='left')
        self.query.trace_add('write',self.search_changed)
        content=ttk.Frame(self.full)
        content.pack(fill='both',expand=True)
        left=ttk.Frame(content)
        left.pack(side='left',fill='y',padx=(0,12))
        year_nav=ttk.Frame(left)
        year_nav.pack(fill='x')
        ttk.Button(year_nav,text='‹ Year',command=lambda:self.step_year(-1)).pack(side='left')
        self.year_label=ttk.Label(year_nav,font=('Segoe UI Semibold',14),anchor='center')
        self.year_label.pack(side='left',fill='x',expand=True)
        ttk.Button(year_nav,text='Year ›',command=lambda:self.step_year(1)).pack(side='right')
        self.months=ttk.Frame(left)
        self.months.pack(fill='x',pady=6)
        for month in range(1,13):
            cell=ttk.Button(self.months,text=calendar.month_abbr[month],width=5,
                            command=lambda m=month:self.select_day(self.day.replace(month=m,day=1)))
            cell.grid(row=(month-1)//4,column=(month-1)%4,padx=1,pady=1,sticky='ew')
        month_nav=ttk.Frame(left)
        month_nav.pack(fill='x',pady=4)
        ttk.Button(month_nav,text='‹',width=3,command=lambda:self.step_month(-1)).pack(side='left')
        ttk.Button(month_nav,text='›',width=3,command=lambda:self.step_month(1)).pack(side='right')
        self.month_name=ttk.Label(month_nav,font=('Segoe UI Semibold',13),foreground=PHOSPHOR)
        self.month_name.pack(expand=True)
        self.grid=ttk.Frame(left)
        self.grid.pack()
        ttk.Button(left,text='Today',command=lambda:self.select_day(date.today())).pack(anchor='w',pady=8)

        right=ttk.Frame(content)
        right.pack(side='left',fill='both',expand=True)
        self.day_heading=ttk.Label(right,font=('Segoe UI Semibold',14),foreground=PHOSPHOR)
        self.day_heading.pack(anchor='w')
        self.events=self.entry_list(right,show_date=True)
        self.events.bind('<Double-1>',lambda event:self.go() if self.query.get() else self.edit())
        self.events.bind('<Return>',lambda event:self.go())
        actions=ttk.Frame(right)
        actions.pack(fill='x',pady=5)
        ttk.Button(actions,text='Edit selected',command=self.edit).pack(side='left',padx=(0,5))
        ttk.Button(actions,text='Mark task done',command=lambda:self.mark_done(self.events)).pack(side='left',padx=(0,5))
        ttk.Button(actions,text='Remove',command=self.remove).pack(side='left')
        self.form_heading=ttk.Label(right,text='Add an event')
        self.form_heading.pack(anchor='w')
        self.full_title=tk.StringVar(self.root)
        self.full_time=tk.StringVar(self.root)
        self.full_task=tk.BooleanVar(self.root)
        self.full_vital=tk.BooleanVar(self.root)
        self.full_cutoff=tk.StringVar(self.root)
        self.full_title_box=ttk.Entry(right,textvariable=self.full_title)
        self.full_title_box.pack(fill='x',pady=4)
        options=ttk.Frame(right)
        options.pack(fill='x')
        ttk.Label(options,text='Time').pack(side='left',padx=(0,4))
        time_box=time_picker(options,self.full_time)
        time_box.pack(side='left',padx=(0,5))
        ttk.Checkbutton(options,text='Send as task',variable=self.full_task).pack(side='left')
        ttk.Checkbutton(options,text='Ultra Vital',variable=self.full_vital).pack(side='left',padx=5)
        cutoff=ttk.Frame(right)
        cutoff.pack(fill='x',pady=(4,0))
        ttk.Label(cutoff,text='Focus cutoff').pack(side='left',padx=(0,5))
        cutoff_box=time_picker(cutoff,self.full_cutoff)
        cutoff_box.pack(side='left',padx=(0,7))
        ttk.Label(cutoff,text='Alarm 30 min before cutoff',foreground=PURPLE).pack(side='left')
        submit=ttk.Frame(right)
        submit.pack(fill='x',pady=5)
        self.save_button=ttk.Button(submit,text='Add event',command=self.add_full,style='Action.Readable.TButton')
        self.save_button.pack(side='left',padx=(0,5))
        ttk.Button(submit,text='Clear',command=self.clear_form).pack(side='left')
        for field in (self.full_title_box,time_box,cutoff_box):
            field.bind('<Return>',lambda event:self.add_full())

    def entry_list(self,parent,show_date=False):
        frame=ttk.Frame(parent)
        frame.pack(fill='both',expand=True,pady=(4,0))
        columns=('date','time','name','status') if show_date else ('time','name','status')
        tree=ttk.Treeview(frame,columns=columns,show='headings',height=4 if show_date else 6,
                          selectmode='browse',style='Readable.Treeview')
        tree.tag_configure('alternate',background='#303a34')
        tree.tag_configure('vital',foreground='#ffd28f')
        tree.tag_configure('done',foreground='#cbc2ce')
        for col,title,width in [('date','Date',108),('time','Time',116),('name','Title',190),('status','Status',112)]:
            if col in columns:
                tree.heading(col,text=title)
                tree.column(col,width=width,minwidth=42 if col!='name' else 100,stretch=col=='name')
        scroll=ttk.Scrollbar(frame,command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        def update_scroll(first,last):
            scroll.set(first,last)
            if float(first)<=0 and float(last)>=1:
                scroll.pack_forget()
            elif not scroll.winfo_manager():
                scroll.pack(before=tree,side='right',fill='y')
        tree.configure(yscrollcommand=update_scroll)
        tree.pack(fill='both',expand=True)
        detail=ttk.Label(parent,justify='left',foreground=TEXT)
        def show_detail(event=None):
            selected=self.selected(tree)
            if selected is None:
                detail.pack_forget()
                return
            detail.configure(text=selected.title,wraplength=max(180,frame.winfo_width()-12))
            if not detail.winfo_manager():
                detail.pack(after=frame,anchor='w',pady=(6,0))
        tree.bind('<<TreeviewSelect>>',show_detail)
        frame.bind('<Configure>',show_detail)
        return tree

    def refresh(self,force=False):
        entries=self.store.records()
        tomorrow=date.today()+timedelta(days=1)
        if force or entries!=self.entries or self.tomorrow!=tomorrow:
            self.entries=entries
            self.tomorrow=tomorrow
            self.render_days()
            self.render_lists()

    def render_days(self):
        self.year_label.configure(text=str(self.day.year))
        self.month_name.configure(text=self.day.strftime('%B'))
        for widget in self.grid.winfo_children():
            widget.destroy()
        for col,name in enumerate(calendar.day_abbr):
            ttk.Label(self.grid,text=name,anchor='center').grid(row=0,column=col,sticky='ew')
        dates={entry.day for entry in self.entries}
        for row,week in enumerate(calendar.Calendar().monthdayscalendar(self.day.year,self.day.month),1):
            for col,number in enumerate(week):
                if number:
                    day=self.day.replace(day=number)
                    caption=str(number)+(' •' if day.isoformat() in dates else '')
                    style='Selected.CalendarDay.TButton' if self.day==day else 'CalendarDay.TButton'
                    ttk.Button(self.grid,text=caption,width=4,style=style,command=lambda selected=day:self.select_day(selected)).grid(
                        row=row,column=col,padx=1,pady=1)

    def render_lists(self):
        for offset,(heading,_,_,_,_,agenda) in enumerate(self.agendas):
            day=self.tomorrow-timedelta(days=1-offset)
            entries=[entry for entry in self.entries if entry.day==day.isoformat()]
            pending=sum(entry.task and not entry.done for entry in entries)
            count=f' · {pending} open' if pending else ''
            heading.configure(text=('Today','Tomorrow')[offset])
            self.dates[offset].configure(text=f'{day:%A, %b %d}{count}'.upper())
            if entries:
                self.empty_states[offset].place_forget()
            else:
                self.empty_states[offset].place(relx=.5,rely=.45,anchor='center')
            self.fill_list(agenda,entries)
        self.render_results()

    def render_results(self):
        query=self.query.get().strip().casefold()
        self.day_heading.configure(text='Search results' if query else self.day.strftime('%A, %B %d'))
        events=(entry for entry in self.entries if (query in f'{entry.title} {entry.day} {entry.clock}'.casefold()
                if query else entry.day==self.day.isoformat()))
        self.fill_list(self.events,events,True)
        if query and not self.events.get_children():
            self.day_heading.configure(text='Enter a date or weekday · Esc for today')

    @staticmethod
    def fill_list(tree,entries,show_date=False):
        selected=tree.selection()
        tree.delete(*tree.get_children())
        for index,entry in enumerate(entries):
            status=('Done' if entry.done else f'Focus {entry.cutoff}' if entry.cutoff else
                    'Ultra Vital' if entry.vital else 'Task' if entry.task else 'Event')
            if not show_date and entry.task and not entry.done:
                status='☐ Done'
            values=(display_time(entry.clock) or 'All day',('↻ ' if entry.repeat!='Once' else '')+('Vital · ' if entry.vital else '')+entry.title,status)
            tags=('alternate',) if index%2 else ()
            tags+=('done',) if entry.done else ('vital',) if entry.vital else ()
            tree.insert('','end',iid=entry.id,values=(entry.day,*values) if show_date else values,tags=tags)
        if selected and tree.exists(selected[0]):
            tree.selection_set(selected)

    def check_updates(self):
        try:
            if self.root.state()!='withdrawn':self.refresh()
        except (OSError,sqlite3.Error) as error:
            self.message.set(f'Could not read calendar: {error}')
        self.poll=self.root.after(2000,self.check_updates)

    def select_day(self,day):
        if day!=self.day:
            fields=(self.full_title,self.full_time,self.full_task,self.full_vital,self.full_cutoff,self.full_repeat)
            if not self.edit_id:self.drafts[self.day]=[field.get() for field in fields]
            self.day=day
            self.clear_form()
            for field,value in zip(fields,self.drafts.pop(day,())):field.set(value)
        self.query.set('')
        self.render_days()

    def step_month(self,delta):
        year,month=divmod(self.day.year*12+self.day.month-1+delta,12)
        if 1900<=year<=9998:
            self.select_day(date(year,month+1,1))

    def clear_search(self,event=None):
        self.query.set('')
        self.focus_short(0)
        return 'break'

    def step_year(self,delta):
        year=max(1900,min(9998,self.day.year+delta))
        self.select_day(self.day.replace(year=year,day=1))

    def selected(self,tree):
        selection=tree.selection()
        return next((entry for entry in self.entries if selection and entry.id==selection[0]),None)

    def go(self):
        text=self.query.get().strip()
        today=date.today()
        shortcuts={'today':today,'tomorrow':today+timedelta(days=1)}
        for i,name in enumerate(calendar.day_name):
            target=today+timedelta(days=(i-today.weekday())%7)
            shortcuts[name.casefold()]=target
            shortcuts[calendar.day_abbr[i].casefold()]=target
        if text.casefold() in shortcuts:
            self.tabs.select(self.full)
            self.select_day(shortcuts[text.casefold()])
            self.full_title_box.focus_set()
            return
        try:
            day=date.fromisoformat(text)
        except ValueError:
            entry=self.selected(self.events)
            if not entry and len(self.events.get_children())==1:
                self.events.selection_set(self.events.get_children()[0])
                entry=self.selected(self.events)
            if not text or not entry:
                return
            day=date.fromisoformat(entry.day)
        self.select_day(day)

    def search_changed(self,*args):
        if self.query.get().strip():self.tabs.select(self.full)
        self.render_results()

    def find(self,event=None):
        self.tabs.select(self.full)
        self.search_box.focus_set()
        self.search_box.selection_range(0,'end')
        return 'break'

    def focus_results(self):
        rows=self.events.get_children()
        if rows:
            self.events.focus(rows[0])
            self.events.selection_set(rows[0])
            self.events.focus_set()
        return 'break'

    def tab_changed(self,event=None):
        if self.tabs.select()==str(self.short):
            self.short_title_box.focus_set()

    def focus_short(self,offset):
        self.tabs.select(self.short)
        self.root.after_idle(self.agendas[offset][1].focus_set)
        return 'break'

    @staticmethod
    def preview_capture(label,title,deadline,offset,repeat="Once"):
        message=''
        if title.strip() or deadline.strip():
            try:
                entry=capture_entry(title,date.today()+timedelta(days=offset),deadline,repeat=repeat)
                message=date.fromisoformat(entry.day).strftime('%a %d %b')+'  ·  '+(display_time(entry.clock) or 'Any time')
                if entry.repeat!='Once':message+='  ·  '+entry.repeat
            except ValueError as error:
                message=str(error)
        label.configure(text=message or "Repeat   ·   Time   ·   Priority")

    def add_short(self,offset):
        _,field,title,clock,vital,_=self.agendas[offset]
        def add():
            entry=capture_entry(title.get(),date.today()+timedelta(days=offset),clock.get(),vital=vital.get(),repeat=self.repeats[offset].get())
            self.store.save(entry)
            self.last_add=entry
            self.undo_button.pack(side='right')
            title.set('')
            clock.set('')
            vital.set(False)
            self.repeats[offset].set('Once')
            field.focus_set()
            self.message.set('Added for '+entry.day+'  '+display_time(entry.clock)+'    ·    Ctrl+Z to undo')
        return self.change(add)

    def undo_add(self):
        def undo():
            if self.last_add and self.last_add in self.store.records():
                self.store.remove(self.last_add.id)
                self.message.set('Task removed.')
            else:self.message.set('Task changed. Undo unavailable.')
            self.last_add=None
            self.undo_button.pack_forget()
        return self.change(undo)

    def add_full(self):
        def add():
            entry=make_entry(self.full_title.get(),self.day.isoformat(),self.full_time.get(),
                             task=self.full_task.get(),vital=self.full_vital.get(),id=self.edit_id,cutoff=self.full_cutoff.get(),repeat=self.full_repeat.get())
            self.store.save(entry)
            self.clear_form()
            self.query.set('')
            self.message.set('Saved and shared with Foul Imp.' if entry.task else 'Event saved.')
        return self.change(add)

    def clear_form(self):
        self.edit_id=None
        self.full_repeat.set('Once')
        self.full_title.set('')
        self.full_time.set('')
        self.full_task.set(False)
        self.full_vital.set(False)
        self.full_cutoff.set('')
        self.form_heading.configure(text='Add an event')
        self.save_button.configure(text='Add event')

    def edit(self):
        entry=self.selected(self.events)
        if not entry:
            self.message.set('Select an event to edit.')
            return
        self.select_day(date.fromisoformat(entry.day))
        self.edit_id=entry.id
        self.full_repeat.set(entry.repeat)
        self.full_title.set(entry.title)
        self.full_time.set(display_time(entry.clock))
        self.full_task.set(bool(entry.task))
        self.full_vital.set(bool(entry.vital))
        self.full_cutoff.set(display_time(entry.cutoff))
        self.form_heading.configure(text='Edit the selected event')
        self.save_button.configure(text='Save changes')
        self.full_title_box.focus_set()

    def open_agenda_item(self,event,tree):
        row=tree.identify_row(event.y) if event else next(iter(tree.selection()),None)
        if row and (not event or tree.identify_column(event.x) in ('#1','#2')):
            tree.selection_set(row)
            entry=self.selected(tree)
            if entry:
                self.tabs.select(self.full)
                self.select_day(date.fromisoformat(entry.day))
                self.events.selection_set(row)
                self.events.see(row)
                if not entry.done:self.edit()
        return 'break'

    def click_completion(self,event,tree):
        row=tree.identify_row(event.y)
        if row and tree.identify_column(event.x) in ('#1','#2'):
            return self.open_agenda_item(event,tree)
        if tree.identify_region(event.x,event.y)=='cell' and tree.identify_column(event.x)=='#3' and row:
            tree.selection_set(row)
            entry=self.selected(tree)
            if entry and entry.task and not entry.done:
                return self.mark_done(tree)

    def mark_done(self,tree):
        entry=self.selected(tree)
        if not entry or not entry.task:
            self.message.set('Select a task to mark it done.')
            return 'break'
        def mark():
            self.store.complete([entry.id])
            self.message.set('Task done.' if entry.repeat=='Once' else 'Done. Next occurrence scheduled.')
        return self.change(mark)

    def remove(self):
        entry=self.selected(self.events)
        if entry and messagebox.askyesno('Remove event',f'Remove “{entry.title}” from Imp Calendar?',parent=self.root):
            def discard():
                self.store.remove(entry.id)
                if self.edit_id==entry.id:
                    self.clear_form()
                self.message.set('Event removed.')
            self.change(discard)

    def import_file(self):
        from pathlib import Path
        path=filedialog.askopenfilename(parent=self.root,title='Add calendar events',
                                        filetypes=[('Calendar files','*.ics *.csv')])
        if path:
            def add():
                entries=import_entries(Path(path))
                added=self.store.add_import(entries)
                self.message.set(f'Added {added} events. Skipped {len(entries)-added} duplicates.')
            self.change(add)

    def change(self,action):
        try:
            action()
            self.refresh(force=True)
        except (OSError,ValueError,sqlite3.Error) as error:
            self.message.set(str(error))
        return 'break'

    def close(self):
        self.root.after_cancel(self.poll)
        self.root.destroy()


def calendar_events():
    kernel=C.WinDLL('kernel32',use_last_error=True)
    kernel.CreateEventW.argtypes=[C.c_void_p,W.BOOL,W.BOOL,W.LPCWSTR]
    kernel.CreateEventW.restype=W.HANDLE
    kernel.CloseHandle.argtypes=[W.HANDLE]
    kernel.SetEvent.argtypes=[W.HANDLE]
    kernel.WaitForSingleObject.argtypes=[W.HANDLE,W.DWORD]
    kernel.OpenEventW.argtypes=[W.DWORD,W.BOOL,W.LPCWSTR]
    kernel.OpenEventW.restype=W.HANDLE
    return kernel


def close_calendar_for_reset(profile):
    import time
    kernel=calendar_events()
    signal=kernel.OpenEventW(2,False,instance_key(profile,'Calendar.Close'))
    if signal:
        try:
            if not kernel.SetEvent(signal):raise C.WinError(C.get_last_error())
        finally:
            kernel.CloseHandle(signal)
    deadline=time.monotonic()+4.
    while True:
        live=kernel.OpenEventW(0x100000,False,instance_key(profile,'Calendar'))
        if not live:
            if C.get_last_error()!=2:raise C.WinError(C.get_last_error())
            return
        kernel.CloseHandle(live)
        if time.monotonic()>=deadline:
            raise OSError('Close Imp Calendar, then try Abandon Imp again.')
        time.sleep(.05)


def show_running_calendar(profile):
    kernel=calendar_events()
    signal=kernel.OpenEventW(2,False,instance_key(profile,'Calendar'))
    if not signal:return False
    try:return bool(kernel.SetEvent(signal))
    finally:kernel.CloseHandle(signal)


def run(profile,icon,warm_parent=None):
    kernel=calendar_events()
    gate=SingleInstance(instance_key(profile,'ProfileChange'))
    handle=stop=parent=None
    try:
        try:
            if gate.already_running:return
            handle=kernel.CreateEventW(None,False,False,instance_key(profile,'Calendar'))
            if not handle:raise C.WinError(C.get_last_error())
            if C.get_last_error()==183:
                if warm_parent is None:kernel.SetEvent(handle)
                return
            stop=kernel.CreateEventW(None,False,False,instance_key(profile,'Calendar.Close'))
            if not stop:raise C.WinError(C.get_last_error())
        finally:
            gate.close()
        root=tk.Tk()
        if warm_parent is not None:
            root.withdraw()
            kernel.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD]
            kernel.OpenProcess.restype=W.HANDLE
            parent=kernel.OpenProcess(0x100000,False,warm_parent)
            if not parent:
                root.destroy()
                return
        try:
            calendar=ImpCalendar(root,CalendarStore(profile),icon)
        except (OSError,sqlite3.Error) as error:
            root.withdraw()
            if warm_parent is None:messagebox.showerror('Imp Calendar',str(error),parent=root)
            root.destroy()
            return
        def parent_active():
            return bool(parent and kernel.WaitForSingleObject(parent,0)==258)

        def dismiss():
            if parent_active():root.withdraw()
            else:calendar.close()

        root.protocol('WM_DELETE_WINDOW',dismiss)

        front_job=None
        def show_front():
            nonlocal front_job
            if front_job is not None:root.after_cancel(front_job)
            root.attributes('-topmost',True)
            root.deiconify()
            root.lift()
            root.focus_force()
            if calendar.tabs.index("current")==0:calendar.short_title_box.focus_set()
            def release():
                nonlocal front_job
                front_job=None
                root.attributes('-topmost',False)
            front_job=root.after(220,release)

        def activate():
            if kernel.WaitForSingleObject(stop,0)==0:
                calendar.close()
                return
            if kernel.WaitForSingleObject(handle,0)==0:
                show_front()
                calendar.refresh()
            elif warm_parent is not None and root.state()=='withdrawn' and not parent_active():
                calendar.close()
                return
            root.after(50,activate)
        root.after(50,activate)
        if warm_parent is None:root.after_idle(show_front)
        root.mainloop()
    finally:
        if stop:kernel.CloseHandle(stop)
        if handle:kernel.CloseHandle(handle)
        if parent:kernel.CloseHandle(parent)
