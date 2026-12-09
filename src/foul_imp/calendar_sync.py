"""Read-only calendar-feed import. Feed URLs remain local and DPAPI-encrypted."""
from dataclasses import dataclass
from datetime import datetime,time,timezone
from hashlib import sha256
import ctypes as C
from ctypes import wintypes as W
from urllib.parse import urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler
from zoneinfo import ZoneInfo,ZoneInfoNotFoundError


@dataclass(frozen=True)
class CalendarItem:
    source_id: str
    title: str
    due: str
    all_day: bool = False


def validate_feed_url(url):
    parts=urlsplit(url.strip())
    if parts.scheme!='https' or not parts.hostname or parts.username or parts.password or parts.fragment or len(url)>4096:
        raise ValueError('Use the HTTPS calendar-feed URL from your school, without a username or password.')
    return url.strip()


def origin(url):
    p=urlsplit(url)
    return p.scheme,p.hostname,p.port or 443


class SameOriginRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if origin(req.full_url)!=origin(newurl):
            raise ValueError('Calendar feed redirected to a different service. Use its direct HTTPS feed URL.')
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def calendar_date(value,parameters):
    if parameters.get('VALUE')=='DATE' or len(value)==8:
        return datetime.combine(datetime.strptime(value,'%Y%m%d').date(),time(23,59)).astimezone()
    if value.endswith('Z'):
        return datetime.strptime(value,'%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)
    naive=datetime.strptime(value,'%Y%m%dT%H%M%S')
    tzid=parameters.get('TZID')
    if tzid:
        try:return naive.replace(tzinfo=ZoneInfo(tzid))
        except ZoneInfoNotFoundError:
            raise ValueError('Feed uses a named timezone unavailable on this PC. Use a UTC Canvas feed or install Python tzdata.') from None
    return naive.astimezone()


def text_value(value):
    # RFC 5545 TEXT escaping; treat feed data solely as display text.
    out=[];i=0
    while i<len(value):
        if value[i]=='\\' and i+1<len(value):
            i+=1;out.append(' ' if value[i] in 'nN' else value[i])
        else:out.append(value[i])
        i+=1
    return ''.join(out).strip()[:160]


def parse_calendar(text,namespace='calendar'):
    if len(text)>4*1024*1024:raise ValueError('Calendar feed exceeds 4 MB')
    unfolded=[]
    for line in text.replace('\r\n','\n').split('\n'):
        if line.startswith((' ','\t')) and unfolded:unfolded[-1]+=line[1:]
        else:unfolded.append(line)
    if 'BEGIN:VCALENDAR' not in unfolded or 'END:VCALENDAR' not in unfolded:
        raise ValueError('This address did not return an iCalendar feed')
    result=[];event=None;seen=set()
    for line in unfolded:
        if line=='BEGIN:VEVENT':event={};continue
        if line=='END:VEVENT':
            if event and event.get('STATUS',('',''))[1]!='CANCELLED' and all(k in event for k in ('UID','SUMMARY','DTSTART')):
                uid=event['UID'][1]
                source_id=namespace+':'+sha256(uid.encode()).hexdigest()
                if source_id not in seen:
                    params,value=event['DTSTART'];due=calendar_date(value,params).astimezone(timezone.utc).isoformat()
                    title=text_value(event['SUMMARY'][1])
                    if title:
                        result.append(CalendarItem(source_id,title,due,params.get('VALUE')=='DATE' or len(value)==8))
                        seen.add(source_id)
                    if len(result)>2000:raise ValueError('Calendar has more than 2000 entries')
            event=None;continue
        if event is not None and ':' in line:
            name,value=line.split(':',1);pieces=name.split(';');parameters={}
            for piece in pieces[1:]:
                if '=' in piece:
                    k,v=piece.split('=',1);parameters[k]=v.strip('"')
            event[pieces[0]]=(parameters,value)
    return sorted(result,key=lambda item:item.due)


def fetch_calendar(url):
    url=validate_feed_url(url)
    request=Request(url,headers={'Accept':'text/calendar','User-Agent':'FoulImp/0.1 (local calendar reader)'})
    with build_opener(SameOriginRedirect()).open(request,timeout=15) as response:
        data=response.read(4*1024*1024+1)
    if len(data)>4*1024*1024:raise ValueError('Calendar feed exceeds 4 MB')
    return parse_calendar(data.decode('utf-8-sig'))


class FeedSecret:
    def __init__(self,path):self.path=path

    def _crypt(self,data,decrypt=False):
        class Blob(C.Structure):_fields_=[('size',W.DWORD),('data',C.POINTER(C.c_ubyte))]
        source=C.create_string_buffer(data);inp=Blob(len(data),C.cast(source,C.POINTER(C.c_ubyte)));out=Blob()
        crypt=C.WinDLL('crypt32',use_last_error=True);kernel=C.WinDLL('kernel32')
        fn=crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
        fn.argtypes=[C.POINTER(Blob),C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,W.DWORD,C.POINTER(Blob)]
        # CRYPTPROTECT_UI_FORBIDDEN; user-scoped encryption, no machine-wide flag.
        if not fn(C.byref(inp),None,None,None,None,1,C.byref(out)):raise OSError('Windows could not access the saved feed credential')
        kernel.LocalFree.argtypes=[C.c_void_p]
        try:return C.string_at(out.data,out.size)
        finally:kernel.LocalFree(out.data)

    def save(self,url):
        validate_feed_url(url)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        encrypted=self._crypt(url.encode('utf-8'))
        tmp=self.path.with_suffix('.tmp');tmp.write_bytes(encrypted);tmp.replace(self.path)

    def load(self):
        if not self.path.exists():return None
        if self.path.stat().st_size>16384:raise ValueError('Invalid feed credential file')
        return validate_feed_url(self._crypt(self.path.read_bytes(),True).decode('utf-8'))

    def clear(self):self.path.unlink(missing_ok=True)
