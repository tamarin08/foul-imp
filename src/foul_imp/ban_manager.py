"""Review and edit opted-in executable groups and their enforcement mode."""
from copy import deepcopy
from pathlib import Path, PureWindowsPath
from queue import Queue, Empty
import threading
import tkinter as tk
from tkinter import ttk, filedialog, simpledialog, messagebox

from .core import AppGroup, exact_path, validate_target
from .steam_library import scan_library, steam_root
from .theme import BG, PANEL, TEXT, PHOSPHOR, PURPLE, GlassButton, readable_controls, title_strip


class BanManager(tk.Toplevel):
    def __init__(self,parent,settings,on_save,foreground,icon,*,practice=False,websites=None):
        super().__init__(parent)
        self.title('EZ Ban Manager')
        self.configure(bg=BG)
        self.iconbitmap(str(icon))
        self.practice=practice
        self.on_save=on_save
        self.foreground=foreground
        self.direct=[] if practice else deepcopy(settings.targets)
        self.groups=[] if practice else deepcopy(settings.app_groups)
        self.index=0
        self.capture_job=None
        self.picker=None
        readable_controls(self)
        width=min(1040,self.winfo_screenwidth()-60)
        height=min(660,self.winfo_screenheight()-90)
        self.geometry(f'{width}x{height}')
        self.minsize(min(820,width),min(510,height))
        self.protocol('WM_DELETE_WINDOW',self.close)
        self.bind('<Escape>',lambda event:self.close())
        title_strip(self,'EZ Ban Manager   /   Practice' if practice else 'EZ Ban Manager')
        if practice:
            self.coach=tk.Label(self,bg='#15382d',fg=TEXT,anchor='w',padx=16,pady=7,
                                font=('Segoe UI Semibold',-18),wraplength=width-50)
            self.coach.pack(fill='x')
        body=tk.Frame(self,bg=BG,padx=16,pady=9)
        body.pack(fill='both',expand=True)
        columns=tk.Frame(body,bg=BG)
        columns.pack(fill='both',expand=True)
        sidebar=tk.Frame(columns,bg=BG)
        sidebar.pack(side='left',fill='y',padx=(0,18))
        tk.Label(sidebar,text='Groups',bg=BG,fg=PHOSPHOR,anchor='w',font=('Georgia',-22,'bold italic')).pack(fill='x')
        groups=tk.Frame(sidebar,bg=BG)
        groups.pack(fill='both',expand=True,pady=6)
        self.group_list=tk.Listbox(groups,width=22,height=2,bg=PANEL,fg=TEXT,exportselection=False,
                                  selectbackground='#3d604b',selectforeground='white',
                                  font=('Segoe UI',-18),activestyle='none',highlightcolor=PHOSPHOR)
        group_scroll=ttk.Scrollbar(groups,command=self.group_list.yview)
        group_scroll.pack(side='right',fill='y')
        self.group_list.configure(yscrollcommand=group_scroll.set)
        self.group_list.pack(side='left',fill='both',expand=True)
        self.group_list.bind('<<ListboxSelect>>',self.select_group)
        self.group_actions=[]
        for label,action in [('New group…',self.new_group),('Rename…',self.rename),('Enable / disable',self.toggle),('Delete group…',self.delete_group)]:
            button=ttk.Button(sidebar,text=label,command=action,style='Readable.TButton')
            button.pack(fill='x',pady=2)
            if action!=self.new_group:self.group_actions.append(button)
        main=tk.Frame(columns,bg=BG)
        main.pack(side='left',fill='both',expand=True)
        header=tk.Frame(main,bg=BG)
        header.pack(fill='x',pady=(0,6))
        self.heading=tk.Label(header,bg=BG,fg=PHOSPHOR,anchor='w',font=('Georgia',-22,'bold italic'))
        self.heading.pack(fill='x')
        add_row=tk.Frame(main,bg=BG)
        add_row.pack(fill='x',pady=(0,8))
        for label,action in [('Add from Steam…',self.steam),('Browse EXEs…',self.browse),('Capture app',self.capture)]:
            ttk.Button(add_row,text=label,command=action,style='Readable.TButton').pack(side='left',padx=(0,6))
        table=tk.Frame(main,bg=BG)
        table.pack(fill='both',expand=True)
        self.apps=ttk.Treeview(table,height=2,columns=('app','path'),show='headings',selectmode='extended',style='Readable.Treeview')
        self.apps.tag_configure('alternate',background='#2d2530')
        self.apps.heading('app',text='Executable')
        self.apps.heading('path',text='Exact path')
        self.apps.column('app',width=175,minwidth=115)
        self.apps.column('path',width=390,minwidth=120)
        scroll=ttk.Scrollbar(table,command=self.apps.yview)
        self.apps.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right',fill='y')
        horizontal=ttk.Scrollbar(table,orient='horizontal',command=self.apps.xview)
        self.apps.configure(xscrollcommand=horizontal.set)
        horizontal.pack(side='bottom',fill='x')
        self.apps.pack(fill='both',expand=True)
        self.path_detail=tk.Label(main,bg=BG,fg=TEXT,font=('Segoe UI',-16),justify='left',anchor='w')
        self.path_detail.pack(fill='x',pady=(6,0))
        self.apps.bind('<<TreeviewSelect>>',self.show_path)
        self.path_detail.bind('<Configure>',self.show_path)
        row=tk.Frame(main,bg=BG)
        row.pack(fill='x',pady=8)
        for label,action in [('Move selected…',self.move),('Remove selected',self.remove)]:
            ttk.Button(row,text=label,command=action,style='Readable.TButton').pack(side='left',padx=(0,6))
        self.note=tk.Label(body,bg=BG,fg=PURPLE,anchor='w',justify='left',wraplength=max(380,width-60),font=('Segoe UI',-16))
        self.note.pack(side='bottom',before=columns,fill='x',pady=6)
        actions=tk.Frame(body,bg=BG)
        actions.pack(side='bottom',before=columns,fill='x')
        ttk.Button(actions,text='Save changes',command=self.save,style='Action.Readable.TButton').pack(side='right')
        ttk.Button(actions,text='Cancel',command=self.close,style='Readable.TButton').pack(side='right',padx=8)
        if websites:
            ttk.Button(actions,text='Block websites…',command=websites,style='Readable.TButton').pack(side='left')
        if not practice:
            self.initial_rule=('Off' if not settings.enabled else 'Preview' if settings.preview_only
                               else 'Block now' if settings.block_apps_now else 'Focus rules')
            self.rule=tk.StringVar(self,self.initial_rule)
            self.focus_mode=settings.mode
            rule_row=tk.Frame(body,bg=BG)
            rule_row.pack(side='bottom',before=columns,fill='x')
            tk.Label(rule_row,text='Blocking',bg=BG,fg=TEXT,font=('Segoe UI Semibold',-17)).pack(side='left',padx=6)
            for choice in ('Off','Preview','Focus rules','Block now'):
                ttk.Radiobutton(rule_row,text=choice,value=choice,variable=self.rule,
                                command=self.describe_rule).pack(side='left',padx=4)
        self.render()
        self.note.configure(text='Sample apps only. Nothing is saved or blocked.' if practice else 'Changes apply after you save.')

        if not practice:self.describe_rule()

    def describe_rule(self):
        details={'Off':'Apps will only be saved. Choose Block now to minimise them.',
                 'Preview':'Detect selected apps without minimising them.',
                 'Focus rules':f'Use your {self.focus_mode} focus policy for apps and configured sites.',
                 'Block now':'Minimise selected apps even without tasks. Pause and earned breaks still work.'}
        self.note.configure(text=details[self.rule.get()]+' Press Save changes.')

    def paths(self,index=None):
        index=self.index if index is None else index
        return self.direct if index==0 else self.groups[index-1].paths

    def render(self):
        if self.practice:
            self.coach.configure(text=(
                '1 / 4    Click New group… to make a Games group.' if not self.index else
                '2 / 4    Choose Add from Steam… to try a sample game. Browse EXEs also works.' if not self.paths() else
                '3 / 4    Click Enable / disable to take this whole group off duty.' if self.groups[self.index-1].enabled else
                '4 / 4    Click Save changes to finish practice. Real groups live under the dial → EZ Ban Manager.'))
        for button in self.group_actions:button.configure(state='normal' if self.index else 'disabled')
        self.group_list.delete(0,'end')
        self.group_list.insert('end',f'Ungrouped  ({len(self.direct)})')
        for group in self.groups:
            self.group_list.insert('end',f'{group.name}  ({len(group.paths)})'+(' · Off' if not group.enabled else ''))
        self.group_list.selection_set(self.index)
        self.group_list.see(self.index)
        self.heading.configure(text='Ungrouped apps' if self.index==0 else self.groups[self.index-1].name)
        self.apps.delete(*self.apps.get_children())
        for index,path in enumerate(self.paths()):
            self.apps.insert('','end',iid=str(index),values=(PureWindowsPath(path).name,path),
                             tags=('alternate',) if index%2 else ())

    def show_path(self,event=None):
        selected=self.apps.selection()
        path=self.apps.set(selected[0],'path') if len(selected)==1 else ''
        if len(selected)>1:
            path=f'{len(selected)} apps selected'
        self.path_detail.configure(text=path,wraplength=max(180,self.path_detail.winfo_width()-8))

    def select_group(self,event=None):
        selection=self.group_list.curselection()
        if selection and selection[0]!=self.index:
            self.index=selection[0]
            self.render()

    def name_prompt(self,initial=''):
        value=simpledialog.askstring('Group name','Name this group',initialvalue=initial,parent=self)
        if value is None:
            return None
        value=value.strip()
        try:
            AppGroup(value).validate()
            if any(group.name.casefold()==value.casefold() and group.name!=initial for group in self.groups):
                raise ValueError('A group already has that name.')
        except ValueError as error:
            self.note.configure(text=str(error))
            return None
        return value

    def new_group(self):
        if len(self.groups)>=32:
            self.note.configure(text='You can keep up to 32 groups.')
            return
        if self.practice and self.groups:
            self.index=1
            self.render()
            return
        name='Games' if self.practice else self.name_prompt()
        if name:
            self.groups.append(AppGroup(name))
            self.index=len(self.groups)
            self.render()

    def rename(self):
        if self.index:
            group=self.groups[self.index-1]
            name=self.name_prompt(group.name)
            if name:
                group.name=name
                self.render()

    def toggle(self):
        if self.index:
            group=self.groups[self.index-1]
            group.enabled=not group.enabled
            self.render()

    def delete_group(self):
        if self.index and messagebox.askyesno('Delete group','Remove this group and its app selections?',parent=self):
            del self.groups[self.index-1]
            self.index=max(0,self.index-1)
            self.render()

    def add_paths(self,paths,index=None,*,show_note=True):
        index=self.index if index is None else index
        target=self.paths(index)
        limit=100 if index==0 else 1024
        known={exact_path(path) for path in target}
        before=len(target)
        for value in paths:
            path=str(value)
            try:
                validate_target(path)
            except ValueError:
                continue
            key=exact_path(path)
            if key not in known and len(target)<limit:
                target.append(path)
                known.add(key)
        self.render()
        if show_note:
            count=len(target)-before
            if count:
                self.apps.see(str(len(target)-1))
                self.apps.selection_set(str(len(target)-1))
                detail=PureWindowsPath(target[-1]).name if count==1 else f'{count} apps'
                self.note.configure(text=f'Added {detail}. Press Save changes.'+
                                    (' Blocking is off.' if not self.practice and self.rule.get()=='Off' else ''))
            else:
                self.note.configure(text='Nothing added. Check for duplicates, protected apps or a full group.')

    def browse(self):
        if self.practice:
            if self.index:self.add_paths([r'C:\Sample\Midnight Tennis.exe'])
            return
        paths=filedialog.askopenfilenames(parent=self,title='Choose executables',filetypes=[('Windows executables','*.exe')])
        if paths:
            self.add_paths(paths)

    def capture(self):
        if self.practice:
            if self.index:self.add_paths([r'C:\Sample\Midnight Tennis.exe'])
            return
        if self.capture_job is not None:
            return
        destination=self.paths()
        self.note.configure(text='Switch to the app you want to add within 5 seconds.')
        def identify():
            self.capture_job=None
            app=self.foreground()
            index=next((i for i in range(len(self.groups)+1) if self.paths(i) is destination),None)
            if app and index is not None:
                self.add_paths([app.path],index)
            else:
                self.note.configure(text='No eligible foreground app found. Try again or browse for its EXE.')
        self.capture_job=self.after(5000,identify)

    def move(self):
        indexes=[int(iid) for iid in self.apps.selection()]
        if not indexes:
            return
        options=['Ungrouped']+[group.name for group in self.groups]
        window=tk.Toplevel(self)
        window.title('Move selected apps')
        window.configure(bg=BG)
        available=[i for i in range(len(options)) if i!=self.index]
        if not available:
            window.destroy()
            self.note.configure(text='Create a group before moving apps.')
            return
        choice=ttk.Combobox(window,values=[options[i] for i in available],state='readonly')
        choice.pack(padx=14,pady=12,fill='x')
        choice.current(0)
        source_index=self.index
        selection=[self.paths(source_index)[i] for i in indexes]
        def transfer():
            target_index=available[choice.current()]
            self.add_paths(selection,target_index,show_note=False)
            keys={exact_path(path) for path in self.paths(target_index)}
            moved={exact_path(path) for path in selection if exact_path(path) in keys}
            original=self.paths(source_index)
            original[:]=[path for path in original if exact_path(path) not in moved]
            window.destroy()
            self.render()
            self.note.configure(text=f'Moved {len(moved)} selected apps.')
        GlassButton(window,'Move apps',transfer,variant='primary').pack(padx=14,pady=(0,12))
        window.transient(self)
        window.grab_set()

    def remove(self):
        paths=self.paths()
        for index in sorted(map(int,self.apps.selection()),reverse=True):
            del paths[index]
        self.render()

    def steam(self):
        if self.practice:
            if self.index:self.add_paths([r'C:\Sample\Midnight Tennis.exe'])
            return
        if self.picker is not None and self.picker.winfo_exists():
            self.picker.lift()
            return
        self.picker=SteamPicker(self,self.add_paths)
        self.picker.transient(self)
        self.picker.grab_set()
        self.picker.lift()
        self.picker.search.focus_set()

    def save(self):
        if self.practice:
            if self.index and self.paths() and not self.groups[self.index-1].enabled:
                self.close()
            else:self.note.configure(text='Follow the green practice strip, or Cancel to move on.')
            return
        try:
            self.on_save(self.direct,self.groups,self.rule.get() if self.rule.get()!=self.initial_rule else None)
        except (OSError,ValueError) as error:
            self.note.configure(text=str(error))
            return
        self.close()

    def close(self):
        if self.capture_job is not None:
            self.after_cancel(self.capture_job)
        if self.picker is not None and self.picker.winfo_exists():
            self.picker.close()
        self.destroy()
        return 'break'


class SteamPicker(tk.Toplevel):
    def __init__(self,parent,on_add):
        super().__init__(parent)
        self.title('Steam library')
        self.configure(bg=BG)
        self.on_add=on_add
        self.results=Queue()
        self.games=[]
        self.matches={}
        self.wait_job=None
        self.protocol('WM_DELETE_WINDOW',self.close)
        self.bind('<Escape>',lambda event:self.close())
        title_strip(self,'Steam library')
        body=tk.Frame(self,bg=BG,padx=14,pady=12)
        body.pack(fill='both',expand=True)
        self.geometry(f'{min(940,self.winfo_screenwidth()-60)}x{min(580,self.winfo_screenheight()-90)}')
        controls=tk.Frame(body,bg=BG)
        controls.pack(fill='x')
        self.query=tk.StringVar(master=self)
        tk.Label(controls,text='Find a game',bg=BG,fg=TEXT).pack(side='left',padx=(0,8))
        self.search=ttk.Entry(controls,textvariable=self.query)
        self.search.pack(side='left',fill='x',expand=True,padx=(0,8))
        GlassButton(controls,'Choose library folder…',self.pick_folder).pack(side='right')
        self.query.trace_add('write',lambda *args:self.render())
        table=tk.Frame(body,bg=BG)
        table.pack(fill='both',expand=True,pady=8)
        self.tree=ttk.Treeview(table,height=2,columns=('game','exe','path'),show='headings',selectmode='extended',style='Readable.Treeview')
        for key,label,width in [('game','Game',200),('exe','Suggested EXE',180),('path','Exact path',480)]:
            self.tree.heading(key,text=label)
            self.tree.column(key,width=width)
        scroll=ttk.Scrollbar(table,command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right',fill='y')
        horizontal=ttk.Scrollbar(table,orient='horizontal',command=self.tree.xview)
        self.tree.configure(xscrollcommand=horizontal.set)
        horizontal.pack(side='bottom',fill='x')
        self.tree.pack(fill='both',expand=True)
        self.tree.bind('<Double-1>',self.quick_add)
        self.tree.bind('<Return>',lambda event:self.add())
        self.tree.bind('<<TreeviewSelect>>',self.selection_note)
        self.tree.bind('<Control-a>',lambda event:self.select_all())
        self.note=tk.Label(body,bg=BG,fg=TEXT,anchor='w',wraplength=690,justify='left')
        self.note.pack(side='bottom',before=table,fill='x')
        actions=tk.Frame(body,bg=BG)
        actions.pack(side='bottom',before=table,fill='x',pady=(8,0))
        GlassButton(actions,'Choose another EXE…',self.alternatives).pack(side='left')
        GlassButton(actions,'Select matched games',self.select_all).pack(side='left',padx=8)
        GlassButton(actions,'Add selected games',self.add,variant='primary').pack(side='right')
        self.scan()

    def scan(self,folder=None):
        if self.wait_job is not None:
            return
        self.note.configure(text='Reading local Steam manifests…')
        def work():
            try:
                root=folder or steam_root()
                self.results.put((scan_library(root) if root else [],None))
            except (OSError,ValueError) as error:
                self.results.put(([],str(error)))
        threading.Thread(target=work,daemon=True).start()
        self.wait_job=self.after(100,self.poll)

    def pick_folder(self):
        if self.wait_job is None:
            folder=filedialog.askdirectory(parent=self,title='Choose a Steam library or steamapps folder')
            if folder:
                self.scan(Path(folder))

    def poll(self):
        self.wait_job=None
        try:
            self.games,error=self.results.get_nowait()
        except Empty:
            self.wait_job=self.after(100,self.poll)
            return
        self.matches={i:game.executables[0] for i,game in enumerate(self.games) if game.executables}
        self.note.configure(text=error or (f'{len(self.games)} installed games. Review suggested paths, then Ctrl-click or Shift-click to add several.' if self.games else 'No installed games found. Choose a Steam library folder.'))
        self.render()

    def render(self):
        query=self.query.get().strip().casefold()
        self.tree.delete(*self.tree.get_children())
        for index,game in enumerate(self.games):
            if query and query not in game.name.casefold():
                continue
            match=self.matches.get(index)
            self.tree.insert('','end',iid=str(index),values=(game.name,match.name if match else 'Choose EXE',str(match or game.folder)))

    def selection_note(self,event=None):
        keys=self.tree.selection()
        if keys:
            self.note.configure(text=f'{len(keys)} selected. Click Add selected games, then Save changes in EZ Ban Manager.')

    def quick_add(self,event):
        key=self.tree.identify_row(event.y)
        if key:
            self.tree.selection_set(key)
            if int(key) in self.matches:self.add()
            else:self.alternatives()
        return 'break'

    def alternatives(self):
        selection=self.tree.selection()
        if len(selection)!=1:
            self.note.configure(text='Select one game to choose its executable.')
            return
        index=int(selection[0])
        game=self.games[index]
        dialog=tk.Toplevel(self)
        dialog.title(f'Executable for {game.name}')
        dialog.configure(bg=BG)
        title_strip(dialog,'Choose the game executable',size=14)
        choices=tk.Listbox(dialog,width=76,height=8,bg=PANEL,fg=TEXT,exportselection=False)
        choices.pack(fill='both',expand=True,padx=12,pady=10)
        for candidate in game.executables:
            choices.insert('end',str(candidate.relative_to(game.folder)))
        if game.executables:
            choices.selection_set(0)
        row=tk.Frame(dialog,bg=BG)
        row.pack(fill='x',padx=12,pady=(0,12))
        dialog.transient(self)
        dialog.grab_set()

        def close():
            dialog.destroy()
            self.grab_set()

        def save(path):
            try:
                validate_target(str(path))
            except ValueError as error:
                self.note.configure(text=str(error))
                close()
                return
            self.matches[index]=Path(path)
            close()
            self.render()
            self.tree.selection_set(str(index))

        def choose():
            selected=choices.curselection()
            if selected:
                save(game.executables[selected[0]])

        def browse():
            path=filedialog.askopenfilename(parent=dialog,title=f'Choose EXE for {game.name}',initialdir=str(game.folder),filetypes=[('Windows executables','*.exe')])
            if path:
                save(path)

        GlassButton(row,'Use selected',choose,variant='primary').pack(side='left')
        GlassButton(row,'Browse…',browse).pack(side='left',padx=8)
        GlassButton(row,'Cancel',close).pack(side='right')
        dialog.protocol('WM_DELETE_WINDOW',close)
        dialog.bind('<Escape>',lambda event:(close(),'break')[1])
        choices.bind('<Double-1>',lambda event:choose())

    def select_all(self):
        self.tree.selection_set([key for key in self.tree.get_children() if int(key) in self.matches])
        return 'break'

    def add(self):
        indexes=[int(key) for key in self.tree.selection()]
        if not indexes:
            self.note.configure(text='Select games to add to this group.')
            return
        if any(index not in self.matches for index in indexes):
            self.note.configure(text='Choose an executable for every selected game first.')
            return
        self.on_add([self.matches[index] for index in indexes])
        self.close()

    def close(self):
        if self.wait_job is not None:
            self.after_cancel(self.wait_job)
        self.destroy()
        return 'break'
