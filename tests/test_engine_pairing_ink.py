"""Offline tests for locating the final unlit additive rectangle. Never grant replacement."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))


class TestLastDraw(unittest.TestCase):
    def test_earlier_duplicate_is_a_negative_control(self):
        from review_terminal import classify, SIGNATURE as hit
        for item,expected in (
            (dict(state='ready',overflow=0,draws=[hit,(12,1)]),'early_only'),
            (dict(state='ready',overflow=0,draws=[hit,(12,1),hit]),'terminal'),
            (dict(state='ready',overflow=0,draws=[(12,1),hit]),'different'),
            (dict(state='ready',overflow=0,draws=[hit,hit,(12,1)]),'different'),
            (dict(state='ready',overflow=1,draws=[hit,(12,1),hit]),'unavailable'),
            (dict(state='pending',overflow=0,draws=[hit,(12,1),hit]),'unavailable')):
            self.assertEqual(classify(item),expected)

    def test_geometry_centres_and_fleet_controls(self):
        from review_terminal import anchor, summarize
        self.assertEqual(anchor((200,30,1720,1020)),(996,516))
        self.assertEqual(anchor((200,30,1680,980)),(976,496))
        self.assertEqual(anchor((0,30,1880,980)),(876,496))
        self.assertIsNone(anchor((1,30,1919,1020)))
        from review_terminal import SIGNATURE as hit
        items=[dict(ordinal=10+7*i,state='ready',overflow=0,draws=[hit,(12,1),hit],
                    positions=['no_signal','no_signal']) for i in range(2)]
        poses=[dict(frame=i,offered=100+i,camera=[1,2,[200,30,1680,980]]) for i in range(8)]
        result=summarize(items,poses,10,60)
        self.assertEqual(result['views']['fleet_normal']['terminal'],2)
        self.assertEqual(result['direct_positive'],0)
        self.assertEqual(result['fleet_inferred'],2)
        self.assertFalse(result['can_replace'])
        poses[3]['camera'][2][0]=199
        self.assertEqual(len(summarize(items,poses,10,60)['runs']),2)
        with self.assertRaises(ValueError):
            summarize(items[::-1],poses,10,60)

    def test_only_matching_anchor_and_scene_count_as_direct(self):
        from review_terminal import SIGNATURE as hit, summarize
        items=[dict(ordinal=10+7*i,state='ready',overflow=0,draws=[hit,(12,1),hit],
                    positions=positions) for i,positions in enumerate((
                        ['no_signal','scene'],['scene','no_signal'],['no_signal','cpu_interval']))]
        poses=[dict(frame=i,offered=100+i,camera=[1,2,[200,30,1720,1020]]) for i in range(15)]
        result=summarize(items,poses,10,60)
        self.assertEqual(result['direct_positive'],1)
        self.assertEqual(result['views']['normal']['terminal'],3)
        self.assertEqual(result['views']['normal']['other_signal'],2)
        self.assertFalse(result['can_replace'])

class TestInk(unittest.TestCase):
    def data(self,**fields):
        import ink_survey as ink
        a=dict(ordinal=1,attempt=2,draw=3,flags=7,errors=0,checked=1920*1080*8,
               mismatch=0,changed=400,lit=405,normal=(3,91,94,392))
        a.update(fields)
        return ink.RECORD.pack(*(a[k] for k in ('ordinal','attempt','draw','flags','errors',
            'checked','mismatch','changed','lit')),
            *(v for key in ink.VIEWS for v in a.get(key,(0,0,0,0))))

    def sample(self):
        from review_terminal import SIGNATURE as hit
        return dict(state='ready',ordinal=1,draws=(hit,(87,2),hit),overflow=0,
                    scores=(0,0,0,0,0,91,91,91,91,0))

    def test_clean_negative_requires_the_earlier_draw_and_a_different_last_draw(self):
        import ink_survey as ink
        from review_terminal import SIGNATURE as hit
        for draws,want in [([],False),([hit],False),([(3,3),hit],False),([hit,(3,3)],True)]:
            item=dict(self.sample(),draws=draws,scores=(0,)*10)
            values=ink.RECORD.pack(1,draws.count(hit),0,0,0,*([0]*20))
            self.assertEqual(ink.decode(values,[item])[0]['state']=='no_candidate',want,draws)

    def test_require_tail_current_frame_and_exact_original(self):
        import ink_survey as ink
        def state(data):
            return ink.decode(data,[self.sample()])[0]['state']
        self.assertEqual(state(self.data()),'exact')
        self.assertEqual(state(self.data(mismatch=1)),'mismatch')
        for changes in (dict(ordinal=2),dict(draw=4),dict(checked=7),dict(lit=1920*1080+1),
                        dict(normal=(97,91,94,392)),dict(normal=(3,89,94,392)),dict(attempt=1),
                        dict(flags=2),dict(flags=3)):
            with self.assertRaises(ValueError):
                state(self.data(**changes))
        sample=self.sample()
        for changes in (dict(overflow=7),dict(state='route_rejected')):
            self.assertNotEqual(ink.decode(self.data(),[dict(sample,**changes)])[0]['state'],'exact')
        self.assertNotEqual(state(self.data(draw=1)),'exact')

    def test_zero_contribution_or_only_prior_signal_cannot_identify_label(self):
        import ink_survey as ink
        for changes in (dict(changed=0,normal=(3,91,94,0)),dict(lit=0),dict(mismatch=2),
                        dict(normal=(90,91,94,4)),dict(normal=(3,91,20,17))):
            item=ink.decode(self.data(**changes),[self.sample()])[0]
            self.assertFalse(ink.localized(item,'normal'))
        item=ink.decode(self.data(),[self.sample()])[0]
        self.assertTrue(ink.localized(item,'normal'))
        self.assertFalse(ink.localized(item,'fleet_normal'))
        self.assertFalse(ink.localized(item,'transition'))

    def test_validity_is_independent_of_metadata_collision(self):
        import ink_survey as ink
        item=ink.decode(self.data(),[self.sample()])[0]
        self.assertFalse(ink.localized(dict(item,counts={**item['counts'],'hidden':(0,91,91,200)}),'normal'))
        self.assertFalse(ink.localized(dict(item,counts={**item['counts'],'normal':(0,91,91,0)}),'normal'))
        with self.assertRaises(ValueError):
            ink.decode(self.data()+b'x',[self.sample()])
        for flags in (0,1,3):
            sample=self.sample()
            obs=ink.RECORD.pack(1,2,3,flags,0,*([0]*20))
            item=ink.decode(obs,[sample])[0]
            self.assertNotEqual(item['state'],'exact')

class TestInkReview(unittest.TestCase):
    def setUp(self):
        import ink_survey as ink
        self.poses=[dict(camera=[1,2,[*ink.VIEWS['fleet_normal']]],frame=i,offered=i+100)
                    for i in range(119)]
        self.items=[]
        for j in range(17):
            obs=dict(ordinal=j*7+1,state='no_candidate',errors=0,checked=0,mismatch=0,
                     changed=0,lit=0,counts={k:(0,0,0,0) for k in ink.VIEWS})
            if 5<=j<12:
                obs.update(state='exact',lit=400,changed=350,checked=ink.SAMPLES)
                obs['counts']['fleet_normal']=(0,81,94,272)
            self.items.append(obs)

    def read(self):
        from review_ink import assess
        return assess(self.items,self.poses,1,50)

    def test_require_stable_camera_complete_window_and_validated_negative_controls(self):
        report=self.read()
        self.assertEqual([v['view'] for v in report['bracketed']],['fleet_normal'])
        self.assertFalse(report['can_replace'])
        self.assertEqual(report['bracketed'][0]['samples'],7)
        for j in (4,7,12):
            prev=self.items[j]['state']
            self.items[j]['state']='unmeasured'
            self.assertFalse(self.read()['bracketed'])
            self.items[j]['state']=prev
        self.poses[59]['camera'][2][1]=29
        self.assertFalse(self.read()['bracketed'])
        self.poses[59]['camera'][2][1]=30
        self.poses[57]['camera'][0]=2
        self.assertFalse(self.read()['bracketed'])

    def test_direct_replay_keep_separate_from_camera_control_on_each_side(self):
        from review_ink import assess
        stable=self.read()
        self.assertEqual(stable['located_runs'][0]['samples'],7)
        self.assertTrue(stable['located_runs'][0]['bracketed'])
        # Removing one unsampled camera observation must break the controls.
        a=assess(self.items,self.poses[:60],1,50)
        b=assess(self.items,self.poses[61:],62,50)
        self.assertEqual(a['samples']+b['samples'],17)
        self.assertEqual([v['samples'] for v in a['located_runs']+b['located_runs']],[4,3])
        self.assertFalse(a['bracketed'] or b['bracketed'])
        self.assertFalse(any(v['bracketed'] for v in a['located_runs']+b['located_runs']))

    def test_never_hide_a_mismatch_or_accept_the_wrong_view(self):
        for data in self.poses:
            data['camera'][2][2:]=[1720,1020]
        self.assertFalse(self.read()['bracketed'])
        self.items[7].update(state='mismatch',mismatch=1)
        self.assertEqual(self.read()['mismatched_samples'],1)
        self.items.pop(4)
        with self.assertRaises(ValueError):
            self.read()

    def test_missing_start_or_end_must_be_reported(self):
        self.items=self.items[1:]
        with self.assertRaises(ValueError):
            self.read()
        self.setUp()
        self.items.pop()
        with self.assertRaises(ValueError):
            self.read()

    def test_installation_is_never_used_by_default(self):
        import observe_ink as obs,observe_pause as previous
        run=obs.NativeInk([])
        self.assertEqual(run.trial,'B')
        self.assertNotEqual(run.files.ADDON,previous.NativePause.files.ADDON)
        self.assertFalse(run.ue_first)
        self.assertFalse(run.pointer_check)
        self.assertEqual(run.label,'B-ink')
        self.assertEqual(run.probe_id,'PAIRED-INK-001')
