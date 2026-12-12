from datetime import timedelta
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.core import Engine, State, instant
from foul_imp.imp_calendar import CalendarStore, import_entries, make_entry, sync_tasks


class ImpCalendarTests(unittest.TestCase):
    def setUp(self):
        temporary=TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory=Path(temporary.name)
        self.store=CalendarStore(self.directory)

    def test_append_import_leaves_existing_entries_unchanged(self):
        manual=make_entry('A manually added event','2030-06-14')
        self.store.save(manual)
        csv=self.directory/'events.csv'
        csv.write_text('title,date,time\nWork session,2030-06-14,5 PM\n',encoding='utf-8')
        ics=self.directory/'other.ics'
        ics.write_text('BEGIN:VCALENDAR\nBEGIN:VEVENT\nUID:other\nSUMMARY:All day\n'
                       'DTSTART;VALUE=DATE:20300615\nEND:VEVENT\nEND:VCALENDAR\n',encoding='utf-8')
        self.assertEqual(self.store.add_import(import_entries(csv)),1)
        self.assertEqual(self.store.add_import(import_entries(ics)),1)
        self.assertEqual(self.store.add_import(import_entries(csv)),0)
        rows=self.store.records()
        self.assertIn(manual,rows)
        self.assertEqual([(item.title,item.clock,item.task) for item in rows[1:]],
                         [('Work session','17:00',0),('All day','',0)])

    def test_ultra_vital_uses_existing_opt_in_and_completes_once(self):
        state=State()
        state.settings.targets=[r'C:\Games\Game.exe']
        engine=Engine(state)
        entry=make_entry('Call doctor','2030-06-14','5 PM',vital=True)
        self.store.save(entry)
        start,due=map(instant,entry.schedule())
        self.assertEqual(due.astimezone().strftime('%H:%M'),'17:00')
        now=start+timedelta(hours=8)
        self.assertTrue(sync_tasks(engine,self.store,now))
        self.assertEqual(engine.policy(now,now,state.settings.targets[0]).action,'allow')
        state.settings.enabled=True
        self.assertEqual(engine.policy(start-timedelta(seconds=1),now,state.settings.targets[0]).action,'allow')
        self.assertEqual(engine.policy(now,now,r'C:\Apps\NotSelected.exe').action,'allow')
        self.assertEqual(engine.policy(now,now,state.settings.targets[0]).action,'restrict')
        state.settings.mode='gentle'
        self.assertEqual(engine.policy(now,now,state.settings.targets[0]).action,'warn')
        self.store.complete([entry.id])
        self.assertTrue(sync_tasks(engine,self.store,now))
        self.assertFalse(sync_tasks(engine,self.store,now))
        self.assertEqual(state.completed_count,1)
        self.assertEqual(engine.policy(now,now,state.settings.targets[0]).action,'allow')

    def test_timed_cutoff_persists_and_import_keeps_it(self):
        entry=make_entry('Call doctor','2030-06-14','5 PM',vital=True,cutoff='3 PM')
        self.store.save(entry)
        self.assertEqual(self.store.focus_alarms(),[entry])
        warning,cutoff=entry.alarm_window()
        self.assertEqual(warning.astimezone().strftime('%H:%M'),'14:30')
        self.assertEqual(cutoff.astimezone().strftime('%H:%M'),'15:00')
        engine=Engine(State())
        sync_tasks(engine,self.store,warning)
        self.assertFalse(engine.state.tasks[0].active(warning))
        self.assertTrue(engine.state.tasks[0].active(cutoff))
        self.store.complete([entry.id])
        self.assertEqual(self.store.focus_alarms(),[])
        with self.assertRaises(ValueError):
            make_entry('Call doctor','2030-06-14','2 PM',vital=True,cutoff='3 PM')
        with self.assertRaises(ValueError):
            make_entry('Call doctor','2030-06-14',cutoff='3 PM')

    def test_pet_completion_and_calendar_removal_sync(self):
        engine=Engine(State())
        first=make_entry('One','2030-06-14',task=True)
        second=make_entry('Two','2030-06-14',vital=True)
        for entry in (first,second):
            self.store.save(entry)
        now=instant(first.schedule()[0])
        sync_tasks(engine,self.store,now)
        engine.defer(engine.state.tasks[0].id,now)
        self.assertFalse(sync_tasks(engine,self.store,now))
        self.assertEqual(engine.state.tasks[0].status,'deferred')
        engine.complete(engine.state.tasks[0].id,now)
        self.store.remove(second.id)
        sync_tasks(engine,self.store,now)
        self.assertEqual([(item.id,item.done) for item in self.store.records()],[(first.id,1)])
        self.assertEqual(engine.state.tasks[1].status,'skipped')
