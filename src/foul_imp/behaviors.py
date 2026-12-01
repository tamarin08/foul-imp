"""Quiet pet gestures and occasional invitations, gated around real obligations."""
from dataclasses import dataclass
import math
import random

def mood_label(satisfaction):
    return 'insufferably pleased' if satisfaction>=70 else 'irritable' if satisfaction>=40 else 'furious'

def mood_expression(satisfaction):
    return 'smug' if satisfaction>=70 else 'peeved' if satisfaction>=40 else 'frustrated'


def talk_pose(elapsed,expression='neutral'):
    # Speaker-like flutter, not a flashing effect or a fabricated mouth sprite.
    syllable=.5+.5*math.sin(elapsed*2*math.pi*3.1)
    texture=.65+.35*math.sin(elapsed*2*math.pi*5.3)**2
    amount=syllable*texture
    if expression=='gloating':return (1-.012*amount,1+.028*amount)
    if expression=='jovial':
        bounce=math.sin(elapsed*math.pi*4)**2
        return (1+.014*bounce,1-.022*bounce)
    if expression=='smug':
        pride=.5+.5*math.sin(elapsed*math.pi*1.3)
        return (1-.009*pride,1+.018*pride)
    if expression=='peeved':return (1+.018*amount,1-.015*amount)
    if expression=='frustrated':return (1+.009*math.sin(elapsed*math.pi*15),1-.023*amount)
    if expression=='disappointed':
        sigh=.5+.5*math.sin(elapsed*math.pi*.9)
        return (1+.005*sigh,1-.012*sigh)
    if expression=='questioning':return (1-.008*amount,1+.022*amount)
    if expression=='sobbing':return (1+.007*math.sin(elapsed*math.pi*7),1-.015*syllable)
    if expression=='at_a_loss':
        stutter=max(0,math.sin(elapsed*math.pi*2.2))**4
        return (1+.014*stutter,1-.009*stutter)
    return (1+.009*amount,1+.020*amount)


def gesture_pose(kind,elapsed):
    if kind=='stretch':return (1-.022*math.sin(min(1,elapsed/2)*math.pi),1+.03*math.sin(min(1,elapsed/2)*math.pi))
    if kind=='yawn':return (1+.018*math.sin(min(1,elapsed/2)*math.pi),1-.025*math.sin(min(1,elapsed/2)*math.pi))
    if kind=='nuzzle':return (1+.012*math.sin(elapsed*7)*math.exp(-elapsed),1+.008*math.sin(elapsed*4))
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
        self.next_gesture=now+self.rng.uniform(30,60)
        self.next_challenge=now+interval*60
        self.next_chatter=now+self.rng.uniform(180,360)

    def defer_challenge(self,now,minutes):self.next_challenge=now+minutes*60

    def tick(self,now,*,awake,paused,rest_hours,focus,obligations,leisure,busy,enabled=True,invites=True,interval=30,chatter=True):
        events=[];resting=not awake or paused or rest_hours
        if resting!=self.resting:
            self.resting=resting
            if not resting:self.defer_challenge(now,interval);self.next_chatter=now+self.rng.uniform(180,360)
            if enabled:events.append(PetEvent('doze' if resting else 'wake','neutral' if resting else 'questioning'))
        if resting:
            self.next_gesture=max(self.next_gesture,now+30)
            return events
        if busy:return events
        if enabled and now>=self.next_gesture:
            self.next_gesture=now+self.rng.uniform(45,90)
            if not focus or leisure:events.append(PetEvent(self.rng.choice(['inspect','preen','stretch','yawn']),self.rng.choice(['questioning','smug'])))
        # The Imp does not propose distractions during an unfinished focus obligation.
        if invites and now>=self.next_challenge and (not focus or leisure) and (not obligations or leisure):
            events.append(PetEvent('challenge','smug'));self.defer_challenge(now,interval)
        elif chatter and now>=self.next_chatter and (not focus or leisure):
            events.append(PetEvent('chatter'));self.next_chatter=now+self.rng.uniform(180,360)
        return events
