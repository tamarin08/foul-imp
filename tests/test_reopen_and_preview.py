import ctypes
from pathlib import Path
import random
import sys
import unittest
from unittest.mock import MagicMock

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from foul_imp.windows import activate_existing,pet_class_name,ACTIVATION_ACK
from foul_imp.reactions import Reactions


class WindowsReopen(unittest.TestCase):
    def test_exact_profile_and_acknowledged_message(self):
        user=MagicMock();user.FindWindowW.return_value=123;user.RegisterWindowMessageW.return_value=0xC020
        def delivered(hwnd,message,wp,lp,flags,timeout,out):
            ctypes.cast(out,ctypes.POINTER(ctypes.c_size_t))[0]=ACTIVATION_ACK
            return 1
        user.SendMessageTimeoutW.side_effect=delivered
        self.assertTrue(activate_existing('FoulImp.Activate.profile123',user))
        user.FindWindowW.assert_called_once_with('FoulImpAlpha.profile123',None)
        args=user.SendMessageTimeoutW.call_args.args
        self.assertEqual(args[0],123);self.assertLessEqual(args[5],1000)
        user.PostMessageW.assert_not_called()
    def test_missing_profile_does_not_broadcast(self):
        user=MagicMock();user.FindWindowW.return_value=0
        self.assertFalse(activate_existing('FoulImp.Activate.missing',user))
        user.SendMessageTimeoutW.assert_not_called();user.PostMessageW.assert_not_called()
    def test_unresponsive_window_and_unexpected_reply_fail_cleanly(self):
        for result in (0,1):
            user=MagicMock();user.FindWindowW.return_value=123;user.SendMessageTimeoutW.return_value=result
            self.assertFalse(activate_existing('FoulImp.Activate.test',user))
    def test_profiles_have_distinct_window_classes(self):
        self.assertNotEqual(pet_class_name('FoulImp.Activate.a'),pet_class_name('FoulImp.Activate.b'))


class PreviewIsolation(unittest.TestCase):
    def test_repeated_preview_has_history_without_live_events(self):
        preview=Reactions(ROOT/'assets/dialogue/en.json',random.Random(11))
        samples=[preview.sample('denial',0) for _ in range(16)]
        for i,item in enumerate(samples):
            self.assertNotIn(item.line,[x.line for x in samples[max(0,i-3):i]])
            self.assertTrue(item.line_id.startswith('denial.'))
        self.assertIsNone(preview.current);self.assertEqual(list(preview.seen),[]);self.assertEqual(preview.cooldowns,{})
    def test_preview_does_not_change_live_selection_or_priority(self):
        live=Reactions(ROOT/'assets/dialogue/en.json',random.Random(7));preview=Reactions(ROOT/'assets/dialogue/en.json',random.Random(7))
        live.emit('denial','real',0,True)
        before=(live.current,dict(live.cooldowns),list(live.seen),live.rng.getstate())
        for _ in range(10):preview.sample('complete',1)
        self.assertEqual(before,(live.current,live.cooldowns,list(live.seen),live.rng.getstate()))
    def test_preview_does_not_enable_unconfirmed_denial(self):
        preview=Reactions(ROOT/'assets/dialogue/en.json',random.Random(4))
        self.assertIsNotNone(preview.sample('denial',0))
        self.assertIsNone(preview.emit('denial','not-confirmed',1))
        self.assertIsNone(preview.current)


if __name__=='__main__':unittest.main()
