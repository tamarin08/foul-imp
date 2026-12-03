"""Read-only Windows adapter probe plus offline speech-to-WAV validation."""
from pathlib import Path
import ctypes
from ctypes import wintypes
import json
import subprocess
import sys
import tempfile
import wave
import queue
import time

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
from foul_imp.windows import WindowsAdapter
from foul_imp.tray import TRAY_CALLBACK, TRAY_ICON_ID, Tray
from foul_imp.calendar_sync import FeedSecret

adapter=WindowsAdapter()
print(adapter.status)
print('Awake session:',adapter.awake(300))
fg=adapter.foreground()
print('Foreground identity resolvable:',fg is not None)  # no unrelated titles or paths
print('Primary work area:',adapter.work_area(0,0))
commands=queue.Queue()
tray=Tray(root/'assets/icon/foul-imp.ico',commands)
try:
    for _ in range(20):
        if tray.status!='Tray starting':break
        time.sleep(.05)
    print('Notification area:',tray.status)
    if tray.status=='Tray ready' and tray.version4:
        post=ctypes.windll.user32.PostMessageW
        post.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
        assert post(tray.hwnd,TRAY_CALLBACK,0,(TRAY_ICON_ID<<16)|0x401)
        assert commands.get(timeout=2)=='open'
        print('Explorer registered the accessible tray icon and its keyboard activation reached the app queue.')
finally:
    tray.close()
    tray.thread.join(timeout=2)
with tempfile.TemporaryDirectory(prefix='foul-imp-voice-') as tmp:
    secret=FeedSecret(Path(tmp)/'synthetic-feed.dpapi')
    synthetic='https://example.invalid/private-calendar.ics?token=synthetic-test-only'
    secret.save(synthetic)
    assert secret.load()==synthetic
    assert b'synthetic-test-only' not in secret.path.read_bytes()
    secret.clear()
    print('User-scoped feed credential encryption round-trip passed; no network request made.')
    path=Path(tmp)/'audition.wav'
    script=(root/'tools/speak.ps1').read_text(encoding='utf-8')
    result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],
                          input=json.dumps({'text':'Look what I made you do!','rate':0,'volume':35,'outputPath':str(path)}).encode('utf-8'),
                          capture_output=True,timeout=25)
    if result.returncode:
        print('Windows speech unavailable:',result.stderr.decode(errors='replace')[:800])
        sys.exit(1)
    with wave.open(str(path),'rb') as wav:
        assert wav.getnframes()>0
        print(f'Windows speech synthesized: {wav.getnchannels()} channel(s), {wav.getframerate()} Hz, {wav.getnframes()} frames. No audio played.')
