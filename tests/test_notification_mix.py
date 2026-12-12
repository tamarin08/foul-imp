from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.audio_duck import AudioDuck


class NotificationMixTests(unittest.TestCase):
    def test_one_second_ease_in_and_out_from_current_mix(self):
        now=0.
        root=Mock()
        session=Mock()
        mix=AudioDuck(root,lambda stack:[session],lambda:now)
        mix.start()
        self.assertEqual(mix.factor,1.)
        now=.5
        root.after.call_args.args[1]()
        self.assertAlmostEqual(mix.factor,.665)
        now=1.
        root.after.call_args.args[1]()
        self.assertAlmostEqual(mix.factor,.33)
        mix.fade()
        now=1.5
        root.after.call_args.args[1]()
        self.assertAlmostEqual(mix.factor,.665)
        now=2.
        root.after.call_args.args[1]()
        session.apply.assert_called_with(1.)
        self.assertEqual(mix.sessions,[])

    def test_shutdown_restores_immediately_even_during_transition(self):
        root=Mock()
        session=Mock()
        mix=AudioDuck(root,lambda stack:[session],lambda:0.)
        mix.start()
        mix.close()
        session.apply.assert_called_with(1.)
        root.after_cancel.assert_called_once()
