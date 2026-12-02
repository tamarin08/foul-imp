from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.activity import record_focus, recent_activity, TASK_TEMPLATES
from foul_imp.core import Engine, State, stamp


class ActivityTests(unittest.TestCase):
    def test_focus_counts_only_time_spent_in_eligible_ticks(self):
        state=State()
        state.settings.active_start=state.settings.active_end=0
        engine=Engine(state)
        task=engine.add_task('Study')
        engine.start_focus(task.id,1)
        now=datetime(2026,12,1,15,tzinfo=timezone.utc)
        state.pause_until=stamp(now+timedelta(seconds=10))
        engine.tick(2,now,now)
        state.pause_until=None
        engine.tick(2,now,now,awake=False)
        engine.tick(30,now,now)
        state.leisure_until=stamp(now+timedelta(seconds=10))
        engine.tick(2,now,now)
        self.assertEqual(state.focus_history,{})
        state.leisure_until=None
        engine.tick(2,now,now)
        state.focus_remaining=1
        self.assertIn('focus_finished',engine.tick(4,now,now))
        self.assertEqual(state.focus_history,{'2026-12-01':3})
        self.assertEqual(State.from_dict(state.to_dict()).focus_history,state.focus_history)

    def test_history_is_bounded_and_week_includes_completed_tasks(self):
        today=datetime(2026,12,1).date()
        history={}
        for offset in range(100):
            record_focus(history,today-timedelta(days=offset),60)
        self.assertEqual(len(history),90)
        rows=recent_activity(history,[today,today-timedelta(days=1),today-timedelta(days=8)],today)
        self.assertEqual(len(rows),7)
        self.assertEqual(sum(row[1] for row in rows),420)
        self.assertEqual(sum(row[2] for row in rows),2)

    def test_legacy_and_invalid_history(self):
        raw=State().to_dict()
        raw.pop('focus_history')
        self.assertEqual(State.from_dict(raw).focus_history,{})
        for invalid in ({'2026-12-01':True},{'2026-02-30':1},{'2026-12-01':float('nan')}):
            with self.assertRaises(ValueError):
                State.from_dict(dict(raw,focus_history=invalid))

    def test_templates_make_valid_tasks_without_activating_focus(self):
        state=State()
        engine=Engine(state)
        for title,size,repeat in TASK_TEMPLATES.values():
            engine.add_task(title,size,repeat=repeat)
        self.assertIsNone(state.focus_task)
        self.assertEqual(State.from_dict(state.to_dict()).tasks,state.tasks)
