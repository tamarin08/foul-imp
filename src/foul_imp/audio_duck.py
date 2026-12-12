"""Temporary gain on the Windows audio sessions that are already playing."""
from contextlib import ExitStack
import ctypes as C
from ctypes import wintypes as W
from dataclasses import dataclass
import os
from queue import Empty,Queue
import subprocess
import sys
import threading
import time
from uuid import UUID


def _guid(value):
    return (C.c_ubyte*16).from_buffer_copy(UUID(value).bytes_le)


def _call(interface,slot,result,signature,*args):
    vtable=C.cast(interface,C.POINTER(C.POINTER(C.c_void_p)))[0]
    return C.WINFUNCTYPE(result,C.c_void_p,*signature)(vtable[slot])(interface,*args)


def _check(code):
    if code<0:
        raise OSError(f'Windows audio session error 0x{code & 0xffffffff:08x}')


def _interface(stack,invoke):
    result=C.c_void_p()
    _check(invoke(C.byref(result)))
    if not result:
        raise OSError('Windows audio session is unavailable')
    stack.callback(_call,result,2,W.ULONG,())
    return result


def _query(stack,interface,iid):
    return _interface(stack,lambda out:_call(interface,0,W.LONG,(C.c_void_p,C.c_void_p),_guid(iid),out))


def _count(interface,slot):
    number=W.UINT()
    _check(_call(interface,slot,W.LONG,(C.c_void_p,),C.byref(number)))
    return number.value


def _at(stack,interface,slot,index):
    return _interface(stack,lambda out:_call(interface,slot,W.LONG,(W.UINT,C.c_void_p),index,out))


@dataclass
class Session:
    volume: C.c_void_p
    original: float
    last: float
    owned: bool=True

    def read(self):
        number=C.c_float()
        _check(_call(self.volume,4,W.LONG,(C.c_void_p,),C.byref(number)))
        return number.value

    def apply(self,factor):
        if not self.owned:
            return
        try:
            # A manual volume adjustment takes precedence over the notification.
            if abs(self.read()-self.last)>.002:
                self.owned=False
                return
            value=self.original*factor
            _check(_call(self.volume,3,W.LONG,(C.c_float,C.c_void_p),value,None))
            self.last=value
        except OSError:
            pass


def windows_sessions(stack,excluded_pid=None):
    ole=C.WinDLL('ole32')
    # An already initialized STA is usable too. Only balance initialization we own.
    init=ole.CoInitializeEx
    init.argtypes=[C.c_void_p,W.DWORD]
    status=init(None,0)
    if status>=0:
        ole.CoUninitialize.restype=None
        stack.callback(ole.CoUninitialize)
    elif status & 0xffffffff !=0x80010106:
        _check(status)
    create=ole.CoCreateInstance
    create.argtypes=[C.c_void_p,C.c_void_p,W.DWORD,C.c_void_p,C.c_void_p]
    enumerator=_interface(stack,lambda out:create(
        _guid('BCDE0395-E52F-467C-8E3D-C4579291692E'),None,1,
        _guid('A95664D2-9614-4F35-A746-DE8DB63617E6'),out))
    devices=_interface(stack,lambda out:_call(enumerator,3,W.LONG,(W.DWORD,W.DWORD,C.c_void_p),0,1,out))
    for index in range(_count(devices,3)):
        try:
            device=_at(stack,devices,4,index)
            manager=_interface(stack,lambda out:_call(device,3,W.LONG,
                (C.c_void_p,W.DWORD,C.c_void_p,C.c_void_p),
                _guid('77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F'),23,None,out))
            sessions=_interface(stack,lambda out:_call(manager,5,W.LONG,(C.c_void_p,),out))
            for i in range(_count(sessions,3)):
                try:
                    control=_at(stack,sessions,4,i)
                    if _count(control,3)!=1:
                        continue
                    pid_control=_query(stack,control,'BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D')
                    if _count(pid_control,14)==(excluded_pid or os.getpid()):
                        continue
                    volume=_query(stack,control,'87CE5498-68D6-44E5-9215-6DA47EF883D8')
                    session=Session(volume,0.,0.)
                    session.original=session.last=session.read()
                    yield session
                except OSError:
                    continue
        except OSError:
            continue


class AudioDuck:
    def __init__(self,root,enumerate_sessions=windows_sessions,clock=time.monotonic):
        self.root=root
        self.enumerate_sessions=enumerate_sessions
        self.clock=clock
        self.resources=ExitStack()
        self.sessions=[]
        self.factor=1.
        self.job=None
        self.target=1.

    def start(self):
        if not self.sessions:
            try:
                self.sessions=list(self.enumerate_sessions(self.resources))
            except OSError:
                self.resources.close()
        if not self.sessions:
            self.resources.close()
            return
        self.fade(.33)

    def fade(self,target=1.):
        if self.job is not None:
            self.root.after_cancel(self.job)
            self.job=None
        start=self.factor
        began=self.clock()
        self.target=target
        def step():
            self.job=None
            x=min(1.,max(0.,self.clock()-began))
            self.factor=start+(target-start)*x*x*(3-2*x)
            for session in self.sessions:
                session.apply(self.factor)
            if x<1.:
                self.job=self.root.after(25,step)
            elif target==1.:
                self.close()
        if self.sessions:
            step()

    def close(self):
        if self.job is not None:
            self.root.after_cancel(self.job)
            self.job=None
        for session in self.sessions:
            session.apply(1.)
        self.sessions=[]
        self.resources.close()
        self.factor=self.target=1.


class NotificationMixer:
    """A helper owns every changed level and restores them if the app exits."""
    def __init__(self,root_path):
        self.root_path=root_path
        self.process=None
        self.target=1.

    def warm(self):
        if self.process is not None and self.process.poll() is None:
            return
        args=[sys.executable]
        if not getattr(sys,'frozen',False):
            args.append(str(self.root_path/'run.py'))
        args.extend(('--notification-mixer',str(os.getpid())))
        try:
            self.process=subprocess.Popen(args,stdin=subprocess.PIPE,
                                          creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError:
            self.process=None

    def _send(self,command):
        if self.process is not None and self.process.poll() is None:
            try:
                self.process.stdin.write(command+b'\n')
                self.process.stdin.flush()
            except (OSError,ValueError):
                pass

    def start(self):
        self.warm()
        self.target=.33
        self._send(b'start')

    def fade(self):
        self.target=1.
        self._send(b'restore')

    def close(self):
        self.target=1.
        if self.process is not None:
            self._send(b'close')
            self.process.stdin.close()
            try:
                self.process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                pass
            self.process=None


def run_mixer(parent_pid):
    """Drive the fade on a single COM thread with a short-lived duck lease."""
    commands=Queue()
    def read_pipe():
        try:
            if sys.stdin is not None:
                for line in sys.stdin.buffer:
                    commands.put(line.strip())
            else:
                import msvcrt
                handle=C.WinDLL('kernel32').GetStdHandle
                handle.argtypes=[W.DWORD]
                handle.restype=W.HANDLE
                incoming=handle(0xfffffff6)  # STD_INPUT_HANDLE
                if incoming and incoming!=C.c_void_p(-1).value:
                    with os.fdopen(msvcrt.open_osfhandle(incoming,os.O_RDONLY|os.O_BINARY),'rb') as pipe:
                        for line in pipe:
                            commands.put(line.strip())
        finally:
            commands.put(b'close')
    threading.Thread(target=read_pipe,daemon=True).start()

    class Timer:
        callback=None
        def after(self,delay,callback):
            self.callback=callback
            return callback
        def after_cancel(self,callback):
            self.callback=None

    timer=Timer()
    duck=AudioDuck(timer,lambda stack:windows_sessions(stack,parent_pid))
    lease=float('inf')
    try:
        while True:
            try:
                command=commands.get(timeout=.025 if timer.callback else .20)
            except Empty:
                if time.monotonic()>=lease:
                    lease=float('inf')
                    duck.fade()
                elif timer.callback:
                    timer.callback()
                continue
            if command==b'close':
                return
            if command==b'start':
                lease=time.monotonic()+50
                duck.start()
            elif command==b'restore':
                lease=float('inf')
                duck.fade()
    finally:
        duck.close()
