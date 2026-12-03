"""Authored imp dialogue: petty malice, profanity, no claims of actual sabotage."""
import json
from pathlib import Path

LINES={
'startup':[
"Oh, good. You're here. I was running out of things to judge.",
"Nice desk. Very 'the suspect was found here.'",
"I'm awake. There goes the fucking neighborhood.",
"You look busy. I'll take that personally."],
'complete':[
"One task. You want a fucking parade? Fine. I'll spit confetti.",
"Done? Shit. I had a whole insult prepared.",
"Look at you, briefly defeating your own attention span.",
"Another task dead. I'd send flowers, but I ate the florist."],
'last_complete':[
"Nothing left? Get out of here before I invent a fucking chore.",
"You're free. Disgusting. I hope your chair makes that noise again.",
"All done. Now I have to find something else wrong with you.",
"Go enjoy yourself. I'll practice looking abandoned. Little tremble. Big eyes. Bastard."],
'idle_proud':[
"I've been judging your desk. The jury wants the death penalty for that cable.",
"You're my favorite human. Low fucking bar, but still.",
"Click harder. Maybe you'll squeeze a useful thought out of one of us.",
"I want a little throne. Upholster it with the excuses you keep making."],
'idle_peeved':[
"Still there? Blink twice if you're waiting for the task to do itself.",
"Your attention span owes me child support. Little bastard keeps running off.",
"I'm charging rent for idle brain cells. You owe me a fucking mansion.",
"I'd haunt you properly, but apparently this counts as enrichment."],
'idle_furious':[
"Finish something. I'm bored enough to start naming your dust.",
"You're staring at me like I'm the problem. Adorable little defense mechanism.",
"I have eight imaginary teeth and zero fucking patience. Pick a task.",
"Go on. Another distraction. Feed the little bastard in your skull."],
'squish_outraged':[
"Get your fucking cursor off my organs!",
"Squeeze me again. I'll make a noise so embarrassing the neighbors will move.",
"That was my spleen, you desktop pervert.",
"Harder. Maybe this time you'll crush my will to complain. HA! No."],
'game_imp_win':[
"HAHA! I beat you without moving a single inch of furniture. Put THAT on your fucking resume!",
"I beat you without hands. I need a minute. This is delicious.",
"Again? Good. The humiliation was getting cold.",
"Hold still. I'm mentally framing the exact face you just made."],
'game_user_win':[
"Oh, fuck off. I was winning in a much more interesting universe.",
"Enjoy your win. I'm going to be unbearable about this for weeks.",
"You beat me. Congratulations on bullying a household appliance.",
"That trophy better fit up your ass, because I'm not displaying it."],
'size_down':[
"I AM NOT A FUCKING KEYCHAIN!",
"Smaller body. Same capacity to be a prick. Keep going.",
"Wonderful. Now my rage has to sit on my lap."],
'size_up':[
"YES! More room for my bullshit!",
"Look at the SIZE of me! Your poor fucking desktop!",
"Keep dragging. I want to be visible from the scene of the crime."]}

def rewrite(rules):
    for kind,lines in LINES.items():
        if kind not in rules:continue
        for item,text in zip(rules[kind]['lines'],lines):item['text']=text;item['weight']=3
    return rules

if __name__=='__main__':
    path=Path(__file__).resolve().parents[1]/'assets/dialogue/en.json'
    path.write_text(json.dumps(rewrite(json.loads(path.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
