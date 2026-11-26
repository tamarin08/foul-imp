from pathlib import Path
import random
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from foul_imp.minigames import RockPaperScissors,SnakeVersus,make_game,record_result
from foul_imp.core import State
from foul_imp.pet_window import TV_CORNERS,resize_corner,resized_geometry,corner_offset,in_dial


class VersusGames(unittest.TestCase):
    def test_rps_all_nine_throws(self):
        for theirs in RockPaperScissors.choices:
            for ours in RockPaperScissors.choices:
                game=RockPaperScissors();game._committed=theirs;game.play(ours)
                expected='tie' if theirs==ours else 'you' if game.beats[ours]==theirs else 'imp'
                self.assertEqual(game.rounds[-1],(ours,theirs,expected))
                self.assertEqual(game.your_score,int(expected=='you'));self.assertEqual(game.imp_score,int(expected=='imp'))

    def test_rps_commit_is_independent_of_current_throw(self):
        left=RockPaperScissors(random.Random(42));right=RockPaperScissors(random.Random(42))
        left.play('rock');right.play('paper')
        self.assertEqual(left.rounds[0][1],right.rounds[0][1])
        self.assertEqual(left._committed,right._committed)

    def test_rps_first_to_three_and_no_tie_point(self):
        game=RockPaperScissors()
        game._committed='rock';game.play('rock');self.assertEqual((game.your_score,game.imp_score),(0,0))
        for _ in range(3):game._committed='rock';game.play('paper')
        self.assertEqual(game.status,'won');self.assertFalse(game.play('rock'))
        lost=RockPaperScissors()
        for _ in range(3):lost._committed='paper';lost.play('rock')
        self.assertEqual(lost.status,'lost')

    def test_rps_invalid_does_not_reroll_or_score(self):
        game=RockPaperScissors();committed=game._committed
        with self.assertRaises(ValueError):game.play('dynamite')
        self.assertEqual(game._committed,committed);self.assertEqual(game.rounds,[])

    def test_snake_turn_is_one_per_tick_and_cannot_reverse(self):
        game=SnakeVersus(random.Random(1))
        self.assertFalse(game.turn('left'));self.assertTrue(game.turn('up'));self.assertFalse(game.turn('left'))
        game.step();self.assertEqual(game.player[0],(5,6));self.assertTrue(game.turn('left'))

    def test_snake_growth_and_empty_food_placement(self):
        game=SnakeVersus(random.Random(1));game.food=(6,7);game.step()
        self.assertEqual(len(game.player),4);self.assertNotIn(game.food,game.player+game.imp)
        self.assertTrue(game._inside(game.food))

    def test_snake_wall_crash_is_loss(self):
        game=SnakeVersus(random.Random(1));game.player=[(27,0),(26,0),(25,0)]
        game.step();self.assertEqual(game.status,'lost');ticks=game.ticks
        self.assertFalse(game.step());self.assertEqual(game.ticks,ticks)

    def test_head_on_is_draw_and_swap_is_draw(self):
        for player,imp in ( ([(4,5),(3,5),(2,5)],[(6,5),(7,5),(8,5)]),
                            ([(4,5),(3,5),(2,5)],[(5,5),(6,5),(7,5)]) ):
            game=SnakeVersus();game.player=player;game.imp=imp
            with patch.object(game,'_imp_turn',return_value='left'):game.step()
            self.assertEqual(game.status,'draw')

    def test_other_body_and_self_collisions(self):
        game=SnakeVersus();game.player=[(5,5),(5,6),(6,6),(6,5),(7,5)];game.food=(0,0)
        game.step();self.assertEqual(game.status,'lost')
        game=SnakeVersus();game.player=[(5,5),(4,5),(3,5)];game.imp=[(6,6),(6,5),(7,5)];game.food=(0,0)
        with patch.object(game,'_imp_turn',return_value='down'):game.step()
        self.assertEqual(game.status,'lost')

    def test_vacated_own_tail_is_legal(self):
        game=SnakeVersus();game.player=[(5,5),(5,6),(6,6),(6,5)];game.food=(0,0)
        game.step();self.assertEqual(game.status,'playing');self.assertEqual(game.player[0],(6,5))

    def test_time_limit_uses_length_and_ties(self):
        for extra,status in ((0,'draw'),(1,'won')):
            game=SnakeVersus(random.Random(4));game.food=(0,0);game.ticks=game.limit-1
            if extra:game.player.append((2,7))
            game.step();self.assertEqual(game.status,status)

    def test_basic_ai_avoids_immediate_wall_and_follows_food(self):
        game=SnakeVersus(random.Random(2));game.imp=[(0,5),(1,5),(2,5)];game.food=(0,3)
        self.assertEqual(game._imp_turn(),'up')

    def test_draw_roundtrip_and_old_stats_migrate(self):
        state=State();game=SnakeVersus();game.status='draw';recorded=set()
        self.assertTrue(record_result(state.arcade,game,recorded));self.assertFalse(record_result(state.arcade,game,recorded))
        self.assertEqual((state.arcade.played,state.arcade.draws),(1,1));State.from_dict(state.to_dict())
        raw=State().to_dict();raw['arcade'].pop('draws');self.assertEqual(State.from_dict(raw).arcade.draws,0)
        raw['arcade']['draws']=-1
        with self.assertRaises(ValueError):State.from_dict(raw)

    def test_versus_boards_are_ascii(self):
        for kind in ('rps','snake'):self.assertTrue(make_game(kind).ascii().isascii())


class CornerResize(unittest.TestCase):
    def test_only_cabinet_corners_resize_not_dial_or_face(self):
        for size in (128,256,768):
            for key,point in TV_CORNERS.items():self.assertEqual(resize_corner(*point,size),key)
            for point in ((.5,.6),(.87,.82),(.5,.05)):
                self.assertIsNone(resize_corner(*point,size))
        self.assertTrue(in_dial(.87,.82))

    def test_drag_all_corners_grows_and_anchors_opposite(self):
        opposite={'nw':'se','ne':'sw','sw':'ne','se':'nw'}
        for corner in TV_CORNERS:
            dx=-80 if 'w' in corner else 80;dy=-60 if 'n' in corner else 60
            size,x,y=resized_geometry(256,-500,40,corner,dx,dy)
            self.assertGreater(size,256)
            before=corner_offset(256,opposite[corner]);after=corner_offset(size,opposite[corner])
            self.assertAlmostEqual(-500+before[0],x+after[0],delta=.6)
            self.assertAlmostEqual(40+before[1],y+after[1],delta=.6)

    def test_resize_bounds_and_no_drag(self):
        self.assertEqual(resized_geometry(256,10,20,'se',0,0),(256,10,20))
        self.assertEqual(resized_geometry(256,0,0,'se',10000,10000)[0],768)
        self.assertEqual(resized_geometry(256,0,0,'se',-10000,-10000)[0],128)
        with self.assertRaises(ValueError):resized_geometry(256,0,0,'bad',1,1)


if __name__=='__main__':unittest.main()
