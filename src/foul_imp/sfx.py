"""Small original stingers, independently muted; one asynchronous output slot."""
from array import array
from collections import OrderedDict
from dataclasses import dataclass,field
import io
import json
from pathlib import Path
import tempfile
import threading
import time
import wave
import winsound
from .sound_rules import EVENT_SOUNDS

CARTOON_DEFAULTS={'power_on':'cartoon_18','complete':'cartoon_21','last_complete':'cartoon_29','denied':'cartoon_11','deadline':'cartoon_43','focus_start':'cartoon_20','focus_finished':'cartoon_22','break_redeemed':'cartoon_38','break_expired':'cartoon_23','error':'cartoon_13','dial':'cartoon_16','squish':'cartoon_15'}



@dataclass
class SoundCue:
    seconds: float
    finished: threading.Event = field(default_factory=threading.Event)


def scaled_wav(data,volume):
    """Attenuate existing PCM; never boost the original bounded master."""
    gain=max(0,min(100,volume))/100
    with wave.open(io.BytesIO(data),'rb') as source:
        if source.getsampwidth()!=2 or source.getnchannels()!=2 or source.getframerate() not in (44100,48000) or source.getnframes()>source.getframerate()*10:
            raise ValueError('Unexpected sound-effect format')
        rate=source.getframerate();samples=array('h',source.readframes(source.getnframes()))
    output=io.BytesIO()
    with wave.open(output,'wb') as target:
        target.setnchannels(2);target.setsampwidth(2);target.setframerate(rate)
        target.writeframes(array('h',(round(x*gain) for x in samples)).tobytes())
    return output.getvalue()


class SoundEffects:
    def __init__(self,root,settings):
        self.settings=settings;self.root=root/'assets/audio/sfx'
        self.manifest=json.loads((self.root/'manifest.json').read_text(encoding='utf-8'))['effects']
        cartoon=self.root/'cartoon/manifest.json'
        if cartoon.is_file():self.manifest.update(json.loads(cartoon.read_text(encoding='utf-8'))['effects'])
        self.condition=threading.Condition();self.generation=0;self.pending=None;self.closed=False
        self.last=-100.;self.cooldowns={};self.play_until=0.;self.priority=-1
        self.status='CRT and cartoon sound effects ready';self.cache=OrderedDict()
        self.current_cue=None;self.finish_timer=None
        self.temp=tempfile.TemporaryDirectory(prefix='FoulImp-sfx-',ignore_cleanup_errors=True)
        self.thread=threading.Thread(target=self._worker,daemon=True);self.thread.start()

    def play(self,event,priority=30,audition=False,duck=False):
        cue=self.cue(event,priority,audition,duck)
        return cue.seconds if cue else 0.

    def cue(self,event,priority=30,audition=False,duck=False,*,gain=1.,original=False):
        name=self.resolve(event,audition or original)
        if name not in self.manifest:return None
        if (not self.settings.sfx_enabled and not audition) or self.settings.sfx_volume==0:return None
        now=time.monotonic()
        with self.condition:
            if self.closed:return None
            if not audition and ((now-self.last<.18 and priority<=self.priority) or now<self.cooldowns.get(name,0)):return None
            if not audition and self.current_cue is not None and priority<self.priority:return None
            if not audition and now<self.play_until and priority<self.priority:return None
            self._release_cue()
            self.generation+=1;self.last=now
            self.priority=priority
            self.cooldowns[name]=now+(1.2 if event.startswith('squish') else 2.)
            volume=min(100,round(self.settings.sfx_volume*gain*(.35 if duck else 1.)))
            cue=SoundCue(self.manifest[name]['seconds']);self.current_cue=cue
            self.pending=(self.generation,name,volume,priority,cue)
            self.condition.notify()
            return cue

    def resolve(self,event,audition=False):
        name=EVENT_SOUNDS.get(event,event)
        if audition:return name
        override=self.settings.sound_overrides.get(event)
        if override=='silent':return None
        if override in self.manifest and self.manifest[override]['seconds']<=2:return override
        if self.settings.cartoon_sfx and CARTOON_DEFAULTS.get(name) in self.manifest:return CARTOON_DEFAULTS[name]
        return name

    def _release_cue(self):
        if self.finish_timer:self.finish_timer.cancel();self.finish_timer=None
        if self.current_cue:self.current_cue.finished.set();self.current_cue=None

    def _finish(self,generation,cue):
        with self.condition:
            cue.finished.set()
            if generation==self.generation:
                self.current_cue=None;self.finish_timer=None;self.play_until=0.;self.priority=-1

    def _worker(self):
        while True:
            with self.condition:
                self.condition.wait_for(lambda:self.pending is not None or self.closed)
                if self.closed:return
                generation,name,volume,priority,cue=self.pending;self.pending=None
            try:
                key=(name,volume)
                path=self.cache.get(key)
                if path is None:
                    path=Path(self.temp.name)/f'{name}-{volume}.wav'
                    path.write_bytes(scaled_wav((self.root/self.manifest[name]['file']).read_bytes(),volume))
                    self.cache[key]=path
                self.cache.move_to_end(key)
                with self.condition:
                    if generation!=self.generation or self.closed:continue
                    # Guard and native asynchronous start share the cancellation lock.
                    winsound.PlaySound(str(path),winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT)
                    self.play_until=time.monotonic()+self.manifest[name]['seconds'];self.priority=priority
                    self.finish_timer=threading.Timer(cue.seconds,self._finish,args=(generation,cue))
                    self.finish_timer.daemon=True;self.finish_timer.start()
                while len(self.cache)>24:
                    _,stale=self.cache.popitem(last=False)
                    try:stale.unlink()
                    except OSError:pass
            except (OSError,ValueError,RuntimeError,wave.Error):
                cue.finished.set();self.status='Sound effect unavailable; character and tasks remain active'

    def stop(self):
        with self.condition:
            self.generation+=1;self.pending=None;self.play_until=0.;self.priority=-1
            self._release_cue()
            winsound.PlaySound(None,0)

    def close(self):
        with self.condition:
            self.stop();self.closed=True;self.condition.notify_all()
        self.thread.join(timeout=2)
        self.temp.cleanup()
