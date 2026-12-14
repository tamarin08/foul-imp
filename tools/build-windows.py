"""Build a console-free Windows EXE with Python/Tk and the app's runtime assets."""
from pathlib import Path
import importlib.metadata
import json
import shutil
import subprocess
import sys
import hashlib
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from foul_imp import __version__
from foul_imp.update import EXECUTABLE,MANIFEST


def main():
    if sys.platform!='win32':raise SystemExit('Build this Windows application on Windows.')
    release=ROOT/'dist'/__version__
    licenses=ROOT/'build/runtime-licenses';licenses.mkdir(parents=True,exist_ok=True)
    for candidate in [Path(sys.base_prefix)/'LICENSE.txt',Path(sys.base_prefix)/'LICENSE_PYTHON.txt',Path(sys.base_prefix)/'LICENSE']:
        if candidate.is_file():shutil.copy2(candidate,licenses/'Python-LICENSE.txt');break
    else:raise SystemExit('Python runtime license not found; cannot produce a distribution.')
    for pattern in ['tcl/**/license.terms','Library/lib/tcl*/license.terms','Library/lib/tk*/license.terms']:
        for candidate in Path(sys.base_prefix).glob(pattern):
            shutil.copy2(candidate,licenses/(candidate.parent.name+'-license.terms'))
    # Preserve component notices from the actual Conda runtime used for this build.
    for component in ('tk','openssl','libffi','bzip2','zlib','libzlib','xz','liblzma'):
        for record in (Path(sys.base_prefix)/'conda-meta').glob(f'{component}-*.json'):
            metadata=json.loads(record.read_text())
            if metadata.get('name')!=component:continue
            origin=Path(sys.base_prefix)/'pkgs'/record.stem/'info/licenses'
            if origin.is_dir():shutil.copytree(origin,licenses/component,dirs_exist_ok=True)
    tz_distribution=importlib.metadata.distribution('tzdata')
    for item in tz_distribution.files or []:
        if 'licenses' in item.parts:
            target=licenses/'tzdata'/item.name;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(tz_distribution.locate_file(item),target)
    command=[sys.executable,'-m','PyInstaller','--noconfirm','--onefile','--windowed','--noupx',
        '--name','Foul Imp','--paths',str(ROOT/'src'),'--hidden-import','tzdata','--collect-data','tzdata','--distpath',str(release),
        '--workpath',str(ROOT/'build/pyinstaller'),'--specpath',str(ROOT/'build'),
        '--icon',str(ROOT/'assets/icon/foul-imp.ico'),'--version-file',str(ROOT/'packaging/windows-version.txt'),
        '--manifest',str(ROOT/'packaging/windows.manifest')]
    browser_bundle=ROOT/'build/browser_bundle'
    shutil.copytree(ROOT/'browser/extension',browser_bundle/'extension',dirs_exist_ok=True)
    subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--onefile','--console','--noupx',
        '--name','Foul Imp Browser Bridge','--paths',str(ROOT/'src'),'--distpath',str(browser_bundle),
        '--workpath',str(ROOT/'build/browser-pyinstaller'),'--specpath',str(ROOT/'build'),
        str(ROOT/'src/foul_imp/native_browser.py')],cwd=ROOT,check=True)
    agent_bundle=ROOT/'build/agent_bundle'
    subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--onefile','--console','--noupx',
        '--name','FoulImpAgent','--paths',str(ROOT/'src'),'--distpath',str(agent_bundle),
        '--workpath',str(ROOT/'build/agent-pyinstaller'),'--specpath',str(ROOT/'build'),
        str(ROOT/'src/foul_imp/agent.py')],cwd=ROOT,check=True)
    data=[(agent_bundle/'FoulImpAgent.exe','agent_bundle'),(ROOT/'assets/dialogue','assets/dialogue'),(ROOT/'assets/audio','assets/audio'),
          (ROOT/'vendor/espeak-ng','vendor/espeak-ng'),(browser_bundle,'browser_bundle'),
          (ROOT/'assets/icon','assets/icon'),(ROOT/'assets/sprites/manifest.json','assets/sprites'),
          (ROOT/'tools/speak.ps1','tools'),(ROOT/'tools/install-shortcuts.ps1','tools'),
          (ROOT/'tools/uninstall.ps1','tools'),(licenses,'licenses')]
    data.append((ROOT/'assets/materials','assets/materials'))
    for name in ('alloy','stock','mahogany'):
        data.append((ROOT/'site'/f'{name}.png','site'))
    for size in (256,1024):
        for asset in sorted((ROOT/'assets/sprites').glob(f'*-{size}.png')):data.append((asset,'assets/sprites'))
    for source,dest in data:command.extend(['--add-data',f'{source};{dest}'])
    command.append(str(ROOT/'run.py'))
    subprocess.run(command,cwd=ROOT,check=True)
    exe=release/'Foul Imp.exe'
    report={'product':'Foul Imp','version':__version__,'python':sys.version,'pyinstaller':importlib.metadata.version('pyinstaller'),'tzdata':tz_distribution.version,
            'executable':'Foul Imp.exe','mode':'single-file Windows GUI application; asInvoker; PerMonitorV2',
            'runtime_dependencies':'Python and Tk bundled; no external Python required. Offline eSpeak NG, voice data, runtime DLLs, notices and corresponding source are bundled.',
            'sha256':hashlib.sha256(exe.read_bytes()).hexdigest()}
    update_bundle=release/f'Foul-Imp-{__version__}-update.zip'
    with ZipFile(update_bundle,'w') as bundle:
        bundle.writestr(MANIFEST,json.dumps({'format':1,'product':'Foul Imp','version':__version__,
                                            'bytes':exe.stat().st_size,'sha256':report['sha256']}))
        bundle.write(exe,EXECUTABLE)
    instructions=f'FOUL IMP {__version__}\n\nDouble-click Foul Imp.exe. Python is bundled; no commands or administrator access are required.\nSettings > App > Add app shortcuts creates a per-user installed copy and Desktop / Start Menu icons.\nUse Uninstall Foul Imp from the Start menu to remove the installed app and keep your profile.\nSettings > App > Install update from file applies a newer Foul Imp release ZIP.\nQuit an older version from its tray menu before upgrading. Reopening the same version brings up its existing control room.\n\nClick the round channel dial for quick tasks, focus, breaks and website controls. Choose Control room for advanced settings.\nOpen EZ Ban Manager from the pet menu to create app groups, capture an app, or bulk-add games discovered from your own Steam libraries. Press the TV body to squish; drag to move.\nDrag any wooden cabinet corner to resize (128-768 px, proportions fixed).\nRight-click the pet for Mute, Unmute, transparency and dialogue appearance. Tap the flames to interrupt speech. Click the brown panel to add tasks in Imp Calendar. Settings controls size, voice, sound effects and optional task imports.\nInvitation-only games: Ratings War, Dial Hunt, Drop Three, High Voltage, VS RPG (1-4), Dead Air (1-3), Rock / Paper / Scissors (R/P/S), Snake versus the Imp (Arrows/WASD, Space pauses).\nSnake starts when you choose Start round and pauses when you switch away.\nRename your Imp under Settings > App.\nMute all and Pause are always available in the control room; the tray also offers quick task entry, EZ Ban Manager, audio and recovery actions. Use Win+B to reach the tray with the keyboard.\n\nEnforcement starts disabled and Preview starts enabled. Canvas is unconnected by default.\n\nProfile and bounded logs: %LOCALAPPDATA%\\FoulImp\nOriginal royalty-free sound-effect license: SOUND-LICENSE.txt\nBundled runtime notices are included inside the executable.\n'
    for directory in (release,ROOT/'dist'):
        (directory/'build-info.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        shutil.copy2(ROOT/'assets/audio/LICENSE.txt',directory/'SOUND-LICENSE.txt')
        (directory/'START HERE.txt').write_text(instructions,encoding='utf-8')
    (ROOT/'dist/latest.json').write_text(json.dumps({'version':__version__,'executable':__version__+'/Foul Imp.exe'},indent=2)+'\n',encoding='utf-8')
    # Publish the familiar alias atomically if it is not locked by a running copy.
    temporary=ROOT/'dist/Foul Imp.update.tmp'
    try:
        shutil.copy2(exe,temporary);temporary.replace(ROOT/'dist/Foul Imp.exe')
    except OSError:
        temporary.unlink(missing_ok=True)
        print('A running copy retained its EXE. The new versioned release is ready.')
    print('Built:',exe)


if __name__=='__main__':main()
