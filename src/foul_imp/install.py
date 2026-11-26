"""Per-user app copy and ordinary Desktop/Start-menu shortcuts; no startup changes."""
import ctypes as C
from ctypes import wintypes as W
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from . import __version__


def known_folder(identifier):
    shell=C.WinDLL('shell32');shell.SHGetFolderPathW.argtypes=[W.HWND,C.c_int,W.HANDLE,W.DWORD,W.LPWSTR]
    buffer=C.create_unicode_buffer(32768)
    if shell.SHGetFolderPathW(None,identifier,None,0,buffer)!=0 or not buffer.value:raise OSError('Windows could not locate the user app folders')
    return Path(buffer.value)


def install_application(executable,resources,folders=None,create_shortcuts=True):
    source=Path(executable).resolve()
    if not source.is_file() or source.suffix.casefold()!='.exe':raise ValueError('A built Windows executable is required')
    folders=folders or {'local':known_folder(0x1c),'desktop':known_folder(0x10),'programs':known_folder(0x02)}
    app_root=Path(folders['local'])/'Programs/Foul Imp';marker=app_root/'foul-imp-install.json'
    if marker.exists():
        previous=json.loads(marker.read_text(encoding='utf-8'))
        if not isinstance(previous,dict) or previous.get('app')!='Foul Imp':raise ValueError('This install folder contains an unrecognized installation record')
    digest=sha256(source.read_bytes()).hexdigest()
    destination=app_root/f'{__version__}-{digest[:8]}'/'Foul Imp.exe'
    destination.parent.mkdir(parents=True,exist_ok=True)
    if destination.exists():
        if sha256(destination.read_bytes()).hexdigest()!=digest:raise ValueError('The existing app copy is different; it has been left untouched')
    else:shutil.copy2(source,destination)
    license_path=Path(resources)/'assets/audio/LICENSE.txt'
    if license_path.exists():shutil.copy2(license_path,destination.parent/'SOUND-LICENSE.txt')
    links=[]
    if create_shortcuts:
        payload={'target':str(destination),'source':str(source),'appRoot':str(app_root),
                 'desktop':str(folders['desktop']),'programs':str(folders['programs'])}
        script=(Path(resources)/'tools/install-shortcuts.ps1').read_text(encoding='utf-8')
        result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],
            input=json.dumps(payload).encode('utf-8'),capture_output=True,timeout=20,creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode:raise OSError('Windows could not create the app shortcuts. The EXE copy is available in your local Programs folder.')
        links=json.loads(result.stdout.decode('utf-8-sig'))['shortcuts']
    record={'app':'Foul Imp','version':__version__,'executable':str(destination),'sha256':digest,'shortcuts':links}
    temporary=marker.with_suffix('.tmp');temporary.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');temporary.replace(marker)
    return record
