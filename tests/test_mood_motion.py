import sys,unittest,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.behaviors import talk_pose
from foul_imp.pet_window import NativePet
from unittest.mock import Mock

class MoodMotion(unittest.TestCase):
    def test_every_expression_has_a_distinct_subtle_speaking_pose(self):
        root=Path(__file__).resolve().parents[1]
        expressions=[item['id'] for item in json.loads((root/'assets/sprites/manifest.json').read_text(encoding='utf-8-sig'))['expressions']]
        signatures=[]
        for expression in expressions:
            poses=[talk_pose(i/60,expression) for i in range(180)]
            for x,y in poses:self.assertTrue(.97<=x<=1.03 and .97<=y<=1.03,expression)
            signatures.append(tuple(poses))
        self.assertEqual(len(set(signatures)),len(expressions))
    def test_native_speech_uses_current_expression_and_respects_rest_and_reduce_motion(self):
        pet=Mock();pet.reduce_motion=False;pet.resting=False;pet.release_at=None;pet.gesture=None;pet.talking=True;pet.talk_started=0;pet.expression='peeved'
        pet.resize_settle_at=None
        pet.notification_started=None
        pet.notification_pose=lambda now:NativePet.notification_pose(pet,now)
        self.assertEqual(NativePet._pose(pet,.3),talk_pose(.3,'peeved'))
        pet.reduce_motion=True;self.assertEqual(NativePet._pose(pet,.3),(1.,1.))
        pet.reduce_motion=False;pet.resting=True;self.assertEqual(NativePet._pose(pet,.3),(1.,1.))

if __name__=='__main__':unittest.main()
