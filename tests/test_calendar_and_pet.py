from datetime import datetime,timedelta,timezone
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.core import State,Engine,stamp,instant
from foul_imp.calendar_sync import parse_calendar,validate_feed_url,SameOriginRedirect
from foul_imp.pet_window import in_dial,spring

NOW=datetime(2026,11,25,15,tzinfo=timezone.utc)


class RepeatedTasks(unittest.TestCase):
    def test_daily_completion_spawns_one_future_occurrence(self):
        s=State();e=Engine(s);t=e.add_task('Chore',start=stamp(NOW),due=stamp(NOW+timedelta(hours=1)),repeat='daily')
        e.complete(t.id,NOW);e.complete(t.id,NOW)
        self.assertEqual(len(s.tasks),2)
        self.assertEqual(s.credits,15)
        nxt=s.tasks[1];self.assertEqual(nxt.series_id,t.series_id)
        self.assertEqual(instant(nxt.start),NOW+timedelta(days=1));self.assertFalse(nxt.reward_granted)
        self.assertEqual(State.from_dict(s.to_dict()),s)
    def test_weekdays_skips_weekend(self):
        friday=NOW+timedelta(days=2);s=State();e=Engine(s)
        t=e.add_task('Weekday work',start=stamp(friday),repeat='weekdays');e.complete(t.id,friday)
        self.assertEqual(instant(s.tasks[1].start).astimezone().weekday(),0)
    def test_skip_creates_next_without_reward(self):
        s=State();e=Engine(s);t=e.add_task('Weekly',start=stamp(NOW),repeat='weekly')
        e.skip(t.id,NOW);e.skip(t.id,NOW)
        self.assertEqual(len(s.tasks),2);self.assertEqual(s.credits,0)
        self.assertEqual(instant(s.tasks[1].start),NOW+timedelta(days=7))
    def test_offline_days_do_not_flood_backlog(self):
        s=State();e=Engine(s);t=e.add_task('Daily',start=stamp(NOW-timedelta(days=90)),repeat='daily')
        e.complete(t.id,NOW);self.assertEqual(len(s.tasks),2);self.assertGreater(instant(s.tasks[1].start),NOW)
    def test_recurring_future_task_does_not_block(self):
        s=State();e=Engine(s);s.settings.enabled=True;s.satisfaction=0
        t=e.add_task('Daily',start=stamp(NOW),repeat='daily');e.complete(t.id,NOW)
        self.assertEqual(e.policy(NOW,NOW).action,'allow')


ICS='''BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:assignment-42
SUMMARY:Essay\\, draft
 continued
DTSTART:20261201T180000Z
END:VEVENT
BEGIN:VEVENT
UID:cancelled-1
SUMMARY:Cancelled work
STATUS:CANCELLED
DTSTART:20261202T180000Z
END:VEVENT
END:VCALENDAR
'''


class Calendar(unittest.TestCase):
    def test_folded_text_and_cancelled_entries(self):
        items=parse_calendar(ICS);self.assertEqual(len(items),1)
        self.assertEqual(items[0].title,'Essay, draftcontinued')
        self.assertEqual(instant(items[0].due),datetime(2026,12,1,18,tzinfo=timezone.utc))
    def test_repeat_scan_stable_identity(self):self.assertEqual(parse_calendar(ICS),parse_calendar(ICS))
    def test_duplicate_uid_is_not_imported_twice(self):
        event=ICS.split('BEGIN:VEVENT')[1].split('END:VEVENT')[0]
        items=parse_calendar('BEGIN:VCALENDAR\n'+('BEGIN:VEVENT'+event+'END:VEVENT\n')*2+'END:VCALENDAR')
        self.assertEqual(len(items),1)
    def test_date_only_end_of_day(self):
        items=parse_calendar(ICS.replace('DTSTART:20261201T180000Z','DTSTART;VALUE=DATE:20261201'))
        local=instant(items[0].due).astimezone();self.assertEqual((local.hour,local.minute),(23,59))
    def test_bad_and_oversized_feed_rejected(self):
        for text in ['<html>Login first</html>','x'*(4*1024*1024+1)]:
            with self.assertRaises(ValueError):parse_calendar(text)
    def test_feed_validation(self):
        for url in ['http://school.test/feed.ics','file:///secret','https://user:pass@school.test/a','https://school.test/a#part','']:
            with self.subTest(url=url),self.assertRaises(ValueError):validate_feed_url(url)
        self.assertEqual(validate_feed_url('https://school.test/calendar?token=secret'),'https://school.test/calendar?token=secret')
    def test_private_feed_cross_origin_redirect_rejected(self):
        from urllib.request import Request
        with self.assertRaises(ValueError):SameOriginRedirect().redirect_request(Request('https://school.test/secret'),None,302,'',{},'https://another.test/collect')
    def test_blank_modular_school_setting(self):self.assertEqual(State().settings.canvas_base_url,'')


class PetInteraction(unittest.TestCase):
    def test_whole_control_panel_opens_menu(self):
        self.assertTrue(in_dial(.87,.82))
        self.assertFalse(in_dial(.85,.5))
        for point in [(.5,.6),(.6,.8),(.2,.2),(1.1,.8)]:self.assertFalse(in_dial(*point))
    def test_squish_spring_recovers(self):
        self.assertLess(spring(0)[1],1);self.assertGreater(spring(0)[0],1)
        self.assertEqual(spring(1),(1.,1.))
        for i in range(100):
            x,y=spring(i/100);self.assertTrue(.75<y<1.25 and .75<x<1.25)
    def test_size_and_opacity_bounds(self):
        for size in [128,200,512,768]:
            s=State();s.settings.sprite_size=size;State.from_dict(s.to_dict())
        s=State();s.settings.pet_opacity=0
        with self.assertRaises(ValueError):State.from_dict(s.to_dict())


if __name__=='__main__':unittest.main()
