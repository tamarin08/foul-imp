from datetime import date,timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from foul_imp.calendar_ui import capture_entry
from foul_imp.imp_calendar import CalendarStore

class Capture(TestCase):
    def test_relative(self):
        entry=capture_entry("Call Sam tomorrow at 2:30 pm",date.today())
        self.assertEqual((entry.title,entry.day,entry.clock),("Call Sam",(date.today()+timedelta(days=1)).isoformat(),"14:30"))
        self.assertRaises(ValueError,capture_entry,"Walk at 5",date.today())

    def test_repeat(self):
        entry=capture_entry("Swim every Friday at noon",date.today())
        self.assertEqual((entry.title,date.fromisoformat(entry.day).weekday(),entry.repeat,entry.clock),("Swim",4,"Weekly","12:00"))

    def test_missed_repeat_advances_only_once(self):
        with TemporaryDirectory() as tmp:
            store=CalendarStore(Path(tmp))
            entry=capture_entry("Walk daily",date.today()-timedelta(days=2))
            store.save(entry)
            store.roll_forward()
            store.roll_forward()
            self.assertEqual([e.done for e in store.records()],[0,0])
            store.complete([entry.id])
            self.assertEqual([e.done for e in store.records()],[1,0])
