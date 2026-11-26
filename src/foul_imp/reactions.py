"""Affect is presentation only. This module cannot change rewards or policy."""
from collections import deque
from dataclasses import dataclass
import json
import random


@dataclass(frozen=True)
class Reaction:
    expression: str
    line: str
    priority: int
    expires: float
    line_id: str = ''


class Reactions:
    def __init__(self,path,rng=None):
        self.rules=json.loads(path.read_text(encoding='utf-8'))
        self.rng=rng or random.Random()
        self.recent={}
        self.seen=deque(maxlen=256)
        self.cooldowns={}
        self.current=None

    def emit(self,kind,event_id,now,confirmed=False):
        if event_id in self.seen:return None
        self.seen.append(event_id)
        if kind=='denial' and not confirmed:return None
        if kind not in self.rules:return None
        rule=self.rules[kind]
        if now<self.cooldowns.get(kind,0):return None
        if self.current and now<self.current.expires and self.current.priority>rule['priority']:return None
        chosen=self._choose(kind)
        self.cooldowns[kind]=now+rule.get('cooldown',2)
        self.current=self._reaction(chosen,rule['priority'],now)
        return self.current

    def _choose(self,kind):
        rule=self.rules[kind]
        history=self.recent.setdefault(kind,deque(maxlen=3))
        choices=[x for x in rule['lines'] if x['text'] not in history] or rule['lines']
        chosen=self.rng.choices(choices,weights=[x.get('weight',1) for x in choices],k=1)[0]
        history.append(chosen['text'])
        return chosen

    @staticmethod
    def _reaction(chosen,priority,now):
        duration=max(4.,min(9.,len(chosen['text'].split())*.30+1.2))
        return Reaction(chosen['expression'],chosen['text'],priority,now+duration,chosen.get('id',''))

    def sample(self,kind,now):
        """Explicit authoring preview; no live event, cooldown, or current-state mutation."""
        if kind not in self.rules:return None
        return self._reaction(self._choose(kind),0,now)

    def presentation(self,now,baseline='neutral'):
        if self.current and now<self.current.expires:return self.current.expression,self.current.line
        self.current=None
        return baseline,''
