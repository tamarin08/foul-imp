"""Imp Calendar's standalone Windows window."""
import calendar
import ctypes as C
from ctypes import wintypes as W
from datetime import date, timedelta
from hashlib import sha256
import re
import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .imp_calendar import CalendarStore, import_entries, make_entry
from .theme import BG, PANEL, PHOSPHOR, PURPLE, TEXT


class ImpCalendar:
    def __init__(self,root,store,icon):
        self.root=root
        self.store=store
        self.entries=[]
        self.day=date.today()
        self.tomorrow=date.today()+timedelta(days=1)
        self.edit_id=None
        root.title('Imp Calendar')
        root.iconbitmap(str(icon))
        root.configure(bg=BG)
        root.geometry(f'{min(980,root.winfo_screenwidth()-60)}x{min(710,root.winfo_screenheight()-100)}')
        root.minsize(min(810,root.winfo_screenwidth()-60),min(620,root.winfo_screenheight()-100))
        style=ttk.Style(root)
        style.theme_use('clam')
        style.configure('.',background=BG,foreground=TEXT,font=('Segoe UI',11))
        style.configure('TButton',padding=(10,5))
        style.configure('TEntry',fieldbackground=PANEL,foreground=TEXT,insertcolor=TEXT,padding=5)
        style.configure('Treeview',background=PANEL,fieldbackground=PANEL,foreground=TEXT,rowheight=28)
        style.configure('Treeview.Heading',foreground=PURPLE,background=BG)
        style.map('TButton',background=[('active','#3b3042')],foreground=[('disabled','#777277')])
        style.map('TNotebook.Tab',background=[('selected','#33493a')])
        shell=ttk.Frame(root,padding=15)
        shell.pack(fill='both',expand=True)
        ttk.Label(shell,text='Imp Calendar',font=('Segoe UI Semibold',21),foreground=PHOSPHOR).pack(anchor='w',pady=(0,8))
        self.tabs=ttk.Notebook(shell)
        self.tabs.pack(fill='both',expand=True)
        self.short=ttk.Frame(self.tabs,padding=12)
        self.full=ttk.Frame(self.tabs,padding=12)
        self.tabs.add(self.short,text='Short Task')
        self.tabs.add(self.full,text='Full Calendar')
        self.message=tk.StringVar(root)
        ttk.Label(shell,textvariable=self.message,wraplength=760).pack(fill='x',pady=(8,0))
        self.build_short()
        self.build_full()
        self.tabs.bind('<<NotebookTabChanged>>',self.tab_changed)
        root.bind('<Control-f>',self.find)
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
        for offset in (0,1):
            pane=ttk.Frame(self.short)
            pane.grid(row=0,column=offset,sticky='nsew',padx=(0,8) if offset==0 else (8,0))
            heading=ttk.Label(pane,font=('Segoe UI Semibold',17),foreground=PHOSPHOR)
            heading.pack(anchor='w')
            row=ttk.Frame(pane)
            row.pack(fill='x',pady=(8,4))
            title=tk.StringVar(self.root)
            clock=tk.StringVar(self.root)
            vital=tk.BooleanVar(self.root)
            entry=ttk.Entry(row,textvariable=title)
            entry.pack(side='left',fill='x',expand=True,padx=(0,6))
            ttk.Button(row,text='Add task',command=lambda day=offset:self.add_short(day)).pack(side='right')
            options=ttk.Frame(pane)
            options.pack(fill='x',pady=(0,6))
            ttk.Label(options,text='By (optional)').pack(side='left',padx=(0,5))
            time_box=ttk.Entry(options,textvariable=clock,width=8)
            time_box.pack(side='left',padx=(0,10))
            ttk.Checkbutton(options,text='Ultra Vital',variable=vital).pack(side='left')
            agenda=self.entry_list(pane)
            ttk.Button(pane,text='Mark task done',command=lambda tree=agenda:self.mark_done(tree)).pack(anchor='w',pady=(8,0))
            for field in (entry,time_box):
                field.bind('<Return>',lambda event,day=offset:self.add_short(day))
            self.agendas.append((heading,entry,title,clock,vital,agenda))
        self.short_title_box=self.agendas[1][1]
        ttk.Label(self.short,text='Ultra Vital uses the focus controls enabled in Foul Imp.',foreground=PURPLE).grid(
            row=1,column=0,columnspan=2,sticky='w',pady=(10,0))

    def build_full(self):
        search=ttk.Frame(self.full)
        search.pack(fill='x',pady=(0,8))
        self.query=tk.StringVar(self.root)
        ttk.Label(search,text='Find event or date').pack(side='left',padx=(0,7))
        self.search_box=ttk.Entry(search,textvariable=self.query)
        self.search_box.pack(side='left',fill='x',expand=True)
        ttk.Button(search,text='Go',command=self.go).pack(side='left',padx=8)
        ttk.Button(search,text='Import ICS / CSV…',command=self.import_file).pack(side='right')
        self.search_box.bind('<Return>',lambda event:self.go())
        self.search_box.bind('<Down>',lambda event:self.focus_results())
        self.query.trace_add('write',lambda *args:self.render_lists())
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
        self.month_name=ttk.Label(left,font=('Segoe UI Semibold',12),foreground=PHOSPHOR)
        self.month_name.pack(pady=(6,4))
        self.grid=ttk.Frame(left)
        self.grid.pack()
        ttk.Button(left,text='Today',command=lambda:self.select_day(date.today())).pack(anchor='w',pady=8)

        right=ttk.Frame(content)
        right.pack(side='left',fill='both',expand=True)
        self.day_heading=ttk.Label(right,font=('Segoe UI Semibold',14),foreground=PHOSPHOR)
        self.day_heading.pack(anchor='w')
        self.events=self.entry_list(right,show_date=True)
        self.events.bind('<Double-1>',lambda event:self.go())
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
        self.full_title_box=ttk.Entry(right,textvariable=self.full_title)
        self.full_title_box.pack(fill='x',pady=4)
        options=ttk.Frame(right)
        options.pack(fill='x')
        ttk.Label(options,text='Time (24h)').pack(side='left',padx=(0,4))
        time_box=ttk.Entry(options,textvariable=self.full_time,width=7)
        time_box.pack(side='left',padx=(0,5))
        ttk.Checkbutton(options,text='Send as task',variable=self.full_task).pack(side='left')
        ttk.Checkbutton(options,text='Ultra Vital',variable=self.full_vital).pack(side='left',padx=5)
        submit=ttk.Frame(right)
        submit.pack(fill='x',pady=5)
        self.save_button=ttk.Button(submit,text='Add event',command=self.add_full)
        self.save_button.pack(side='left',padx=(0,5))
        ttk.Button(submit,text='Clear',command=self.clear_form).pack(side='left')
        for field in (self.full_title_box,time_box):
            field.bind('<Return>',lambda event:self.add_full())

    def entry_list(self,parent,show_date=False):
        frame=ttk.Frame(parent)
        frame.pack(fill='both',expand=True,pady=(4,0))
        columns=('date','time','name','status') if show_date else ('time','name','status')
        tree=ttk.Treeview(frame,columns=columns,show='headings',height=7,selectmode='browse')
        for col,title,width in [('date','Date',95),('time','Time',63),('name','Title',210),('status','Type',96)]:
            if col in columns:
                tree.heading(col,text=title)
                tree.column(col,width=width,minwidth=42 if col!='name' else 100,stretch=col=='name')
        scroll=ttk.Scrollbar(frame,command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right',fill='y')
        tree.pack(fill='both',expand=True)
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
                    if self.day==day:
                        caption=f'[{number}]' + ('•' if day.isoformat() in dates else '')
                    ttk.Button(self.grid,text=caption,width=4,command=lambda selected=day:self.select_day(selected)).grid(
                        row=row,column=col,padx=1,pady=1)

    def render_lists(self):
        for offset,(heading,_,_,_,_,agenda) in enumerate(self.agendas):
            day=self.tomorrow-timedelta(days=1-offset)
            heading.configure(text=f'{("Today","Tomorrow")[offset]} · {day:%a, %b %d}')
            self.fill_list(agenda,(entry for entry in self.entries if entry.day==day.isoformat()))
        query=self.query.get().strip().casefold()
        self.day_heading.configure(text='Search results' if query else self.day.strftime('%A, %B %d'))
        events=(entry for entry in self.entries if (query in f'{entry.title} {entry.day} {entry.clock}'.casefold()
                if query else entry.day==self.day.isoformat()))
        self.fill_list(self.events,events,True)

    @staticmethod
    def fill_list(tree,entries,show_date=False):
        selected=tree.selection()
        tree.delete(*tree.get_children())
        for entry in entries:
            status='Done' if entry.done else 'Ultra Vital' if entry.vital else 'Task' if entry.task else 'Event'
            values=(entry.clock or 'All day',entry.title,status)
            tree.insert('','end',iid=entry.id,values=(entry.day,*values) if show_date else values)
        if selected and tree.exists(selected[0]):
            tree.selection_set(selected)

    def check_updates(self):
        try:
            self.refresh()
        except (OSError,sqlite3.Error) as error:
            self.message.set(f'Could not read calendar: {error}')
        self.poll=self.root.after(2000,self.check_updates)

    def select_day(self,day):
        self.day=day
        self.clear_form()
        self.query.set('')
        self.render_days()

    def step_year(self,delta):
        year=max(1900,min(9998,self.day.year+delta))
        self.select_day(self.day.replace(year=year,day=1))

    def selected(self,tree):
        selection=tree.selection()
        return next((entry for entry in self.entries if selection and entry.id==selection[0]),None)

    def go(self):
        text=self.query.get().strip()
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

    def add_short(self,offset):
        _,field,title,clock,vital,_=self.agendas[offset]
        def add():
            day=date.today()+timedelta(days=offset)
            text=title.get()
            deadline=clock.get()
            if not deadline.strip():
                match=re.fullmatch(r'(.+?)\s+(?:by|before)\s+(\d{1,2}:\d{2}(?:\s+[ap]m)?|\d{1,2}\s+[ap]m)\s*',text,re.IGNORECASE)
                if match:
                    text,deadline=match.groups()
            entry=make_entry(text,day.isoformat(),deadline,task=True,vital=vital.get())
            self.store.save(entry)
            title.set('')
            clock.set('')
            vital.set(False)
            field.focus_set()
            self.message.set('Task added and shared with Foul Imp.')
        return self.change(add)

    def add_full(self):
        def add():
            entry=make_entry(self.full_title.get(),self.day.isoformat(),self.full_time.get(),
                             task=self.full_task.get(),vital=self.full_vital.get(),id=self.edit_id)
            self.store.save(entry)
            self.clear_form()
            self.query.set('')
            self.message.set('Saved and shared with Foul Imp.' if entry.task else 'Event saved.')
        return self.change(add)

    def clear_form(self):
        self.edit_id=None
        self.full_title.set('')
        self.full_time.set('')
        self.full_task.set(False)
        self.full_vital.set(False)
        self.form_heading.configure(text='Add an event')
        self.save_button.configure(text='Add event')

    def edit(self):
        entry=self.selected(self.events)
        if not entry:
            self.message.set('Select an event to edit.')
            return
        self.select_day(date.fromisoformat(entry.day))
        self.edit_id=entry.id
        self.full_title.set(entry.title)
        self.full_time.set(entry.clock)
        self.full_task.set(bool(entry.task))
        self.full_vital.set(bool(entry.vital))
        self.form_heading.configure(text='Edit the selected event')
        self.save_button.configure(text='Save changes')
        self.full_title_box.focus_set()

    def mark_done(self,tree):
        entry=self.selected(tree)
        if not entry or not entry.task:
            self.message.set('Select a task to mark it done.')
            return
        def mark():
            self.store.complete([entry.id])
            self.message.set('Task done.')
        self.change(mark)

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


def run(profile,icon):
    kernel=C.WinDLL('kernel32',use_last_error=True)
    kernel.CreateEventW.argtypes=[C.c_void_p,W.BOOL,W.BOOL,W.LPCWSTR]
    kernel.CreateEventW.restype=W.HANDLE
    kernel.CloseHandle.argtypes=[W.HANDLE]
    kernel.SetEvent.argtypes=[W.HANDLE]
    kernel.WaitForSingleObject.argtypes=[W.HANDLE,W.DWORD]
    name='Local\\FoulImp.Calendar.'+sha256(str(profile.resolve()).casefold().encode()).hexdigest()[:20]
    handle=kernel.CreateEventW(None,False,False,name)
    if not handle:
        raise C.WinError(C.get_last_error())
    existing=C.get_last_error()==183
    try:
        if existing:
            kernel.SetEvent(handle)
            return
        root=tk.Tk()
        try:
            ImpCalendar(root,CalendarStore(profile),icon)
        except (OSError,sqlite3.Error) as error:
            root.withdraw()
            messagebox.showerror('Imp Calendar',str(error),parent=root)
            root.destroy()
            return
        def activate():
            if kernel.WaitForSingleObject(handle,0)==0:
                root.deiconify()
                root.lift()
                root.focus_force()
            root.after(150,activate)
        root.after(150,activate)
        root.mainloop()
    finally:
        kernel.CloseHandle(handle)
