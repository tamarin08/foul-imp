"""Publish short-lived browser decisions for the per-user native host."""
import json
import re
from urllib.parse import urlsplit
import os
import time
from pathlib import Path

HOST = 'com.monitorimp.bridge'
EXTENSION_ID = 'idokbmainmehagmbmafmpgodegeecpmm'
ORIGIN = f'chrome-extension://{EXTENSION_ID}/'
MAX_SITES = 100
DOMAIN = re.compile(r'(?:\*\.)?(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]*[a-z0-9]')


def valid_sites(sites):
    return (isinstance(sites,list) and len(sites)<=MAX_SITES and
            all(isinstance(x,str) and len(x)<=253 and DOMAIN.fullmatch(x) and
                len(x.rsplit('.',1)[1])<=63 for x in sites) and len(set(sites))==len(sites))


def site_from_input(value):
    value=value.strip()
    try:
        url=urlsplit(value if '://' in value else 'https://'+value)
        host=(url.hostname or '').rstrip('.').encode('idna').decode().lower()
        if (url.scheme in ('http','https') and url.username is None and
                '\\' not in url.netloc and url.port in (None,80,443) and valid_sites([host])):
            return host
    except (ValueError,UnicodeError):
        pass
    raise ValueError('Enter a domain or web address, for example reddit.com.')


LEASE_MS = 45000
KEY = rf'Software\Google\Chrome\NativeMessagingHosts\{HOST}'


def browser_folder():
    return Path(os.environ['LOCALAPPDATA']) / 'FoulImp' / 'browser'


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(payload, separators=(',', ':')), encoding='utf-8')
    temporary.replace(path)


def setup_browser(resources):
    import shutil
    import winreg
    folder = browser_folder()
    source = resources / 'browser_bundle'
    if not (source / 'Foul Imp Browser Bridge.exe').is_file():
        raise ValueError('Open the packaged Foul Imp app to set up Chrome.')
    folder.mkdir(parents=True, exist_ok=True)
    manifest = folder / 'native-host.json'
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as key:
            if winreg.QueryValueEx(key, '')[0] != str(manifest):
                raise ValueError('Another native bridge already uses this name.')
    except FileNotFoundError:
        pass
    bridge = folder / 'Foul Imp Browser Bridge.exe'
    if not bridge.is_file() or (source / bridge.name).read_bytes() != bridge.read_bytes():
        try:
            shutil.copy2(source / bridge.name, bridge)
        except PermissionError as exc:
            raise ValueError('Close Chrome before updating the browser bridge.') from exc
    shutil.copytree(source / 'extension', folder / 'extension', dirs_exist_ok=True)
    write_json(manifest, {'name': HOST, 'description': 'Foul Imp local focus controls', 'type': 'stdio',
                          'path': str(bridge), 'allowed_origins': [ORIGIN]})
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, KEY) as key:
        winreg.SetValueEx(key, '', 0, winreg.REG_SZ, str(manifest))
    return folder / 'extension'


def disconnect_browser():
    import winreg
    manifest = browser_folder() / 'native-host.json'
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as key:
            owned = winreg.QueryValueEx(key, '')[0] == str(manifest)
        if owned:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, KEY)
    except FileNotFoundError:
        pass


class BrowserPublisher:
    def __init__(self, profile):
        self.path = profile / 'browser' / 'policy.json'
        self.last = None if self.path.exists() else ([], '', [])
        self.next_write = 0
        self.revision = 0

    def update(self, engine, now, local, awake, *, force_allow=False):
        settings = engine.state.settings
        if not settings.browser_targets and self.last is not None and not self.last[2]:
            return
        decision = engine.policy(now, local, available=awake)
        targets = sorted(settings.browser_targets) if decision.action == 'restrict' and not settings.preview_only and not force_allow else []
        if (settings.browser_now and settings.enabled and not settings.preview_only and awake and
                not force_allow and not engine.paused(now) and not engine.leisure(now)):
            targets=sorted(settings.browser_targets)
        reason = 'Preview mode' if settings.preview_only else decision.reason
        if targets and settings.browser_now:
            reason='Block now is on for websites'
        if force_allow:
            reason = 'Foul Imp is unavailable'
        value = (targets, reason, sorted(settings.browser_targets))
        mono = time.monotonic()
        if self.last == value and mono < self.next_write:
            return
        self.revision = max(self.revision+1, time.time_ns()//1_000_000)
        write_json(self.path, {'version': 1, 'revision': self.revision, 'targets': targets,
                               'requested': value[2], 'reason': reason, 'expires': int(time.time()*1000)+LEASE_MS})
        self.last, self.next_write = value, mono+15


def read_policy(path, now_ms):
    try:
        with path.open('rb') as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            return None
        data = json.loads(raw)
        if not isinstance(data, dict) or set(data)-{'requested'} != {'version','revision','targets','reason','expires'}:
            return None
        if type(data['version']) is not int or data['version'] != 1:
            return None
        if type(data['revision']) is not int or not 0 < data['revision'] <= now_ms+1000:
            return None
        if type(data['expires']) is not int or not now_ms < data['expires'] <= now_ms+LEASE_MS+1000:
            return None
        targets = data['targets']
        requested=data.get('requested',targets)
        if not valid_sites(targets) or not valid_sites(requested) or not set(targets)<=set(requested):
            return None
        if not isinstance(data['reason'], str) or len(data['reason'])>160:
            return None
        return data
    except (OSError, ValueError, RecursionError):
        return None
