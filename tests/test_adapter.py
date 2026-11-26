from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.windows import WindowsAdapter,Foreground


class MinimizationBoundary(unittest.TestCase):
    def setUp(self):
        self.expected=Foreground(123,456,r'C:\Games\Game.exe',False)
        self.calls=[]
        self.adapter=object.__new__(WindowsAdapter)
        self.adapter.available=True;self.adapter.last_action={}
        self.adapter.foreground=lambda:self.expected
        self.adapter.user=SimpleNamespace(IsWindow=lambda hwnd:True,
            GetForegroundWindow=lambda:123,
            ShowWindowAsync=lambda hwnd,cmd:self.calls.append((hwnd,cmd)))

    def test_rechecks_and_debounces(self):
        self.assertTrue(self.adapter.minimize(self.expected,lambda:True))
        self.assertEqual(self.calls,[(123,6)])
        self.assertFalse(self.adapter.minimize(self.expected,lambda:True))
        self.assertEqual(len(self.calls),1)
    def test_changed_identity_no_action(self):
        self.adapter.foreground=lambda:Foreground(123,999,r'C:\Games\Game.exe',False)
        self.assertFalse(self.adapter.minimize(self.expected,lambda:True));self.assertEqual(self.calls,[])
    def test_last_boundary_policy_change_no_action(self):
        results=iter([True,False])
        self.assertFalse(self.adapter.minimize(self.expected,lambda:next(results)));self.assertEqual(self.calls,[])
    def test_last_boundary_foreground_change_no_action(self):
        self.adapter.user.GetForegroundWindow=lambda:124
        self.assertFalse(self.adapter.minimize(self.expected,lambda:True));self.assertEqual(self.calls,[])
    def test_elevation_unavailable_and_protected_no_action(self):
        for target in [Foreground(123,456,r'C:\Games\Game.exe',True),Foreground(123,456,r'C:\Windows\Taskmgr.exe',False)]:
            self.assertFalse(self.adapter.minimize(target,lambda:True))
        self.adapter.available=False
        self.assertFalse(self.adapter.minimize(self.expected,lambda:True));self.assertEqual(self.calls,[])
    def test_unknown_or_invalid_window_no_action(self):
        self.adapter.foreground=lambda:None
        self.assertFalse(self.adapter.minimize(self.expected,lambda:True))
        self.adapter.foreground=lambda:self.expected;self.adapter.user.IsWindow=lambda hwnd:False
        self.assertFalse(self.adapter.minimize(self.expected,lambda:True));self.assertEqual(self.calls,[])


if __name__=='__main__':unittest.main()
