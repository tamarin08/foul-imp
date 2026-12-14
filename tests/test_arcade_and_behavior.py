from pathlib import Path
import random
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from foul_imp.minigames import ArcadeStats,record_result,make_game
from foul_imp.behaviors import BehaviorScheduler,talk_pose,gesture_pose
from foul_imp.core import State
from foul_imp.install import install_application


class ArcadeGames(unittest.TestCase):
    def test_arcade_factory_offers_eight_games(self):
        for kind in ('rps','snake','rpg','fuses','drop','volts','ratings','dial'):
            game=make_game(kind,random.Random(3))
            self.assertTrue(game.ascii().isascii())
        for retired in ('casket','signal'):
            with self.assertRaises(ValueError):
                make_game(retired)

    def test_results_are_cosmetic_and_idempotent(self):
        state=State();before=(state.satisfaction,state.credits,state.completed_count)
        game=make_game('rps',random.Random(3))
        for _ in range(3):
            game._committed='rock'
            game.play('paper')
        recorded=set()
        self.assertTrue(record_result(state.arcade,game,recorded));self.assertFalse(record_result(state.arcade,game,recorded))
        self.assertEqual((state.arcade.played,state.arcade.wins,state.arcade.losses),(1,1,0))
        self.assertEqual((state.satisfaction,state.credits,state.completed_count),before)
        self.assertEqual(State.from_dict(state.to_dict()),state)
    def test_retired_game_score_in_an_old_profile_loads(self):
        raw=State().to_dict()
        raw['arcade'].update(best_signal_guesses=1,played=2,wins=1,losses=1)
        self.assertEqual(State.from_dict(raw).arcade.played,2)

    def test_older_profile_gets_empty_arcade(self):
        raw=State().to_dict();raw.pop('arcade');raw['settings'].pop('pet_behaviors');raw['settings'].pop('arcade_invites');raw['settings'].pop('challenge_interval_minutes')
        self.assertEqual(State.from_dict(raw).arcade,ArcadeStats())
    def test_bad_arcade_state_rejected(self):
        for raw_stats in ({'played':1,'wins':0,'losses':0},{'wins':-1},{'best_signal_guesses':7}):
            raw=State().to_dict();raw['arcade']=raw_stats
            with self.assertRaises(ValueError):State.from_dict(raw)


class PetBehaviors(unittest.TestCase):
    def setUp(self):
        self.scheduler=BehaviorScheduler(0,random.Random(4),interval=10)
        self.context=dict(awake=True,paused=False,focus=False,obligations=False,leisure=False,busy=False)
    def events(self,now,**kw):return self.scheduler.tick(now,**(self.context|kw))
    def test_invitation_waits_and_repeats_at_interval(self):
        self.assertNotIn('challenge',[x.kind for x in self.events(599)])
        self.assertIn('challenge',[x.kind for x in self.events(600,interval=10)])
        self.assertNotIn('challenge',[x.kind for x in self.events(601,interval=10)])
    def test_no_challenge_during_work_and_busy_reaction(self):
        self.assertNotIn('challenge',[x.kind for x in self.events(1000,focus=True,obligations=True)])
        self.assertNotIn('challenge',[x.kind for x in self.events(1001,obligations=True)])
        self.assertNotIn('challenge',[x.kind for x in self.events(1002,busy=True)])
    def test_earned_leisure_allows_invitation(self):
        self.assertIn('challenge',[x.kind for x in self.events(1000,focus=True,obligations=True,leisure=True)])
    def test_pause_and_idle_doze_without_invites(self):
        events=self.events(1000,paused=True)
        self.assertIn('doze',[x.kind for x in events]);self.assertNotIn('challenge',[x.kind for x in events])
        self.assertNotIn('challenge',[x.kind for x in self.events(1001,awake=False)])
    def test_wake_does_not_catch_up_old_invites(self):
        self.events(1000,awake=False)
        events=self.events(10000,awake=True)
        self.assertIn('wake',[x.kind for x in events]);self.assertNotIn('challenge',[x.kind for x in events])
    def test_opt_out_is_respected(self):
        self.assertEqual(self.events(1000,enabled=False,invites=False,chatter=False),[])
    def test_animation_is_small_bounded_and_variable(self):
        poses=[talk_pose(i/60) for i in range(120)]
        self.assertGreater(len(set(poses)),50)
        for x,y in poses:self.assertTrue(.97<=x<=1.03 and .97<=y<=1.03)
        for kind in ('boast','sulk','inspect'):
            for i in range(120):
                x,y=gesture_pose(kind,i/60);self.assertTrue(.94<=x<=1.06 and .94<=y<=1.06)


class AppInstall(unittest.TestCase):
    def test_per_user_copy_is_idempotent_without_user_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);exe=base/'source.exe';exe.write_bytes(b'MZ-test-fixture')
            folders={name:base/name for name in ('local','desktop','programs')}
            first=install_application(exe,ROOT,folders,create_shortcuts=False)
            second=install_application(exe,ROOT,folders,create_shortcuts=False)
            self.assertEqual(first,second);self.assertEqual(Path(first['executable']).read_bytes(),exe.read_bytes())
            self.assertTrue(Path(first['executable']).is_relative_to(base/'local'))
    def test_unrecognized_record_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);exe=base/'source.exe';exe.write_bytes(b'MZ-test-fixture')
            folder=base/'local/Programs/Foul Imp';folder.mkdir(parents=True);marker=folder/'foul-imp-install.json';marker.write_text('{"app":"other"}')
            with self.assertRaises(ValueError):install_application(exe,ROOT,{'local':base/'local'},create_shortcuts=False)
            self.assertEqual(marker.read_text(),'{"app":"other"}')


if __name__=='__main__':unittest.main()
