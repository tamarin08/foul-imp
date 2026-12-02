"""Local focus history and reusable starting points for task entry."""
from datetime import date, timedelta
import math

HISTORY_DAYS = 90
TASK_TEMPLATES = {
    'Study or review': ('Review course notes', 'medium', 'none'),
    'Deep work': ('Work on project', 'large', 'none'),
    'Daily reset': ('Tidy desk and plan tomorrow', 'small', 'daily'),
    'Weekday check-in': ('Review assignments and deadlines', 'small', 'weekdays'),
    'Weekly planning': ('Plan the week', 'medium', 'weekly'),
}


def validate_focus_history(history):
    if not isinstance(history, dict) or len(history) > HISTORY_DAYS:
        raise ValueError('Invalid focus history')
    for day, seconds in history.items():
        if not isinstance(day, str) or date.fromisoformat(day).isoformat() != day:
            raise ValueError('Invalid focus date')
        if type(seconds) not in (int, float) or not math.isfinite(seconds) or not 0 <= seconds <= 172800:
            raise ValueError('Invalid focus duration')


def record_focus(history, day, seconds):
    if seconds <= 0:
        return
    key = day.isoformat()
    history[key] = min(172800, history.get(key, 0) + seconds)
    while len(history) > HISTORY_DAYS:
        del history[min(history)]


def recent_activity(history, completed_dates, today, days=7):
    dates = [today - timedelta(days=offset) for offset in range(days)]
    counts = dict.fromkeys(dates, 0)
    for day in completed_dates:
        if day in counts:
            counts[day] += 1
    return [(day, history.get(day.isoformat(), 0), counts[day]) for day in dates]
