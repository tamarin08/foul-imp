from pathlib import Path
import unittest,sys,random,io,wave,math
from array import array
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.pet_window import in_dial,resize_corner,resize_expression
from foul_imp.behaviors import BehaviorScheduler
from foul_imp.voice import colour_voice,bundled_command
from foul_imp.core import State
ROOT=Path(__file__).resolve().parents[1]

class LivePet(unittest.TestCase):
    def test_entire_control_panel_is_menu_even_at_small_size(self):
        for x in (.811,.85,.913):
            for y in (.361,.45,.60,.80,.886):
                self.assertTrue(in_dial(x,y))
                for size in (128,256,768):self.assertIsNone(resize_corner(x,y,size))
        for x,y in ((.5,.6),(.95,.6),(.8,.6),(.85,.3),(.85,.92)):self.assertFalse(in_dial(x,y))
    def test_live_resize_faces_follow_direction_and_strength(self):
        self.assertEqual([resize_expression(x) for x in (5,40,100)],['smug','jovial','gloating'])
        self.assertEqual([resize_expression(x) for x in (-5,-40,-100)],['disappointed','peeved','frustrated'])
    def context(self):return dict(awake=True,paused=False,rest_hours=False,focus=False,obligations=False,leisure=False,busy=False,invites=False,enabled=False)
    def test_chatter_waits_then_varies_interval(self):
        scheduler=BehaviorScheduler(0,random.Random(4));self.assertTrue(180<=scheduler.next_chatter<=360)
        at=scheduler.next_chatter
        self.assertEqual(scheduler.tick(at-1,**self.context()),[])
        self.assertEqual([e.kind for e in scheduler.tick(at,**self.context())],['chatter'])
        self.assertTrue(at+180<=scheduler.next_chatter<=at+360)
    def test_chatter_respects_focus_rest_busy_and_optout(self):
        for change in ({'focus':True},{'awake':False},{'paused':True},{'rest_hours':True},{'busy':True},{'chatter':False}):
            scheduler=BehaviorScheduler(0,random.Random(4))
            self.assertNotIn('chatter',[e.kind for e in scheduler.tick(1000,**(self.context()|change))])
    def test_no_offline_chatter_catchup(self):
        scheduler=BehaviorScheduler(0,random.Random(4));scheduler.tick(1000,**(self.context()|{'awake':False}))
        self.assertNotIn('chatter',[e.kind for e in scheduler.tick(10000,**self.context())])
        self.assertGreater(scheduler.next_chatter,10000)
    def test_new_settings_migrate_and_validate(self):
        raw=State().to_dict();raw['settings'].pop('idle_chatter');raw['settings'].pop('tv_voice')
        self.assertTrue(State.from_dict(raw).settings.idle_chatter)
        raw['settings']['idle_chatter']='yes'
        with self.assertRaises(ValueError):State.from_dict(raw)
    def test_coloration_preserves_timing_and_does_not_boost_or_clip(self):
        pcm=array('h',(round(12000*math.sin(i*.17)) for i in range(22050)))
        output=io.BytesIO()
        with wave.open(output,'wb') as target:target.setnchannels(1);target.setsampwidth(2);target.setframerate(22050);target.writeframes(pcm.tobytes())
        results=[]
        for preset in ('A','B','C'):
            processed=colour_voice(output.getvalue(),preset);results.append(processed)
            with wave.open(io.BytesIO(processed)) as source:
                self.assertEqual((source.getframerate(),source.getnframes()),(22050,22050))
                samples=array('h',source.readframes(22050));self.assertLessEqual(max(abs(x) for x in samples),12000)
        self.assertEqual(len(set(results)),3)
        self.assertEqual(len({bundled_command(ROOT,p)[5] for p in ('A','B','C')}),3)

if __name__=='__main__':unittest.main()
