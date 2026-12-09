"""Per-pixel-alpha Win32 pet. No chroma key, outline, or replacement artwork."""
import ctypes as C
from ctypes import wintypes as W
from collections import deque
from itertools import islice
import math
import os
import time
from .windows import pet_class_name,ACTIVATION_ACK
from .behaviors import talk_pose,gesture_pose


def in_dial(x,y):
    """Normalized coordinates in the registered square sprite, not the window."""
    return .810 <= x <= .914 and .360 <= y <= .887

def in_antenna(x,y,size):
    if not .075<=y<.326:
        return False
    if .417<=x<=.527 and y>=.310:
        return True
    radius=max(.012,3.5/size)
    for ax,ay,bx,by in ((.235,.098,.421,.311),(.698,.098,.511,.311)):
        dx,dy=bx-ax,by-ay
        fraction=max(0.,min(1.,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
        if math.hypot(x-ax-fraction*dx,y-ay-fraction*dy)<=radius:
            return True
    return False

def resize_expression(delta):
    magnitude=abs(delta)
    if delta>0:return 'gloating' if magnitude>=80 else 'jovial' if magnitude>=35 else 'smug'
    return 'frustrated' if magnitude>=80 else 'peeved' if magnitude>=35 else 'disappointed'


# The visible wooden cabinet, inside the registered square PNG; flames are above it.
TV_CORNERS={'nw':(.052,.326),'ne':(.946,.326),'sw':(.052,.923),'se':(.946,.923)}


def resize_corner(x,y,size):
    if in_dial(x,y):return None
    radius=max(.024,min(.065,11/max(1,size)))
    for name,(cx,cy) in TV_CORNERS.items():
        if abs(x-cx)<=radius and abs(y-cy)<=radius:return name
    return None


def corner_offset(size,corner):
    dim=int(size*1.26);cx,cy=TV_CORNERS[corner]
    return (dim-size)//2+size*cx,dim-size-8+size*cy


def resized_geometry(size,x,y,corner,dx,dy):
    """Aspect-preserving diagonal drag with the opposite cabinet corner anchored."""
    if corner not in TV_CORNERS:raise ValueError('Unknown resize corner')
    sx=-1 if 'w' in corner else 1;sy=-1 if 'n' in corner else 1
    width=.946-.052;height=.923-.326
    delta=(sx*dx*width+sy*dy*height)/(width*width+height*height)
    new_size=max(128,min(768,round(size+delta)))
    opposite={'nw':'se','ne':'sw','sw':'ne','se':'nw'}[corner]
    old_anchor=corner_offset(size,opposite);new_anchor=corner_offset(new_size,opposite)
    return new_size,round(x+old_anchor[0]-new_anchor[0]),round(y+old_anchor[1]-new_anchor[1])


def spring(elapsed):
    if elapsed>=.65:return (1.0,1.0)
    wave=math.cos(elapsed*19)*math.exp(-elapsed*7)
    return (1+.12*wave,1-.22*wave)

RESIZE_SETTLE_SECONDS=.62


def resize_release_speed(samples,released_at):
    """Average size velocity over the last 120 ms, including time held still."""
    cutoff=released_at-.12
    if len(samples)<2 or samples[-1][0]<=cutoff:
        return 0.
    end_size=samples[-1][1]
    left=samples[0]
    if left[0]>=cutoff:
        return abs(end_size-left[1])/max(.016,released_at-left[0])
    for right in islice(samples,1,None):
        if right[0]>cutoff:
            fraction=(cutoff-left[0])/(right[0]-left[0])
            start_size=left[1]+fraction*(right[1]-left[1])
            return abs(end_size-start_size)/.12
        left=right
    return 0.


def resize_settle(elapsed,delta,speed=0.):
    if not delta or elapsed>=RESIZE_SETTLE_SECONDS:return (1.,1.)
    strength=1+1.25*min(1,(abs(delta)-1)/319)+.9*min(1,speed/750)
    phase=max(0.,elapsed-.035)
    overshoot=math.copysign(.073*strength,delta)*math.cos(phase*21)*math.exp(-phase*5.5)
    return (1+overshoot,1+.8*overshoot)


class NativePet:
    def __init__(self,root,asset_root,events,activation_message_name='FoulImp.Activate'):
        self.root=root;self.asset_root=asset_root;self.events=events
        self.size=256;self.x=0;self.y=0;self.expression='neutral';self.topmost=True
        self.images={};self.surface=None;self.pressed=False;self.dragged=False;self.release_at=None
        self.animation_id=None;self.reduce_motion=False;self.closed=False;self.status='Per-pixel alpha ready'
        self.opacity=100
        self.resizing=None
        self.resize_settle_at=None
        self.resize_delta=0
        self.resize_speed=0.
        self.resize_samples=deque(maxlen=32)
        self.pointer_events=deque()
        self.capturing=False
        self.down_flame=False
        self.down_antenna=False
        self.level_provider=None
        self.on_layout=None
        self.talking=False;self.talk_started=0.;self.gesture=None;self.gesture_started=0.;self.gesture_until=0.;self.resting=False
        self.user=C.WinDLL('user32',use_last_error=True);self.gdi=C.WinDLL('gdi32');self.gdip=C.WinDLL('gdiplus');self.kernel=C.WinDLL('kernel32')
        self.user.RegisterWindowMessageW.argtypes=[W.LPCWSTR]
        self.activation_message=self.user.RegisterWindowMessageW(activation_message_name)
        self.activation_message_name=activation_message_name
        self._bind();self._start();self._window();self.render()
        self.pointer_job=self.root.after(16,self.drain_pointer_events)

    def _bind(self):
        u,g,p,k=self.user,self.gdi,self.gdip,self.kernel
        def bind(lib,name,args,ret=C.c_int):
            f=getattr(lib,name);f.argtypes=args;f.restype=ret;return f
        bind(k,'GetModuleHandleW',[W.LPCWSTR],W.HINSTANCE)
        bind(u,'CreateWindowExW',[W.DWORD,W.LPCWSTR,W.LPCWSTR,W.DWORD,C.c_int,C.c_int,C.c_int,C.c_int,W.HWND,W.HMENU,W.HINSTANCE,C.c_void_p],W.HWND)
        bind(u,'DefWindowProcW',[W.HWND,W.UINT,W.WPARAM,W.LPARAM],C.c_ssize_t)
        bind(u,'SetWindowPos',[W.HWND,W.HWND,C.c_int,C.c_int,C.c_int,C.c_int,W.UINT])
        bind(u,'DestroyWindow',[W.HWND]);bind(u,'ShowWindow',[W.HWND,C.c_int])
        bind(u,'SetCapture',[W.HWND],W.HWND);bind(u,'ReleaseCapture',[])
        bind(u,'LoadCursorW',[W.HINSTANCE,C.c_void_p],W.HANDLE);bind(u,'SetCursor',[W.HANDLE],W.HANDLE)
        bind(u,'ScreenToClient',[W.HWND,C.POINTER(W.POINT)])
        bind(u,'ClientToScreen',[W.HWND,C.POINTER(W.POINT)])
        self.cursors={key:u.LoadCursorW(None,C.c_void_p(value)) for key,value in {'arrow':32512,'hand':32649,'nw':32642,'se':32642,'ne':32643,'sw':32643}.items()}
        bind(u,'UpdateLayeredWindow',[W.HWND,W.HDC,C.POINTER(W.POINT),C.POINTER(W.SIZE),W.HDC,C.POINTER(W.POINT),W.DWORD,C.c_void_p,W.DWORD])
        bind(g,'CreateCompatibleDC',[W.HDC],W.HDC)
        bind(g,'DeleteDC',[W.HDC]);bind(g,'DeleteObject',[W.HANDLE]);bind(g,'SelectObject',[W.HDC,W.HANDLE],W.HANDLE)
        bind(g,'CreateDIBSection',[W.HDC,C.c_void_p,W.UINT,C.POINTER(C.c_void_p),W.HANDLE,W.DWORD],W.HBITMAP)
        bind(p,'GdiplusStartup',[C.POINTER(C.c_size_t),C.c_void_p,C.c_void_p])
        bind(p,'GdiplusShutdown',[C.c_size_t],None)
        bind(p,'GdipLoadImageFromFile',[W.LPCWSTR,C.POINTER(C.c_void_p)])
        bind(p,'GdipDisposeImage',[C.c_void_p])
        bind(p,'GdipCreateBitmapFromScan0',[C.c_int,C.c_int,C.c_int,C.c_int,C.c_void_p,C.POINTER(C.c_void_p)])
        bind(p,'GdipGetImageGraphicsContext',[C.c_void_p,C.POINTER(C.c_void_p)])
        bind(p,'GdipDeleteGraphics',[C.c_void_p])
        bind(p,'GdipSetInterpolationMode',[C.c_void_p,C.c_int])
        bind(p,'GdipSetPixelOffsetMode',[C.c_void_p,C.c_int])
        bind(p,'GdipSetCompositingMode',[C.c_void_p,C.c_int])
        bind(p,'GdipGraphicsClear',[C.c_void_p,W.UINT])
        bind(p,'GdipFlush',[C.c_void_p,C.c_int])
        bind(p,'GdipDrawImageRectI',[C.c_void_p,C.c_void_p,C.c_int,C.c_int,C.c_int,C.c_int])

    def _start(self):
        class Startup(C.Structure):
            _fields_=[('version',W.UINT),('callback',C.c_void_p),('background',W.BOOL),('codecs',W.BOOL)]
        self.token=C.c_size_t();options=Startup(1,None,False,False)
        if self.gdip.GdiplusStartup(C.byref(self.token),C.byref(options),None):raise OSError('GDI+ startup failed')

    def _window(self):
        proc_type=C.WINFUNCTYPE(C.c_ssize_t,W.HWND,W.UINT,W.WPARAM,W.LPARAM)
        class Class(C.Structure):
            _fields_=[('style',W.UINT),('proc',proc_type),('clsExtra',C.c_int),('wndExtra',C.c_int),('instance',W.HINSTANCE),('icon',W.HICON),('cursor',W.HANDLE),('background',W.HBRUSH),('menu',W.LPCWSTR),('name',W.LPCWSTR)]
        self.callback=proc_type(self._proc)
        self.cls=Class();self.cls.proc=self.callback;self.cls.instance=self.kernel.GetModuleHandleW(None)
        self.cls.name=pet_class_name(self.activation_message_name)
        if not self.user.RegisterClassW(C.byref(self.cls)):raise OSError('Pet window registration failed')
        # LAYERED | TOOLWINDOW | NOACTIVATE. Alpha-zero pixels pass through natively.
        self.hwnd=self.user.CreateWindowExW(0x80000|0x80|0x8000000,self.cls.name,'Foul Imp — pet',0x80000000,0,0,320,320,None,None,self.cls.instance,None)
        if not self.hwnd:raise OSError('Pet window creation failed')

    def _point(self,lp):
        return C.c_short(lp&0xffff).value,C.c_short((lp>>16)&0xffff).value

    def _dial_point(self,lp):
        x,y=self._point(lp);left,top,width,height=self.draw_rect
        return in_dial((x-left)/width,(y-top)/height)

    def _corner_point(self,x,y):
        left,top,width,height=self.draw_rect
        return resize_corner((x-left)/width,(y-top)/height,self.size)

    def _antenna_point(self,x,y):
        left,top,width,height=self.draw_rect
        return in_antenna((x-left)/width,(y-top)/height,self.size)

    def pointer_down(self,x,y,screen_x,screen_y,at=None):
        self.resizing=self._corner_point(x,y)
        self.resize_settle_at=None
        self.pressed=True;self.dragged=False
        left,top,width,height=self.draw_rect
        self.down_antenna=not self.resizing and self._antenna_point(x,y)
        self.down_flame=not self.resizing and not self.down_antenna and (y-top)/height<.326
        if self.down_flame:self.events.put('pet_flame')
        self.down_dial=not self.resizing and in_dial((x-left)/width,(y-top)/height)
        self.drag=(screen_x,screen_y,self.x,self.y);self.resize_start=self.size
        self.resize_samples.clear()
        if self.resizing:self.resize_samples.append((time.monotonic() if at is None else at,self.size))
        if self.resizing:self.render()
        elif not (self.down_dial or self.down_flame or self.down_antenna):self.render(1.10,.78)

    def pointer_move(self,screen_x,screen_y,at=None):
        if not self.pressed:return
        dx=screen_x-self.drag[0];dy=screen_y-self.drag[1]
        if abs(dx)+abs(dy)>5:self.dragged=True
        if not self.dragged:return
        if self.resizing:
            previous_geometry=(self.size,self.x,self.y)
            self.size,self.x,self.y=resized_geometry(self.resize_start,self.drag[2],self.drag[3],self.resizing,dx,dy)
            if previous_geometry==(self.size,self.x,self.y):return
            previous=previous_geometry[0]
            if self.size!=previous:
                self.resize_samples.append((time.monotonic() if at is None else at,self.size))
                self.expression=resize_expression((1 if self.size>previous else -1)*max(abs(self.size-self.resize_start),1))
            self.render()
        else:
            self.x=self.drag[2]+dx;self.y=self.drag[3]+dy
            self.user.SetWindowPos(self.hwnd,None,self.x,self.y,0,0,0x1|0x4|0x10)
        if self.on_layout:self.on_layout()

    def pointer_up(self,x=None,y=None,cancelled=False,at=None):
        if not self.pressed:return
        self.pressed=False
        if self.resizing:
            self.resizing=None
            self.events.put(('pet_resize',self.size,self.x,self.y))
            if cancelled or self.size==self.resize_start:
                self.render_current()
            else:
                speed=resize_release_speed(self.resize_samples,time.monotonic() if at is None else at)
                self.finish_resize(self.size-self.resize_start,speed)
            return
        if self.dragged:self.events.put(('pet_move',self.x,self.y))
        elif not cancelled and self.down_antenna and x is not None and self._antenna_point(x,y):
            self.events.put('imp_calendar')
        elif not cancelled and self.down_dial and x is not None:
            left,top,width,height=self.draw_rect
            if in_dial((x-left)/width,(y-top)/height):self.events.put('pet_dial')
        if not (self.down_dial or self.down_flame or self.down_antenna):
            self.squish()
            if not self.dragged and not cancelled:self.events.put('pet_squish')

    def drain_pointer_events(self):
        # Win32 can invoke the window procedure while Tcl is dispatching messages.
        # Keep drawing, Tk timers and app callbacks on Tk's event loop.
        try:
            for _ in range(min(32,len(self.pointer_events))):
                kind,x,y,screen_x,screen_y,at=self.pointer_events.popleft()
                if kind=='down':
                    self.pointer_down(x,y,screen_x,screen_y,at)
                elif kind=='move':
                    self.pointer_move(screen_x,screen_y,at)
                elif kind=='up':
                    if self.resizing:
                        self.pointer_move(screen_x,screen_y,at)
                    self.pointer_up(x,y,at=at)
                else:
                    self.pointer_up(cancelled=True,at=at)
        finally:
            if not self.closed:self.pointer_job=self.root.after(16,self.drain_pointer_events)

    def queue_pointer(self,kind,hwnd,lp):
        x,y=self._point(lp)
        point=W.POINT(x,y)
        self.user.ClientToScreen(hwnd,C.byref(point))
        event=(kind,x,y,point.x,point.y,time.monotonic())
        if kind=='move' and self.pointer_events and self.pointer_events[-1][0]=='move':
            self.pointer_events[-1]=event
        else:
            self.pointer_events.append(event)

    def _proc(self,hwnd,msg,wp,lp):
        try:
            if msg==self.activation_message:self.events.put('open');return ACTIVATION_ACK
            if msg==0x21:return 3  # MA_NOACTIVATE
            if msg==0x20 and lp&0xffff==1:
                p=W.POINT();self.user.GetCursorPos(C.byref(p));self.user.ScreenToClient(hwnd,C.byref(p))
                corner=self.resizing or self._corner_point(p.x,p.y)
                cursor=corner or ('hand' if self._antenna_point(p.x,p.y) else 'arrow')
                self.user.SetCursor(self.cursors[cursor]);return 1
            if msg==0x201:
                self.queue_pointer('down',hwnd,lp)
                self.capturing=True
                self.user.SetCapture(hwnd)
                return 0
            if msg==0x200 and self.capturing:
                self.queue_pointer('move',hwnd,lp)
                return 0
            if msg==0x202 and self.capturing:
                self.queue_pointer('up',hwnd,lp)
                self.capturing=False
                self.user.ReleaseCapture()
                return 0
            if msg==0x215 and self.capturing:
                self.capturing=False
                self.queue_pointer('cancel',hwnd,0)
                return 0
            if msg==0x205:
                p=W.POINT();self.user.GetCursorPos(C.byref(p));self.events.put(('pet_menu',p.x,p.y));return 0
            if msg==0x10:self.events.put('quit');return 0
        except Exception:
            self.status='Pet interaction failed; control room remains available'
        return self.user.DefWindowProcW(hwnd,msg,wp,lp)

    def _dispose_surface(self):
        if self.surface:
            dc,bitmap,old,image,graphics,bits=self.surface
            self.gdip.GdipDeleteGraphics(graphics);self.gdip.GdipDisposeImage(image)
            self.gdi.SelectObject(dc,old);self.gdi.DeleteObject(bitmap);self.gdi.DeleteDC(dc)
            self.surface=None

    def _make_surface(self,dimension):
        class Header(C.Structure):
            _fields_=[('size',W.DWORD),('width',W.LONG),('height',W.LONG),('planes',W.WORD),('bitCount',W.WORD),('compression',W.DWORD),('imageSize',W.DWORD),('xppm',W.LONG),('yppm',W.LONG),('used',W.DWORD),('important',W.DWORD)]
        self._dispose_surface();header=Header();header.size=C.sizeof(header);header.width=dimension;header.height=-dimension;header.planes=1;header.bitCount=32
        dc=self.gdi.CreateCompatibleDC(None);bits=C.c_void_p()
        bitmap=self.gdi.CreateDIBSection(dc,C.byref(header),0,C.byref(bits),None,0)
        if not bitmap or not bits.value:raise OSError('Pet alpha surface allocation failed')
        old=self.gdi.SelectObject(dc,bitmap);image=C.c_void_p();graphics=C.c_void_p()
        status=self.gdip.GdipCreateBitmapFromScan0(dimension,dimension,dimension*4,0xE200B,bits,C.byref(image))
        if status:raise OSError(f'Pet bitmap failed: {status}')
        if self.gdip.GdipGetImageGraphicsContext(image,C.byref(graphics)):raise OSError('Pet graphics context failed')
        self.gdip.GdipSetInterpolationMode(graphics,7);self.gdip.GdipSetPixelOffsetMode(graphics,4);self.gdip.GdipSetCompositingMode(graphics,1)
        self.surface=(dc,bitmap,old,image,graphics,bits);self.dimension=dimension

    def update(self,expression,size,x,y,topmost,reduce_motion,opacity=100):
        if self.closed:return
        old_layout=(self.size,self.x,self.y,self.opacity)
        changed=(expression,size,x,y,topmost,opacity)!=(self.expression,self.size,self.x,self.y,self.topmost,self.opacity)
        if not self.resizing:self.expression=expression
        if not self.resizing:self.size=size
        self.topmost=topmost;self.reduce_motion=reduce_motion
        if not self.pressed:self.x=x;self.y=y
        self.opacity=opacity
        if changed and not self.pressed:self.render_current()
        if self.reduce_motion and self.animation_id:
            self.root.after_cancel(self.animation_id);self.animation_id=None;self.render()
        self._ensure_animation()
        if self.on_layout and old_layout!=(self.size,self.x,self.y,self.opacity):self.on_layout()

    @property
    def alpha_byte(self):
        return round(255*self.opacity/100*(.65 if self.resting else 1.))

    def render(self,sx=1.,sy=1.):
        if self.closed:return
        dim=int(self.size*1.26)
        if not self.surface or self.dimension!=dim:self._make_surface(dim)
        if self.expression not in self.images:
            image=C.c_void_p()
            if self.gdip.GdipLoadImageFromFile(str(self.asset_root/f'{self.expression}-1024.png'),C.byref(image)):raise OSError('Pet image load failed')
            self.images[self.expression]=image
        dc,bitmap,old,image,graphics,bits=self.surface
        self.gdip.GdipGraphicsClear(graphics,0)
        width=round(self.size*sx);height=round(self.size*sy);left=(dim-width)//2;top=dim-height-8
        self.draw_rect=(left,top,width,height)
        status=self.gdip.GdipDrawImageRectI(graphics,self.images[self.expression],left,top,width,height)
        if status:raise OSError(f'Pet image transform failed: {status}')
        self.gdip.GdipFlush(graphics,1)
        class Blend(C.Structure):_fields_=[('op',C.c_byte),('flags',C.c_byte),('alpha',C.c_ubyte),('format',C.c_byte)]
        dst=W.POINT(self.x,self.y);src=W.POINT(0,0);size=W.SIZE(dim,dim);blend=Blend(0,0,self.alpha_byte,1)
        if not self.user.UpdateLayeredWindow(self.hwnd,None,C.byref(dst),C.byref(size),dc,C.byref(src),0,C.byref(blend),2):
            raise OSError(f'Alpha compositing failed: {C.get_last_error()}')
        self.user.SetWindowPos(self.hwnd,W.HWND(-1 if self.topmost else -2),self.x,self.y,dim,dim,0x10|0x40)

    def squish(self):
        if not self.reduce_motion:self.release_at=time.monotonic()
        self.render_current()
        self._ensure_animation()

    def finish_resize(self,delta,speed=0.):
        if delta and not self.reduce_motion:
            self.resize_delta=delta
            self.resize_speed=speed
            self.render(*resize_settle(0.,delta,speed))
            self.resize_settle_at=time.monotonic()
            self._ensure_animation()
        else:
            self.render_current()

    def set_talking(self,active):
        active=bool(active) and not self.resting
        if active==self.talking:return
        self.talking=active;self.talk_started=time.monotonic()
        self._ensure_animation();self.render_current()

    def set_resting(self,active):
        active=bool(active)
        if active==self.resting:return
        self.resting=active
        if active:
            self.talking=False;self.gesture_until=0;self.release_at=None
        self._ensure_animation();self.render_current()
        if self.on_layout:self.on_layout()

    def play_gesture(self,kind,duration=2.):
        if self.closed or self.resting or self.reduce_motion:return
        self.gesture=kind;self.gesture_started=time.monotonic();self.gesture_until=self.gesture_started+duration
        self._ensure_animation()

    def _pose(self,now):
        if self.reduce_motion:return (1.,1.)
        if self.resize_settle_at is not None and now-self.resize_settle_at<RESIZE_SETTLE_SECONDS:
            return resize_settle(now-self.resize_settle_at,self.resize_delta,self.resize_speed)
        if self.resting:return (1.,1.)
        if self.release_at is not None and now-self.release_at<.65:return spring(now-self.release_at)
        if self.gesture=='tippy' and now<self.gesture_until:return gesture_pose('tippy',now-self.gesture_started)
        if self.talking:
            x,y=talk_pose(now-self.talk_started,self.expression)
            provider=getattr(self,'level_provider',None);level=provider() if callable(provider) else None
            strength=.2+.8*max(0,min(1,level)) if type(level) in (float,int) else 1.
            return 1+(x-1)*strength,1+(y-1)*strength
        if self.gesture and now<self.gesture_until:return gesture_pose(self.gesture,now-self.gesture_started)
        return (1.,1.)

    def render_current(self,now=None):
        if not self.pressed:self.render(*self._pose(time.monotonic() if now is None else now))

    def _ensure_animation(self,now=None):
        if self.closed:return
        if now is None:now=time.monotonic()
        settling=self.resize_settle_at is not None and now-self.resize_settle_at<RESIZE_SETTLE_SECONDS
        performance=not self.resting and (self.talking or now<self.gesture_until or (self.release_at is not None and now-self.release_at<.65))
        needed=not self.reduce_motion and (settling or performance)
        if needed and self.animation_id is None:self.animation_id=self.root.after(33,self._animate)
        elif not needed and self.animation_id is not None:
            self.root.after_cancel(self.animation_id);self.animation_id=None

    def _animate(self):
        if self.closed:return
        now=time.monotonic()
        self.animation_id=None;self.render_current(now);self._ensure_animation(now)

    def close(self):
        if self.closed:return
        self.closed=True
        self.root.after_cancel(self.pointer_job)
        if self.animation_id:self.root.after_cancel(self.animation_id)
        self.user.DestroyWindow(self.hwnd);self._dispose_surface()
        for image in self.images.values():self.gdip.GdipDisposeImage(image)
        self.images.clear();self.gdip.GdiplusShutdown(self.token)
        self.user.UnregisterClassW.argtypes=[W.LPCWSTR,W.HINSTANCE]
        self.user.UnregisterClassW(self.cls.name,self.cls.instance)
