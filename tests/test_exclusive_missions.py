"""Separate source identity from a long pause, menu display or camera change."""
from pathlib import Path
from types import SimpleNamespace as Row
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
from test_exclusive_delivery import paired
from test_exclusive_origins import origin
import draw_visibility as dv
from review_models import ROW
from review_turnover import turnover


class MissionReview(unittest.TestCase):
    def setUp(self):
        self.hz=1000
        t=[100,200,1300,1400,3100,3200,4300]
        self.rows=[paired(i+1,stamp) for i,stamp in enumerate(t)]
        self.stamps=t+[4400]
        self.scenes=[]
        self.poses=[]
        for i,stamp in enumerate(t):
            owner=1 if i<3 else 2 if i>=4 else 0
            f=Row(seq=i+1,frame=i,start=stamp+5,draw=stamp+14 if owner else 0,finish=stamp+50,
                  epoch=1,faults=0,primary=int(bool(owner)))
            ids={owner:7} if owner else {}
            cameras=dict(begin=(1,),draw=(1,) if owner else None,end=(1,))
            end=Row(tick=stamp+25,outcome=dv.PUBLISHED if owner and i else dv.NO_BATCH)
            calls=[Row(kind=dv.PRIMARY,owner=owner,ordinal=1)] if owner else []
            self.scenes.append((f,ids,cameras,calls,{},end))
            if end.outcome:
                self.poses.append(dict(frame=i,sequence=i,offered=end.tick,instances=[{'owner_epoch':owner}]))
        self.trace=dict(roster_limit_reached=False,roster=[
            dict(kind='first intact',epoch=1,frame=1,offered=225),
            dict(kind='empty',last_epoch=1,retired_frame=3),
            dict(kind='first intact',epoch=2,frame=4,offered=3125)])
        self.models=b''

    def report(self):
        return turnover(self.rows,self.stamps,self.scenes,self.models,self.poses,self.trace,self.hz)

    def test_clock_continues_across_menu_with_two_distinct_rosters(self):
        r=self.report()
        self.assertEqual((6,5,5),(r['linked_scenes'],r['numbered'],r['linked_poses']))
        self.assertEqual([225,3125],[s['first_offer'] for s in r['missions']])
        self.assertEqual([2,3],[s['numbered'] for s in r['missions']])
        self.assertEqual([1,5],[s['first_ordinal'] for s in r['missions']])
        self.assertEqual(1,r['menu_displays'])
        self.assertFalse(r['can_replace'])
        self.assertIsNone(r['boundary']['enhanced_reset'])

    def test_two_battles_round_trip_the_compressed_recording_and_real_producer(self):
        import io,json,struct,tempfile
        import observation as outer
        import verify_instances as vi
        from test_exclusive_observation import record,offer
        from test_exclusive_origins import v65
        from test_exclusive_visibility import IDENTITY
        from zoom_timing import ZoomTrace
        if not vi.SOURCE.is_file():
            self.skipTest('Build the private x86 producer first')
        raw=bytearray(outer.storage.CURRENT)
        stream=bytearray()
        trace=ZoomTrace()
        for f,ids,_,_,_,end in self.scenes:
            owner=next(iter(ids),0)
            row=record(f.seq,f.frame,bool(owner),start=f.start)
            struct.pack_into('<Q',row,8,f.start+28)
            if owner:
                struct.pack_into('<Q',row,32,f.draw)
                struct.pack_into('<I',row,80,owner)
                stream.extend(dv.DETAIL.pack(f.seq,f.frame,1,owner,owner,1,1,0,f.draw,0,0,IDENTITY,0))
            raw.extend(v65(row)[8:])
            if end.outcome:
                stream.extend(dv.DETAIL.pack(f.seq,f.frame,5,owner,owner,1,0,0,end.tick+1,0,0,IDENTITY,0))
                p=offer(end.tick,f.frame,owner)
                p['instances'][0].update(revision=owner,model=p['camera'][0])
                trace.observe(dict(p,sequence=f.frame,cohort_hash=12))
                stream.extend(dv.DETAIL.pack(f.seq,f.frame,6,owner,owner,1,2,0,end.tick,f.frame,12,bytes(68),0))
            else:
                stream.extend(dv.DETAIL.pack(f.seq,f.frame,6,0,0,0,0,0,end.tick,0,0,bytes(68),0))
        with tempfile.TemporaryDirectory(dir=vi.LAB) as tmp:
            path=Path(tmp)
            meta=dict(hz=self.hz,pid=42)
            outer.storage.store(path,lambda:(raw,meta),lambda:(stream,{}),lambda:(b'',{}))
            (path/'outer-scenes.json').write_text(json.dumps(meta))
            (path/'presentation.json').write_text(json.dumps(dict(final=dict(width=1920,height=1080))))
            trace.save(path/'zoom-poses.bin')
            journal=dv.journal(outer.storage.load(path,'outer-scenes'),outer.storage.load(path,'owner-draws'))
            display=turnover(self.rows,self.stamps,journal,b'',list(outer.read_poses(path/'zoom-poses.bin')),
                             self.trace,self.hz)
            wire=io.BytesIO()
            report,samples=vi.submit(path,dict(display=display,assets=[dict(owner=i,revision=i)
                                                                     for i in (1,2)]),wire)
            self.assertEqual({'1/startup':1,'1/steady':1,'2/startup':2,'2/steady':1},report['replay_phases'])
            self.assertEqual({1,2,4,6},samples)
            _,outputs,_,count=vi.execute(wire,samples)
            self.assertEqual([1,2,4,6],[int(r.split()[1]) for r in outputs])
            self.assertEqual(5,count)

    def test_no_restart_from_gap_or_device_alone(self):
        self.trace['roster'].pop(1)
        for epoch in (1,2):
            for entry in self.scenes[4:]:
                entry[0].epoch=epoch
            with self.assertRaises(ValueError):
                self.report()

    def test_missing_or_stale_pose_cannot_certify_new_mission(self):
        for bad in ({'frame':1},{'offered':3126},{'instances':[{'owner_epoch':1}]}):
            self.setUp()
            self.poses[2].update(bad)
            with self.assertRaises(ValueError):
                self.report()

    def test_reject_old_primary_roster_and_fragment(self):
        for place in ('visit','staged','fragment','early'):
            self.setUp()
            if place=='visit':
                self.scenes[4][1][1]=1
            if place=='staged':
                self.scenes[4][4][1]=Row(owner=1)
            if place=='fragment':
                self.models=ROW.pack(5,4,2,5,30,121,3120,bytes(68),origin(parent=1,pieces=1,epoch=9))
            if place=='early':
                self.scenes[1][1][2]=1
            with self.subTest(place=place),self.assertRaises(ValueError):
                self.report()

    def test_fragment_cannot_borrow_a_parent_from_later_in_the_same_mission(self):
        # The same mission has both owners, but only owner 2 has been drawn yet.
        self.scenes[6][1][3]=7
        self.scenes[6][3].append(Row(kind=dv.PRIMARY,owner=3,ordinal=2))
        self.models=ROW.pack(5,4,2,5,30,121,3120,bytes(68),origin(parent=3,pieces=1,epoch=9))
        with self.assertRaisesRegex(ValueError,'prior primary'):
            self.report()
        self.models=ROW.pack(7,6,1,5,30,121,4320,bytes(68),origin(parent=3,pieces=1,epoch=9))
        with self.assertRaisesRegex(ValueError,'prior primary'):
            self.report()
        self.models=ROW.pack(7,6,3,5,30,121,4320,bytes(68),origin(parent=3,pieces=1,epoch=9))
        self.assertEqual(2,self.report()['missions'][1]['submitted_owners'])

    def test_menu_must_be_witnessed_and_outside_both_displays(self):
        self.scenes.pop(3)
        with self.assertRaises(ValueError):
            self.report()
        self.setUp()
        self.scenes[3][1][1]=4
        with self.assertRaises(ValueError):
            self.report()

    def test_device_generation_change_is_only_reported_between_missions(self):
        self.scenes[5][0].epoch=2
        with self.assertRaises(ValueError):
            self.report()
        for entry in self.scenes[3:]:
            entry[0].epoch=2
        self.scenes[3][0].faults=64
        with self.assertRaisesRegex(ValueError,'independent menu'):
            self.report()
        # A device-change marker alone cannot serve as a clean menu sample.
        current=self.scenes[3]
        for s in self.scenes[4:]:
            s[0].seq+=1
        stable=Row(**dict(vars(current[0]),seq=5,start=1550,finish=1590,faults=0))
        self.scenes.insert(4,(stable,*current[1:]))
        r=self.report()
        self.assertTrue(r['device_generation_changed'])
        self.assertFalse(r['device_loss_proven'])

    def test_mission_requires_both_startup_and_steady_publications(self):
        self.scenes[-1][-1].outcome=dv.NO_BATCH
        self.poses.pop()
        with self.assertRaises(ValueError):
            self.report()


class ReplayTimeline(unittest.TestCase):
    def test_preserves_game_frame_numbers_over_menu(self):
        from verify_instances import replay_clock
        two=dict(numbered=5,missions=[
            dict(mission=1,first_frame=0,last_frame=2,numbered=2,first_offer=225),
            dict(mission=2,first_frame=4,last_frame=6,numbered=3,first_offer=3125)])
        self.assertEqual([(1,1,225),(1,2,225),(2,4,3125),(2,5,3125),(2,6,3125)],
                         list(replay_clock(two,240)))
        self.assertEqual([(1,1,225),(1,2,225)],list(replay_clock({'numbered':2},225)))
        for bad in (dict(mission=1),dict(first_frame=2),dict(numbered=4),dict(first_offer=225)):
            record=dict(two,missions=[two['missions'][0],dict(two['missions'][1],**bad)])
            with self.assertRaises(ValueError):
                list(replay_clock(record,240))

    def test_independent_deadline_at_the_exact_second(self):
        from verify_instances import check_deadline,REQUEST
        import struct
        for offered,first,limit in [(1999,1000,50),(2000,1000,34),(10000,0,34),(3001,3001,50)]:
            key=(1,2,3,4,42,1,1,1,1,1000,offered-1,first,offered)
            data=bytearray(REQUEST+128)
            struct.pack_into('<Q',data,REQUEST+112,offered-1+limit)
            check_deadline(data,key)
            data[REQUEST+112]^=1
            with self.assertRaises(ValueError):
                check_deadline(data,key)


class ReplayInput(unittest.TestCase):
    def test_linear_pose_records_reject_crossed_assets(self):
        from verify_turnover import pose_catalog
        p=[dict(frame=3,instances=[dict(owner_epoch=1,revision=1)]),
           dict(frame=100,instances=[dict(owner_epoch=2,revision=2)])]
        b=dict(retired_frame=8,last_epoch=1)
        self.assertEqual([1,2],pose_catalog(p,b)[:2])
        for owner,rev in ((1,1),(2,1),(2,0),(2,1025),(0,1),(0x80000003,3)):
            p[1]['instances'][0]=dict(owner_epoch=owner,revision=rev)
            with self.assertRaises(ValueError):
                pose_catalog(p,b)


if __name__=='__main__':
    unittest.main()
