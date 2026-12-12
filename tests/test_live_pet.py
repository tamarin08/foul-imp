from pathlib import Path
import unittest,sys,random,io,wave,math
from array import array
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.pet_window import RESIZE_SETTLE_SECONDS,cursor_zone,in_flames,panel_action,resize_corner,resize_expression,resize_release_speed,resize_settle
from foul_imp.tray import TRAY_ICON_ID,tray_event
from foul_imp.behaviors import BehaviorScheduler
from foul_imp.voice import colour_voice,bundled_command
from foul_imp.core import State
ROOT=Path(__file__).resolve().parents[1]

class LivePet(unittest.TestCase):
    def test_tray_notification_routes_keyboard_activation_and_context_menu(self):
        icon=TRAY_ICON_ID<<16
        self.assertEqual(tray_event(0,icon|0x401,True),'open')
        self.assertEqual(tray_event(0,icon|0x7b,True),'menu')
        self.assertIsNone(tray_event(0,icon|0x205,True))
        self.assertIsNone(tray_event(0,0x7b,True))
        self.assertEqual(tray_event(TRAY_ICON_ID,0x205,False),'menu')
        self.assertEqual(tray_event(TRAY_ICON_ID,0x203,False),'open')
    def test_controls_keep_separate_actions_at_every_size(self):
        for x in (.811,.85,.913):
            for y in (.361,.45,.60,.76,.886):
                self.assertEqual(panel_action(x,y),'imp_calendar')
                for size in (128,256,768):self.assertIsNone(resize_corner(x,y,size))
        self.assertEqual(panel_action(.859,.828),'pet_dial')
        for x,y in ((.5,.6),(.95,.6),(.8,.6),(.85,.3),(.85,.92)):self.assertIsNone(panel_action(x,y))
    def test_rectangles_cover_dial_edges_and_flame_gaps_without_changing_flame_cursor(self):
        for point in ((.825,.785),(.895,.865)):
            self.assertEqual(panel_action(*point),'pet_dial')
            self.assertEqual(cursor_zone(*point,128),'hand')
        self.assertEqual(panel_action(.857,.749),'imp_calendar')
        self.assertEqual(cursor_zone(.85,.5,256),'hand')
        for x,y in ((77,17),(130,14),(181,31)):
            self.assertTrue(in_flames(x/256,y/256))
            self.assertEqual(cursor_zone(x/256,y/256,128),'arrow')
        self.assertFalse(in_flames(96/256,14/256))
        self.assertEqual(cursor_zone(.052,.326,256),'nwse')
        self.assertEqual(cursor_zone(.946,.326,256),'nesw')
        self.assertEqual(cursor_zone(.45,.65,256),'arrow')
    def test_live_resize_faces_follow_direction_and_strength(self):
        self.assertEqual([resize_expression(x) for x in (5,40,100)],['smug','jovial','gloating'])
        self.assertEqual([resize_expression(x) for x in (-5,-40,-100)],['disappointed','peeved','frustrated'])
    def test_resize_spring_scales_in_both_directions_and_settles(self):
        at=.05
        self.assertGreater(resize_settle(at,1)[0]-1,.04)
        self.assertLess(resize_settle(at,1)[0],resize_settle(at,160)[0])
        self.assertLess(resize_settle(at,-160)[0],resize_settle(at,-1)[0])
        self.assertLess(resize_settle(at,160)[0],resize_settle(at,160,750)[0])
        self.assertGreater(resize_settle(at,-160)[0],resize_settle(at,-160,750)[0])
        self.assertEqual(resize_settle(at,160,750),resize_settle(at,160,1500))
        self.assertEqual(resize_settle(at,320),resize_settle(at,640))
        self.assertEqual(resize_settle(at,0),(1.,1.))
        self.assertEqual(resize_settle(RESIZE_SETTLE_SECONDS,640),(1.,1.))
    def test_resize_release_speed_measures_recent_motion(self):
        slow=[(0.,256),(.24,280),(.3,286)]
        fast=[(0.,256),(.24,256),(.3,286)]
        self.assertAlmostEqual(resize_release_speed(slow,.3),100)
        self.assertAlmostEqual(resize_release_speed(fast,.3),250)
        self.assertAlmostEqual(resize_release_speed([(0.,286),(.06,256)],.06),500)
        self.assertEqual(resize_release_speed(fast,.5),0)
    def context(self):return dict(awake=True,paused=False,focus=False,obligations=False,leisure=False,busy=False,invites=False,enabled=False)
    def test_chatter_waits_then_varies_interval(self):
        scheduler=BehaviorScheduler(0,random.Random(4));self.assertTrue(180<=scheduler.next_chatter<=360)
        at=scheduler.next_chatter
        self.assertEqual(scheduler.tick(at-1,**self.context()),[])
        self.assertEqual([e.kind for e in scheduler.tick(at,**self.context())],['chatter'])
        self.assertTrue(at+180<=scheduler.next_chatter<=at+360)
    def test_chatter_respects_focus_rest_busy_and_optout(self):
        for change in ({'focus':True},{'awake':False},{'paused':True},{'busy':True},{'chatter':False}):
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
    def test_dialogue_preferences_default_to_matched_transparency(self):
        raw=State().to_dict()
        raw['settings'].pop('dialogue_size')
        raw['settings'].pop('dialogue_follows_opacity')
        settings=State.from_dict(raw).settings
        self.assertEqual(settings.dialogue_size,'Standard')
        self.assertTrue(settings.dialogue_follows_opacity)
        for invalid in ({'dialogue_size':'Tiny'},{'dialogue_follows_opacity':0}):
            with self.assertRaises(ValueError):
                State.from_dict(raw|{'settings':raw['settings']|invalid})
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
