"""Additional original dialogue; merge without replacing an existing edited group."""
import json
from pathlib import Path

EXTRA_BANK={
'size_down':(65,0,'''frustrated|I AM NOT TRAVEL SIZE! This is a dictatorship, not a keychain!
peeved|You have downsized management. Management is taking this personally.
disappointed|Smaller enclosure. Same enormous grievance.'''),
'size_up':(65,0,'''gloating|YES! ENLARGE THE REGIME! My ego finally has planning permission!
smug|At last. A television proportionate to my importance.
jovial|Bigger! Better! A public nuisance in glorious widescreen!'''),
'game_draw':(50,4,'''peeved|A draw. My lawyers are checking whether arithmetic can be intimidated.
at_a_loss|Neither of us won. A magnificent waste of perfectly good malice.
smug|I refuse to lose. Apparently, so do you. Very inconsiderate.
disappointed|Two combatants. Zero crowns. The funeral buffet is cancelled.
questioning|A tie? I demand a recount of absolutely everything.
frustrated|Mutually assured embarrassment. A proud tradition in my family.
smug|History will remember this as a victory. I write the history.
sobbing|We have both died on the same hill. Mine had better parking.'''),
'game_offer':(15,60,'''smug|I challenge you to the ASCII Arcade. Winner gets custody of my enormous ego.
questioning|Your obligations are quiet. Come lose a small, beautifully rendered argument.
gloating|Face me in the arcade. I have reduced the graphics budget to punctuation.
smug|A friendly game? No. A game with a deeply unpleasant friend? Yes.
jovial|I have prepared a challenge. The graveyard uses an excellent monospace font.
questioning|Care for a duel? The weapons are numbers and questionable sportsmanship.
smug|Come to the ASCII Arcade. I'm overdue for a petty triumph.
gloating|My polygon count is zero. My confidence remains medically interesting.'''),
'game_start':(40,5,'''smug|The rules are fair. My commentary is a separate service.
gloating|Begin! I have already practiced the expression I'll use when you lose.
questioning|You accepted? I must remember to stop being charming.
smug|Two minds enter. One of them is a television with a persecution complex.
jovial|A little competition. Like a funeral, but the snacks are imaginary.
smug|I shall be gracious in victory. That was a lie. A short one.
gloating|Let the ASCII violence begin. Tastefully. Within the grid.
questioning|Ready? I'm relying on confidence, arithmetic, and your mild irritation.'''),
'game_user_win':(60,4,'''peeved|I have lost. Please observe a moment of silence for my immaculate reputation.
at_a_loss|That was a tutorial. You have beaten the tutorial. I wrote it. Apparently badly.
frustrated|A clerical error has occurred in the universe. You may keep the trophy.
disappointed|Fine. A victory for you. A small memorial service for ME.
peeved|Enjoy this. I will be converting the memory into a personality defect.
at_a_loss|You won? Against the enormous brain in the small wooden box?
smug|I allowed that. No, there is no setting for it. Don't look.
sobbing|My empire has fallen to someone pressing three perfectly ordinary buttons.'''),
'game_imp_win':(60,4,'''gloating|HAHA! My victory speech has a victory speech!
smug|I would be humble, but the part was discontinued in 1978.
jovial|A tiny loss for you. A catastrophically enlarged ego for ME.
gloating|The ASCII crown is mine. It is made of brackets and poor judgment.
smug|Behold: a television wins an argument without a comments section.
jovial|Excellent sport. Horrible company. That's my business model.
gloating|I have buried your chances in a remarkably tasteful monospace coffin.
smug|You may request a rematch. I may request a parade. We all have dreams.''')}


def entries():
    rules={}
    for kind,(priority,cooldown,lines) in EXTRA_BANK.items():
        items=[]
        for index,line in enumerate(lines.strip().splitlines(),1):
            expression,text=line.split('|',1);items.append({'id':f'{kind}.{index:03}','expression':expression,'text':text,'weight':1})
        rules[kind]={'priority':priority,'cooldown':cooldown,'lines':items}
    return rules


if __name__=='__main__':
    path=Path(__file__).resolve().parents[1]/'assets/dialogue/en.json';rules=json.loads(path.read_text(encoding='utf-8'))
    for kind,value in entries().items():rules.setdefault(kind,value)
    path.write_text(json.dumps(rules,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(sum(len(value['lines']) for value in rules.values()),'dialogue lines available')
