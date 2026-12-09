"""Deterministic gameplay. No UI, audio or Windows dependencies."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta, timezone
from pathlib import PureWindowsPath
import math
import uuid
from .minigames import ArcadeStats
from .sound_rules import EVENT_SOUNDS,SOUND_IDS
from .identity import ImpIdentity
from .pet_life import PetLife
from .activity import validate_focus_history, record_focus
from .browser_control import TARGETS as BROWSER_TARGETS

UTC = timezone.utc
REWARDS = {'small': (10, 5), 'medium': (20, 15), 'large': (30, 30)}
DIALOGUE_SIZES = {'Standard': 1., 'Large': 1.25, 'Extra large': 1.5}
PROTECTED_NAMES = frozenset({
    'taskmgr.exe', 'explorer.exe', 'cmd.exe', 'powershell.exe', 'pwsh.exe',
    'windowsterminal.exe', 'conhost.exe', 'systemsettings.exe', 'applicationframehost.exe',
    'utilman.exe', 'osk.exe', 'magnify.exe', 'narrator.exe', 'sethc.exe',
    'consent.exe', 'logonui.exe', 'winlogon.exe', 'msedge.exe', 'chrome.exe',
    'firefox.exe', 'python.exe', 'pythonw.exe', 'foul-imp.exe', 'foul imp.exe', 'codex.exe',
})


def utcnow() -> datetime:
    return datetime.now(UTC)


def stamp(value: datetime | None) -> str | None:
    return value.astimezone(UTC).isoformat() if value else None


def instant(value: str | None) -> datetime | None:
    if value is None:
        return None
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError('Dates must include a timezone')
    return parsed.astimezone(UTC)


def exact_path(path: str) -> str:
    return str(PureWindowsPath(path)).casefold()


def protected(path: str) -> bool:
    p = PureWindowsPath(path)
    return (p.name.casefold() in PROTECTED_NAMES or
            any(x.casefold() in {'windows', 'windowsapps'} for x in p.parts))

def validate_target(path):
    if not isinstance(path,str) or len(path)>1024 or not PureWindowsPath(path).is_absolute() or PureWindowsPath(path).suffix.lower()!='.exe' or protected(path):
        raise ValueError('Invalid or protected executable target')


@dataclass
class AppGroup:
    name: str
    enabled: bool = True
    paths: list[str] = field(default_factory=list)

    def validate(self):
        if not isinstance(self.name,str) or not self.name.strip() or len(self.name)>48 or any(ord(c)<32 for c in self.name):
            raise ValueError('Use a group name of 1–48 characters')
        if type(self.enabled) is not bool or not isinstance(self.paths,list) or len(self.paths)>1024:
            raise ValueError('Invalid app group')
        for path in self.paths:
            validate_target(path)
        if len({exact_path(path) for path in self.paths})!=len(self.paths):
            raise ValueError('Duplicate apps in group')


@dataclass
class Task:
    id: str
    title: str
    difficulty: str = 'medium'
    status: str = 'pending'
    start: str | None = None
    due: str | None = None
    reward_granted: bool = False
    deadline_penalty: bool = False
    completed: str | None = None
    repeat: str = 'none'
    series_id: str | None = None
    next_generated: bool = False
    source_id: str | None = None
    ultra_vital: bool = False
    calendar_key: str | None = None

    def active(self, now: datetime, focus_task: str | None = None) -> bool:
        return self.status in {'pending', 'in_progress', 'deferred'} and (
            self.id == focus_task or
            (self.start is not None and instant(self.start) <= now) or
            (self.due is not None and instant(self.due) <= now))


@dataclass
class Settings:
    browser_targets: list[str] = field(default_factory=list)
    enabled: bool = False
    preview_only: bool = True
    mode: str = 'balanced'
    active_start: int = 8
    active_end: int = 22
    targets: list[str] = field(default_factory=list)
    app_groups: list[AppGroup] = field(default_factory=list)

    topmost: bool = True
    sprite_size: int = 256
    pet_x: int | None = None
    pet_y: int | None = None
    sound: bool = True
    sfx_enabled: bool = True
    sfx_volume: int = 25
    cartoon_sfx: bool = True
    sound_overrides: dict[str,str] = field(default_factory=dict)
    voice_preset: str = 'B'
    voice_engine: str = 'bundled'
    tv_voice: bool = True
    espeak_path: str = ''
    volume: int = 35
    reduce_motion: bool = False
    idle_seconds: int = 300
    warn_below: int = 60
    restrict_below: int = 40
    release_at: int = 45
    decay_amount: int = 2
    decay_interval_seconds: int = 900
    calendar_auto_sync: bool = False
    canvas_base_url: str = ''
    pet_opacity: int = 100
    dialogue_size: str = 'Standard'
    dialogue_follows_opacity: bool = True
    pet_behaviors: bool = True
    idle_chatter: bool = True
    arcade_invites: bool = True
    challenge_interval_minutes: int = 30

    def selected_apps(self):
        selected={exact_path(path) for path in self.targets}
        for group in self.app_groups:
            if group.enabled:
                selected.update(exact_path(path) for path in group.paths)
        return selected

    def active_hours(self, local: datetime) -> bool:
        if self.active_start == self.active_end:
            return True
        if self.active_start < self.active_end:
            return self.active_start <= local.hour < self.active_end
        return local.hour >= self.active_start or local.hour < self.active_end


@dataclass
class State:
    schema_version: int = 1
    satisfaction: int = 70
    credits: int = 0
    leisure_until: str | None = None
    pause_until: str | None = None
    latched: bool = False
    tasks: list[Task] = field(default_factory=list)
    settings: Settings = field(default_factory=Settings)
    focus_task: str | None = None
    focus_remaining: float = 0
    completed_count: int = 0
    arcade: ArcadeStats = field(default_factory=ArcadeStats)
    imp: ImpIdentity = field(default_factory=ImpIdentity)
    pet: PetLife = field(default_factory=PetLife)
    focus_history: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict) -> State:
        if not isinstance(raw, dict) or raw.get('schema_version') != 1:
            raise ValueError('Unsupported state schema')
        data = dict(raw)
        task_data = data.pop('tasks')
        if not isinstance(task_data, list) or len(task_data) > 10000:
            raise ValueError('Invalid task collection')
        settings_data = data.pop('settings')
        if not isinstance(settings_data, dict):
            raise ValueError('Invalid settings')
        settings_data = dict(settings_data)
        groups = settings_data.pop('app_groups',[])
        if not isinstance(groups,list) or len(groups)>32 or any(not isinstance(group,dict) for group in groups):
            raise ValueError('Invalid app groups')
        settings = Settings(**settings_data,app_groups=[AppGroup(**group) for group in groups])
        for group in settings.app_groups:
            group.validate()
        if len({group.name.strip().casefold() for group in settings.app_groups})!=len(groups):
            raise ValueError('Duplicate app group names')
        sites = settings.browser_targets
        if not isinstance(sites,list) or len(sites)>len(BROWSER_TARGETS) or any(not isinstance(site,str) or site not in BROWSER_TARGETS for site in sites) or len(set(sites))!=len(sites):
            raise ValueError('Invalid browser targets')
        if not isinstance(settings.sound_overrides,dict) or len(settings.sound_overrides)>len(EVENT_SOUNDS):raise ValueError('Invalid reaction sounds')
        for event,sound in settings.sound_overrides.items():
            if event not in EVENT_SOUNDS or not isinstance(sound,str) or sound not in SOUND_IDS:raise ValueError('Invalid reaction sound choice')
        stats=data.pop('arcade',{})
        care=data.pop('pet',{})
        if not isinstance(care,dict):raise ValueError('Invalid pet care')
        pet=PetLife(**care);pet.validate()
        identity=data.pop('imp',{})
        if not isinstance(identity,dict):raise ValueError('Invalid pet identity')
        if 'voice_seed' not in identity:settings.voice_preset='B'
        imp=ImpIdentity(**identity);imp.validate()
        if not isinstance(stats,dict):raise ValueError('Invalid arcade statistics')
        s = cls(**data, tasks=[Task(**x) for x in task_data], settings=settings,arcade=ArcadeStats(**stats),imp=imp,pet=pet)
        validate_focus_history(s.focus_history)
        for value in (s.arcade.played,s.arcade.wins,s.arcade.losses,s.arcade.draws):
            if type(value) is not int or not 0<=value<=1000000000:raise ValueError('Invalid arcade totals')
        if s.arcade.played!=s.arcade.wins+s.arcade.losses+s.arcade.draws:raise ValueError('Inconsistent arcade totals')
        if type(s.arcade.best_signal_guesses) is not int or not 0<=s.arcade.best_signal_guesses<=6:raise ValueError('Invalid arcade best score')
        for key, low, high in [('satisfaction', 0, 100), ('credits', 0, 120), ('completed_count', 0, 10000000)]:
            if type(getattr(s, key)) is not int or not low <= getattr(s, key) <= high:
                raise ValueError(f'Invalid {key}')
        for name in ['enabled', 'preview_only', 'topmost', 'sound','sfx_enabled', 'cartoon_sfx', 'reduce_motion','calendar_auto_sync','pet_behaviors','arcade_invites','idle_chatter','tv_voice','dialogue_follows_opacity']:
            if type(getattr(settings, name)) is not bool:
                raise ValueError('Invalid settings boolean')
        for name, lo, hi in [('active_start',0,23),('active_end',0,23),('volume',0,100),('sfx_volume',0,100),
                              ('idle_seconds',30,3600),('warn_below',1,100),('restrict_below',0,99),
                              ('release_at',1,100),('decay_amount',0,20),('decay_interval_seconds',60,86400),('pet_opacity',20,100),('challenge_interval_minutes',10,120)]:
            v = getattr(settings, name)
            if type(v) is not int or not lo <= v <= hi:
                raise ValueError(f'Invalid setting: {name}')
        if not settings.restrict_below < settings.release_at <= settings.warn_below:
            raise ValueError('Thresholds must satisfy restrict < release <= warn')
        if settings.mode not in {'gentle','balanced','strict'} or type(settings.sprite_size) is not int or not 128<=settings.sprite_size<=768:
            raise ValueError('Invalid mode or sprite size')
        if not isinstance(settings.dialogue_size,str) or settings.dialogue_size not in DIALOGUE_SIZES:
            raise ValueError('Invalid dialogue size')
        if settings.voice_preset not in {'A','B','C'} or settings.voice_engine not in {'bundled','windows','espeak'}:
            raise ValueError('Invalid voice settings')
        if not isinstance(settings.espeak_path,str) or len(settings.espeak_path)>1024:
            raise ValueError('Invalid speech path')
        if not isinstance(settings.canvas_base_url,str) or len(settings.canvas_base_url)>1024:
            raise ValueError('Invalid Canvas URL')
        if settings.canvas_base_url:
            from urllib.parse import urlsplit
            u=urlsplit(settings.canvas_base_url)
            if u.scheme!='https' or not u.hostname or u.username or u.password or u.query or u.fragment:
                raise ValueError('Canvas school URL must be an HTTPS base address, with no credentials')
        for name in ['pet_x','pet_y']:
            if getattr(settings,name) is not None and (type(getattr(settings,name)) is not int or abs(getattr(settings,name))>100000):
                raise ValueError('Invalid position')
        if not isinstance(settings.targets,list) or len(settings.targets)>100:
            raise ValueError('Invalid targets')
        for p in settings.targets:
            validate_target(p)
        if type(s.latched) is not bool or not isinstance(s.focus_remaining,(int,float)) or isinstance(s.focus_remaining,bool) or not math.isfinite(s.focus_remaining) or not 0<=s.focus_remaining<=8*3600:
            raise ValueError('Invalid runtime state')
        instant(s.leisure_until); instant(s.pause_until)
        ids=set()
        for t in s.tasks:
            if not isinstance(t.id,str) or not 1<=len(t.id)<=100 or t.id in ids:
                raise ValueError('Invalid task ID')
            ids.add(t.id)
            if not isinstance(t.title,str) or not 1<=len(t.title)<=160:
                raise ValueError('Invalid task title')
            if t.difficulty not in REWARDS or t.status not in {'pending','in_progress','deferred','completed','skipped'}:
                raise ValueError('Invalid task')
            if type(t.reward_granted) is not bool or type(t.deadline_penalty) is not bool:
                raise ValueError('Invalid task flags')
            if t.repeat not in {'none','daily','weekdays','weekly'} or type(t.next_generated) is not bool:
                raise ValueError('Invalid recurrence')
            if t.series_id is not None and (not isinstance(t.series_id,str) or not 1<=len(t.series_id)<=100):
                raise ValueError('Invalid recurring series')
            if t.source_id is not None and (not isinstance(t.source_id,str) or not 1<=len(t.source_id)<=512):
                raise ValueError('Invalid import identity')
            if type(t.ultra_vital) is not bool or (t.ultra_vital and not (t.source_id or '').startswith('imp-calendar:')):
                raise ValueError('Invalid calendar priority')
            if t.calendar_key is not None and (not isinstance(t.calendar_key,str) or len(t.calendar_key)!=64):
                raise ValueError('Invalid calendar schedule signature')
            if t.reward_granted != (t.status=='completed'):
                raise ValueError('Inconsistent completion')
            instant(t.start); instant(t.due); instant(t.completed)
        if s.focus_task is not None and (s.focus_task not in ids or s.focus_remaining<=0 or next(t for t in s.tasks if t.id==s.focus_task).status in {'completed','skipped'}):
            raise ValueError('Invalid focus task')
        return s


@dataclass(frozen=True)
class Decision:
    action: str
    reason: str


class Engine:
    def __init__(self, state: State):
        self.state = state
        self.decay_elapsed = 0.0  # never catch up offline time
        self.calendar_vital_ids = None

    def obligations(self, now: datetime) -> list[Task]:
        return [t for t in self.state.tasks if t.active(now,self.state.focus_task)]

    def paused(self, now: datetime) -> bool:
        return self.state.pause_until is not None and instant(self.state.pause_until)>now

    def leisure(self, now: datetime) -> bool:
        return self.state.leisure_until is not None and instant(self.state.leisure_until)>now

    def update_latch(self):
        s=self.state
        if s.satisfaction < s.settings.restrict_below:
            s.latched=True
        elif s.satisfaction >= s.settings.release_at:
            s.latched=False

    def policy(self, now: datetime, local: datetime, target: str | None = None, available: bool = True) -> Decision:
        s=self.state; cfg=s.settings
        if not cfg.enabled: return Decision('allow','Enforcement is disabled')
        if not available: return Decision('allow','Activity adapter unavailable; allowing access')
        if self.paused(now): return Decision('allow','Paused for you')
        if not cfg.active_hours(local): return Decision('allow','Outside active hours')
        if target is not None and (protected(target) or exact_path(target) not in cfg.selected_apps()):
            return Decision('allow','Unselected or protected application')
        if self.leisure(now): return Decision('allow','Earned leisure is active')
        obligations=self.obligations(now)
        if not obligations: return Decision('allow','No active obligations')
        if any(task.ultra_vital and (self.calendar_vital_ids is None or task.source_id in self.calendar_vital_ids)
               for task in obligations):
            if cfg.mode=='gentle':
                return Decision('warn','An Ultra Vital calendar task is waiting')
            return Decision('restrict','An Ultra Vital calendar task is waiting')
        if cfg.mode == 'gentle':
            return Decision('warn' if s.satisfaction<cfg.warn_below else 'allow','Gentle mode: reminders only')
        if cfg.mode == 'strict' and s.focus_task:
            return Decision('restrict','Strict focus session is active')
        if s.satisfaction<cfg.restrict_below or (s.latched and s.satisfaction<cfg.release_at):
            return Decision('restrict',f'Satisfaction below release threshold ({cfg.release_at})')
        if s.satisfaction<cfg.warn_below: return Decision('warn','An active obligation needs attention')
        return Decision('allow','Satisfaction is above the warning threshold')

    def add_task(self, title: str, difficulty='medium', start=None, due=None, repeat='none') -> Task:
        title=title.strip()
        if not title or len(title)>160 or difficulty not in REWARDS:
            raise ValueError('Use a title of 1–160 characters and a valid difficulty')
        instant(start);instant(due)
        if start and due and instant(due)<instant(start):
            raise ValueError('Due time must follow start time')
        t=Task(str(uuid.uuid4()),title,difficulty,start=start,due=due)
        if repeat not in {'none','daily','weekdays','weekly'}:raise ValueError('Invalid repeat schedule')
        t.repeat=repeat
        if repeat!='none':t.series_id=t.id
        self.state.tasks.append(t)
        return t

    def task(self, task_id: str) -> Task:
        return next(t for t in self.state.tasks if t.id==task_id)

    def complete(self, task_id: str, now: datetime) -> tuple[int,int]:
        s=self.state;t=self.task(task_id)
        if t.reward_granted or t.status in {'completed','skipped'}: return (0,0)
        points,minutes=REWARDS[t.difficulty]
        t.status='completed';t.reward_granted=True;t.completed=stamp(now)
        s.satisfaction=min(100,s.satisfaction+points);s.credits=min(120,s.credits+minutes)
        s.completed_count+=1
        if s.focus_task==task_id:self.stop_focus()
        self.update_latch()
        if not self.obligations(now):s.latched=False
        self.spawn_next(t,now)
        return points,minutes

    def spawn_next(self,t: Task,now: datetime):
        """One next occurrence, at the next local wall time; never backfill offline work."""
        if t.repeat=='none' or t.next_generated:return None
        anchor=instant(t.start or t.due) if (t.start or t.due) else now
        wall=anchor.astimezone().replace(tzinfo=None)
        candidate=wall
        step=7 if t.repeat=='weekly' else 1
        for _ in range(100000):
            candidate+=timedelta(days=step)
            if t.repeat=='weekdays' and candidate.weekday()>=5:continue
            scheduled=candidate.astimezone()
            if scheduled>now:break
        else:raise ValueError('Recurring date is outside supported range')
        shift_days=(candidate.date()-wall.date()).days
        def shifted(value):
            if value is None:return None
            local=instant(value).astimezone().replace(tzinfo=None)+timedelta(days=shift_days)
            return stamp(local.astimezone())
        child=self.add_task(t.title,t.difficulty,start=shifted(t.start) or stamp(scheduled),due=shifted(t.due),repeat=t.repeat)
        child.series_id=t.series_id or t.id;t.next_generated=True
        return child

    def start_focus(self, task_id: str, minutes: int):
        if type(minutes) is not int or not 1<=minutes<=480:
            raise ValueError('Focus must be 1–480 minutes')
        t=self.task(task_id)
        if t.status in {'completed','skipped'}:raise ValueError('Choose an unfinished task')
        self.stop_focus()
        t.status='in_progress';self.state.focus_task=task_id;self.state.focus_remaining=minutes*60

    def stop_focus(self):
        s=self.state
        if s.focus_task:
            t=self.task(s.focus_task)
            if t.status=='in_progress':t.status='pending'
        s.focus_task=None;s.focus_remaining=0

    def defer(self, task_id: str, now: datetime, minutes: int=60):
        t=self.task(task_id)
        if t.status in {'completed','skipped'}:raise ValueError('Choose an unfinished task')
        if self.state.focus_task==task_id:self.stop_focus()
        # Shift due date too, so a past due date cannot immediately reactivate it.
        t.start=stamp(now+timedelta(minutes=minutes))
        if t.due and instant(t.due)<instant(t.start):t.due=t.start
        t.status='deferred'

    def skip(self, task_id: str, now: datetime | None=None):
        t=self.task(task_id)
        if t.status in {'completed','skipped'}:return
        if self.state.focus_task==task_id:self.stop_focus()
        t.status='skipped'
        self.spawn_next(t,now or utcnow())

    def redeem(self, minutes: int, now: datetime):
        if type(minutes) is not int or not 5<=minutes<=30 or minutes>self.state.credits:
            raise ValueError('Redeem 5–30 minutes, within your available credit')
        if self.leisure(now):raise ValueError('Leisure is already active; it does not auto-renew')
        self.state.credits-=minutes;self.state.leisure_until=stamp(now+timedelta(minutes=minutes))

    def tick(self, elapsed: float, now: datetime, local: datetime, awake: bool=True) -> list[str]:
        s=self.state;events=[]
        if s.leisure_until and instant(s.leisure_until)<=now:
            s.leisure_until=None;events.append('leisure_expired')
        # Dropped UI ticks / sleep / resume are never charged as active time.
        if not awake or not 0<elapsed<=5 or self.paused(now) or self.leisure(now) or not s.settings.active_hours(local):
            return events
        for t in s.tasks:
            if t.status not in {'completed','skipped'} and t.due and instant(t.due)<=now and not t.deadline_penalty:
                t.deadline_penalty=True;s.satisfaction=max(0,s.satisfaction-10);events.append('missed_deadline')
        if s.focus_task:
            consumed=min(s.focus_remaining,elapsed)
            s.focus_remaining-=consumed
            record_focus(s.focus_history,local.date(),consumed)
            if s.focus_remaining==0:
                self.stop_focus();events.append('focus_finished')
        if self.obligations(now):
            self.decay_elapsed+=elapsed
            while self.decay_elapsed>=s.settings.decay_interval_seconds:
                self.decay_elapsed-=s.settings.decay_interval_seconds
                s.satisfaction=max(0,s.satisfaction-s.settings.decay_amount);events.append('neglect')
        else:
            self.decay_elapsed=0;s.latched=False
        self.update_latch()
        return events
