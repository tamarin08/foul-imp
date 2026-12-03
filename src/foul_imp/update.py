"""Validate and install an explicitly selected offline Windows release."""
from contextlib import contextmanager
import ctypes as C
from ctypes import wintypes as W
from dataclasses import dataclass
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from . import __version__
from .install import file_digest, install_application, install_folders

EXECUTABLE='Foul Imp.exe'
MANIFEST='update.json'
MAX_EXE_SIZE=256*1024*1024


def version_parts(text):
    if not isinstance(text,str) or not re.fullmatch(r'(?:0|[1-9][0-9]{0,4})(?:\.(?:0|[1-9][0-9]{0,4})){2}',text):
        raise ValueError('Invalid Foul Imp release version.')
    return tuple(map(int,text.split('.')))


def executable_identity(path):
    version=C.WinDLL('version')
    version.GetFileVersionInfoSizeW.argtypes=[W.LPCWSTR,C.POINTER(W.DWORD)]
    version.GetFileVersionInfoSizeW.restype=W.DWORD
    version.GetFileVersionInfoW.argtypes=[W.LPCWSTR,W.DWORD,W.DWORD,C.c_void_p]
    version.VerQueryValueW.argtypes=[C.c_void_p,W.LPCWSTR,C.POINTER(C.c_void_p),C.POINTER(W.UINT)]
    size=version.GetFileVersionInfoSizeW(str(path),None)
    if not 0<size<=1024*1024:
        raise ValueError('The update does not contain a Windows release executable.')
    data=C.create_string_buffer(size)
    if not version.GetFileVersionInfoW(str(path),0,size,data):
        raise ValueError('Windows could not read the update executable version.')

    def read(key):
        result=C.c_void_p()
        length=W.UINT()
        if not version.VerQueryValueW(data,'\\StringFileInfo\\040904B0\\'+key,C.byref(result),C.byref(length)) or not length.value:
            raise ValueError('The update executable is missing its product metadata.')
        return C.wstring_at(result,length.value-1)

    return read('ProductName'),read('ProductVersion')


@dataclass(frozen=True)
class Update:
    executable: Path
    version: str
    digest: str

    def install(self,resources,folders=None,*,current=__version__):
        folders=folders or install_folders()
        installed=Path(folders['local'])/'Programs/Foul Imp/foul-imp-install.json'
        newer_than=version_parts(current)
        if installed.is_file():
            record=json.loads(installed.read_text(encoding='utf-8'))
            if not isinstance(record,dict) or record.get('app')!='Foul Imp':
                raise ValueError('The existing installation record is unrecognized.')
            newer_than=max(newer_than,version_parts(record.get('version')))
        if version_parts(self.version)<=newer_than:
            raise ValueError('Choose a release newer than the running and installed versions.')
        return install_application(self.executable,resources,folders,version=self.version,expected_digest=self.digest)


@contextmanager
def read_update(path):
    with TemporaryDirectory(prefix='FoulImp-update-') as directory:
        executable=Path(directory)/EXECUTABLE
        try:
            with ZipFile(path) as bundle:
                if sorted(bundle.namelist())!=sorted((EXECUTABLE,MANIFEST)):
                    raise ValueError('Choose a Foul Imp update ZIP with its original contents.')
                metadata=bundle.getinfo(MANIFEST)
                payload=bundle.getinfo(EXECUTABLE)
                if not 0<metadata.file_size<=4096 or not 0<payload.file_size<=MAX_EXE_SIZE:
                    raise ValueError('The update package exceeds its size limits.')
                document=json.loads(bundle.read(metadata))
                if not isinstance(document,dict) or document.get('product')!='Foul Imp' or document.get('format')!=1:
                    raise ValueError('This is not a supported Foul Imp update package.')
                release=document.get('version')
                version_parts(release)
                digest=document.get('sha256')
                if not isinstance(digest,str) or not re.fullmatch('[0-9a-f]{64}',digest):
                    raise ValueError('The update is missing a valid checksum.')
                if document.get('bytes')!=payload.file_size:
                    raise ValueError('The update executable does not match the package size.')
                with bundle.open(payload) as source,executable.open('wb') as target:
                    shutil.copyfileobj(source,target,1024*1024)
        except (BadZipFile,NotImplementedError,RuntimeError,UnicodeError) as error:
            raise ValueError('The update ZIP is unreadable or damaged.') from error
        if file_digest(executable)!=digest:
            raise ValueError('The update checksum does not match. Get a fresh copy of the release.')
        if executable_identity(executable)!=('Foul Imp',release):
            raise ValueError('The executable product or version does not match the update package.')
        yield Update(executable,release,digest)
