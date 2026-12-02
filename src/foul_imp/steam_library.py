"""Read local Steam library manifests and suggest exact executable paths."""
from dataclasses import dataclass
from pathlib import Path
import os
import re
import stat

from .core import protected

PAIR = re.compile(r'^\s*"([^"\r\n]+)"[ \t]+"((?:\\.|[^"\\\r\n])*)"', re.MULTILINE)
MANIFEST_LIMIT = 2_000_000


@dataclass(frozen=True)
class Game:
    name: str
    folder: Path
    executables: tuple[Path, ...]


def fields(path):
    try:
        with path.open('rb') as stream:
            raw = stream.read(MANIFEST_LIMIT+1)
        if len(raw)>MANIFEST_LIMIT:
            return []
    except OSError:
        return []
    return [(key.casefold(),value.replace('\\\\','\\').replace('\\"','"'))
            for key,value in PAIR.findall(raw.decode('utf-8-sig',errors='replace'))]


def steam_root():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam') as key:
            path=Path(winreg.QueryValueEx(key,'SteamPath')[0])
        if path.is_dir():
            return path
    except (OSError,TypeError):
        pass
    candidate=Path(os.environ.get('ProgramFiles(x86)',r'C:\Program Files (x86)'))/'Steam'
    return candidate if candidate.is_dir() else None


def regular_local(path):
    try:
        return not path.is_symlink() and not (getattr(path.lstat(),'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT)
    except OSError:
        return False


def library_paths(root):
    found=[root]
    for key,value in fields(root/'steamapps/libraryfolders.vdf'):
        path=Path(value)
        if (key=='path' or key.isdecimal()) and path.is_absolute() and not value.startswith(('\\\\','//')):
            found.append(path)
    return tuple(dict.fromkeys(found))[:32]


def ranked_executables(folder,title):
    candidates=[]
    token=lambda text:re.sub('[^a-z0-9]','',text.casefold())
    title_key=token(title)
    visited=0
    for current,dirs,files in os.walk(folder,followlinks=False):
        visited+=1
        if visited>1500:
            break
        current=Path(current)
        depth=len(current.relative_to(folder).parts)
        ignored={'redist','_commonredist','redistributables','installers','support','crashreportclient'}
        dirs[:]=[name for name in dirs if depth<6 and name.casefold() not in ignored and regular_local(current/name)]
        for name in files:
            path=current/name
            if path.suffix.casefold()!='.exe' or protected(str(path)) or not regular_local(path):
                continue
            key=token(path.stem)
            if any(word in key for word in ('uninstall','crashreport','crashpad','vcredist','dxsetup','dotnet','easyanticheat','battleye','setup','updater','unitycrash')):
                continue
            rank=(4 if '-shipping' in path.stem.casefold() else 0)+(3 if title_key and key.startswith(title_key) else 0)
            if 'launcher' in key:
                rank-=3
            candidates.append((-rank,depth,str(path).casefold(),path))
    return tuple(item[-1] for item in sorted(candidates)[:12])


def scan_library(root):
    games=[]
    root=Path(root)
    if root.name.casefold()=='steamapps':
        root=root.parent
    for library in library_paths(root):
        if not regular_local(library) or not regular_local(library/'steamapps'):
            continue
        common=library/'steamapps/common'
        if not regular_local(common):
            continue
        for manifest in (library/'steamapps').glob('appmanifest_*.acf'):
            if len(games)>=1000:
                break
            if not regular_local(manifest):
                continue
            info=dict(fields(manifest))
            directory=info.get('installdir','')
            if not directory or directory in {'.','..'} or any(c in directory for c in '/\\:'):
                continue
            folder=common/directory
            if not folder.is_dir() or not regular_local(folder):
                continue
            name=info.get('name') or directory
            games.append(Game(name,folder,ranked_executables(folder,name)))
    return sorted(games,key=lambda game:game.name.casefold())
