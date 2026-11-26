"""Native notification-area icon; sends commands to Tk through a queue."""
import ctypes as C
from ctypes import wintypes as W
import os
import threading


class Tray:
    def __init__(self,icon,commands):
        self.commands=commands;self.hwnd=None;self.status='Tray starting'
        self.icon_path=str(icon)
        self.thread=threading.Thread(target=self._run,daemon=True)
        if os.name=='nt':self.thread.start()
        else:self.status='Tray unavailable'

    def close(self):
        if self.hwnd:
            user=C.WinDLL('user32');user.PostMessageW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM]
            user.PostMessageW(self.hwnd,0x10,0,0)

    def _run(self):
        try:self._loop()
        except Exception as exc:self.status=f'Tray unavailable: {exc}'

    def _loop(self):
        user=C.WinDLL('user32',use_last_error=True);shell=C.WinDLL('shell32',use_last_error=True);kernel=C.WinDLL('kernel32')
        callback=C.WINFUNCTYPE(C.c_ssize_t,W.HWND,W.UINT,W.WPARAM,W.LPARAM)
        class WindowClass(C.Structure):
            _fields_=[('style',W.UINT),('proc',callback),('clsExtra',C.c_int),('wndExtra',C.c_int),('instance',W.HINSTANCE),('icon',W.HICON),('cursor',W.HANDLE),('background',W.HBRUSH),('menu',W.LPCWSTR),('name',W.LPCWSTR)]
        class IconData(C.Structure):
            _fields_=[('size',W.DWORD),('window',W.HWND),('id',W.UINT),('flags',W.UINT),('message',W.UINT),('icon',W.HICON),('tip',W.WCHAR*128),('state',W.DWORD),('mask',W.DWORD),('info',W.WCHAR*256),('version',W.UINT),('title',W.WCHAR*64),('infoFlags',W.DWORD),('guid',C.c_byte*16),('balloon',W.HICON)]
        user.DefWindowProcW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM];user.DefWindowProcW.restype=C.c_ssize_t
        user.CreateWindowExW.argtypes=[W.DWORD,W.LPCWSTR,W.LPCWSTR,W.DWORD,C.c_int,C.c_int,C.c_int,C.c_int,W.HWND,W.HMENU,W.HINSTANCE,C.c_void_p];user.CreateWindowExW.restype=W.HWND
        user.LoadImageW.argtypes=[W.HINSTANCE,W.LPCWSTR,W.UINT,C.c_int,C.c_int,W.UINT];user.LoadImageW.restype=W.HANDLE
        user.CreatePopupMenu.restype=W.HMENU
        user.AppendMenuW.argtypes=[W.HMENU,W.UINT,C.c_size_t,W.LPCWSTR]
        user.TrackPopupMenu.argtypes=[W.HMENU,W.UINT,C.c_int,C.c_int,C.c_int,W.HWND,C.c_void_p];user.TrackPopupMenu.restype=W.UINT
        user.DestroyMenu.argtypes=[W.HMENU];user.DestroyWindow.argtypes=[W.HWND]
        user.DestroyIcon.argtypes=[W.HICON];user.SetForegroundWindow.argtypes=[W.HWND]
        kernel.GetModuleHandleW.argtypes=[W.LPCWSTR];kernel.GetModuleHandleW.restype=W.HINSTANCE
        shell.Shell_NotifyIconW.argtypes=[W.DWORD,C.POINTER(IconData)]
        self.taskbar_message=user.RegisterWindowMessageW('TaskbarCreated')
        def menu(hwnd):
            popup=user.CreatePopupMenu()
            try:
                for item,title in [(1,'Open Foul Imp'),(2,'Pause for 15 minutes'),(3,'Disable enforcement'),(4,'Quit Foul Imp')]:
                    user.AppendMenuW(popup,0,item,title)
                point=W.POINT();user.GetCursorPos(C.byref(point));user.SetForegroundWindow(hwnd)
                choice=user.TrackPopupMenu(popup,0x100|2,point.x,point.y,0,hwnd,None)
                if choice:self.commands.put({1:'open',2:'pause',3:'disable',4:'quit'}[choice])
            finally:user.DestroyMenu(popup)
        def proc(hwnd,msg,wp,lp):
            if msg==self.taskbar_message and hasattr(self,'data'):
                shell.Shell_NotifyIconW(0,C.byref(self.data));return 0
            if msg==0x8001:
                event=lp&0xffff
                if event in (0x203,0x400,0x401):self.commands.put('open')
                elif event in (0x205,0x7b):menu(hwnd)
                return 0
            if msg==0x10:user.DestroyWindow(hwnd);return 0
            if msg==2:
                if hasattr(self,'data'):shell.Shell_NotifyIconW(2,C.byref(self.data))
                user.PostQuitMessage(0);return 0
            return user.DefWindowProcW(hwnd,msg,wp,lp)
        self.proc=callback(proc)
        instance=kernel.GetModuleHandleW(None)
        cls=WindowClass();cls.proc=self.proc;cls.instance=instance;cls.name=f'FoulImpTray{os.getpid()}'
        if not user.RegisterClassW(C.byref(cls)):raise OSError(C.get_last_error())
        self.hwnd=user.CreateWindowExW(0,cls.name,'Foul Imp tray',0,0,0,0,0,None,None,instance,None)
        if not self.hwnd:raise OSError(C.get_last_error())
        icon=user.LoadImageW(None,self.icon_path,1,32,32,0x10)
        self.data=IconData();self.data.size=C.sizeof(self.data);self.data.window=self.hwnd
        self.data.id=1;self.data.flags=1|2|4;self.data.message=0x8001;self.data.icon=icon
        self.data.tip='Foul Imp — right-click for pause, disable, or quit'
        if not icon:raise OSError(f'Cannot load tray icon (Windows error {C.get_last_error()})')
        if not shell.Shell_NotifyIconW(0,C.byref(self.data)):
            error=C.get_last_error()
            user.DestroyWindow(self.hwnd);self.hwnd=None;user.DestroyIcon(icon)
            raise OSError(f'Cannot add notification icon (Windows error {error}, structure {C.sizeof(self.data)} bytes)')
        # Legacy callback semantics deliberately selected (version 0).
        self.data.version=0;shell.Shell_NotifyIconW(4,C.byref(self.data))
        self.status='Tray ready'
        msg=W.MSG()
        while user.GetMessageW(C.byref(msg),None,0,0)>0:
            user.TranslateMessage(C.byref(msg));user.DispatchMessageW(C.byref(msg))
        if icon:user.DestroyIcon(icon)
        self.hwnd=None
