"""Local calendar shared by the companion and the desktop pet."""
from contextlib import closing
from dataclasses import dataclass
from datetime import date, datetime, time
from hashlib import sha256
from io import StringIO
import csv
import sqlite3
from uuid import uuid4

from .calendar_sync import parse_calendar
from .core import instant, stamp

SOURCE_PREFIX='imp-calendar:'
MAX_IMPORT=4*1024*1024


@dataclass(frozen=True)
class Entry:
    id: str
    title: str
    day: str
    clock: str
    task: int
    vital: int
    done: int = 0

    def schedule(self):
        day=date.fromisoformat(self.day)
        due=time.fromisoformat(self.clock) if self.clock else time(23,59)
        return (stamp(datetime.combine(day,time.min).astimezone()),
                stamp(datetime.combine(day,due).astimezone()))


def make_entry(title,day,clock='',*,task=False,vital=False,id=None):
    title=' '.join(title.strip().split())
    if not 1<=len(title)<=160:
        raise ValueError('Enter a title of 1–160 characters.')
    try:
        day=date.fromisoformat(day).isoformat()
        clock=clock.strip()
        if clock:
            for format in ('%H:%M','%I:%M %p','%I %p'):
                try:
                    clock=datetime.strptime(clock,format).strftime('%H:%M')
                    break
                except ValueError:
                    continue
            else:
                raise ValueError
    except ValueError:
        raise ValueError('Use a valid date and a time such as 5 PM or 17:00.') from None
    return Entry(id or uuid4().hex,title,day,clock,int(task or vital),int(vital))


class CalendarStore:
    def __init__(self,profile):
        self.path=profile/'imp-calendar.sqlite3'
        profile.mkdir(parents=True,exist_ok=True)
        with closing(self.connect()) as db,db:
            db.execute("""CREATE TABLE IF NOT EXISTS entries (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, day TEXT NOT NULL, clock TEXT NOT NULL,
                task INTEGER NOT NULL CHECK(task IN (0,1)), vital INTEGER NOT NULL CHECK(vital IN (0,1)),
                done INTEGER NOT NULL DEFAULT 0 CHECK(done IN (0,1)))""")
            db.execute('CREATE INDEX IF NOT EXISTS calendar_day ON entries(day)')
            db.execute('CREATE TABLE IF NOT EXISTS removed (id TEXT PRIMARY KEY)')

    def connect(self):
        return sqlite3.connect(self.path,timeout=1)

    def records(self,*,include_removed=False):
        query="""SELECT e.id,e.title,e.day,e.clock,
            CASE WHEN r.id IS NULL THEN e.task ELSE 0 END,
            CASE WHEN r.id IS NULL THEN e.vital ELSE 0 END,e.done
            FROM entries e LEFT JOIN removed r ON e.id=r.id"""
        if not include_removed:
            query+=' WHERE r.id IS NULL'
        with closing(self.connect()) as db:
            return [Entry(*row) for row in db.execute(query+' ORDER BY e.day,e.clock,e.title COLLATE NOCASE')]

    def save(self,entry):
        with closing(self.connect()) as db,db:
            db.execute("""INSERT INTO entries VALUES(?,?,?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET title=excluded.title,day=excluded.day,clock=excluded.clock,
                task=excluded.task,vital=excluded.vital""",
                (entry.id,entry.title,entry.day,entry.clock,entry.task,entry.vital,entry.done))

    def complete(self,ids):
        with closing(self.connect()) as db,db:
            db.executemany('UPDATE entries SET done=1 WHERE id=? AND task=1 AND done=0',((id,) for id in ids))

    def remove(self,id):
        with closing(self.connect()) as db,db:
            db.execute('INSERT OR IGNORE INTO removed VALUES (?)',(id,))

    def add_import(self,entries):
        with closing(self.connect()) as db,db:
            db.executemany('INSERT OR IGNORE INTO entries VALUES(?,?,?,?,0,0,0)',
                           ((entry.id,entry.title,entry.day,entry.clock) for entry in entries))
            return db.total_changes


def import_entries(path):
    with path.open('rb') as stream:
        data=stream.read(MAX_IMPORT+1)
    if len(data)>MAX_IMPORT:
        raise ValueError('Calendar files can be up to 4 MB.')
    text=data.decode('utf-8-sig')
    if path.suffix.lower()=='.ics':
        entries=[]
        for item in parse_calendar(text,'imp-calendar-ics'):
            local=instant(item.due).astimezone()
            entries.append(make_entry(item.title,local.date().isoformat(),'' if item.all_day else local.strftime('%H:%M'),
                                      id=item.source_id))
        return entries
    if path.suffix.lower()!='.csv':
        raise ValueError('Choose an ICS or CSV calendar file.')
    reader=csv.DictReader(StringIO(text))
    if not reader.fieldnames or not {'title','date'}<=set(reader.fieldnames):
        raise ValueError('CSV files need title and date columns. An optional time column uses 24-hour time.')
    entries=[]
    for row in reader:
        entry=make_entry(row['title'] or '',row['date'] or '',row.get('time') or '')
        key=sha256(f'{entry.title.casefold()}\0{entry.day}\0{entry.clock}'.encode()).hexdigest()
        entries.append(Entry('imp-calendar-csv:'+key,entry.title,entry.day,entry.clock,0,0))
        if len(entries)>2000:
            raise ValueError('Import up to 2,000 calendar entries at a time.')
    return entries


def sync_tasks(engine,store,now):
    """Only the pet process writes its profile and awards completion credit."""
    records=store.records(include_removed=True)
    tasks={task.source_id[len(SOURCE_PREFIX):]:task for task in engine.state.tasks
           if task.source_id and task.source_id.startswith(SOURCE_PREFIX)}
    completed=[]
    changed=False
    for entry in records:
        task=tasks.get(entry.id)
        if not entry.task:
            if task and task.status not in {'completed','skipped'}:
                engine.skip(task.id,now)
                changed=True
            continue
        if task and task.status in {'completed','skipped'}:
            if task.status=='completed' and not entry.done:
                completed.append(entry.id)
            continue
        if not task and len(engine.state.tasks)>=10000:
            continue
        start,due=entry.schedule()
        if not task:
            task=engine.add_task(entry.title,start=start,due=due)
            task.source_id=SOURCE_PREFIX+entry.id
            changed=True
        values=(entry.title,start,due,bool(entry.vital))
        key=sha256(repr(values).encode()).hexdigest()
        if task.calendar_key!=key:
            task.title,task.start,task.due,task.ultra_vital=values
            task.calendar_key=key
            changed=True
        if entry.done:
            engine.complete(task.id,now)
            changed=True
    if completed:
        store.complete(completed)
    engine.calendar_vital_ids={SOURCE_PREFIX+entry.id for entry in records if entry.vital and entry.task and not entry.done}
    return changed
