import json
from datetime import datetime,timedelta,timezone
from pathlib import Path
import random
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.core import State,Engine,stamp,instant,protected
from foul_imp.storage import StateStore
from foul_imp.reactions import Reactions

NOW=datetime(2026,11,25,15,tzinfo=timezone.utc)
ROOT=Path(__file__).resolve().parents[1]


class Gameplay(unittest.TestCase):
    def setUp(self):
        self.s=State();self.e=Engine(self.s)
        self.s.settings.active_start=self.s.settings.active_end=0

    def active(self,**kw):return self.e.add_task('Test obligation',start=stamp(NOW-timedelta(days=1)),**kw)
    def policy(self,target=None):return self.e.policy(NOW,NOW,target)
    def test_initial_state(self):self.assertEqual((self.s.satisfaction,self.s.credits,self.s.settings.enabled),(70,0,False))
    def test_all_rewards_and_idempotency(self):
        for size,points,minutes in [('small',10,5),('medium',20,15),('large',30,30)]:
            with self.subTest(size=size):
                self.s.satisfaction=20;self.s.credits=0
                t=self.e.add_task('Work',size)
                self.assertEqual(self.e.complete(t.id,NOW),(points,minutes))
                self.assertEqual(self.e.complete(t.id,NOW),(0,0))
                self.assertEqual((self.s.satisfaction,self.s.credits),(20+points,minutes))
    def test_caps(self):
        self.s.satisfaction=99;self.s.credits=119
        self.e.complete(self.active(difficulty='large').id,NOW)
        self.assertEqual((self.s.satisfaction,self.s.credits),(100,120))
    def test_future_and_unscheduled_backlog_allow(self):
        self.s.settings.enabled=True;self.s.satisfaction=0;self.s.latched=True
        self.e.add_task('Future',start=stamp(NOW+timedelta(days=1)));self.e.add_task('Backlog')
        self.assertEqual(self.policy().action,'allow')
    def test_disabled_precedes_strict(self):
        t=self.active();self.e.start_focus(t.id,25);self.s.settings.mode='strict'
        self.assertEqual(self.policy().action,'allow')
    def test_strict_focus(self):
        t=self.active();self.e.start_focus(t.id,25);self.s.settings.enabled=True;self.s.settings.mode='strict'
        self.assertEqual(self.policy().action,'restrict')
    def test_policy_precedence(self):
        self.active();self.s.settings.enabled=True;self.s.satisfaction=10
        self.assertEqual(self.policy().action,'restrict')
        self.s.pause_until=stamp(NOW+timedelta(minutes=5));self.assertEqual(self.policy().action,'allow')
        self.s.pause_until=None;self.s.leisure_until=stamp(NOW+timedelta(minutes=5));self.assertEqual(self.policy().action,'allow')
        self.s.leisure_until=None;self.assertEqual(self.e.policy(NOW,NOW,available=False).action,'allow')
    def test_target_opt_in_and_protection(self):
        self.active();self.s.settings.enabled=True;self.s.satisfaction=0
        self.s.settings.targets=[r'C:\Games\Game.exe']
        self.assertEqual(self.policy(r'c:\games\GAME.EXE').action,'restrict')
        self.assertEqual(self.policy(r'C:\Games\OtherGame.exe').action,'allow')
        self.assertEqual(self.policy(r'C:\Windows\System32\Taskmgr.exe').action,'allow')
        self.assertTrue(protected(r'C:\Tools\narrator.exe'))
    def test_gentle_never_restricts(self):
        self.active();self.s.settings.enabled=True;self.s.settings.mode='gentle';self.s.satisfaction=0
        self.assertEqual(self.policy().action,'warn')
    def test_hysteresis(self):
        self.active();self.s.settings.enabled=True
        for score,expected in [(39,'restrict'),(42,'restrict'),(45,'warn'),(42,'warn'),(60,'allow')]:
            self.s.satisfaction=score;self.e.update_latch();self.assertEqual(self.policy().action,expected)
    def test_last_obligation_releases_at_low_satisfaction(self):
        self.s.satisfaction=0;self.s.settings.enabled=True;t=self.active(difficulty='small')
        self.e.complete(t.id,NOW);self.assertEqual(self.policy().action,'allow');self.assertFalse(self.s.latched)
    def test_single_overdue_penalty_and_clamp(self):
        self.s.satisfaction=4;t=self.active(due=stamp(NOW-timedelta(seconds=1)))
        self.assertEqual(self.e.tick(1,NOW,NOW),['missed_deadline'])
        self.e.tick(1,NOW,NOW);self.assertEqual(self.s.satisfaction,0);self.assertTrue(t.deadline_penalty)
    def test_no_penalty_while_paused_idle_or_suspended(self):
        self.active(due=stamp(NOW-timedelta(hours=1)))
        self.e.tick(1,NOW,NOW,False);self.e.tick(10000,NOW,NOW)
        self.s.pause_until=stamp(NOW+timedelta(minutes=15));self.e.tick(1,NOW,NOW)
        self.assertEqual(self.s.satisfaction,70)
    def test_decay_active_time_only(self):
        self.active()
        for i in range(180):self.e.tick(5,NOW,NOW)
        self.assertEqual(self.s.satisfaction,68)
    def test_backlog_never_decays(self):
        self.e.add_task('Someday')
        for i in range(360):self.e.tick(5,NOW,NOW)
        self.assertEqual(self.s.satisfaction,70)
    def test_focus_timer_does_not_complete_task(self):
        t=self.e.add_task('Short focus');self.e.start_focus(t.id,1)
        for i in range(12):events=self.e.tick(5,NOW,NOW)
        self.assertIn('focus_finished',events);self.assertEqual(t.status,'pending');self.assertFalse(t.reward_granted)
    def test_focus_freezes_during_leisure(self):
        t=self.active();self.e.start_focus(t.id,25);self.s.credits=15;self.e.redeem(5,NOW)
        self.e.tick(5,NOW,NOW);self.assertEqual(self.s.focus_remaining,1500)
    def test_focus_freezes_at_rest(self):
        t=self.active();self.e.start_focus(t.id,25);self.s.settings.active_start=8;self.s.settings.active_end=10
        self.e.tick(5,NOW,NOW);self.assertEqual(self.s.focus_remaining,1500)
    def test_defer_past_due_and_focus(self):
        t=self.active(due=stamp(NOW-timedelta(hours=1)));self.e.start_focus(t.id,10);self.e.defer(t.id,NOW)
        self.assertFalse(t.active(NOW));self.assertIsNone(self.s.focus_task)
        self.assertEqual(instant(t.due),NOW+timedelta(hours=1))
    def test_skip_without_reward(self):
        t=self.active();self.e.start_focus(t.id,10);self.e.skip(t.id)
        self.assertEqual(self.e.complete(t.id,NOW),(0,0));self.assertEqual(self.s.credits,0)
    def test_redemption_restart_expiry(self):
        self.s.credits=30;self.e.redeem(15,NOW)
        restarted=Engine(State.from_dict(self.s.to_dict()))
        self.assertEqual(restarted.state.credits,15)
        self.assertTrue(restarted.leisure(NOW+timedelta(minutes=14)))
        self.assertFalse(restarted.leisure(NOW+timedelta(minutes=15)))
        with self.assertRaises(ValueError):self.e.redeem(5,NOW)
    def test_redemption_bounds(self):
        for n in [0,4,31,True,5]:
            with self.subTest(n=n),self.assertRaises(ValueError):self.e.redeem(n,NOW)
    def test_overnight_hours(self):
        self.s.settings.active_start=22;self.s.settings.active_end=6
        self.assertTrue(self.s.settings.active_hours(NOW.replace(hour=23)))
        self.assertTrue(self.s.settings.active_hours(NOW.replace(hour=3)))
        self.assertFalse(self.s.settings.active_hours(NOW.replace(hour=6)))
    def test_timezone_offsets_same_instant(self):
        self.assertEqual(instant('2026-11-01T01:30:00-04:00'),datetime(2026,11,1,5,30,tzinfo=timezone.utc))
        self.assertEqual(instant('2026-11-01T01:30:00-05:00'),datetime(2026,11,1,6,30,tzinfo=timezone.utc))
    def test_round_trip(self):self.assertEqual(State.from_dict(self.s.to_dict()),self.s)
    def test_malformed_state_rejected(self):
        for key,value in [('schema_version',99),('satisfaction',float('nan')),('credits',1000),('focus_remaining',float('nan')),('latched','false')]:
            d=self.s.to_dict();d[key]=value
            with self.subTest(key=key),self.assertRaises((ValueError,TypeError)):State.from_dict(d)
    def test_malformed_settings_fail_open(self):
        for key,value in [('enabled','false'),('targets',[r'C:\Windows\taskmgr.exe']),('mode','evil'),('restrict_below',100),('volume',999)]:
            d=self.s.to_dict();d['settings'][key]=value
            with self.subTest(key=key),self.assertRaises((ValueError,TypeError)):State.from_dict(d)


class Persistence(unittest.TestCase):
    def test_atomic_save_backup_recovery_disables(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=StateStore(Path(tmp));s=State();s.settings.enabled=True;store.save(s)
            s.satisfaction=20;store.save(s)
            store.path.write_text('{broken',encoding='utf-8')
            recovered=store.load();self.assertEqual(recovered.satisfaction,70)
            self.assertFalse(recovered.settings.enabled);self.assertTrue(recovered.settings.preview_only)
            self.assertEqual(store.path.read_text(),'{broken')
    def test_both_invalid_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=StateStore(Path(tmp));store.path.write_text('{}');store.backup.write_text('[]')
            recovered=store.load();defaults=State()
            actual=recovered.to_dict();expected=defaults.to_dict();actual.pop('imp');expected.pop('imp')
            self.assertEqual(actual,expected);recovered.imp.validate()
    def test_reject_bad_save_preserves_good(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=StateStore(Path(tmp));s=State();store.save(s);s.credits=-1
            with self.assertRaises(ValueError):store.save(s)
            self.assertEqual(store.load().credits,0)


class Character(unittest.TestCase):
    def setUp(self):self.r=Reactions(ROOT/'assets/dialogue/en.json',random.Random(42))
    def test_denial_requires_confirmation(self):self.assertIsNone(self.r.emit('denial','x',0))
    def test_duplicates_and_cooldown(self):
        self.assertIsNotNone(self.r.emit('denial','a',0,True))
        self.assertIsNone(self.r.emit('denial','a',31,True))
        self.assertIsNone(self.r.emit('denial','b',2,True))
        self.assertIsNotNone(self.r.emit('denial','c',31,True))
    def test_priority_and_expiry_baseline(self):
        self.r.emit('denial','a',0,True)
        self.assertIsNone(self.r.emit('neglect','b',1))
        self.assertEqual(self.r.presentation(5,'peeved'),('peeved',''))
    def test_recent_lines_not_repeated(self):
        lines=[self.r.emit('complete',str(i),i*5).line for i in range(20)]
        for i,line in enumerate(lines):self.assertNotIn(line,lines[max(0,i-3):i])
    def test_all_dialogue_expressions_exist(self):
        ids={e['id'] for e in json.loads((ROOT/'assets/sprites/manifest.json').read_text(encoding='utf-8-sig'))['expressions']}
        for rule in self.r.rules.values():
            for line in rule['lines']:self.assertIn(line['expression'],ids)


if __name__=='__main__':unittest.main()
