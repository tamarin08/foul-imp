from datetime import datetime, timezone, timedelta
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import time
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.browser_control import BrowserPublisher, ORIGIN, read_policy, write_json
from foul_imp.core import Engine, State, stamp
from foul_imp.native_browser import serve


class BrowserControls(unittest.TestCase):
    def test_policy_uses_opt_in_preview_pause_leisure_and_desktop_availability(self):
        state = State()
        settings = state.settings
        settings.active_start = settings.active_end = 0
        settings.enabled = True
        settings.mode = 'strict'
        settings.browser_targets = ['youtu.be']
        engine = Engine(state)
        engine.start_focus(engine.add_task('Study').id,25)
        now = datetime.now(timezone.utc)
        with tempfile.TemporaryDirectory() as folder:
            pub = BrowserPublisher(Path(folder))
            def targets(awake=True,force_allow=False):
                pub.update(engine,now,now,awake,force_allow=force_allow)
                return read_policy(pub.path,int(time.time()*1000))['targets']
            self.assertEqual(targets(),[])
            settings.preview_only = False
            self.assertEqual(targets(),['youtu.be'])
            self.assertEqual(targets(awake=False),[])
            state.pause_until = stamp(now+timedelta(seconds=60))
            self.assertEqual(targets(),[])
            state.pause_until = None
            state.leisure_until = stamp(now+timedelta(seconds=60))
            self.assertEqual(targets(),[])
            state.leisure_until = None
            self.assertEqual(targets(True,True),[])
            settings.browser_targets = []
            self.assertEqual(targets(),[])

    def test_host_rejects_wrong_origin_unknown_command_and_large_message(self):
        def packet(message):
            payload = json.dumps(message).encode()
            return io.BytesIO(struct.pack('<I',len(payload))+payload)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            for source,origin in ((packet({'command':'policy'}),'https://example.com'),(packet({'command':'unknown'}),ORIGIN),(io.BytesIO(struct.pack('<I',513)),ORIGIN)):
                out = io.BytesIO()
                serve(source,out,path,origin)
                self.assertEqual(out.getvalue(),b'')
            now = int(time.time()*1000)
            value = dict(version=1,revision=now,targets=['youtube.com'],reason='Focus',expires=now+45000)
            write_json(path/'policy.json',value)
            out = io.BytesIO()
            serve(packet({'command':'policy'}),out,path,ORIGIN)
            self.assertEqual(json.loads(out.getvalue()[4:]),{'policy':value})
            self.assertIsNone(read_policy(path/'policy.json',now+45000))
            value['targets']=['example.com']
            write_json(path/'policy.json',value)
            self.assertIsNone(read_policy(path/'policy.json',now))

    def test_browser_targets_migrate_empty(self):
        raw = State().to_dict()
        raw['settings'].pop('browser_targets')
        self.assertEqual(State.from_dict(raw).settings.browser_targets,[])
        raw['settings']['browser_targets']=['https://youtube.com']
        with self.assertRaises(ValueError):
            State.from_dict(raw)
