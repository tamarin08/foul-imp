"""A cancellable CRT static bed generated from noise and interference."""
from array import array
import io
import math
import random
import wave


def static_wav(seconds=60,volume=25):
    rate=12000
    rng=random.Random(1986)
    samples=array('h')
    previous=0.
    gain=min(.68,max(0.,volume/100)*1.2)*32767
    for i in range(seconds*rate):
        t=i/rate
        raw=rng.uniform(-1,1)
        hiss=(raw-previous)*.35
        previous=raw
        burst=.30+.70*(.5+.5*math.sin(14*t+2*math.sin(.7*t)))**2
        whine=math.sin(2*math.pi*(1030*t+4*math.sin(t*3)))*.095
        fade=min(1.,t/.12,(seconds-t)/.5)
        samples.append(round((hiss*burst+whine)*gain*fade))
    stream=io.BytesIO()
    with wave.open(stream,'wb') as wav:
        wav.setparams((1,2,rate,0,'NONE','not compressed'))
        wav.writeframes(samples.tobytes())
    return stream.getvalue()
