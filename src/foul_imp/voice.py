"""Single cancellable offline utterance. Missing engines are text-only."""
from pathlib import Path
import json
import os
import subprocess
import threading
import time
import io
import wave
from array import array
import math
import random

PRESETS={'A':(76,193,0,2),'B':(82,205,0,3),'C':(71,184,1,1)}
VARIANTS={'A':'en-us+m3','B':'en-us+croak','C':'en-us+klatt'}
AUDITION=["Look what I made you do!", "HAHA! I'M INVINCIBLE!", "WHAT?! Already?!", "I did that on purpose.", "TIME'S UP!"]

def bundled_command(root,preset='B',volume=35,voice_seed=None):
    directory=Path(root)/'vendor/espeak-ng';path=directory/'espeak-ng.exe'
    if not path.is_file() or not (directory/'espeak-ng-data/phontab').is_file():raise ValueError('Bundled voice files are missing')
    pitch,speed,gap,_=PRESETS[preset]
    variant=VARIANTS[preset]
    if voice_seed is not None:
        rng=random.Random(voice_seed);pitch=max(60,min(95,pitch+rng.randint(-8,8)));speed=max(165,min(225,speed+rng.randint(-16,16)));gap=rng.choice((0,0,1));variant=rng.choice(tuple(VARIANTS.values()))
    return [str(path),'--path='+str(directory),'--stdin','--stdout','-v',variant,'-p',str(pitch),'-s',str(speed),'-g',str(gap),'-a',str(max(0,min(100,volume)))]

def colour_voice(raw,preset='A'):
    """Restrained CRT speaker bandwidth/grit; preserves timing and never boosts peaks."""
    fixed=normalise_wav(raw)
    with wave.open(io.BytesIO(fixed),'rb') as source:
        rate=source.getframerate();channels=source.getnchannels();pcm=array('h',source.readframes(source.getnframes()))
    last=[0.]*channels;high=[0.]*channels;low=[0.]*channels
    cutoff=1-math.exp(-2*math.pi*3300/rate);decay=math.exp(-2*math.pi*110/rate)
    result=array('h');grit={'A':1.7,'B':2.2,'C':1.3}[preset]
    for index,sample in enumerate(pcm):
        channel=index%channels;value=sample/32768
        high[channel]=decay*(high[channel]+value-last[channel]);last[channel]=value
        low[channel]+=cutoff*(high[channel]-low[channel])
        tremolo=.97+.03*math.sin(2*math.pi*31*(index//channels)/rate)
        result.append(round(32767*math.tanh(low[channel]*grit)/grit*tremolo))
    peak=max((abs(x) for x in result),default=0);original=max((abs(x) for x in pcm),default=0)
    gain=min(1,min(original,27852)/max(1,peak))
    result=array('h',(round(x*gain) for x in result))
    output=io.BytesIO()
    with wave.open(output,'wb') as target:
        target.setnchannels(channels);target.setsampwidth(2);target.setframerate(rate);target.writeframes(result.tobytes())
    return output.getvalue()

def normalise_wav(raw):
    """Replace eSpeak's streaming length placeholders with actual PCM lengths."""
    with wave.open(io.BytesIO(raw),'rb') as source:
        channels=source.getnchannels();width=source.getsampwidth();rate=source.getframerate()
        if channels not in (1,2) or width!=2 or not 8000<=rate<=96000:raise ValueError('Unexpected speech audio')
        pcm=source.readframes(len(raw))
    if not pcm or len(pcm)%(channels*width):raise ValueError('Empty speech audio')
    output=io.BytesIO()
    with wave.open(output,'wb') as target:
        target.setnchannels(channels);target.setsampwidth(width);target.setframerate(rate);target.writeframes(pcm)
    return output.getvalue()


class Voice:
    def __init__(self,root,settings,identity=None):
        self.identity=identity
        self.root=root;self.settings=settings;self.process=None
        self.lock=threading.RLock();self.generation=0;self.last=-100.0
        self.priority=-1;self.status='Speech off — subtitles remain available'
        self.cancel=threading.Event()
        self._speaking=False

    @property
    def is_speaking(self):
        with self.lock:return self._speaking

    def stop(self):
        with self.lock:
            self.generation+=1
            self.cancel.set()
            self._speaking=False
            if self.process and self.process.poll() is None:self.process.terminate()
            self.process=None;self.priority=-1

    def speak(self,text,priority=40,audition=False,delay=0.,ready=None,voice_seed=None):
        if not self.settings.sound and not audition:return
        now=time.monotonic()
        with self.lock:
            busy=self.priority>=0
            if not audition and ((now-self.last<8 and not (busy and priority>self.priority)) or (busy and priority<=self.priority)):return
            self.stop();self.priority=priority;generation=self.generation;self.last=now
            self.cancel=threading.Event();cancel=self.cancel
        # Queue size is zero: stale speech is dropped, high priority can replace it.
        threading.Thread(target=self._play,args=(str(text)[:400],generation,audition,delay,cancel,ready,voice_seed if voice_seed is not None else getattr(self.identity,'voice_seed',None)),daemon=True).start()

    def _play(self,text,generation,audition,delay,cancel,ready,voice_seed=None):
        try:
            deadline=time.monotonic()+3.
            while ready is not None and not ready.wait(.03):
                if cancel.is_set():return
                if time.monotonic()>=deadline:break
            if cancel.wait(max(0,min(2.,delay))):return
            s=self.settings;pitch,speed,gap,rate=PRESETS[s.voice_preset]
            if s.voice_engine=='bundled':
                args=bundled_command(self.root,s.voice_preset,s.volume,voice_seed);input_bytes=text.encode('utf-8')
            elif s.voice_engine=='espeak':
                path=Path(s.espeak_path)
                if not path.is_absolute() or not path.is_file():raise ValueError('Choose an installed eSpeak NG executable')
                args=[str(path),'--stdin','--stdout','-p',str(pitch),'-s',str(speed),'-g',str(gap),'-a',str(min(100,s.volume))]
                input_bytes=text.encode('utf-8')
            else:
                # Static source, data on stdin. No execution-policy change or text interpolation.
                args=['powershell.exe','-NoProfile','-NonInteractive','-Command',(self.root/'tools/speak.ps1').read_text(encoding='utf-8')]
                input_bytes=json.dumps({'text':text,'rate':rate,'volume':s.volume}).encode('utf-8')
            with self.lock:
                if generation!=self.generation:return
                proc=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
                self.process=proc
                if s.voice_engine=='windows':self._speaking=True
            try:
                out,err=proc.communicate(input_bytes,timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill();proc.communicate();raise ValueError('Speech engine timed out')
            with self.lock:
                if generation!=self.generation:return
                if proc.returncode:raise ValueError('Speech engine unavailable. Subtitles are active.')
                if s.voice_engine in {'espeak','bundled'}:
                    if len(out)>8*1024*1024 or not out.startswith(b'RIFF'):raise ValueError('Invalid speech output')
                    # Async playback permits immediate stop without holding the lock.
                    # SND_MEMORY cannot be asynchronous: own a bounded temporary WAV.
                    import tempfile
                    out=colour_voice(out,s.voice_preset) if s.tv_voice else normalise_wav(out)
                    fd,name=tempfile.mkstemp(prefix='foul-imp-',suffix='.wav')
                    with os.fdopen(fd,'wb') as f:f.write(out)
                    self.status='Bundled eSpeak NG — '+s.voice_preset if s.voice_engine=='bundled' else 'External eSpeak NG'
                else:
                    name=None;self.status='Windows voice — cadence only; pitch control unavailable'
            if name:
                try:
                    # A separate PowerShell audio player keeps cancellation scoped to our process.
                    script="$p=New-Object System.Media.SoundPlayer; $p.SoundLocation=[Console]::In.ReadToEnd(); $p.PlaySync(); $p.Dispose()"
                    with self.lock:
                        if generation!=self.generation:return
                        player=subprocess.Popen(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
                        self.process=player
                        self._speaking=True
                    try:player.communicate(name.encode('utf-8'),timeout=20)
                    except subprocess.TimeoutExpired:player.kill();player.communicate()
                finally:
                    try:os.unlink(name)
                    except OSError:pass
        except (OSError,ValueError,wave.Error,EOFError) as exc:
            with self.lock:
                if generation==self.generation:self.status=str(exc)
        finally:
            with self.lock:
                if generation==self.generation:self.priority=-1;self.process=None;self._speaking=False
