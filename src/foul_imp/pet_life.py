"""Gentle pet care, separate from task satisfaction and access rules."""
from dataclasses import dataclass

@dataclass
class PetLife:
    bond: int=10
    energy: float=75.
    care_count: int=0

    def validate(self):
        if type(self.bond) is not int or not 0<=self.bond<=100:raise ValueError('Invalid pet bond')
        if type(self.energy) not in (float,int) or not 0<=self.energy<=100:raise ValueError('Invalid pet energy')
        if type(self.care_count) is not int or not 0<=self.care_count<=1000000:raise ValueError('Invalid pet care count')

class PetCare:
    def __init__(self,state):self.state=state;self.cooldowns={}
    def care(self,kind,now):
        if kind not in {'scratch','snack','play'}:raise ValueError('Unknown pet interaction')
        if now<self.cooldowns.get(kind,0):return False
        self.cooldowns[kind]=now+30
        pet=self.state;pet.care_count+=1;pet.bond=min(100,pet.bond+1)
        pet.energy=min(100,max(0,pet.energy+{'scratch':2,'snack':10,'play':-6}[kind]))
        return True
    def tick(self,seconds,resting):
        if not 0<seconds<=5:return
        self.state.energy=min(100,max(0,self.state.energy+seconds*(.025 if resting else -.004)))

def disposition(pet):return 'sleepy' if pet.energy<30 else 'settled' if pet.bond>=35 else 'curious'
