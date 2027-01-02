"""Closed native work replay. Synthetic periods use a separate display and ship clock."""
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper'))
from gameplay_mcp import catalog, work
from gameplay_mcp.primary import SHIP, survey
from gameplay_mcp.client import Client


def bundle(count=3,draws=1):
    layers,events = bytearray(),bytearray()
    for i in range(1,count+1):
        tick = i*1000
        def emit(op,*args):
            events.extend(struct.pack('<Q10I',tick,i,op,*args,*([0]*(8-len(args)))))
        if i==1:
            emit(28,1,*struct.unpack('<6I',struct.pack('<6f',20,0,620,320,0,1)))
        for j in range(draws):
            emit(29,j,0xfffffff9,3)
            emit(2,8,4,0,2,0,6,1)
        emit(26,10)
        layers.extend(survey.ROW.pack(tick,0,0,0,0,tick,draws,draws,0,0,0,
                                     2,1,640,360,8,27,57,0,0,1,i,draws,0))
    closed = len(events)
    events.extend(struct.pack('<Q10I',tick+2,count+1,16,8,*([0]*7)))
    raw = zlib.compress(events)
    meta = dict(capacity=262144,peak_pending=4,version=68,hz=1000,pid=65,thread=9,
                bytes=len(events),closed=closed,compressed=len(raw),discarded=0,other=0,
                sha256=hashlib.sha256(events).hexdigest())
    route = dict(survey.analyze(layers,[],1000),pid=65,thread=9,hz=1000,
                 discarded=0,other_thread_events=0,fixture=False)
    files = {'graphics-ops.json':json.dumps(meta).encode(),'graphics-ops.z':raw,
             'layer-route.bin':bytes(layers)}
    return files,route,meta


def fleet(distances=(90,25,25,25,99)):
    # Native ship frame zero starts after the menu. Moving the camera in and out
    # must use the actual transform, not the submitted frame number.
    views,ships = {},bytearray()
    for n,distance in enumerate(distances):
        pose = (1,0,0,0,0,1,0,0,0,0,1,-distance,0,0,0,1)
        model = (1,0,0,0,0,1,0,0,0,0,1,5,0,0,0,1)
        viewport = (20,0,620,320) if n<2 else (0,0,640,360)
        views[n] = dict(count=1,byte=len(ships),tick=(n+2)*1000,scene=n+15,
                        pose=pose+model+viewport+(310,160),native_interval=dict(ordinal=n+2))
        ships.extend(SHIP.pack(9,3,1,struct.pack('<16fI',*model,0)))
    return SimpleNamespace(views=views,ships=ships)


class NativeWork(unittest.TestCase):
    def test_interval_boundaries_page_and_unknown_owner(self):
        log = work.WorkLog(*bundle(6,18),fleet())
        self.assertEqual(log.summary['frames'],6)
        self.assertEqual(log.summary['after_present'],{'destroy':1})
        first = log.query(dict(interval=1))
        self.assertIsNone(first['frame'])
        self.assertIsNone(first['mission'])
        self.assertEqual(first['next_offset'],32)
        self.assertEqual(first['total'],38)
        self.assertEqual(first['items'][2]['base_vertex'],-7)
        self.assertEqual(first['items'][2]['first_element'],0)
        self.assertIsNone(first['items'][2]['owner'])
        self.assertEqual(first['items'][2]['viewport'],[20,0,620,320])
        self.assertEqual(log.query(dict(interval=1,offset=32))['items'][-1]['operation'],'present')
        at_zero = log.query(dict(frame=0))
        self.assertEqual((at_zero['interval'],at_zero['mission']),(2,1))
        self.assertEqual(at_zero['items'][1]['viewport'],[20,0,620,320])
        self.assertEqual(at_zero,log.query(dict(interval=2)))
        for bad in (dict(interval=7),dict(frame=9),{},dict(frame=0,interval=2),dict(interval=1,offset=39)):
            self.assertEqual(log.query(bad)['status'],'unavailable')

    def test_unknown_context_cannot_inherit_last_viewport(self):
        prior = work.op.Event(10,1,29,0,0,0,0,0,0,0,0)
        for flag in (1,2,32):
            draw = work.op.Event(10,1,2,0,0,0,0,0,3,1,flag)
            self.assertIsNone(work.entry(draw,prior,[0,0,320,240])['viewport'])

    def test_measurement_is_not_intent(self):
        log = work.WorkLog(*bundle(6),fleet())
        ranges = log.summary['camera']['ranges']
        self.assertEqual(len(ranges),1)
        self.assertEqual((ranges[0]['owner'],ranges[0]['nearest_distance'],ranges[0]['last_distance']),(9,20,94))
        self.assertEqual(ranges[0]['near_span_ms'],0)  # 1s gaps cannot count as a hold.
        moving = fleet([90]+[25]*21+[99])
        for row in moving.views.values():
            row['tick'] //= 10
        self.assertEqual(work.camera_summary(moving,1000)['ranges'][0]['near_span_ms'],1900)
        # The first near sample used a different viewport. Restore a fixed one.
        moving.views[1]['pose'] = moving.views[2]['pose']
        self.assertEqual(work.camera_summary(moving,1000)['ranges'][0]['near_span_ms'],2000)
        self.assertEqual(log.summary['camera']['viewport_changes'],1)
        self.assertEqual(log.summary['camera']['views'][1]['frame'],2)
        self.assertEqual(log.query(dict(interval=3))['camera']['viewport'],[20,0,620,320])
        self.assertFalse(log.summary['verified_gpu_execution'])
        self.assertFalse(log.summary['suppression_allowed'])
        self.assertIsNone(log.summary['camera']['input'])

    def test_distinguish_view_rotation_from_translation_and_ambiguous_placements(self):
        moving = fleet()
        for row in moving.views.values():
            row['tick'] //= 10
        self.assertEqual(work.camera_summary(moving,1000)['view_turn']['max_degrees'],0)
        pose = moving.views[4]['pose']
        moving.views[4]['pose'] = (0,0,1,0,0,1,0,0,-1,0,0,0)+pose[12:]
        turn = work.camera_summary(moving,1000)['view_turn']
        self.assertEqual((turn['first_frame'],turn['max_frame'],turn['max_degrees']),(0,4,90))
        moving.views[2]['count'] = 2
        moving.ships[3*SHIP.size:4*SHIP.size] = SHIP.pack(9,3,2,bytes(68))
        summary = work.camera_summary(moving,1000)
        self.assertEqual(summary['missing'],2)
        self.assertEqual(summary['ambiguous_or_unready'],1)
        self.assertEqual(summary['ranges'][0]['samples'],3)

    def test_old_or_conflicting_work_receipt_is_rejected(self):
        import tempfile
        with tempfile.TemporaryDirectory(dir=ROOT/'artifacts') as tmp:
            folder = Path(tmp)
            original = make_synthetic_run(folder)
            files = {n:(folder/n).read_bytes() for n in catalog.Run(folder.name,'WORK',original).required()}
            manifest = json.loads(files['manifest.json'])
            result = json.loads(files['result.json'])
            route = result['layer_route']
            for override in (dict(visibility_proven=True),dict(suppression_allowed=True),
                             dict(scene_observer={}),dict(outer_scenes={}),dict(scene_missions=2),
                             dict(final=dict(result['final'],qpcFrequency=99))):
                with self.subTest(override=override),self.assertRaises(ValueError):
                    work.verify_trial(manifest,dict(result,**override),route,files)

    def test_mismatched_identity_limits_tail_and_duplicate_joins(self):
        for change in (dict(other=1),dict(pid=5),dict(hz=999),dict(discarded=1),
                       dict(version=67),dict(capacity=1),dict(peak_pending=262145),
                       dict(bytes=2**32),dict(closed=48),dict(compressed=0),dict(sha256='a'*64)):
            files,route,meta = bundle(6)
            meta.update(change)
            files['graphics-ops.json']=json.dumps(meta).encode()
            with self.subTest(change=change),self.assertRaises(ValueError):
                work.WorkLog(files,route,meta,fleet())
        files,route,meta = bundle(6)
        cohort = fleet()
        cohort.views[2]['native_interval']['ordinal']=3
        with self.assertRaises(ValueError):
            work.WorkLog(files,route,meta,cohort)
        files['graphics-ops.z']+=b'unacknowledged'
        with self.assertRaises(ValueError):
            work.WorkLog(files,route,meta,fleet())

    def test_other_trials_and_wrong_selectors(self):
        with Client() as client:
            tools = {x['name']:x for x in client.request('tools/list',{})['tools']}
            self.assertTrue(tools['get_graphics_work']['annotations']['readOnlyHint'])
            if catalog.present(catalog.APPROVED['missions-005']):
                token = client.call('open_recording',source='missions-005')['session']
                # Independent calculation from the inverse of the rigid view matrix.
                for frame in (43,1832,2288,3234):
                    view = client.call('get_camera',session=token,frame=frame)['camera']['view']
                    centre = [-sum(view[i][j]*view[i][3] for i in range(3)) for j in range(3)]
                    batch = client.call('get_visible_ships',session=token,frame=frame)
                    self.assertTrue(batch['items'])
                    for ship in batch['items']:
                        origin = [ship['model'][i][3] for i in range(3)]
                        self.assertAlmostEqual(ship['distance'],math.dist(centre,origin),delta=.001)
                result = client.call('get_graphics_work',session=token,frame=2288)
                self.assertEqual(result['status'],'unavailable')
                with self.assertRaises(ValueError):
                    client.call('get_graphics_work',session=token,interval=0)


def make_synthetic_run(folder):
    """Build one entirely artificial journal with the actual v52, v65 and v68 layouts."""
    from test_exclusive_trace import known
    from test_exclusive_link import marked
    from test_exclusive_observation import record
    from gameplay_mcp import recording, primary
    from zoom_timing import HEADER, OWNER, MAGIC
    pid,hz = 65,10000
    def save(name,obj):
        raw = obj if isinstance(obj,bytes) else json.dumps(obj).encode()
        path = folder/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
        return len(raw)
    ordered = marked(known())
    pairs = [(k,1000+i*100) for i,(k,*_) in enumerate(ordered)]
    def at(k):
        return next(tick for op,tick in pairs if op==k)
    stream = b''.join(work.op.EVENT.pack(tick,1,work.op.OPS.index(k),*args,*([0]*(8-len(args))))
                      for (k,*args),(_,tick) in zip(ordered,pairs))
    packed = zlib.compress(stream)
    identity = dict(hz=hz,pid=pid,thread=9)
    trace = dict(identity,capacity=262144,peak_pending=len(ordered),version=68,discarded=0,other=0,
                 bytes=len(stream),closed=len(stream),compressed=len(packed),
                 sha256=hashlib.sha256(stream).hexdigest())
    save('graphics-ops.json',trace)
    save('graphics-ops.z',packed)
    offer = at('indexed')+10
    raw = survey.ROW.pack(at('indexed'),at('resolve'),at('map'),at('map')+200,
                          at('present')-200,at('present'),3,1,2,2,2,10,0,
                          1920,1080,8,27,57,33,0,1,1,1,0)
    route = dict(survey.analyze(raw,[offer],hz),**identity,discarded=0,other_thread_events=0,fixture=False)
    save('layer-route.bin',raw)
    save('layer-route.json',route)
    scene = record(frame=12,start=at('indexed')-3)
    scenes = b'SFCROW65'+scene[:-960]+bytes(224*8)+scene[-960:]
    matrix = [float(i%5==0) for i in range(16)]
    model = matrix[:]
    model[11] = -20
    rawpose = struct.pack('<16fI',*model,256)
    poses = MAGIC+HEADER.pack(12,1,offer,9,1,*(matrix*2),200,30,1720,1020,860,510)
    length = save('zoom-poses.bin',poses+OWNER.pack(2,7,*model))
    save('zoom-poses.json',dict(bytes=length,records=1,dropped=0,errors=0,roster_limit_reached=False))
    detail = primary.dv.DETAIL.pack(1,12,1,2,7,1,1,0,at('indexed'),0,0,rawpose,0)
    detail += primary.dv.DETAIL.pack(1,12,5,2,7,1,0,0,offer,0,0,bytes(68),0)
    detail += primary.dv.DETAIL.pack(1,12,6,2,7,1,2,0,offer,1,9,bytes(68),0)
    primary.storage.store(folder,lambda:(scenes,identity),lambda:(detail,identity),lambda:(b'',identity))
    outer = dict(identity,draws=dict(primaries=1),models=dict(origins=dict(matched_pairs=0,children=0)))
    save('outer-scenes.json',outer)
    state = dict(nativeEvents=2,outputs=0,repeats=0,shown=0,busy=0,published=0,error=0,controlPid=122)
    images = b''.join(recording.timing.ROW.pack(t,0,0,0,0,0,i,0) for i,t in enumerate((500,3000),1))
    save('image-timing.bin',images)
    timing = recording.timing.summarize(images,dict(state,native_only=True),hz)
    save('presentation.json',dict(timing=dict(timing,frequency=hz),final=state))
    save('performance/targets.json',dict(sfc=pid,coordinator=122))
    data = b''.join(json.dumps(dict(zoom=dict(begin_ns=ns,foreground='sfc'),gpus=[],
                     processes=dict(sfc=dict(pid=pid,creation_ticks=4)))).encode()+b'\n'
                     for ns in [100000000,200000000])
    save('performance/samples.jsonl',data)
    save('performance/summary.json',dict(schema='sfc.performance.v1',bytes=len(data),samples=2,
                                         error=None,stop_reason='stop'))
    proof = dict(suppression=False,schema=5)
    common = dict(probe=work.PROBE,presenter_trial=work.TRIAL,original_suppressed=False,native_output=False,
                  scene_missions=1,layer_observer=dict(suppression=False,replacement=False,version=68,scene=proof),
                  paired_control=dict(tactical_pose_capture=True,extent=[1920,1080]))
    save('manifest.json',dict(common,launcher_settings_before={},passive_scene=proof,ue_executable=None))
    save('result.json',dict(common,normal_game_exit=True,target_pid=pid,presenter_counters=state,
         original_critical_unchanged=True,launcher_settings_unchanged=True,broad_proxy_restored=True,
         final_report_complete=True,can_replace=False,result='LAYER_REVIEW_REQUIRED',
         outer_status='SCENE_REVIEW_REQUIRED',outer_scenes=outer,error=None,work_trace=trace,
         gate_controller_left_running=False,renderer_exit=0,layer_route=route,suppression_allowed=False,
         visibility_proven=False,scene_observer=proof,final=dict(startupRestored=True,startupVerified=True,
         error=0,gamePid=pid,qpcFrequency=hz)))
    names = catalog.Run(folder.name,'WORK','').required()
    return catalog.signature({name:(folder/name).read_bytes() for name in names})


class BufferRetirement(unittest.TestCase):
    @staticmethod
    def make_events(sequence,frame,begin):
        return b''.join(work.op.EVENT.pack(begin+i,frame,work.op.OPS.index(name),key,*extra,
                                           *([0]*(7-len(extra))))
                        for i,(name,key,*extra) in enumerate(sequence))

    before = [('buffer_unmap',17),('buffer_map',17,2),('buffer_map',18,2),
              ('buffer_unmap',17),('buffer_map',17,2),('present',1)]
    after = [('destroy',7),('buffer_unmap',18),('buffer_unmap',17),('destroy',17),('destroy',18)]

    def test_retirement_only_is_separate_from_strict_evidence(self):
        closed = self.make_events(self.before,1,1)
        tail = self.make_events(self.after,2,10)
        with self.assertRaisesRegex(ValueError,'Unbound work'):
            work.op.review_tail(closed,tail,1,False)
        counts,report = work.retirement(closed,tail,1)
        self.assertEqual(counts,{'buffer_unmap':2,'destroy':3})
        self.assertEqual(report['retired_count'],2)
        self.assertEqual(report['unwitnessed_initial_maps'],[17])
        self.assertFalse(report['strict_review_passed'])
        self.assertFalse(report['suppression_allowed'])
        self.assertEqual(report['closures'][1]['buffer'],17)
        self.assertEqual(report['closures'][1]['last_map_interval'],1)

    def test_only_proven_open_buffers_can_retire(self):
        cases = [
            (self.before,self.after+[('draw',17)]),
            (self.before,self.after+[('buffer_map',19,2)]),
            (self.before,self.after+[('buffer_unmap',56),('destroy',56)]),
            (self.before,self.after+[('destroy',17)]),
            (self.before,self.after[:-1]),
            (self.before,self.after[1:2]*2+self.after[2:]),
            (self.before,[('destroy',18)]+self.after[:-1]),
            (self.before,[('buffer_unmap',18,1)]+self.after[2:]),
            (self.before,[('buffer_unmap',17),('destroy',17),('destroy',18)]),
            ([('buffer_map',18,2)]+self.before,self.after),
            ([('create',17)]+self.before,self.after),
            ([('buffer_unmap',17)]+self.before,self.after),
            ([('buffer_map',17,2),('buffer_unmap',17)]+self.before,self.after),
            (self.before[:-1]+[('destroy',18),('present',1)],self.after),
            (self.before[:-1]+[('buffer_unmap',18),('present',1)],self.after),
        ]
        for closed,tail in cases:
            with self.subTest(before=closed,after=tail),self.assertRaises(ValueError):
                work.retirement(self.make_events(closed,1,1),self.make_events(tail,2,20),1)
        for frame,tick in ((3,13),(2,2)):
            with self.assertRaises(ValueError):
                work.retirement(self.make_events(self.before,1,1),self.make_events(self.after,frame,tick),1)

    def test_missing_close_or_missing_present_is_invalid(self):
        closed = self.make_events(self.before,1,1)
        tail = self.make_events(self.after,2,15)
        for first,last in ((closed,tail[:-1]),(closed[:-48],tail),(closed,b''),(closed,tail[:48])):
            with self.assertRaises(ValueError):
                work.retirement(first,last,1)


class SavedControls(unittest.TestCase):
    @unittest.skipUnless('work-001' in catalog.APPROVED and catalog.present(catalog.APPROVED['work-001']),
                         'Local native WORK replay')
    def test_first_work_capture_through_reader(self):
        with Client() as client:
            session = client.call('open_recording',source='work-001')['session']
            report = client.call('get_trial_report',session=session)
            log = report['graphics']
            self.assertEqual((log['frames'],log['draw_ranges'],log['routes']),(5352,642863,5347))
            self.assertEqual((log['events'],log['primary_intervals']),(4291772,4788))
            self.assertEqual(log['after_present'],dict(destroy=257,buffer_unmap=2))
            self.assertEqual(log['retirement']['retired_count'],2)
            self.assertFalse(log['retirement']['strict_review_passed'])
            self.assertFalse(log['suppression_allowed'])
            self.assertEqual(log['camera']['viewport_changes'],27)
            self.assertEqual(report['fragments']['children'],5)
            self.assertEqual(report['primary']['all_positions'],9319)
            for frame,interval in [(3,562),(550,1109),(3415,3974),(4534,5093),(4790,5349)]:
                observed = client.call('get_graphics_work',session=session,frame=frame)
                self.assertEqual(observed['interval'],interval)
                self.assertTrue(observed['conversion_matched'])
                self.assertEqual(observed,client.call('get_graphics_work',session=session,interval=interval))
                camera = client.call('get_camera',session=session,frame=frame)
                self.assertEqual(camera['camera']['viewport'],observed['camera']['viewport'])
            debris = client.call('get_visible_ships',session=session,frame=4534)['items']
            self.assertEqual(len({x['child'] for x in debris if x['kind']=='fragment'}),5)
            for interval in (1,434,5350,5351,5352):
                other = client.call('get_graphics_work',session=session,interval=interval)
                self.assertIsNone(other['frame'])
                self.assertFalse(other['conversion_matched'])
            status = client.call('get_graphics_work',session=session,interval=5353)['status']
            self.assertEqual(status,'unavailable')

    @unittest.skipUnless((ROOT/'artifacts/ue-exclusive/operations/qualified.json').is_file(),
                         'Local native graphics qualification')
    def test_read_only_replay_matches_qualified_native_graphics(self):
        base = ROOT/'artifacts/ue-exclusive/operations'
        proof = json.loads((base/'qualified.json').read_bytes())
        folders = [catalog.RUNS,base/'hal',base/'ships',base/'ships']
        for i,(parent,name,expected) in enumerate(zip(folders,proof['inputs']['names'],
                                                     proof['checks']['ordered'],strict=True)):
            folder = parent/name
            if not folder.is_dir():
                self.skipTest('Local native control archived')
            files = {k:(folder/k).read_bytes() for k in ('graphics-ops.json','graphics-ops.z','layer-route.bin')}
            route = (json.loads((folder/'route.json').read_bytes()) if i else
                     json.loads((folder/'observation.json').read_bytes())['route'])
            log = work.WorkLog(files,route,json.loads(files['graphics-ops.json']),SimpleNamespace(views={}))
            for field,key in [('frames','frames'),('draw_ranges','ranges'),('routes','conversions')]:
                self.assertEqual(log.summary[field],expected[key])
            self.assertIsNone(log.query(dict(interval=1))['frame'])


class Approval(unittest.TestCase):
    def test_candidate_is_local_and_never_auto_enrolled(self):
        import tempfile
        from unittest.mock import patch
        from gameplay_mcp import review_work_source as review
        name = '20010101-010101-000000-in-game'
        with tempfile.TemporaryDirectory(dir=ROOT/'artifacts') as tmp, patch.object(catalog,'RUNS',Path(tmp)):
            folder = Path(tmp)/name
            digest = make_synthetic_run(folder)
            old = dict(catalog.APPROVED)
            with patch.object(review,'_recheck') as check:
                for bad in ('.','../'+name,'latest',str(folder),name+' '):
                    with self.subTest(name=bad),self.assertRaises(ValueError):
                        review.candidate(bad)
                check.assert_not_called()
                self.assertEqual(review.candidate(name),catalog.Run(name,'WORK',digest))
                check.assert_called_once_with(folder)
                def change(path):
                    with (path/'performance/samples.jsonl').open('ab') as stream:
                        stream.write(b' ')
                check.side_effect = change
                with self.assertRaises(ValueError):
                    review.candidate(name)
                check.side_effect = ValueError('Primary review failed')
                with self.assertRaisesRegex(ValueError,'Primary review'):
                    review.candidate(name)
            self.assertEqual(old,catalog.APPROVED)
            with patch.object(review,'_recheck') as strict,patch.object(review,'_audit_retirement') as audit:
                audit.side_effect = ValueError('Unverified intervals')
                with self.assertRaisesRegex(ValueError,'Unverified intervals'):
                    review.candidate(name,retired_buffers=True)
                strict.assert_not_called()
                self.assertEqual(old,catalog.APPROVED)


class ProcessBoundary(unittest.TestCase):
    def test_offline_only_fresh_peer_and_tamper(self):
        from test_gameplay_mcp_client import GUARDED
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from gameplay_mcp.client import SERVER
        from gameplay_mcp.recording import Recording
        with TemporaryDirectory(dir=ROOT/'artifacts') as name:
            folder = Path(name)/'generated'
            digest = make_synthetic_run(folder)
            # Direct parse gives a precise failure if an ABI changes.
            with patch.object(catalog,'RUNS',Path(name)),patch.dict(
                    catalog.APPROVED,generated=catalog.Run('generated','WORK',digest)):
                self.assertEqual(Recording('generated').report['graphics']['frames'],1)
            # Configure only this isolated test process. No test-only paths or
            # pin overrides in the normal server's command line or MCP schema.
            setup = ("import sys;from pathlib import Path;sys.path.insert(0,str(Path(sys.argv[1]).parents[1]));"
                     "from gameplay_mcp import catalog;catalog.RUNS=Path(sys.argv.pop(2));"
                     "catalog.APPROVED['generated']=catalog.Run('generated','WORK',sys.argv.pop(2));")
            with Client([sys.executable,'-I','-B','-c',setup+GUARDED,str(SERVER),name,digest]) as client:
                session = client.call('open_recording',source='generated')['session']
                report = client.call('get_trial_report',session=session)
                self.assertEqual(report['graphics']['routes'],1)
                self.assertEqual(report['graphics']['camera']['ranges'][0]['nearest_distance'],20)
                self.assertFalse(report['pixels'])
                self.assertIsNone(report['boundary']['enhanced_reset'])
                event = client.call('get_graphics_work',session=session,frame=12)
                self.assertEqual(event,client.call('get_graphics_work',session=session,interval=1))
                self.assertEqual(event['camera']['viewport'],[200,30,1720,1020])
                ship = client.call('get_visible_ships',session=session,frame=12)['items'][0]
                self.assertEqual((ship['distance'],ship['depth']),(20,20))
                self.assertEqual(event['items'][-1]['operation'],'present')
                self.assertEqual(client.call('get_camera',session=session,frame=12)['native_interval']['ordinal'],1)
                self.assertEqual(client.call('get_game_frame',session=session,image=1)['status'],'unavailable')
                archive = folder/'graphics-ops.z'
                archive.write_bytes(archive.read_bytes()[:-1])
                with self.assertRaises(ValueError):
                    client.call('open_recording',source='generated')
                with self.assertRaises(ValueError):
                    client.call('get_graphics_work',session=session,frame=12)
