from pathlib import Path
import sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.core import State
from foul_imp.sfx import SoundEffects,CARTOON_DEFAULTS
ROOT=Path(__file__).resolve().parents[1]

class SoundRouting(unittest.TestCase):
    def setUp(self):
        self.patch=patch('foul_imp.sfx.winsound.PlaySound');self.patch.start()
        self.state=State();self.fx=SoundEffects(ROOT,self.state.settings)
    def tearDown(self):self.fx.close();self.patch.stop()
    def test_override_wins_over_pack_but_direct_preview_uses_exact_clip(self):
        self.state.settings.sound_overrides['complete']='cartoon_13'
        self.assertEqual(self.fx.resolve('complete'),'cartoon_13')
        self.assertEqual(self.fx.resolve('complete',True),'complete')
        self.state.settings.cartoon_sfx=False
        self.assertEqual(self.fx.resolve('complete'),'cartoon_13')
    def test_silent_reaction_does_not_queue_sound(self):
        self.state.settings.sound_overrides['game_offer']='silent'
        self.assertIsNone(self.fx.cue('game_offer'));self.assertIsNone(self.fx.pending)
    def test_removing_override_restores_selected_pack(self):
        self.state.settings.sound_overrides['complete']='error'
        self.state.settings.sound_overrides.pop('complete')
        self.assertEqual(self.fx.resolve('complete'),CARTOON_DEFAULTS['complete'])
        self.state.settings.cartoon_sfx=False;self.assertEqual(self.fx.resolve('complete'),'complete')
    def test_long_override_falls_back_without_delaying_dialogue(self):
        self.state.settings.sound_overrides['complete']='cartoon_07'
        self.assertEqual(self.fx.resolve('complete'),CARTOON_DEFAULTS['complete'])
    def test_mapping_roundtrip_and_older_profile(self):
        self.state.settings.sound_overrides={'complete':'cartoon_01','game_offer':'silent'}
        self.assertEqual(State.from_dict(self.state.to_dict()).settings.sound_overrides,self.state.settings.sound_overrides)
        raw=self.state.to_dict();raw['settings'].pop('sound_overrides')
        self.assertEqual(State.from_dict(raw).settings.sound_overrides,{})
    def test_bad_mappings_do_not_reach_player(self):
        for mapping in ({'unknown':'error'},{'complete':'../some.wav'},{'complete':True},[],{'complete':'cartoon_51'}):
            raw=self.state.to_dict();raw['settings']['sound_overrides']=mapping
            with self.assertRaises(ValueError):State.from_dict(raw)

if __name__=='__main__':unittest.main()
