"""Cancellable, per-utterance Windows PCM playback; independent of SFX."""
import ctypes as C
from ctypes import wintypes as W
import io,wave,time

class Format(C.Structure):
    _fields_=[('tag',W.WORD),('channels',W.WORD),('rate',W.DWORD),('bytes_per_second',W.DWORD),('align',W.WORD),('bits',W.WORD),('extra',W.WORD)]

class Header(C.Structure):
    _fields_=[('data',C.c_void_p),('length',W.DWORD),('recorded',W.DWORD),('user',C.c_size_t),('flags',W.DWORD),('loops',W.DWORD),('next',C.c_void_p),('reserved',C.c_size_t)]

def play_pcm(raw,cancel,on_start=lambda:None,api=None):
    if cancel.is_set():return
    with wave.open(io.BytesIO(raw),'rb') as source:
        channels=source.getnchannels();rate=source.getframerate();width=source.getsampwidth();data=source.readframes(len(raw))
    if width!=2 or channels not in (1,2) or not data:raise ValueError('Invalid voice PCM')
    if api is None:
        api=C.WinDLL('winmm')
        api.waveOutOpen.argtypes=[C.POINTER(C.c_void_p),W.UINT,C.POINTER(Format),C.c_size_t,C.c_size_t,W.DWORD]
        for name in ('waveOutPrepareHeader','waveOutWrite','waveOutUnprepareHeader'):
            getattr(api,name).argtypes=[C.c_void_p,C.POINTER(Header),W.UINT]
        api.waveOutReset.argtypes=[C.c_void_p];api.waveOutClose.argtypes=[C.c_void_p]
    handle=C.c_void_p();fmt=Format(1,channels,rate,rate*channels*width,channels*width,16,0)
    def check(code):
        if code:raise OSError(f'Voice playback device error {code}')
    check(api.waveOutOpen(C.byref(handle),0xffffffff,C.byref(fmt),0,0,0))
    memory=C.create_string_buffer(data);header=Header(C.cast(memory,C.c_void_p),len(data),0,0,0,0,None,0);prepared=False
    try:
        check(api.waveOutPrepareHeader(handle,C.byref(header),C.sizeof(header)));prepared=True
        if cancel.is_set():return
        check(api.waveOutWrite(handle,C.byref(header),C.sizeof(header)));on_start()
        deadline=time.monotonic()+len(data)/(rate*channels*width)+2
        while not header.flags&1:
            if cancel.wait(.02):break
            if time.monotonic()>deadline:raise OSError('Voice playback timed out')
    finally:
        api.waveOutReset(handle)
        if prepared:api.waveOutUnprepareHeader(handle,C.byref(header),C.sizeof(header))
        api.waveOutClose(handle)
