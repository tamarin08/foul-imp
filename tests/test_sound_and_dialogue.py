from array import array
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import patch
import wave

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from foul_imp.core import State
from foul_imp.sfx import SoundEffects,scaled_wav
from foul_imp.voice import Voice


class SoundDesign(unittest.TestCase):
    def test_original_assets_are_consistent_and_not_clipped(self):
        manifest=json.loads((ROOT/'assets/audio/sfx/manifest.json').read_text())
        self.assertEqual(manifest['license'],'CC0-1.0');self.assertEqual(len(manifest['effects']),12)
        for name,item in manifest['effects'].items():
            with self.subTest(name=name):
                raw=(ROOT/'assets/audio/sfx'/item['file']).read_bytes()
                self.assertEqual(sha256(raw).hexdigest(),item['sha256'])
                with wave.open(io.BytesIO(raw),'rb') as w:
                    self.assertEqual((w.getframerate(),w.getsampwidth(),w.getnchannels()),(48000,2,2))
                    self.assertLess(w.getnframes()/w.getframerate(),1.0)
                    pcm=array('h',w.readframes(w.getnframes()))
                self.assertLessEqual(max(abs(x) for x in pcm),round(32768*.471))
                self.assertEqual(list(pcm[:2])+list(pcm[-2:]),[0,0,0,0])
    def test_gain_is_attenuation_and_mute_is_silence(self):
        raw=(ROOT/'assets/audio/sfx/squish.wav').read_bytes()
        for gain in (0,25,100):
            with wave.open(io.BytesIO(scaled_wav(raw,gain)),'rb') as w:pcm=array('h',w.readframes(w.getnframes()))
            self.assertLessEqual(max(abs(x) for x in pcm),round(32768*.471*gain/100)+1)
    def test_disabled_sound_does_not_queue(self):
        s=State().settings;s.sfx_enabled=False
        with patch('foul_imp.sfx.winsound.PlaySound'):
            fx=SoundEffects(ROOT,s)
            try:self.assertEqual(fx.play('squish'),0.);self.assertIsNone(fx.pending)
            finally:fx.close()
    def test_stop_cancels_sound_still_being_prepared(self):
        entered=threading.Event();release=threading.Event();done=threading.Event();original=scaled_wav
        def slow(raw,gain):
            entered.set();release.wait(2);result=original(raw,gain);done.set();return result
        calls=[]
        with patch('foul_imp.sfx.scaled_wav',side_effect=slow),patch('foul_imp.sfx.winsound.PlaySound',side_effect=lambda *a:calls.append(a)):
            fx=SoundEffects(ROOT,State().settings)
            try:
                self.assertGreater(fx.play('squish'),0);self.assertTrue(entered.wait(1))
                fx.stop();release.set();self.assertTrue(done.wait(1))
            finally:release.set();fx.close()
        self.assertTrue(all(call[0] is None for call in calls),'No stale file playback after stop')
    def test_delayed_speech_is_cancelled_before_engine_launch(self):
        settings=State().settings;settings.sound=True
        with patch('foul_imp.voice.subprocess.Popen') as process:
            voice=Voice(ROOT,settings);voice.speak('Cancelled test',delay=1.5);voice.stop()
            self.assertFalse(process.called)
    def test_cue_waits_for_actual_preparation_and_playback(self):
        entered=threading.Event();release=threading.Event();started=threading.Event();original=scaled_wav
        def slow(raw,gain):
            entered.set();release.wait(2);return original(raw,gain)
        with patch('foul_imp.sfx.scaled_wav',side_effect=slow),patch('foul_imp.sfx.winsound.PlaySound',side_effect=lambda *a:started.set() if a[0] else None):
            fx=SoundEffects(ROOT,State().settings)
            try:
                cue=fx.cue('dial',audition=True);self.assertTrue(entered.wait(1))
                self.assertFalse(cue.finished.is_set());self.assertFalse(started.is_set())
                release.set();self.assertTrue(started.wait(1));self.assertTrue(cue.finished.wait(1))
            finally:release.set();fx.close()
    def test_cancelled_cue_releases_waiting_speech(self):
        with patch('foul_imp.sfx.winsound.PlaySound'):
            fx=SoundEffects(ROOT,State().settings)
            try:
                cue=fx.cue('squish');fx.stop();self.assertTrue(cue.finished.wait(.1))
            finally:fx.close()
    def test_voice_waits_for_cue_before_engine_launch(self):
        waiting=threading.Event();launched=threading.Event()
        class WatchedEvent(threading.Event):
            def wait(self,timeout=None):waiting.set();return super().wait(timeout)
        ready=WatchedEvent();settings=State().settings;settings.sound=True
        with patch('foul_imp.voice.subprocess.Popen') as process:
            process.return_value.communicate.return_value=(b'',b'')
            process.return_value.returncode=0;process.return_value.poll.return_value=0
            process.side_effect=lambda *a,**kw:(launched.set() or process.return_value)
            voice=Voice(ROOT,settings)
            try:
                voice.speak('Timing test',ready=ready)
                self.assertTrue(waiting.wait(1));self.assertFalse(launched.is_set())
                ready.set();self.assertTrue(launched.wait(1))
            finally:voice.stop()


class DialogueBank(unittest.TestCase):
    def test_stable_ids_and_original_bank_size(self):
        rules=json.loads((ROOT/'assets/dialogue/en.json').read_text(encoding='utf-8'))
        ids=[];lines=[]
        for kind,rule in rules.items():
            for line in rule['lines']:
                ids.append(line['id']);lines.append(line['text'])
                self.assertTrue(line['id'].startswith(kind+'.'))
                self.assertLessEqual(len(line['text']),160)
        self.assertGreaterEqual(len(ids),150);self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(len(lines),len(set(lines)))
    def test_sound_settings_are_validated_and_older_profiles_migrate(self):
        raw=State().to_dict();raw['settings'].pop('sfx_enabled');raw['settings'].pop('sfx_volume')
        s=State.from_dict(raw);self.assertTrue(s.settings.sfx_enabled);self.assertEqual(s.settings.sfx_volume,25)
        raw['settings']['sfx_volume']=101
        with self.assertRaises(ValueError):State.from_dict(raw)


if __name__=='__main__':unittest.main()
