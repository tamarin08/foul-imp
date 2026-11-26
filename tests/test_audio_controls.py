from pathlib import Path
import sys,unittest
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.core import State
from foul_imp.app import App
from foul_imp.windows import quit_existing,pet_class_name

class AudioControls(unittest.TestCase):
    def app(self):
        app=Mock();app.state=State();return app
    def test_new_profiles_have_voice_and_effects_on(self):
        settings=State().settings
        self.assertTrue(settings.sound);self.assertTrue(settings.sfx_enabled);self.assertEqual(settings.voice_engine,'bundled')
    def test_saved_mute_survives_restart(self):
        state=State();state.settings.sound=False;state.settings.sfx_enabled=False
        restored=State.from_dict(state.to_dict());self.assertFalse(restored.settings.sound);self.assertFalse(restored.settings.sfx_enabled)
    def test_mute_stops_both_and_persists(self):
        app=self.app();App.mute_all(app)
        self.assertFalse(app.state.settings.sound);self.assertFalse(app.state.settings.sfx_enabled)
        app.stop_audio.assert_called_once();app.persist.assert_called_once()
    def test_unmute_restores_zero_levels_but_preserves_other_levels(self):
        for voice,effects,expected in ((0,0,(35,25)),(45,18,(45,18))):
            app=self.app();s=app.state.settings;s.volume=voice;s.sfx_volume=effects;s.sound=False;s.sfx_enabled=False
            App.unmute_all(app);self.assertTrue(s.sound and s.sfx_enabled);self.assertEqual((s.volume,s.sfx_volume),expected)
            app.persist.assert_called_once()
    def test_menu_allows_unmute_for_partial_and_zero_volume_cases(self):
        for speech,effects,volume,mute_state,unmute_state in ((True,True,35,'normal','disabled'),(False,False,35,'disabled','normal'),(True,False,35,'normal','normal'),(True,True,0,'normal','normal')):
            app=self.app();s=app.state.settings;s.sound=speech;s.sfx_enabled=effects;s.volume=volume
            App.update_audio_menu(app)
            self.assertEqual(app.menu.entryconfigure.call_args_list[0].kwargs['state'],mute_state)
            self.assertEqual(app.menu.entryconfigure.call_args_list[1].kwargs['state'],unmute_state)
    def test_quit_targets_only_matching_profile_and_is_bounded(self):
        class Function:
            def __init__(self,results):self.results=iter(results);self.calls=[]
            def __call__(self,*args):self.calls.append(args);return next(self.results)
        user=Mock();user.FindWindowW=Function([123,0]);user.SendMessageTimeoutW=Function([1])
        self.assertTrue(quit_existing('FoulImp.Activate.test',user))
        self.assertEqual(user.FindWindowW.calls[0],(pet_class_name('FoulImp.Activate.test'),None))
        self.assertEqual(user.SendMessageTimeoutW.calls[0][0:2],(123,0x10))
        user.FindWindowW=Function([123]);user.SendMessageTimeoutW=Function([0])
        self.assertFalse(quit_existing('FoulImp.Activate.test',user))

if __name__=='__main__':unittest.main()
