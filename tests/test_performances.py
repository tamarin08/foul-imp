import sys,time,json,wave,io
from pathlib import Path
from array import array
from unittest import TestCase
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.app import App,ROOT
from foul_imp.core import State
from foul_imp.sfx import scaled_wav,CARTOON_DEFAULTS
from foul_imp.behaviors import gesture_pose

class Performances(TestCase):
    def test_flame_cancel_does_not_change_persisted_mood_or_tasks(self):
        app=Mock();app.state=State();before=app.state.to_dict();app.arcade_window=None
        app.behaviors.rng.uniform.return_value=240
        App.cancel_performance(app)
        self.assertEqual(app.state.to_dict(),before);self.assertEqual(app.challenge_until,0)
        self.assertIsNone(app.reactions.current);app.stop_audio.assert_called_once()
        self.assertEqual(app.pet_layer.gesture_until,0)

    def test_challenge_squish_opens_cancellable_invitation(self):
        app=Mock();app.tutorial=None;app.challenge_prompt=None;app.challenge_until=time.monotonic()+20;app.pending_challenge='rps'
        app.engine.paused.return_value=False;app.runtime_resting=False
        with patch('foul_imp.app.HazardPrompt') as prompt:
            App.challenge_squish(app)
            prompt.assert_called_once();self.assertEqual(app.challenge_until,0)
            prompt.call_args.args[2]();app.start_arcade.assert_called_once_with('rps')
        app.challenge_prompt=None;App.challenge_squish(app);app.squish_reaction.assert_called_once()

    def test_pending_prompt_is_not_duplicated(self):
        app=Mock();app.tutorial=None;app.challenge_prompt=object()
        with patch('foul_imp.app.HazardPrompt') as prompt:App.challenge_squish(app);prompt.assert_not_called()

    def test_resize_expression_groups_and_tippy_stretch(self):
        rules=json.loads((ROOT/'assets/dialogue/en.json').read_text(encoding='utf-8'))
        self.assertEqual({x['expression'] for x in rules['size_down']['lines']},{'frustrated','peeved','disappointed'})
        self.assertEqual({x['expression'] for x in rules['size_up']['lines']},{'smug','gloating','jovial'})
        x,y=gesture_pose('tippy',1);self.assertLess(x,1);self.assertGreater(y,1.08)

    def test_cartoon_catalog_level_format_and_cue_lengths(self):
        folder=ROOT/'assets/audio/sfx';manifest=json.loads((folder/'cartoon/manifest.json').read_text())
        self.assertEqual(len(manifest['effects']),50)
        for item in manifest['effects'].values():
            raw=(folder/item['file']).read_bytes()
            with wave.open(io.BytesIO(scaled_wav(raw,100))) as wav:
                self.assertEqual(wav.getframerate(),44100);samples=array('h',wav.readframes(wav.getnframes()))
            self.assertLessEqual(max(abs(x) for x in samples),15300)
        for name in CARTOON_DEFAULTS.values():self.assertLessEqual(manifest['effects'][name]['seconds'],1.5)
