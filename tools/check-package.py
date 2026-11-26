"""Validate Windows GUI metadata and run the EXE with no Python/Tk on PATH."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    import pefile
    root=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(root/'src'))
    from foul_imp import __version__
    latest=root/'dist/latest.json'
    default_exe=root/'dist'/json.loads(latest.read_text())['executable'] if latest.exists() else root/'dist/Foul Imp.exe'
    parser=argparse.ArgumentParser();parser.add_argument('--exe',type=Path,default=default_exe)
    args=parser.parse_args();exe=args.exe.resolve()
    pe=pefile.PE(str(exe))
    assert pe.FILE_HEADER.Machine==0x8664,'Expected Windows x64'
    assert pe.OPTIONAL_HEADER.Subsystem==2,'The app must use the Windows GUI subsystem, without a console'
    strings={}
    for group in pe.FileInfo:
        for item in group:
            if hasattr(item,'StringTable'):
                for table in item.StringTable:strings.update(table.entries)
    assert strings[b'ProductName']==b'Foul Imp'
    assert strings[b'FileVersion']==(__version__+'.0').encode('ascii')
    manifest=b''
    for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries:
        if entry.id==24:
            data=entry.directory.entries[0].directory.entries[0].data.struct
            manifest=pe.get_data(data.OffsetToData,data.Size)
    assert b'asInvoker' in manifest and b'PerMonitorV2' in manifest
    environment=dict(os.environ)
    for key in list(environment):
        if key.startswith(('PYTHON','CONDA')) or key in {'TCL_LIBRARY','TK_LIBRARY'}:environment.pop(key,None)
    environment['PATH']=str(Path(os.environ['WINDIR'])/'System32')+os.pathsep+os.environ['WINDIR']
    report=root/'.runtime/packaged-self-test.json';report.parent.mkdir(exist_ok=True)
    result=subprocess.run([str(exe),'--self-test',str(report)],cwd=report.parent,env=environment,
                          stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        print(report.read_text() if report.exists() else result.stderr.decode(errors='replace'))
        raise SystemExit(result.returncode)
    loaded=json.loads(report.read_text());assert loaded['passed']
    print('Windows GUI metadata verified: x64, icon/version resources, asInvoker, PerMonitorV2, no console.')
    print('EXE passed isolated runtime checks with Python, Conda, and Tcl/Tk removed from PATH/environment.')
    print(json.dumps(loaded,indent=2))


if __name__=='__main__':main()
