"""Offline evidence contract. Published game data is never required for the synthetic checks."""
import json
import math
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools/ue_wrapper'),str(ROOT/'tools/ue_wrapper/pairing')]
from gameplay_mcp import catalog, recording
from gameplay_mcp.server import ReplayApp
from zoom_timing import HEADER, OWNER, MAGIC


class RecordingInputs(unittest.TestCase):
    def test_native_boundaries_require_both_stamps_and_an_ordered_scene(self):
        from gameplay_mcp.primary import NativeIntervals, survey
        from types import SimpleNamespace
        raw = survey.ROW.pack(20,30,34,35,38,40,8,3,2,2,2,10,0,1920,1080,
                              8,27,57,0x21,0,1,1,5,0)
        route = dict(json.loads(json.dumps(survey.analyze(raw,[24],1000))),hz=1000,
                     pid=85,thread=91,fixture=False,discarded=0,other_thread_events=0)
        files = {'layer-route.json':json.dumps(route),'layer-route.bin':raw}
        offer = dict(offered=24)
        def create(images):
            return NativeIntervals(files,route,85,91,1000,images,{3:offer})
        for images in ([(10,)],[(10,),(39,)],[(20,),(42,)]):
            with self.assertRaises(ValueError):
                create(images)
        intervals = create([(10,),(42,)])
        scene = SimpleNamespace(start=16,draw=23,finish=28,faults=0)
        cams = dict(begin=1,draw=1,end=1)
        for ticks, views in ((29,cams),(24,dict(cams,end=2))):
            with self.assertRaises(ValueError):
                intervals.bind(scene,views,dict(offered=ticks))
        self.assertEqual(intervals.bind(scene,cams,offer)['ordinal'],1)
        with self.assertRaises(ValueError):
            intervals.bind(scene,cams,offer)

    def test_reject_invalid_streams(self):
        matrix = [int(i%5==0) for i in range(16)]
        hdr = HEADER.pack(2,3,12,9,1,*(matrix*2),0,0,1280,720,640,360)
        row = OWNER.pack(7,1,*matrix)
        def decode(raw, n=1):
            return recording.read_offers(raw,dict(bytes=len(raw),records=n,errors=0,dropped=0))
        valid = MAGIC+hdr+row
        self.assertEqual(decode(valid)[2]['instances'][0]['owner_epoch'],7)
        for bad in (valid[:-2],valid[3:],valid+b'X',valid+hdr+row,MAGIC+hdr+OWNER.pack(2,1,*([math.nan]*16))):
            with self.subTest(n=len(bad)),self.assertRaises(ValueError):
                decode(bad)
        with self.assertRaises(ValueError):
            decode(valid,2)

    def test_pinned_contents_refuse_mixing_and_aliases(self):
        run = catalog.APPROVED['native-b']
        with TemporaryDirectory(dir=ROOT/'artifacts') as tmp, patch.object(catalog,'RUNS',Path(tmp)):
            sub = Path(tmp)/run.name
            sub.mkdir()
            for key in run.required():
                path = sub/key
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(b'example')
            self.assertTrue(catalog.present(run))
            with self.assertRaisesRegex(ValueError,'identity'):
                catalog.snapshot('native-b')
            with self.assertRaises(KeyError):
                catalog.snapshot('../native-b')
            (sub/'other').hardlink_to(sub/'result.json')
            self.assertFalse(catalog.present(run))

    def test_replay_selection_is_invalidated_even_on_failure(self):
        app = ReplayApp()
        app.recording = object()
        with patch.object(catalog,'snapshot',side_effect=ValueError):
            with self.assertRaises(ValueError):
                app.call('open_recording',{'source':'native-b'})
        self.assertIsNone(app.recording)
        self.assertTrue(app.call('get_camera',dict(session='old',frame=8))['isError'])


def local(alias):
    return unittest.skipUnless(catalog.present(catalog.APPROVED[alias]),'Local retained '+alias+' required')


class RetainedRuns(unittest.TestCase):
    @local('native-b')
    @local('paired-c')
    def test_both_arms_match_independent_mission_and_delivery_audits(self):
        import audit_missions, paired_compare
        for source, counts in (('native-b',(5500,0,[2489,2328],683)),
                               ('paired-c',(5311,29009,[1896,2480],935))):
            trial = recording.Recording(source)
            folder = catalog.RUNS/catalog.APPROVED[source].name
            old = paired_compare.report(folder)
            ref = audit_missions.audit(folder)
            report = trial.query('get_trial_report',{})
            self.assertEqual(report['boundary'],ref)
            self.assertEqual(report['disposition'],old['disposition'])
            self.assertIsNone(report['boundary']['enhanced_reset'])
            self.assertEqual(report['tactical']['age_ms'],old['tactical']['age_ms'])
            self.assertEqual(report['tactical']['present_intervals_ms'],old['tactical']['present_intervals_ms'])
            self.assertEqual(report['tactical']['resources']['graphics_mhz'],old['tactical']['resources']['graphics_mhz'])
            self.assertEqual((report['delivery']['unique'],report['delivery']['repeats'],
                              [m['unique'] for m in report['missions']],report['outside_or_boundary']),counts)
            self.assertEqual(report['delivery']['transition_panels'], 4947 if source=='paired-c' else 0)
            view = trial.query('get_camera',{'frame':8})
            self.assertEqual(view['mission'],1)
            self.assertEqual(view['camera']['viewport'],[200,30,1720,1020])
            self.assertEqual(trial.query('get_visible_ships',{'frame':ref['first_intact_frames'][1]})['mission'],2)
            gap = trial.query('get_camera',{'frame':ref['retired_frame']+1})
            self.assertEqual(gap['status'],'unavailable')
            pixels = trial.query('get_game_frame',{'image':8})
            self.assertIsNone(pixels['pixels'])
            self.assertIsNone(pixels['frame'])
            self.assertIsNone(pixels['mission'])
            self.assertNotIn('C:',json.dumps(report))
            self.assertNotIn('Local\\',json.dumps(report))

    @local('paired-c')
    @local('native-b')
    def test_adjacent_returns_are_clock_context_only(self):
        for alias,total,shared in [('native-b',4819,0),('paired-c',4378,4)]:
            trial = recording.Recording(alias)
            report = trial.query('get_trial_report',{})
            self.assertEqual(report['clock_context']['offers_between_returns'],total)
            self.assertEqual(report['clock_context']['shared_intervals'],shared)
            for frame,pose in trial.offers.items():
                data = trial.query('get_performance',{'frame':frame})
                b = data['adjacent_returns']
                self.assertFalse(b['matched'])
                left,right = b['at_or_before'],b['after']
                self.assertEqual(right['image'],left['image']+1)
                self.assertLessEqual(left['delta_ms'],0)
                self.assertGreater(right['delta_ms'],0)
                for side in (left,right):
                    raw = trial.query('get_game_frame',{'image':side['image']})
                    self.assertEqual(raw['output_return_qpc'],side['qpc'])
                    self.assertEqual(raw['frame'],None)
                    self.assertAlmostEqual(side['delta_ms'],(side['qpc']-pose['offered'])*1000/trial.hz)
                if alias=='paired-c' and frame in (4045,4046):
                    self.assertEqual((left['image'],right['image'],b['offers_in_interval']),(4418,4419,2))

    def test_direct_control_has_two_measured_budgets_without_inventing_poses(self):
        import audit_missions
        self.assertIn('enhanced-two',catalog.APPROVED)
        run = catalog.APPROVED['enhanced-two']
        if not catalog.present(run):
            self.skipTest('Local retained two-mission control required')
        ref = audit_missions.audit(catalog.RUNS/run.name)
        trial = recording.Recording('enhanced-two')
        report = trial.query('get_trial_report',{})
        self.assertEqual(report['boundary'],{k:v for k,v in ref.items() if k not in ('missions','quality')})
        self.assertTrue(report['boundary']['enhanced_reset'])
        self.assertEqual(report['profile_sha256'],ref['quality']['profile_sha256'])
        self.assertEqual(report['quality'],ref['quality']['requested'])
        self.assertEqual(report['recorded_poses'],3563)
        self.assertEqual(len(report['missions']),2)
        for idx,(found,expected) in enumerate(zip(report['missions'],ref['missions']),1):
            self.assertEqual({k:found[k] for k in expected},expected)
            self.assertEqual(found['mission'],idx)
            self.assertEqual(found['fallbacks'],[369,163][idx-1])
            for key,budget in (('first_frame',50000),('steady_frame',33333)):
                actual = trial.query('get_performance',{'frame':found[key]})
                self.assertEqual(actual['admission']['budget_us'],budget)
                self.assertEqual(actual['mission'],idx)
        self.assertIsNone(trial.query('get_performance',{'frame':17})['admission'])
        for frame in (43,48,50):
            self.assertEqual(trial.query('get_camera',{'frame':frame})['status'],'unavailable')
            self.assertEqual(trial.query('get_performance',{'frame':frame})['mission'],1)
        self.assertEqual(trial.query('get_performance',{'frame':1454})['status'],'unavailable')
        self.assertIsNone(report['delivery'])
        self.assertNotIn('C:',json.dumps(report))

    @local('enhanced-a')
    def test_only_one_measured_startup(self):
        trial = recording.Recording('enhanced-a')
        report = trial.query('get_trial_report',{})
        first, = report['missions']
        self.assertEqual((first['startup_offers'],first['steady_offers']),(32,1101))
        self.assertEqual(first['worst_fallback_streak'],[29,544,572])
        self.assertEqual(first['fallbacks'],175)
        self.assertIsNone(report['boundary']['enhanced_reset'])
        self.assertEqual(trial.query('get_performance',{'frame':544})['admission']['outcome'],'fallback')
        self.assertEqual(trial.query('get_performance',{'frame':36})['admission']['budget_us'],50000)

    @local('missions-005')
    def test_two_missions_are_not_inferred_from_empty_frames(self):
        data = recording.Recording('missions-005')
        report = data.query('get_trial_report',{})
        self.assertEqual(report['primary']['numbered_positions'],6419)
        self.assertEqual(report['native_intervals'],4197)
        self.assertEqual(report['delivery']['source_events'],4198)
        self.assertEqual([(m['first_interval'],m['last_interval']) for m in report['missions']],
                         [(563,2485),(2854,4194)])
        for frame, ordinal in [(0,563),(1922,2485),(2288,2854),(3628,4194)]:
            info = data.query('get_performance',{'frame':frame})
            interval = info['native_interval']
            self.assertEqual(interval['ordinal'],ordinal)
            self.assertLess(interval['start_qpc'],info['qpc'])
            self.assertLessEqual(info['qpc'],interval['resolve_qpc'])
            self.assertLessEqual(interval['resolve_qpc'],interval['end_qpc'])
            self.assertIsNone(info['adjacent_returns'])
        self.assertNotIn('native_interval',data.query('get_performance',{'frame':2140}))
        self.assertEqual(report['boundary']['retired_frame'],1922)
        self.assertEqual(data.query('get_camera',{'frame':0})['mission'],1)
        early = data.query('get_visible_ships',{'frame':2288})
        self.assertEqual((early['mission'],early['items'][0]['owner']),(2,3))
        self.assertIsNone(early['offer_qpc'])
        self.assertEqual(data.query('get_camera',{'frame':2292})['mission'],2)
        self.assertIsNone(data.query('get_camera',{'frame':2140})['mission'])
        self.assertIsNone(report['delivery']['unique'])

    @local('fleet-005')
    def test_fleet_instances_and_distinct_debris(self):
        data = recording.Recording('fleet-005')
        report = data.query('get_trial_report',{})
        self.assertEqual(report['primary']['numbered_positions'],816027)
        self.assertEqual(report['native_intervals'],12724)
        native = [row['native_interval']['ordinal'] for row in data.fleet.views.values() if row['count']]
        self.assertEqual(native,sorted(set(native)))
        self.assertEqual(report['fragments']['children'],33)
        self.assertEqual(report['fragments']['parents'],8)
        self.assertEqual(report['fragments']['first_frame'],5793)
        first = data.query('get_visible_ships',{'frame':5793})
        items = list(first['items'])
        while first['next_offset'] is not None:
            first = data.query('get_visible_ships',{'frame':5793,'offset':first['next_offset']})
            items.extend(first['items'])
        self.assertEqual(len(items),first['total'])
        self.assertTrue(all(x['visible'] is None for x in items))
        self.assertTrue(any(x['kind']=='fragment' and x['parent']==59 for x in items))
        self.assertGreater(len(items),len({x.get('owner') for x in items}))
