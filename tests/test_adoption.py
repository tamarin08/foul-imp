import sys,unittest,random,subprocess,io,wave,json,os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.identity import generate_name,validate_name
from foul_imp.core import Engine,State
from foul_imp.imp_calendar import CalendarStore,make_entry
from foul_imp.storage import StateStore,archive_and_reset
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
        for field,value in (('name',''),('name','x'*33),('name','bad\nname'),('id','broken'),('tutorial_step',8),('tutorial_step',True),('adopted','yes')):
            raw=State().to_dict();raw['imp'][field]=value
            with self.assertRaises(ValueError):State.from_dict(raw)
    def test_abandon_archives_profile_and_starts_fresh(self):
        with TemporaryDirectory() as temporary:
            profile=Path(temporary)/'FoulImp'
            state=State()
            state.imp.adopted=True
            state.settings.volume=23
            Engine(state).add_task('Retain the old task')
            StateStore(profile).save(state)
            calendar_record=make_entry('Retain the old calendar','2030-06-14')
            CalendarStore(profile).save(calendar_record)
            archive=archive_and_reset(profile,state.imp.id)
            self.assertIn('FoulImp-abandoned-',archive.name)
            self.assertEqual(StateStore(archive).load(),state)
            self.assertEqual(CalendarStore(archive).records(),[calendar_record])
            fresh=StateStore(profile).load()
            self.assertNotEqual(fresh.imp.id,state.imp.id)
            self.assertFalse(fresh.imp.adopted)
            self.assertEqual(fresh.tasks,[])
            self.assertFalse((profile/'imp-calendar.sqlite3').exists())
    def test_reset_keeps_profile_if_publish_fails(self):
        with TemporaryDirectory() as temporary:
            profile=Path(temporary)/'FoulImp'
            state=State()
            StateStore(profile).save(state)
            rename=Path.rename
            def fail_publish(source,target):
                if source.name.startswith('.FoulImp-new-'):
                    raise OSError('Could not publish the new profile')
                return rename(source,target)
            with patch.object(Path,'rename',fail_publish),self.assertRaises(OSError):
                archive_and_reset(profile,state.imp.id)
            self.assertEqual(StateStore(profile).load().imp.id,state.imp.id)
            self.assertEqual(list(profile.parent.iterdir()),[profile])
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
