"""Pinned, optional Windows voice pack. Synthesis runs offline."""
from hashlib import sha256
from array import array
import ctypes as C
import io
import os
from pathlib import Path, PurePosixPath
import shutil
import tarfile
from tempfile import TemporaryDirectory
import threading
from urllib.request import Request, urlopen
import wave

BASE='https://github.com/k2-fsa/sherpa-onnx/releases/download/'
RUNTIME='sherpa-onnx-v1.12.23-win-x64-shared-MT-Release'
MODEL='kokoro-int8-multi-lang-v1_0'
ARCHIVES=(
    ('v1.12.23',RUNTIME,21936282,'a7be791583eed50470b6ddfa1ce41762bda7d7084094bb8d0c3ab49a1157da6d'),
    ('tts-models',MODEL,132353410,'72c347230107ef8a31098ec4d468a605244beef5f1ed00db97efa13518800653'),
)
MODEL_FILE='model.int8.onnx'


def voice_pack_path():
    return Path(os.environ.get('LOCALAPPDATA',Path.home()))/'FoulImpVoice'/f'{MODEL}-sherpa-1.12.23'


def pack_ready(directory):
    return ((directory/'bin/sherpa-onnx-c-api.dll').is_file() and
            (directory/'model'/MODEL_FILE).is_file() and (directory/'model/voices.bin').is_file())


def verified_archive(release,name,size,expected,target,archives=None):
    digest=sha256()
    source=(archives/f'{name}.tar.bz2').open('rb') if archives else urlopen(
        Request(f'{BASE}{release}/{name}.tar.bz2',headers={'User-Agent':'FoulImp/VoicePack'}),timeout=25)
    total=0
    with source,target.open('wb') as output:
        while chunk:=source.read(1024*1024):
            total+=len(chunk)
            if total>size:raise ValueError('Voice download exceeded its expected size.')
            digest.update(chunk)
            output.write(chunk)
    if total!=size or digest.hexdigest()!=expected:
        raise ValueError('Voice download failed its integrity check.')


def extract_pack(archive,name,stage):
    with tarfile.open(archive,'r:bz2') as bundle:
        for member in bundle:
            path=PurePosixPath(member.name)
            if (not member.isfile() or not path.parts or path.parts[0]!=name or '..' in path.parts
                    or any('\\' in part or ':' in part for part in path.parts)):
                continue
            if name==MODEL:
                target=stage/'model'/Path(*path.parts[1:])
            elif path.name.endswith('.dll') or path.name=='sherpa-onnx-offline-tts.exe':
                target=stage/'bin'/path.name
                if target.exists():continue
            else:
                continue
            target.parent.mkdir(parents=True,exist_ok=True)
            with bundle.extractfile(member) as source,target.open('wb') as output:
                shutil.copyfileobj(source,output)


def install_pack(directory=None,*,archives=None):
    directory=directory or voice_pack_path()
    if pack_ready(directory):return
    directory.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix='ImpVoice-',dir=directory.parent) as temp:
        working=Path(temp)
        stage=working/'voice'
        for release,name,size,digest in ARCHIVES:
            archive=working/'download.tar.bz2'
            verified_archive(release,name,size,digest,archive,archives)
            extract_pack(archive,name,stage)
            archive.unlink()
        if not pack_ready(stage):raise OSError('The voice archive is missing required files.')
        try:
            stage.rename(directory)
        except OSError:
            if not pack_ready(directory):raise


# These layouts match the pinned sherpa-onnx v1.12.23 C API.
P=C.c_char_p
F=C.c_float
I=C.c_int32


class Vits(C.Structure):
    _fields_=[('model',P),('lexicon',P),('tokens',P),('data',P),
              ('noise',F),('noise_w',F),('length',F),('dictionary',P)]


class Matcha(C.Structure):
    _fields_=[('acoustic',P),('vocoder',P),('lexicon',P),('tokens',P),('data',P),
              ('noise',F),('length',F),('dictionary',P)]


class Kokoro(C.Structure):
    _fields_=[('model',P),('voices',P),('tokens',P),('data',P),
              ('length',F),('dictionary',P),('lexicon',P),('language',P)]


class Kitten(C.Structure):
    _fields_=[('model',P),('voices',P),('tokens',P),('data',P),('length',F)]


class ZipVoice(C.Structure):
    _fields_=[('tokens',P),('encoder',P),('decoder',P),('vocoder',P),('data',P),('lexicon',P),
              ('feat',F),('shift',F),('rms',F),('guidance',F)]


class ModelConfig(C.Structure):
    _fields_=[('vits',Vits),('threads',I),('debug',I),('provider',P),('matcha',Matcha),
              ('kokoro',Kokoro),('kitten',Kitten),('zipvoice',ZipVoice)]


class Config(C.Structure):
    _fields_=[('model',ModelConfig),('rules',P),('sentences',I),('rule_fars',P),('silence',F)]


class Audio(C.Structure):
    _fields_=[('samples',C.POINTER(F)),('count',I),('rate',I)]


Callback=C.CFUNCTYPE(I,C.POINTER(F),I)


class NeuralVoice:
    def __init__(self):
        self.lock=threading.Lock()
        self.handle=None

    def load(self,directory):
        if self.handle:return
        with os.add_dll_directory(str(directory/'bin')):
            self.api=C.CDLL(str(directory/'bin/sherpa-onnx-c-api.dll'))
        self.create=self.api.SherpaOnnxCreateOfflineTts
        self.create.argtypes=[C.POINTER(Config)]
        self.create.restype=C.c_void_p
        self.generate=self.api.SherpaOnnxOfflineTtsGenerateWithCallback
        self.generate.argtypes=[C.c_void_p,P,I,F,Callback]
        self.generate.restype=C.POINTER(Audio)
        self.destroy_audio=self.api.SherpaOnnxDestroyOfflineTtsGeneratedAudio
        self.destroy_audio.argtypes=[C.POINTER(Audio)]
        self.destroy_audio.restype=None
        model=directory/'model'
        def path(name):return str(model/name).encode('utf-8')
        config=Config()
        config.model.threads=min(4,max(1,(os.cpu_count() or 2)//2))
        config.model.provider=b'cpu'
        config.model.kokoro=Kokoro(path(MODEL_FILE),path('voices.bin'),path('tokens.txt'),
                                  path('espeak-ng-data'),1.,None,path('lexicon-us-en.txt')+b','+path('lexicon-zh.txt'),None)
        config.sentences=1
        config.silence=.2
        self.handle=self.create(C.byref(config))
        if not self.handle:raise OSError('Could not load the Kokoro voice pack.')

    def warm(self,directory):
        with self.lock:self.load(directory)

    def speech(self,directory,text,seed,preset,expression,cancel):
        speakers=(26,25,24,27,20,21,22,23)  # British voices in Kokoro multi-lang v1.0
        speaker=speakers[(seed or 0)%len(speakers)]
        speed={'A':.98,'B':1.07,'C':.92}[preset]
        speed+= {'frustrated':.10,'jovial':.06,'gloating':.04,'sobbing':-.09,'disappointed':-.06}.get(expression,0.)
        with self.lock:
            if cancel.is_set():return b''
            self.load(directory)
            @Callback
            def keep_going(samples,count):return int(not cancel.is_set())
            result=self.generate(self.handle,text.encode('utf-8'),speaker,speed,keep_going)
            if not result:raise ValueError('Kokoro did not generate speech.')
            try:
                if cancel.is_set():return b''
                audio=result.contents
                if not 0<audio.count<=4*1024*1024 or not 8000<=audio.rate<=96000:
                    raise ValueError('Unexpected neural voice output.')
                samples=array('h',(round(max(-1.,min(1.,x))*32767) for x in audio.samples[:audio.count]))
                buffer=io.BytesIO()
                with wave.open(buffer,'wb') as wav:
                    wav.setparams((1,2,audio.rate,0,'NONE','not compressed'))
                    wav.writeframes(samples.tobytes())
                return buffer.getvalue()
            finally:
                self.destroy_audio(result)
