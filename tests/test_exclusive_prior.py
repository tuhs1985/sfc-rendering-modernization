from pathlib import Path
import copy
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
from review_background import session


class Prior(unittest.TestCase):
    def test_original_focus_lost_releases_keys_and_keeps_gaps(self):
        sample=dict(mode='first-gap',passed=True,host_exit=0,native_exit=0,receipt='a',
                    blocked_input=True,blocked_first=True,post_gap_click=True,focus_violations=0,
                    final=dict(shown=3,error=0,inputError=0,held=0,inputReleases=1,stop=1),
                    timing=dict(complete=True,unique=3,source=4,dropped=1))
        session(sample,'first-gap','a',sample['timing'])
        for name in ('held','inputReleases','inputError','shown','stop','error'):
            broken=copy.deepcopy(sample)
            broken['final'][name]=int(not sample['final'][name])
            with self.assertRaises(ValueError):
                session(broken,'first-gap','a',sample['timing'])
        for name in ('blocked_first','post_gap_click','blocked_input','passed'):
            with self.assertRaises(ValueError):
                session(dict(sample,**{name:False}),'first-gap','a',sample['timing'])
        with self.assertRaises(ValueError):
            session(sample,'first-gap','a',dict(sample['timing'],dropped=0))


if __name__=='__main__':
    unittest.main()
