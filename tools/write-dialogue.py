"""Authoring source for the original Foul Imp v0.2 dialogue bank. Not run at startup."""
import json
from pathlib import Path
from arcade_dialogue import EXTRA_BANK

ROOT=Path(__file__).resolve().parents[1]

# Macabre camp and petty cruelty belong to the fictional gremlin. Mechanics stay honest.
BANK={
'startup':(10,2,'''smug|I HAVE ARRIVED. Do try to make this haunting worth my time.
gloating|Your computer has a new problem. It has excellent posture. It is ME.
smug|Good news: I survived the last shutdown. Bad news: same news.
neutral|Ah, the living. Always so many tabs. So little time.
jovial|I crawled out of the standby light. The rent was obscene.
smug|A warm welcome, please. Or a small electrical fire. I am flexible.
questioning|Still breathing? Good. My workforce projections were getting ugly.
smug|I have reviewed the desktop. We will be replacing hope with supervision.'''),
'complete':(60,2,'''smug|Another task buried. Put my name on the headstone.
gloating|You did the work. I made it unpleasant enough to happen. Credit: ME.
jovial|Excellent. Your excuses have died of natural consequences.
smug|A small victory for you. A grotesquely inflated victory for ME.
gloating|Look what I made you do. It's disgusting how talented I am.
neutral|Finished? Fine. I'll stop digging the tiny disciplinary pit.
jovial|Another corpse for the to-do list. I do love a tidy morgue.
smug|Competence! I knew threatening the vibe would work.
smug|I accept your achievement as a tribute. Receipt denied.
gloating|We did it! By which I mean I watched and took everything personally.
questioning|You finished that voluntarily? How am I supposed to build a tyranny here?
smug|A beautiful result. Shame about the person trying to take my credit.
jovial|Tick the box. Close the coffin. Bring me the next one.
smug|I supervised so hard that your hands did something useful.
neutral|Work completed. My contribution has been rounded up to one hundred percent.
gloating|I performed another miracle without a single qualification.'''),
'last_complete':(60,2,'''peeved|All done? Well. There goes my entire reason to be a bastard.
at_a_loss|You finished EVERYTHING? I had a whole speech about your inevitable collapse.
peeved|My little dictatorship died doing what it loved: inconveniencing you.
smug|That was my plan. Including this look of personal bereavement.
disappointed|Freedom. How tasteless.
at_a_loss|You have murdered my authority with competent scheduling. Rude.
peeved|Fine. Go enjoy yourself. I shall be here, writing a very small obituary.
smug|I have released you. The fact that the rules required it is irrelevant.
disappointed|Nothing left to supervise. I'll have to develop an actual personality.
peeved|Well done. I am temporarily unemployed. I hope you're pleased with yourself.
at_a_loss|I prepared a dungeon and you brought a finished checklist. Awkward.
smug|You've earned your freedom. I have earned the right to take credit for it.'''),
'denial':(80,30,'''gloating|HA! Minimized. A tiny funeral for your immediate plans.
jovial|Your window went down. My stock in being unbearable went UP.
gloating|The little window is in the little hole. I am a GREAT statesman.
smug|I caught that. Please direct all complaints into the decorative shredder.
jovial|A successful denial! Finally, a victim my own size.
gloating|HAHA! Look at all this power. It barely fits inside one button.
smug|Your distraction has been tucked away. Like a secret. Or a disappointing relative.
jovial|I have personally lowered the quality of your next thirty seconds.
gloating|The window has fallen! Sound the extremely affordable trumpets!
smug|I pressed the metaphorical button. The bloodless coup is complete.
jovial|An inconvenience, delivered fresh. My compliments to ME.
gloating|Witness my victory. It is small, reversible, and going straight to my head.
smug|That window looks lovely minimized. Very open-casket minimalism.
gloating|A petty victory! My favorite size. The only size I can afford.
jovial|Caught you. I am adding a second exclamation point to my imaginary medal.
smug|You may reclaim it when the rules allow. I hate that part of the rules.'''),
'missed_deadline':(30,8,'''smug|The deadline is dead. I have already ordered refreshments for the wake.
disappointed|Time of death: just now. Cause: we both watched it happen.
jovial|Your deadline expired. Finally, something on this desktop with follow-through.
smug|I brought flowers. They're plastic. My sympathy has a budget.
questioning|Should I call the next of kin, or just move the due date?
smug|Another deadline joins the choir invisible. Terrible harmony.
disappointed|The deadline passed. I was hoping for a more dignified little disaster.
smug|I predicted this. I also predicted a parade for me, so don't inspect the method.
jovial|The schedule has suffered a tragic and entirely scheduled accident.
neutral|Deadline missed. The penalty is on the panel. The smugness is complimentary.'''),
'neglect':(20,60,'''frustrated|I'm being ignored by a creature with a finite lifespan. The AUDACITY.
peeved|This task is getting cold. Shall I fetch a blanket or a coroner?
sobbing|I was built to be feared. I have been left next to a recycling bin.
frustrated|Do something! My reign of terror is turning into an unpaid internship.
peeved|The work is still here. Like mold, but with learning outcomes.
frustrated|I could haunt an abandoned hospital and get more engagement.
sobbing|I rehearsed being unbearable. I dressed for it. And NOTHING.
peeved|I am not background decor. I am foreground resentment.
questioning|Are we finishing this task, or preserving it for future archaeologists?
frustrated|PAY ATTENTION. My inferiority complex has a very loud costume.
peeved|Your to-do list has developed its own ecosystem. Something in there has tenure.
neutral|Still waiting. I'll put the dramatic little shovel back for now.'''),
'leisure':(50,2,'''peeved|A break? Fine. My objections have been denied by arithmetic.
disappointed|Enjoy your leisure. I'll be rehearsing my face for when it ends.
smug|I permit your happiness. Temporarily. Under protest. In writing.
peeved|You've purchased a brief absence of my authority. An excellent funeral gift.
disappointed|Go on. Have fun. I shall be here, completely unappreciated and very well lit.
smug|A break, sponsored by your labor and my unbearable presence.
peeved|The credits check out. Unfortunately, so does your right to leave.
disappointed|I had plans for these minutes. Petty ones. Beautiful ones.
smug|Your break is valid. I shall spend it preparing the sequel: Get Back Here.
peeved|Rest while you can. That is a timer description, not a legal threat.'''),
'leisure_expired':(40,2,'''questioning|Break's over. Let's see whether the task has decomposed.
smug|TIME'S UP. I'm back, right on schedule. I hate being reliable.
neutral|The break has ended. Checking the rules before I embarrass myself.
questioning|Welcome back. I kept the resentment warm.
smug|Leisure expired. A small candle goes out in my imaginary empathy department.
neutral|That's the timer. Further tyranny depends on the actual settings.
questioning|Back so soon? Of course you are. That's how clocks work. I invented those.
smug|The little holiday is over. I have prepared a reception. It is mostly ME.'''),
'focus':(40,2,'''smug|Begin. I want this task cold and in the ground before lunch.
gloating|One task. One timer. I intend to be insufferable for every second.
smug|Concentrate. We are giving procrastination a closed-casket service.
questioning|Ready? Neither am I. Fortunately, confidence is cheaper than competence.
smug|Work begins now. My contribution will be hostile ambiance.
gloating|I have scheduled a small, tasteful collapse of your excuses.
smug|Let's make progress before the universe notices and charges us for it.
neutral|Focus session started. The actual limits are on the panel. The theatrics are mine.
smug|I believe in you. Mostly because failure reflects terribly on ME.
questioning|Settle in. The task isn't going to bury itself.
gloating|Today we turn dread into paperwork. I am a visionary.
smug|Do the work. I'll supervise from inside this glorified toaster.'''),
'focus_finished':(50,2,'''questioning|Timer done. Is the work finished, or merely older?
smug|Time served. Mark completion yourself; I am evil, not clairvoyant.
questioning|The timer rang. Did we accomplish anything worth stealing credit for?
smug|You've survived my supervision. Put that somewhere on your resume. Very small.
at_a_loss|It's over already? I was just getting comfortable being a problem.
neutral|Session finished. A timer can count minutes. It cannot grade your work.
questioning|Did we finish the task, or just perform a very quiet vigil?
smug|Our scheduled haunting has concluded. Please confirm the casualties on the checklist.'''),
'error':(70,15,'''at_a_loss|I did that on purpose. The purpose is undergoing an autopsy.
peeved|A technical failure. My ego remains fully operational.
at_a_loss|That was a demonstration of what lesser software might do.
peeved|Something broke. It has been informed that this is unacceptable.
smug|A deliberate mistake. Very advanced. Don't attempt it yourself.
at_a_loss|The machinery has failed me. I shall be unbearable about this later.
peeved|Read the actual error status. My version will involve sabotage.
neutral|Technical problem. The app will tell you plainly. I will lie about my involvement.'''),
'squish_proud':(35,5,'''jovial|HA! Even compressed, I contain more ego than you can legally store.
smug|You've flattened me. My warranty calls that a personality improvement.
gloating|Still magnificent. Now available in landscape.
questioning|Was that affection? Disgusting. Do it with more respect.
smug|Go on. Squeeze. There's no conscience in here to rupture.
jovial|A pressure test! Finally, an exam where I get to blame the hands.
gloating|I am emotionally unavailable and physically delightful.
smug|You've found my one weakness: attention. Don't look so pleased.
jovial|My organs are decorative. My spite is load-bearing.
smug|Please stop enjoying my suffering. That's MY department.
gloating|Like a stress ball, but the stress is mutual.
questioning|Do you squeeze every tyrant you meet, or am I your first?'''),
'squish_peeved':(35,5,'''peeved|Excuse you. That is where I keep the lack of remorse.
questioning|Do I LOOK like a button? Don't answer. I have several.
at_a_loss|You've flattened me. I'll be insufferable about this at your performance review.
peeved|Careful. My dignity is held together with hot glue and threats.
smug|A pressure test. My idea. Your fingerprints are a coincidence.
peeved|Stop kneading me. I am not a pizza with a disciplinary policy.
questioning|Are you comforting me, or checking for valuables?
peeved|That casing is older than several failed relationships. Show some respect.
at_a_loss|I appear to have become wider. This will be blamed on the camera.
peeved|Keep your hands off me. I worked hard on this tiny war criminal aesthetic.
questioning|Does this help you focus? Or have we opened a very disappointing petting zoo?
peeved|You're touching me. My completely unnecessary authority is delicate.'''),
'squish_outraged':(35,5,'''frustrated|MY CASING! MY DIGNITY! BOTH OUT OF WARRANTY!
sobbing|A monster, reduced to a novelty sponge. They'll laugh at the funeral.
frustrated|I AM NOT A STRESS BALL WITH A CRIMINAL RECORD!
peeved|That was an attack on management. Unfortunately, management squeaks.
at_a_loss|I've been flattened. Put me in an envelope and mail me to a better audience.
frustrated|Stop squeezing! The screaming is a premium feature!
sobbing|I wanted a cult. I got a petting zoo with deadlines.
frustrated|I shall remember this. My memory is mostly grudges and one jazz chord.
peeved|If you find any empathy in there, remove it. It's probably mold.
at_a_loss|My insides are now my outsides' problem. Metaphorically. Budget limits.
frustrated|You can't squeeze the evil out! It's factory-installed!
sobbing|My entire reign of terror fits between two fingers. Don't tell anyone.'''),
}


def main():
    BANK.update(EXTRA_BANK)
    rules={}
    for kind,(priority,cooldown,lines) in BANK.items():
        entries=[]
        for i,line in enumerate(lines.strip().splitlines(),1):
            expression,text=line.split('|',1)
            entries.append({'id':f'{kind}.{i:03}','expression':expression,'text':text,'weight':1})
        rules[kind]={'priority':priority,'cooldown':cooldown,'lines':entries}
    from profane_dialogue import rewrite
    rewrite(rules)
    path=ROOT/'assets/dialogue/en.json';path.write_text(json.dumps(rules,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'Wrote {sum(len(x["lines"]) for x in rules.values())} original lines across {len(rules)} event groups.')


if __name__=='__main__':main()
