from pathlib import Path
import sys,unittest,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.core import State
from foul_imp.voice import bundled_command,PRESETS
ROOT=Path(__file__).resolve().parents[1]

class GeneratedVoice(unittest.TestCase):
    def test_default_is_b_and_all_styles_are_gremlin_like(self):
        self.assertEqual(State().settings.voice_preset,'B')
        for pitch,speed,gap,_ in PRESETS.values():self.assertTrue(pitch>=70 and speed>=180 and gap<=1)
    def test_each_identity_generates_and_persists_voice(self):
        a=State();b=State();self.assertNotEqual(a.imp.voice_seed,b.imp.voice_seed)
        restored=State.from_dict(a.to_dict());self.assertEqual(restored.imp.voice_seed,a.imp.voice_seed)
        self.assertEqual(bundled_command(ROOT,'B',35,a.imp.voice_seed),bundled_command(ROOT,'B',35,restored.imp.voice_seed))
        self.assertGreater(len({tuple(bundled_command(ROOT,'B',35,seed)) for seed in range(1,31)}),25)
    def test_legacy_identity_gets_voice_and_rejects_invalid_seed(self):
        raw=State().to_dict();raw['imp'].pop('voice_seed');self.assertGreater(State.from_dict(raw).imp.voice_seed,0)
        for value in (True,0,-1,'seed',2147483647):
            raw['imp']['voice_seed']=value
            with self.assertRaises(ValueError):State.from_dict(raw)
    def test_different_generated_voices_synthesize_different_audio(self):
        outputs=[]
        for seed in (42,43):
            result=subprocess.run(bundled_command(ROOT,'B',35,seed),input=b'Your desk is mine now.',capture_output=True,timeout=20,creationflags=subprocess.CREATE_NO_WINDOW)
            self.assertEqual(result.returncode,0);self.assertTrue(result.stdout.startswith(b'RIFF'));outputs.append(result.stdout)
        self.assertNotEqual(outputs[0],outputs[1])

if __name__=='__main__':unittest.main()
