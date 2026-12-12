"""Narrow Windows adapter. No process termination or global input hooks."""
from __future__ import annotations
import ctypes as C
from ctypes import wintypes as W
from dataclasses import dataclass
import os
import time
from .core import protected,exact_path

ACTIVATION_ACK=0xF01


def pet_class_name(message_name):
    return 'FoulImpAlpha.'+message_name.rsplit('.',1)[-1]


def activate_existing(message_name,user=None):
    """Contact only the matching profile window, with a bounded reply timeout."""
    if user is None:user=C.WinDLL('user32',use_last_error=True)
    user.FindWindowW.argtypes=[W.LPCWSTR,W.LPCWSTR];user.FindWindowW.restype=W.HWND
    user.RegisterWindowMessageW.argtypes=[W.LPCWSTR];user.RegisterWindowMessageW.restype=W.UINT
    user.SendMessageTimeoutW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM,W.UINT,W.UINT,C.POINTER(C.c_size_t)]
    user.SendMessageTimeoutW.restype=C.c_ssize_t
    hwnd=user.FindWindowW(pet_class_name(message_name),None)
    if not hwnd:return False
    result=C.c_size_t()
    delivered=user.SendMessageTimeoutW(hwnd,user.RegisterWindowMessageW(message_name),0,0,0x2|0x20,800,C.byref(result))
    return bool(delivered and result.value==ACTIVATION_ACK)


def quit_existing(message_name,user=None,timeout=5.):
    """Ask the matching pet window to save and quit, never terminate its process."""
    if user is None:user=C.WinDLL('user32',use_last_error=True)
    user.FindWindowW.argtypes=[W.LPCWSTR,W.LPCWSTR];user.FindWindowW.restype=W.HWND
    user.SendMessageTimeoutW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM,W.UINT,W.UINT,C.POINTER(C.c_size_t)]
    user.SendMessageTimeoutW.restype=C.c_ssize_t
    name=pet_class_name(message_name);hwnd=user.FindWindowW(name,None)
    if not hwnd:return True
    result=C.c_size_t()
    if not user.SendMessageTimeoutW(hwnd,0x10,0,0,0x2|0x20,800,C.byref(result)):return False
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if not user.FindWindowW(name,None):return True
        time.sleep(.05)
    return False


@dataclass(frozen=True)
class Foreground:
    hwnd: int
    pid: int
    path: str
    elevated: bool


class WindowsAdapter:
    def __init__(self):
        self.available=os.name=='nt'
        self.status='Windows foreground adapter ready' if self.available else 'Windows adapter unavailable'
        self.last_action={}
        if not self.available:return
        self.user=C.WinDLL('user32',use_last_error=True)
        self.kernel=C.WinDLL('kernel32',use_last_error=True)
        self.adv=C.WinDLL('advapi32',use_last_error=True)
        self.user.GetForegroundWindow.restype=W.HWND
        self.user.GetWindowThreadProcessId.argtypes=[W.HWND,C.POINTER(W.DWORD)]
        self.user.IsWindow.argtypes=[W.HWND];self.user.IsIconic.argtypes=[W.HWND]
        self.user.ShowWindowAsync.argtypes=[W.HWND,C.c_int]
        self.kernel.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];self.kernel.OpenProcess.restype=W.HANDLE
        self.kernel.CloseHandle.argtypes=[W.HANDLE]
        self.kernel.QueryFullProcessImageNameW.argtypes=[W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)]
        self.adv.OpenProcessToken.argtypes=[W.HANDLE,W.DWORD,C.POINTER(W.HANDLE)]
        self.adv.GetTokenInformation.argtypes=[W.HANDLE,C.c_int,C.c_void_p,W.DWORD,C.POINTER(W.DWORD)]
        self.user.OpenInputDesktop.argtypes=[W.DWORD,W.BOOL,W.DWORD];self.user.OpenInputDesktop.restype=W.HANDLE
        self.user.GetUserObjectInformationW.argtypes=[W.HANDLE,C.c_int,C.c_void_p,W.DWORD,C.POINTER(W.DWORD)]
        self.user.CloseDesktop.argtypes=[W.HANDLE]
        self.kernel.GetTickCount64.restype=C.c_ulonglong

    def foreground(self):
        if not self.available:return None
        hwnd=self.user.GetForegroundWindow()
        if not hwnd:return None
        pid=W.DWORD();self.user.GetWindowThreadProcessId(hwnd,C.byref(pid))
        if not pid.value or pid.value==os.getpid():return None
        handle=self.kernel.OpenProcess(0x1000,False,pid.value)
        if not handle:return None
        try:
            length=W.DWORD(32768);buf=C.create_unicode_buffer(length.value)
            if not self.kernel.QueryFullProcessImageNameW(handle,0,buf,C.byref(length)):return None
            token=W.HANDLE()
            if not self.adv.OpenProcessToken(handle,0x8,C.byref(token)):return None
            try:
                elevated=W.DWORD();needed=W.DWORD()
                if not self.adv.GetTokenInformation(token,20,C.byref(elevated),C.sizeof(elevated),C.byref(needed)):return None
            finally:self.kernel.CloseHandle(token)
            return Foreground(int(hwnd),pid.value,buf.value,bool(elevated.value))
        finally:self.kernel.CloseHandle(handle)

    def awake(self,idle_seconds):
        if not self.available:return False
        class LastInput(C.Structure):
            _fields_=[('cbSize',W.UINT),('dwTime',W.DWORD)]
        last=LastInput();last.cbSize=C.sizeof(last)
        if not self.user.GetLastInputInfo(C.byref(last)):return False
        elapsed=(self.kernel.GetTickCount64()-last.dwTime)&0xffffffff
        if elapsed>idle_seconds*1000:return False
        desk=self.user.OpenInputDesktop(0,False,1)
        if not desk:return False
        try:
            name=C.create_unicode_buffer(256);needed=W.DWORD()
            return bool(self.user.GetUserObjectInformationW(desk,2,name,C.sizeof(name),C.byref(needed)) and name.value=='Default')
        finally:self.user.CloseDesktop(desk)

    def minimize(self,expected,permitted):
        """Recheck identity and live policy at the intervention boundary."""
        if not self.available or protected(expected.path) or expected.elevated:return False
        if not permitted():return False
        current=self.foreground()
        if current!=expected or not self.user.IsWindow(expected.hwnd):return False
        key=(expected.hwnd,expected.pid,exact_path(expected.path))
        now=time.monotonic()
        if now-self.last_action.get(key,-100)<15:return False
        if len(self.last_action)>256:self.last_action.clear()
        self.last_action[key]=now
        if not permitted() or self.user.GetForegroundWindow()!=expected.hwnd:return False
        self.user.ShowWindowAsync(expected.hwnd,6)
        # Confirmation happens on the next UI tick, not on API enqueue success.
        return True

    def minimized(self,expected):
        if not self.available or not self.user.IsWindow(expected.hwnd):return False
        pid=W.DWORD();self.user.GetWindowThreadProcessId(expected.hwnd,C.byref(pid))
        return pid.value==expected.pid and bool(self.user.IsIconic(expected.hwnd))

    def window_dpi(self,hwnd):
        get_dpi=getattr(self.user,'GetDpiForWindow',None) if self.available else None
        if get_dpi is None:
            return 96
        get_dpi.argtypes=[W.HWND]
        get_dpi.restype=W.UINT
        return get_dpi(hwnd) or 96

    def work_area(self,x,y):
        if not self.available:return (0,0,1280,720)
        class Point(C.Structure):_fields_=[('x',W.LONG),('y',W.LONG)]
        class Monitor(C.Structure):
            _fields_=[('size',W.DWORD),('monitor',W.RECT),('work',W.RECT),('flags',W.DWORD)]
        self.user.MonitorFromPoint.argtypes=[Point,W.DWORD];self.user.MonitorFromPoint.restype=W.HANDLE
        self.user.GetMonitorInfoW.argtypes=[W.HANDLE,C.POINTER(Monitor)]
        handle=self.user.MonitorFromPoint(Point(x,y),2);info=Monitor();info.size=C.sizeof(info)
        if not self.user.GetMonitorInfoW(handle,C.byref(info)):return (0,0,1280,720)
        return (info.work.left,info.work.top,info.work.right,info.work.bottom)


class SingleInstance:
    def __init__(self,name):
        self.handle=None
        if os.name=='nt':
            self.kernel=C.WinDLL('kernel32',use_last_error=True)
            self.kernel.CreateMutexW.argtypes=[C.c_void_p,W.BOOL,W.LPCWSTR]
            self.kernel.CreateMutexW.restype=W.HANDLE
            self.kernel.CloseHandle.argtypes=[W.HANDLE]
            self.handle=self.kernel.CreateMutexW(None,False,name)
            if not self.handle:raise OSError(C.get_last_error(),'Cannot acquire the single-instance profile lock')
            self.already_running=C.get_last_error()==183
        else:self.already_running=False

    def close(self):
        if self.handle:self.kernel.CloseHandle(self.handle);self.handle=None


def instance_key(profile,kind):
    from hashlib import sha256
    digest=sha256(str(profile.resolve()).casefold().encode()).hexdigest()[:20]
    return f'Local\\FoulImp.{kind}.{digest}'
