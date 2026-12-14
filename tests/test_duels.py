import random
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.duels import BossDuel, DropThree, HighVoltage, DeadAir, cuts, solve, resolve, POLICIES


class InvitationGames(unittest.TestCase):
    def test_reads_choose_best_reply_and_hints_are_free(self):
        for boss in range(4):
            for level in POLICIES:
                rng=Mock()
                rng.choices.side_effect=[[level],['READ']]
                rng.randrange.return_value=boss
                game=BossDuel(rng,0)
                self.assertEqual(rng.choices.call_args.kwargs['weights'],(10,25,65))
                before=game.state
                value,rows,blind=solve(boss,level,before)
                self.assertLess(abs(value),.99)
                self.assertTrue(game.hint())
                game.play(2)
                self.assertEqual(game.state,before)
                game.play(0)
                best=rows[0].index(max(rows[0]))
                self.assertEqual(game.state,resolve(boss,before,0,best))
                self.assertIn('READ',game.history[0])

    def test_puzzle_rules(self):
        self.assertEqual(resolve(0,(3,16,1,1,0),1,0)[4],1)
        self.assertEqual(resolve(1,(2,10,16,1,0),3,0)[2],11)
        self.assertEqual(resolve(2,(1,16,3,1,13),0,0)[4],1)
        self.assertEqual(resolve(3,(4,16,16,1,(0,1)),0,0)[2],8)

    def test_bonus_games_end_once(self):
        for seed in range(30):
            rng=random.Random(seed)
            for game in (DropThree(rng),HighVoltage(rng),DeadAir(rng)):
                for _ in range(100):
                    if game.status!='playing':break
                    if isinstance(game,DropThree):
                        game.play(next(i for i,c in enumerate(game.board) if len(c)<4))
                    elif isinstance(game,DeadAir):
                        game.play(cuts(game.left,game.previous)[0]-1)
                    else:
                        game.play(int(game.pot>=6))
                self.assertNotEqual(game.status,'playing')
                before=game.ascii()
                game.play(0)
                self.assertEqual(game.ascii(),before)

    def test_new_invitation_games(self):
        from foul_imp.minigames import make_game
        for seed in range(100):
            game=make_game('ratings',random.Random(seed))
            for _ in range(5):
                game.play(min(game.coins,2))
                self.assertGreaterEqual(min(game.bank,game.coins),0)
            self.assertNotEqual(game.status,'playing')
            self.assertLessEqual(game.you+game.imp,15)
            game=make_game('dial',random.Random(seed))
            for _ in range(10):
                if game.status!='playing':break
                self.assertTrue(game.low<=game.station<=game.high)
                game.play(seed%3)
            self.assertIn(game.status,('won','lost'))
            before=game.ascii()
            game.play(1)
            self.assertEqual(game.ascii(),before)
