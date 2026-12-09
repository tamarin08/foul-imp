"""Per-user app copy and ordinary Desktop/Start-menu shortcuts; no startup changes."""
import ctypes as C
from base64 import b64encode
from ctypes import wintypes as W
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
from tempfile import NamedTemporaryFile
from . import __version__

VERSION_DIRECTORY=re.compile(r'\d+\.\d+\.\d+-[0-9a-f]{8}',re.IGNORECASE)

def powershell_path():
    return str(Path(os.environ['WINDIR'])/'System32/WindowsPowerShell/v1.0/powershell.exe')


def known_folder(identifier):
    shell=C.WinDLL('shell32');shell.SHGetFolderPathW.argtypes=[W.HWND,C.c_int,W.HANDLE,W.DWORD,W.LPWSTR]
    buffer=C.create_unicode_buffer(32768)
    if shell.SHGetFolderPathW(None,identifier,None,0,buffer)!=0 or not buffer.value:raise OSError('Windows could not locate the user app folders')
    return Path(buffer.value)


def install_folders():
    return {'local':known_folder(0x1c),'desktop':known_folder(0x10),'programs':known_folder(0x02)}

def file_digest(path):
    with path.open('rb') as stream:
        return sha256_file(stream)

def sha256_file(stream):
    digest=sha256()
    for chunk in iter(lambda:stream.read(1024*1024),b''):
        digest.update(chunk)
    return digest.hexdigest()


def install_application(executable,resources,folders=None,create_shortcuts=True,*,version=__version__,expected_digest=None):
    source=Path(executable).resolve()
    if not source.is_file() or source.suffix.casefold()!='.exe':raise ValueError('A built Windows executable is required')
    folders=folders or install_folders()
    app_root=Path(folders['local'])/'Programs/Foul Imp';marker=app_root/'foul-imp-install.json'
    if marker.exists():
        previous=json.loads(marker.read_text(encoding='utf-8'))
        if not isinstance(previous,dict) or previous.get('app')!='Foul Imp':raise ValueError('This install folder contains an unrecognized installation record')
    if not re.fullmatch(r'[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}',version):
        raise ValueError('Invalid release version')
    digest=file_digest(source)
    if expected_digest is not None and digest!=expected_digest:
        raise ValueError('The update executable changed before installation.')
    destination=app_root/f'{version}-{digest[:8]}'/'Foul Imp.exe'
    destination.parent.mkdir(parents=True,exist_ok=True)
    if destination.exists():
        if file_digest(destination)!=digest:raise ValueError('The existing app copy is different; it has been left untouched')
    else:
        with NamedTemporaryFile(dir=destination.parent,delete=False) as staged:
            temporary_path=Path(staged.name)
        try:
            shutil.copy2(source,temporary_path)
            if file_digest(temporary_path)!=digest:
                raise ValueError('The executable changed while being copied.')
            temporary_path.replace(destination)
        finally:
            temporary_path.unlink(missing_ok=True)
    license_path=Path(resources)/'assets/audio/LICENSE.txt'
    if license_path.exists():shutil.copy2(license_path,destination.parent/'SOUND-LICENSE.txt')
    links=[]
    uninstall_link=None
    calendar_link=None
    if create_shortcuts:
        payload={'target':str(destination),'source':str(source),'appRoot':str(app_root),
                 'desktop':str(folders['desktop']),'programs':str(folders['programs'])}
        script=(Path(resources)/'tools/install-shortcuts.ps1').read_text(encoding='utf-8')
        result=subprocess.run([powershell_path(),'-NoProfile','-NonInteractive','-Command',script],
            input=json.dumps(payload).encode('utf-8'),capture_output=True,timeout=20,creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode:raise OSError('Windows could not create the app shortcuts. The EXE copy is available in your local Programs folder.')
        created=json.loads(result.stdout.decode('utf-8-sig'))
        links=created['shortcuts']
        uninstall_link=created.get('uninstallShortcut')
        calendar_link=created.get('calendarShortcut')
    record={'app':'Foul Imp','version':version,'executable':str(destination),'sha256':digest,
            'shortcuts':links,'uninstall_shortcut':uninstall_link,'calendar_shortcut':calendar_link}
    temporary=marker.with_suffix('.tmp');temporary.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');temporary.replace(marker)
    return record


def ordinary(path):
    return not (getattr(path.lstat(),'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT)


def uninstall_plan(folders):
    app_root=Path(folders['local'])/'Programs/Foul Imp'
    marker=app_root/'foul-imp-install.json'
    if not marker.is_file() or app_root.resolve()!=app_root.absolute() or not ordinary(marker):
        raise ValueError('No recognized Foul Imp installation was found for this account.')
    record=json.loads(marker.read_text(encoding='utf-8'))
    if not isinstance(record,dict) or record.get('app')!='Foul Imp':
        raise ValueError('The Foul Imp installation record is unrecognized.')
    targets=[]
    for child in app_root.iterdir():
        if not VERSION_DIRECTORY.fullmatch(child.name) or not ordinary(child) or not child.is_dir():
            continue
        executable=child/'Foul Imp.exe'
        if executable.is_file() and ordinary(executable):
            if file_digest(executable).startswith(child.name[-8:].lower()):
                targets.append(str(executable))
    return {'appRoot':str(app_root),'desktop':str(folders['desktop']),'programs':str(folders['programs']),
            'targets':targets}


def start_uninstall(resources,plan):
    script=(resources/'tools/uninstall.ps1').read_text(encoding='utf-8')
    command=b64encode(script.encode('utf-16-le')).decode('ascii')
    process=subprocess.Popen([powershell_path(),'-NoProfile','-NonInteractive','-EncodedCommand',command],
                             stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
    with process.stdin as stream:
        stream.write(json.dumps({**plan,'launcher':os.getpid()}).encode('utf-8'))
