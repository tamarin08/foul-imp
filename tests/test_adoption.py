import sys,unittest,random,subprocess,io,wave,json,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.identity import generate_name,validate_name
from foul_imp.core import State
from foul_imp.voice import bundled_command,normalise_wav
ROOT=Path(__file__).resolve().parents[1]

class Adoption(unittest.TestCase):
    def test_names_vary_and_are_valid(self):
        rng=random.Random(4);names=[generate_name(rng) for _ in range(100)]
        self.assertGreater(len(set(names)),65)
        for name in names:self.assertEqual(validate_name(name),name)
    def test_each_pet_has_independent_identity_and_saved_name(self):
        a=State();b=State();self.assertNotEqual(a.imp.id,b.imp.id)
        a.imp.name='Doctor Grub';a.imp.adopted=True;a.imp.tutorial_step=3
        self.assertEqual(State.from_dict(a.to_dict()).imp,a.imp)
    def test_legacy_profile_migrates_without_task_or_mood_changes(self):
        original=State();raw=original.to_dict();raw.pop('imp')
        loaded=State.from_dict(raw);self.assertFalse(loaded.imp.adopted);self.assertEqual(loaded.imp.tutorial_step,0)
        self.assertEqual((loaded.satisfaction,loaded.credits,loaded.tasks),(original.satisfaction,original.credits,original.tasks))
    def test_invalid_identity_rejected(self):
        for field,value in (('name',''),('name','x'*33),('name','bad\nname'),('id','broken'),('tutorial_step',6),('tutorial_step',True),('adopted','yes')):
            raw=State().to_dict();raw['imp'][field]=value
            with self.assertRaises(ValueError):State.from_dict(raw)
    def test_bundled_engine_synthesizes_without_system_voice_or_python_path(self):
        env=dict(os.environ);env['PATH']=str(Path(os.environ['WINDIR'])/'System32')
        for preset in ('A','B','C'):
            result=subprocess.run(bundled_command(ROOT,preset,20),input=b'I own this tiny desk.',capture_output=True,timeout=20,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
            self.assertEqual(result.returncode,0,result.stderr)
            fixed=normalise_wav(result.stdout)
            with wave.open(io.BytesIO(fixed)) as audio:
                self.assertGreater(audio.getnframes(),1000);self.assertEqual(audio.getnframes()*2,len(audio.readframes(audio.getnframes())))
    def test_bundled_source_and_notices_exist(self):
        folder=ROOT/'vendor/espeak-ng'
        for name in ('COPYING','espeak-ng-1.52.0.tar.gz','MSVC-LICENSE.TXT','manifest.json'):self.assertTrue((folder/name).is_file(),name)
    def test_missing_engine_or_bad_wav_fails_clearly(self):
        with self.assertRaises(ValueError):bundled_command(ROOT/'missing')
        with self.assertRaises((ValueError,wave.Error,EOFError)):normalise_wav(b'bad')

if __name__=='__main__':unittest.main()
