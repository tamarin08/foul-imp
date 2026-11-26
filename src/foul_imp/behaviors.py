"""Quiet pet gestures and occasional invitations, gated around real obligations."""
from dataclasses import dataclass
import math
import random


def talk_pose(elapsed):
    # Speaker-like flutter, not a flashing effect or a fabricated mouth sprite.
    syllable=.5+.5*math.sin(elapsed*2*math.pi*3.1)
    texture=.65+.35*math.sin(elapsed*2*math.pi*5.3)**2
    amount=syllable*texture
    return (1+.009*amount,1+.020*amount)


def gesture_pose(kind,elapsed):
    if kind=='tippy':return (1-.055*min(1,elapsed*3),1+.10*min(1,elapsed*3)+.008*math.sin(elapsed*4))
    if kind=='boast':
        pulse=math.sin(elapsed*math.pi*3)*math.exp(-elapsed*1.3)
        return (1-.020*pulse,1+.035*pulse)
    if kind=='sulk':return (1.005,1-.025*math.sin(min(elapsed,2)/2*math.pi))
    return (1+.007*math.sin(elapsed*2),1+.010*math.sin(elapsed*3))


@dataclass(frozen=True)
class PetEvent:
    kind: str
    expression: str='neutral'


class BehaviorScheduler:
    def __init__(self,now,rng=None,interval=30):
        self.rng=rng or random.Random();self.resting=False
        self.next_gesture=now+self.rng.uniform(60,120)
        self.next_challenge=now+interval*60

    def defer_challenge(self,now,minutes):self.next_challenge=now+minutes*60

    def tick(self,now,*,awake,paused,rest_hours,focus,obligations,leisure,busy,enabled=True,invites=True,interval=30):
        events=[];resting=not awake or paused or rest_hours
        if resting!=self.resting:
            self.resting=resting
            if not resting:self.defer_challenge(now,interval)
            if enabled:events.append(PetEvent('doze' if resting else 'wake','neutral' if resting else 'questioning'))
        if resting:
            self.next_gesture=max(self.next_gesture,now+30)
            return events
        if busy:return events
        if enabled and now>=self.next_gesture:
            self.next_gesture=now+self.rng.uniform(90,180)
            if not focus or leisure:events.append(PetEvent(self.rng.choice(['inspect','preen']),self.rng.choice(['questioning','smug'])))
        # The Imp does not propose distractions during an unfinished focus obligation.
        if invites and now>=self.next_challenge and (not focus or leisure) and (not obligations or leisure):
            events.append(PetEvent('challenge','smug'));self.defer_challenge(now,interval)
        return events
