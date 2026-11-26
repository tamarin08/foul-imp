"""Single cancellable offline utterance. Missing engines are text-only."""
from pathlib import Path
import json
import os
import subprocess
import threading
import time
import io
import wave

PRESETS={'A':(65,155,1,0),'B':(78,205,0,3),'C':(48,165,2,-1)}
AUDITION=["Look what I made you do!", "HAHA! I'M INVINCIBLE!", "WHAT?! Already?!", "I did that on purpose.", "TIME'S UP!"]

def bundled_command(root,preset='A',volume=35):
    directory=Path(root)/'vendor/espeak-ng';path=directory/'espeak-ng.exe'
    if not path.is_file() or not (directory/'espeak-ng-data/phontab').is_file():raise ValueError('Bundled voice files are missing')
    pitch,speed,gap,_=PRESETS[preset]
    return [str(path),'--path='+str(directory),'--stdin','--stdout','-v','en-us','-p',str(pitch),'-s',str(speed),'-g',str(gap),'-a',str(max(0,min(100,volume)))]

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
    def __init__(self,root,settings):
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

    def speak(self,text,priority=40,audition=False,delay=0.,ready=None):
        if not self.settings.sound and not audition:return
        now=time.monotonic()
        with self.lock:
            busy=self.priority>=0
            if not audition and ((now-self.last<8 and not (busy and priority>self.priority)) or (busy and priority<=self.priority)):return
            self.stop();self.priority=priority;generation=self.generation;self.last=now
            self.cancel=threading.Event();cancel=self.cancel
        # Queue size is zero: stale speech is dropped, high priority can replace it.
        threading.Thread(target=self._play,args=(str(text)[:400],generation,audition,delay,cancel,ready),daemon=True).start()

    def _play(self,text,generation,audition,delay,cancel,ready):
        try:
            deadline=time.monotonic()+3.
            while ready is not None and not ready.wait(.03):
                if cancel.is_set():return
                if time.monotonic()>=deadline:break
            if cancel.wait(max(0,min(2.,delay))):return
            s=self.settings;pitch,speed,gap,rate=PRESETS[s.voice_preset]
            if s.voice_engine=='bundled':
                args=bundled_command(self.root,s.voice_preset,s.volume);input_bytes=text.encode('utf-8')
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
                    out=normalise_wav(out)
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
