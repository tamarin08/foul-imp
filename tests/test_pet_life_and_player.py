import unittest,sys,io,wave,threading,ctypes as C
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.pet_life import PetCare,disposition
from foul_imp.core import State
from foul_imp.pcm_player import play_pcm,Header
from foul_imp.voice import Voice,bundled_command
from unittest.mock import patch

def audio():
    out=io.BytesIO()
    with wave.open(out,'wb') as target:target.setnchannels(1);target.setsampwidth(2);target.setframerate(22050);target.writeframes(b'\0'*2204)
    return out.getvalue()

class Driver:
    def __init__(self,cancel=None,fail=False):self.calls=[];self.cancel=cancel;self.fail=fail
    def waveOutOpen(self,*args):self.calls.append('open');return 0
    def waveOutPrepareHeader(self,*args):self.calls.append('prepare');return 0
    def waveOutWrite(self,handle,pointer,size):
        self.calls.append('write')
        if self.fail:return 1
        if self.cancel:self.cancel.set()
        else:C.cast(pointer,C.POINTER(Header)).contents.flags|=1
        return 0
    def waveOutReset(self,*args):self.calls.append('reset');return 0
    def waveOutUnprepareHeader(self,*args):self.calls.append('unprepare');return 0
    def waveOutClose(self,*args):self.calls.append('close');return 0

class PetLifeTests(unittest.TestCase):
    def test_care_is_cosmetic_persistent_and_throttled(self):
        state=State();before=(state.satisfaction,state.credits,state.completed_count,list(state.tasks));care=PetCare(state.pet)
        self.assertTrue(care.care('scratch',100));self.assertFalse(care.care('scratch',101));self.assertTrue(care.care('snack',101))
        self.assertEqual(state.pet.care_count,2);self.assertEqual(state.pet.bond,12)
        self.assertEqual(before,(state.satisfaction,state.credits,state.completed_count,state.tasks));self.assertEqual(State.from_dict(state.to_dict()).pet,state.pet)
    def test_no_offline_neglect_and_rest_recovers(self):
        state=State();care=PetCare(state.pet);energy=state.pet.energy;care.tick(3600,False);self.assertEqual(state.pet.energy,energy)
        care.tick(5,True);self.assertGreater(state.pet.energy,energy)
        state.pet.energy=10;self.assertEqual(disposition(state.pet),'sleepy')
    def test_legacy_and_invalid_care(self):
        raw=State().to_dict();raw.pop('pet');State.from_dict(raw)
        for field,value in (('bond',-1),('energy',float('nan')),('care_count',True)):
            raw=State().to_dict();raw['pet'][field]=value
            with self.assertRaises(ValueError):State.from_dict(raw)
    def test_native_player_cleanup_on_finish_cancel_and_error(self):
        for mode in ('finish','cancel','error'):
            cancel=threading.Event();driver=Driver(cancel if mode=='cancel' else None,mode=='error')
            if mode=='error':
                with self.assertRaises(OSError):play_pcm(audio(),cancel,api=driver)
            else:play_pcm(audio(),cancel,api=driver)
            self.assertEqual(driver.calls,['open','prepare','write','reset','unprepare','close'])
    def test_cancel_before_play_does_not_open_device(self):
        cancel=threading.Event();cancel.set();driver=Driver();play_pcm(audio(),cancel,api=driver);self.assertEqual(driver.calls,[])
    def test_real_synthesis_reaches_native_player_and_loudness_animation_without_audio(self):
        state=State();root=Path(__file__).resolve().parents[1];voice=Voice(root,state.settings,state.imp);observed=[]
        def fake_play(raw,cancel,started):
            started();observed.append((raw[:4],voice.is_speaking,voice.speech_level))
            play_pcm(raw,cancel,api=Driver())
        with patch('foul_imp.voice.play_pcm',side_effect=fake_play):
            voice._play('This is a voice responsiveness check.',0,True,0,threading.Event(),None,state.imp.voice_seed)
        self.assertEqual(observed[0][:2],(b'RIFF',True));self.assertTrue(0<=observed[0][2]<=1);self.assertFalse(voice.is_speaking)
    def test_mood_changes_delivery_without_changing_pet_voice_seed(self):
        root=Path(__file__).resolve().parents[1]
        self.assertNotEqual(bundled_command(root,'B',35,42,'frustrated'),bundled_command(root,'B',35,42,'disappointed'))

if __name__=='__main__':unittest.main()
