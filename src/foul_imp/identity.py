"""A local pet identity, independent from task rewards and mood."""
from dataclasses import dataclass,field
import random
import uuid

TUTORIAL_STEPS=7

FIRST=('Mold','Grim','Fester','Gloom','Snag','Murk','Soot','Grub','Vex','Rot','Bog','Spite','Nib','Crumb','Hex','Worm')
LAST=('wick','bert','snout','gob','mire','wump','fang','lington','whistle','belly','sworth','nibble','grin','boil','muffin','bucket')

def generate_name(rng=None):
    rng=rng or random.SystemRandom()
    return rng.choice(FIRST)+rng.choice(LAST)

def validate_name(value):
    if not isinstance(value,str):raise ValueError('Give your imp a name')
    value=value.strip()
    if not 1<=len(value)<=32 or any(not (c.isalpha() or c in " '-") for c in value):raise ValueError('Use 1–32 letters, spaces, apostrophes or hyphens')
    return value

@dataclass
class ImpIdentity:
    id: str=field(default_factory=lambda:str(uuid.uuid4()))
    name: str=field(default_factory=generate_name)
    voice_seed: int=field(default_factory=lambda:random.SystemRandom().randrange(1,2147483647))
    adopted: bool=False
    tutorial_step: int=0

    def validate(self):
        if type(self.voice_seed) is not int or not 1<=self.voice_seed<2147483647:raise ValueError('Invalid pet voice')
        if not isinstance(self.id,str) or str(uuid.UUID(self.id))!=self.id:raise ValueError('Invalid pet identity')
        if validate_name(self.name)!=self.name:raise ValueError('Invalid pet name')
        if type(self.adopted) is not bool or type(self.tutorial_step) is not int or not 0<=self.tutorial_step<=TUTORIAL_STEPS:raise ValueError('Invalid tutorial progress')
