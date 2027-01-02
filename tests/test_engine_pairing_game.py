from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
from paired_game import criteria, select_extent, disposition, launch_options


class TrialGates(unittest.TestCase):
    def test_waiting_stream_retirement_is_only_a_candidate_for_normal_exit(self):
        from paired_game import retiring_stream
        s=dict(error=9,sourceReady=0,transitionPhase=2,transitionCount=1,transitionResumed=0,
               command=1,held=0,inputError=0,invalid=0,nativeEvents=120,shown=120)
        self.assertTrue(retiring_stream(s,True))
        self.assertFalse(retiring_stream(s,False))
        self.assertFalse(disposition('C',s,False,True))
        for k,v in dict(error=2,sourceReady=1,transitionPhase=0,command=0,
                        held=1,inputError=1,invalid=1,transitionResumed=1).items():
            self.assertFalse(retiring_stream(dict(s,**{k:v}),True),k)

    def test_no_point_sampling_on_the_default_path_or_unqualified_diagnostic(self):
        self.assertFalse(launch_options(['C']).pointer_check)
        self.assertTrue(launch_options(['C','--pointer-check']).pointer_check)
        with self.assertRaisesRegex(ValueError,'only'):
            launch_options(['B','--pointer-check'])
        self.assertIn('pointer',criteria([],[],'obs','host',pointer=True))
        self.assertNotIn('pointer',criteria([],[],'obs','host'))
        candidate = dict(mode='pointer',passed=True,observer='obs',receipt='host')
        for count in (None,0,1,3,5):
            with self.subTest(count=count):
                self.assertIn('pointer',criteria([dict(candidate,checked_points=count)],[],
                                                 'obs','host',pointer=True))
        self.assertNotIn('pointer',criteria([dict(candidate,checked_points=4)],[],
                                            'obs','host',pointer=True))

    def test_exact_current_candidate_and_preflight_controls(self):
        sessions = [dict(mode=m,passed=True,observer='obs',receipt='target') for m in
                    ('input','producer','presenter','stalled','repeat','switch','cancel','native')]
        images = [dict(mode='runtime',passed=True,extent=[1920,1080],observer='obs',receipt='target',
                       captures=[dict(wrong_pixels=0,pixels=2073600)]*4)]
        framed=dict(mode='framed',passed=True,observer='obs',receipt='target',checked_points=4,
                    corners=[[0,0],[1919,0],[1919,1079],[0,1079]],reveal={'previously_hidden':True},
                    placements=[dict(verified=True,restore='verified')])
        for changes in (dict(placements=[]),dict(corners=[]),dict(checked_points=2),
                        dict(reveal={}),dict(placements=[dict(verified=True,restore='unconfirmed')])):
            self.assertIn('framed',criteria([dict(framed,**changes)],images,'obs','target'))
        sessions.append(framed)
        self.assertFalse(criteria(sessions,images,'obs','target'))
        for key, value in [('passed',False),('receipt','other'),('observer','old')]:
            with self.subTest(key=key):
                self.assertIn('switch',criteria(sessions[:5]+[dict(sessions[5],**{key:value})]+sessions[6:],
                                                images,'obs','target'))
        self.assertIn('runtime',criteria(sessions,[dict(images[0],extent=[640,360])],'obs','target'))
        self.assertIn('runtime',criteria(sessions,[dict(images[0],captures=[])],'obs','target'))

    def test_trial_refuses_a_display_change_or_unexpected_ue_peer(self):
        self.assertEqual(select_extent({'one':dict(primary=True,width=1920,height=1080,hz=60)}),(1920,1080))
        with self.assertRaises(ValueError):
            select_extent({'one':dict(primary=True,width=2560,height=1440,hz=60)})
        state=dict(error=0,nativeEvents=10,shown=0,held=0,inputEvents=0)
        self.assertTrue(disposition('B',state,True,True))
        self.assertFalse(disposition('B',dict(state,shown=1),True,True))
        self.assertFalse(disposition('C',state,True,True))
        self.assertFalse(disposition('C',dict(state,error=8,shown=10),True,True))
        self.assertTrue(disposition('C',dict(state,error=9,shown=10),True,True))
        self.assertFalse(disposition('C',dict(state,error=9,shown=10),False,True))
        self.assertFalse(disposition('C',dict(state,shown=10),True,False))
