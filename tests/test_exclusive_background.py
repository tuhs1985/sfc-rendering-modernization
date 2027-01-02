from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import background_checks as checks


class Recovery(unittest.TestCase):
    def setUp(self):
        self.safe=dict(error=0,shown=0,ack=0,held=0,inputEvents=0,interaction=0,invalid=0,
                       hostActive=0,nativeActive=0,hostWindow=42,latestShown=0,stop=0,
                       inputError=0,published=2,busy=1,generation=1,outputs=4)
    def test_no_partial_presentation_without_a_peer(self):
        checks.held(self.safe)
        for k in ('error','shown','ack','held','interaction','inputEvents','hostActive','nativeActive','inputError',
                  'invalid','latestShown','stop','published','generation','busy','hostWindow'):
            with self.subTest(k=k),self.assertRaises(ValueError):
                checks.held(dict(self.safe,**{k:2 if k!='published' and k!='hostWindow' else 0}))

    def test_loss_cannot_count_another_output(self):
        for case,why in checks.DROPS.items():
            positive=dict(self.safe,error=why[0])
            checks.check_drop(case,positive,why[1])
            for k in ('inputEvents','interaction','held','ack','shown','latestShown','invalid'):
                with self.subTest(case=case,k=k),self.assertRaises(ValueError):
                    checks.check_drop(case,dict(positive,**{k:1}),why[1])
            with self.assertRaises(ValueError):
                checks.check_drop(case,positive,[9,10])


if __name__=='__main__':
    unittest.main()
