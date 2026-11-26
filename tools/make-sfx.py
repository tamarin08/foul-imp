"""Deterministic original sound design; no samples, downloads or third-party music."""
from array import array
import hashlib
import json
import math
from pathlib import Path
import random
import wave

RATE=48000
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/audio/sfx'


def midi(number):return 440*2**((number-69)/12)


def render(name,duration,notes,sweep=None,noise=0.):
    rng=random.Random(name);frames=[];previous_noise=0.
    for i in range(round(duration*RATE)):
        t=i/RATE;left=right=0.
        for start,length,pitch,amplitude,kind,pan in notes:
            local=t-start
            if not 0<=local<length:continue
            attack=min(1,local/.006);release=min(1,(length-local)/.04)
            env=attack*release*math.exp(-local/(length*.65))
            phase=2*math.pi*midi(pitch)*local
            if kind=='brass':value=(math.sin(phase)+.34*math.sin(phase*2)+.13*math.sin(phase*3))*env
            elif kind=='bell':value=(math.sin(phase)+.3*math.sin(phase*2.76)*math.exp(-local*12))*env
            elif kind=='organ':value=(math.sin(phase)+.25*math.sin(phase*2)+.2*math.sin(phase*4))*env
            else:value=math.sin(phase)*env
            left+=value*amplitude*math.sqrt((1-pan)/2);right+=value*amplitude*math.sqrt((1+pan)/2)
        if sweep:
            start,length,f0,f1,amount=sweep;local=t-start
            if 0<=local<length:
                phase=2*math.pi*(f0*local+(f1-f0)*local*local/(2*length))
                value=math.sin(phase)*amount*math.sin(math.pi*local/length)**2
                left+=value*.71;right+=value*.71
        # A filtered, very short relay/tube tick. Never a full-scale burst of static.
        sample=rng.uniform(-1,1);previous_noise=.82*previous_noise+.18*sample
        tick=previous_noise*noise*math.exp(-t*45)*min(1,t/.003)
        edge=min(1,t/.006,(duration-t)/.025)
        frames.append((math.tanh(left+tick)*edge,math.tanh(right+tick)*edge))
    # Remove DC, retain a gentle -6.5 dBFS ceiling, and leave the player headroom.
    means=[sum(f[c] for f in frames)/len(frames) for c in (0,1)]
    peak=max(abs(f[c]-means[c]) for f in frames for c in (0,1)) or 1
    gain=min(1,.47/peak);pcm=array('h')
    for i,frame in enumerate(frames):
        fade=min(1,i/(RATE*.006),(len(frames)-1-i)/(RATE*.025))
        for c in (0,1):pcm.append(round((frame[c]-means[c])*gain*max(0,fade)*32767))
    path=OUT/f'{name}.wav'
    with wave.open(str(path),'wb') as stream:
        stream.setnchannels(2);stream.setsampwidth(2);stream.setframerate(RATE);stream.writeframes(pcm.tobytes())
    return {'file':f'{name}.wav','seconds':round(len(frames)/RATE,4),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'peak':max(abs(x) for x in pcm)/32768}


def n(start,length,pitch,amp=.3,kind='brass',pan=0.):return (start,length,pitch,amp,kind,pan)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    definitions={
        'power_on':(.70,[n(.03,.23,48,.22,'organ'),n(.14,.32,60,.25,'bell'),n(.28,.34,67,.18,'bell',.15)],(.02,.25,150,1100,.10),.35),
        'complete':(.73,[n(.01,.15,60,.28),n(.14,.15,64,.28),n(.27,.35,67,.34),n(.27,.35,48,.18,'organ')],None,.1),
        'last_complete':(.82,[n(.01,.25,55,.22,'brass'),n(.20,.25,54,.25,'brass'),n(.39,.32,48,.29,'brass')],None,0.),
        'denied':(.72,[n(.02,.22,48,.31,'organ'),n(.11,.22,51,.23,'organ'),n(.24,.28,54,.30,'organ'),n(.42,.23,51,.25,'organ')],(.01,.12,650,160,.11),.10),
        'squish':(.43,[n(.12,.20,61,.14,'bell')],(.0,.39,190,530,.32),.03),
        'focus_start':(.55,[n(.03,.25,43,.25,'organ'),n(.13,.26,55,.20,'bell')],(.0,.2,900,260,.12),.38),
        'focus_finished':(.86,[n(.01,.71,62,.31,'bell'),n(.08,.52,50,.17,'organ')],None,.05),
        'break_redeemed':(.58,[n(.01,.19,64,.22),n(.14,.19,62,.25),n(.28,.23,59,.26)],None,0.),
        'break_expired':(.66,[n(.02,.14,67,.22,'bell'),n(.21,.14,63,.22,'bell'),n(.40,.16,60,.27,'bell')],None,.05),
        'deadline':(.61,[n(.01,.45,46,.28,'organ'),n(.06,.34,47,.11,'organ')],(.0,.18,470,165,.10),.08),
        'error':(.39,[n(.01,.15,61,.26,'organ'),n(.16,.17,54,.23,'organ')],None,.16),
        'dial':(.13,[n(.01,.08,72,.12,'bell')],None,.55),
    }
    manifest={'schema_version':1,'license':'CC0-1.0','provenance':'Original procedural synthesis by tools/make-sfx.py; no third-party samples','sample_rate':RATE,'effects':{}}
    for name,(duration,notes,sweep,noise) in definitions.items():manifest['effects'][name]=render(name,duration,notes,sweep,noise)
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    print(f'Created {len(definitions)} original 48 kHz stereo PCM effects, with short envelopes and bounded peaks.')


if __name__=='__main__':main()
