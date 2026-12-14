"""Local calendar shared by the companion and the desktop pet."""
from contextlib import closing
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from hashlib import sha256
from io import StringIO
import csv
import re
import sqlite3
from uuid import uuid4

from .calendar_sync import parse_calendar
from .core import instant, stamp

SOURCE_PREFIX='imp-calendar:'
MAX_IMPORT=4*1024*1024
WARNING_LEAD=timedelta(minutes=30)


@dataclass(frozen=True)
class Entry:
    id: str
    title: str
    day: str
    clock: str
    task: int
    vital: int
    done: int = 0
    cutoff: str = ''
    repeat: str = 'Once'

    def schedule(self):
        day=date.fromisoformat(self.day)
        due=time.fromisoformat(self.clock) if self.clock else time(23,59)
        start=time.fromisoformat(self.cutoff) if self.cutoff else time.min
        return (stamp(datetime.combine(day,start).astimezone()),
                stamp(datetime.combine(day,due).astimezone()))

    def alarm_window(self):
        cutoff=instant(self.schedule()[0])
        return cutoff-WARNING_LEAD,cutoff


def clock_value(clock):
    clock=clock.strip()
    if not clock:
        return ''
    clock=re.sub(r'\s*([ap])\.?m\.?$',r' \1m',clock.lower())
    if clock in ('noon','midnight'):
        return '12:00' if clock=='noon' else '00:00'
    clock=re.sub(r'^(\d{1,2})(\d{2})(?= |$)',r'\1:\2',clock)
    for format in ('%H:%M','%I:%M %p','%I %p','%H'):
        try:
            return datetime.strptime(clock,format).strftime('%H:%M')
        except ValueError:
            continue
    raise ValueError


REPEATS=('Once','Daily','Weekdays','Weekly','Fortnightly')


def make_entry(title,day,clock='',*,task=False,vital=False,id=None,cutoff='',repeat='Once'):
    if repeat not in REPEATS:
        raise ValueError('Choose a repeat schedule.')
    task=task or repeat!='Once'
    title=' '.join(title.strip().split())
    if not 1<=len(title)<=160:
        raise ValueError('Enter a title of 1–160 characters.')
    try:
        day=date.fromisoformat(day).isoformat()
        clock=clock_value(clock)
        cutoff=clock_value(cutoff)
    except ValueError:
        raise ValueError('Use a valid date and a time such as 5 PM or 17:00.') from None
    if cutoff and not vital:
        raise ValueError('Select Ultra Vital to schedule a focus cutoff.')
    if cutoff and clock and cutoff>clock:
        raise ValueError('Set the focus cutoff before the task deadline.')
    return Entry(id or uuid4().hex,title,day,clock,int(task or vital),int(vital),cutoff=cutoff,repeat=repeat)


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
            db.execute('CREATE TABLE IF NOT EXISTS advanced (id TEXT PRIMARY KEY, child TEXT UNIQUE)')
            db.execute('CREATE TABLE IF NOT EXISTS repeats (id TEXT PRIMARY KEY, cadence TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS removed (id TEXT PRIMARY KEY)')
            db.execute('CREATE TABLE IF NOT EXISTS focus_cutoff (id TEXT PRIMARY KEY, clock TEXT NOT NULL)')

    def connect(self):
        return sqlite3.connect(self.path,timeout=1)

    def records(self,*,include_removed=False):
        query="""SELECT e.id,e.title,e.day,e.clock,
            CASE WHEN r.id IS NULL THEN e.task ELSE 0 END,
            CASE WHEN r.id IS NULL THEN e.vital ELSE 0 END,e.done,COALESCE(f.clock,''),COALESCE(c.cadence,'Once')
            FROM entries e LEFT JOIN removed r ON e.id=r.id LEFT JOIN focus_cutoff f ON e.id=f.id LEFT JOIN repeats c ON e.id=c.id"""
        if not include_removed:
            query+=' WHERE r.id IS NULL'
        with closing(self.connect()) as db:
            return [Entry(*row) for row in db.execute(query+' ORDER BY e.day,e.clock,e.title COLLATE NOCASE')]

    def save(self,entry,*,only_new=False):
        with closing(self.connect()) as db,db:
            if only_new:
                db.execute('BEGIN IMMEDIATE')
                found=db.execute("""SELECT 1 FROM entries e LEFT JOIN repeats r ON r.id=e.id
                    WHERE e.day=? AND e.clock=? AND e.title=? COLLATE NOCASE AND e.task=?
                    AND COALESCE(r.cadence,'Once')=? AND e.id NOT IN (SELECT id FROM removed)
                    LIMIT 1""",(entry.day,entry.clock,entry.title,entry.task,entry.repeat)).fetchone()
                if found:return False
                if db.execute('SELECT 1 FROM entries WHERE id=?',(entry.id,)).fetchone():
                    raise ValueError('Entry identifier already used.')
            db.execute("""INSERT INTO entries VALUES(?,?,?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET title=excluded.title,day=excluded.day,clock=excluded.clock,
                task=excluded.task,vital=excluded.vital""",
                (entry.id,entry.title,entry.day,entry.clock,entry.task,entry.vital,entry.done))
            if entry.repeat=='Once':
                db.execute('DELETE FROM repeats WHERE id=?',(entry.id,))
            else:
                db.execute('INSERT OR REPLACE INTO repeats VALUES(?,?)',(entry.id,entry.repeat))
            if entry.cutoff:
                db.execute('INSERT OR REPLACE INTO focus_cutoff VALUES(?,?)',(entry.id,entry.cutoff))
            else:
                db.execute('DELETE FROM focus_cutoff WHERE id=?',(entry.id,))

        if only_new:return True

    def focus_alarms(self):
        with closing(self.connect()) as db:
            rows=db.execute("""SELECT e.id,e.title,e.day,e.clock,e.task,e.vital,e.done,f.clock
                FROM focus_cutoff f JOIN entries e ON f.id=e.id
                LEFT JOIN removed r ON r.id=e.id
                WHERE e.task=1 AND e.vital=1 AND e.done=0 AND r.id IS NULL
                ORDER BY e.day,f.clock,e.id""")
            return [Entry(*row) for row in rows]

    def roll_forward(self):
        # Advance a missed occurrence once. Keep the original overdue and actionable.
        with closing(self.connect()) as db:
            due=db.execute("""SELECT e.id FROM entries e JOIN repeats r ON r.id=e.id
                WHERE e.day<? AND e.done=0 AND e.id NOT IN (SELECT id FROM removed)
                AND e.id NOT IN (SELECT id FROM advanced)""",(date.today().isoformat(),)).fetchall()
        if due:self.complete([row[0] for row in due],advance_only=True)

    def complete(self,ids,*,advance_only=False):
        with closing(self.connect()) as db,db:
            for key in ids:
                updated=db.execute('''UPDATE entries SET done=? WHERE id=? AND task=1 AND done=0
                                      AND id NOT IN (SELECT id FROM removed)''',(int(not advance_only),key,))
                if not updated.rowcount:
                    continue
                row=db.execute('''SELECT e.day,r.cadence FROM entries e
                                  JOIN repeats r ON e.id=r.id WHERE e.id=?''',(key,)).fetchone()
                if not row:
                    continue
                day,cadence=row
                start=date.fromisoformat(day)
                interval={'Weekly':7,'Fortnightly':14}.get(cadence,1)
                jumps=max(1,((date.today()-start).days+interval-1)//interval)
                next_day=start+timedelta(days=interval*jumps)
                while cadence=='Weekdays' and next_day.weekday()>=5:
                    next_day+=timedelta(days=1)
                child=uuid4().hex
                if not db.execute('INSERT OR IGNORE INTO advanced VALUES(?,?)',(key,child)).rowcount:
                    continue
                db.execute('''INSERT INTO entries SELECT ?,title,?,clock,task,vital,0
                              FROM entries WHERE id=?''',(child,next_day.isoformat(),key))
                db.execute('INSERT INTO repeats VALUES(?,?)',(child,cadence))
                db.execute('INSERT INTO focus_cutoff SELECT ?,clock FROM focus_cutoff WHERE id=?',(child,key))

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
    store.roll_forward()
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
