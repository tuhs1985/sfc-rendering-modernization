"""Diagnostic cost accounting should reject misleading timings."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import bridge_simulator as sim


class Costs(unittest.TestCase):
    def test_material_reuse_matches_owner_tier_and_source_request(self):
        from bridge_costs import damage_cycle
        owners=[(3,4),(4,5)]
        frames=[dict(frame=i+10,sequence=10*i+1,damage_changes=2 if i in (0,60) else 0,members=2,
                     damage_medium=0 if i<60 else 2,damage_heavy=2 if i<60 else 0,
                     outcome=3 if i==0 else 2) for i in range(120)]
        events=[dict(frame=i+10,sequence=10*i+1,owner=o,revision=r,applied_tier=t,
                     qualified=True,family=0,native_fixed_heavy=False,
                     applied_family=0,library_generation=1,surface_bound=True,
                     surface_layout_key=str(o),materials_updated=0)
                for i,t in [(-1,1),(0,2),(60,1)] for o,r in owners]
        plan=sim.damage_plan(2,'synchronized')
        result=damage_cycle(frames,events,owners,plan)
        self.assertEqual((result['matched'],result['materials_updated'],result['misses']),(4,0,1))
        idle=frames[:1]+[dict(frames[1],outcome=0,members=0)]+frames[2:]
        self.assertEqual(damage_cycle(idle,events,owners,plan)['incomplete'],2)
        partial=frames[:1]+[dict(frames[1],members=1)]+frames[2:]
        self.assertEqual(damage_cycle(partial,events,owners,plan)['incomplete'],2)
        with self.assertRaises(ValueError):damage_cycle(frames,events[1:],owners,plan)
        with self.assertRaises(ValueError):
            damage_cycle([dict(frames[0],damage_medium=1)]+frames[1:],events,owners,plan)
        for bad in (dict(applied_tier=2),dict(surface_bound=False),dict(surface_layout_key='other'),
                    dict(library_generation=0),dict(family=1),dict(native_fixed_heavy=True)):
            with self.assertRaises(ValueError):
                damage_cycle(frames,[dict(events[0],**bad)]+events[1:],owners,plan)
        # Never infer zero writes for the uninstrumented control.
        old=[{k:v for k,v in row.items() if k!='materials_updated'} for row in events]
        self.assertIsNone(damage_cycle(frames,old,owners,plan)['materials_updated'])
        updated=events[:-1]+[dict(events[-1],materials_updated=58)]
        self.assertEqual(damage_cycle(frames,updated,owners,plan)['materials_updated'],58)
        for bad in (dict(applied_tier=2),dict(owner=3),dict(sequence=1),dict(qualified=False),
                    dict(library_generation=2),dict(surface_layout_key='other'),dict(materials_updated=-1)):
            with self.assertRaises(ValueError):
                damage_cycle(frames,events[:-1]+[events[-1]|bad],owners,plan)
        for rows in (events[:-1],events+[events[0]]):
            with self.assertRaises(ValueError):damage_cycle(frames,rows,owners,plan)
        with self.assertRaises(ValueError):damage_cycle(frames[:-1],events,owners,plan)

    def test_applied_bursts_require_exact_event_members_and_frame(self):
        from bridge_costs import applied_bursts
        owners={(3,4),(4,5)}
        rows=[dict(frame=7,sequence=2,damage_changes=2,outcome=3),
              dict(frame=8,sequence=3,damage_changes=2,outcome=2)]
        events=[dict(frame=7,sequence=2,owner=o,revision=r,observed_seconds=t)
                for o,r,t in [(3,4,1),(4,5,1.25)]]
        events+=[dict(events[0],sequence=1),dict(events[1],frame=8,sequence=3)]
        counts=applied_bursts(rows,events,owners)
        self.assertEqual(counts,dict(offered=2,matched=1,unknown=1,median_span_ms=250,misses=1))
        self.assertIsNone(applied_bursts(rows,events+[events[0]],owners)['median_span_ms'])
        self.assertEqual(applied_bursts(rows,events,{(3,6),(4,5)})['matched'],0)

    def test_paced_damage_changes_have_equal_per_ship_work_across_a_cycle(self):
        for n in sim.COUNTS:
            self.assertEqual(sim.damage_plan(n,'legacy'),b'')
            self.assertEqual(sim.damage_plan(n,'medium'),bytes([2])*n*120)
            for mode in ('synchronized','staggered'):
                data=sim.damage_plan(n,mode)
                self.assertEqual(len(data),120*n)
                rows=[data[i:i+n] for i in range(0,len(data),n)]
                for owner in zip(*rows):
                    self.assertEqual(owner.count(2),60)
                    self.assertEqual(owner.count(3),60)
                changes=[sum(x!=y for x,y in zip(a,b)) for a,b in zip([bytes([2])*n]+rows,rows)]
                self.assertEqual(sum(changes),2*n)
                self.assertEqual(max(changes),n if mode=='synchronized' else (n+59)//60)
        with self.assertRaises(ValueError):sim.damage_plan(1,'unknown')
        with self.assertRaises(ValueError):sim.Trial(1,[(0,[])],damage='medium')

    def test_damage_change_groups_do_not_hide_timeouts(self):
        from bridge_costs import damage_groups
        rows=[dict(damage_changes=n,outcome=o,members=m) for n,o,m in
              [(0,2,16),(0,3,0),(1,2,16),(16,3,0),(16,2,8)]]
        g=damage_groups(rows,16)
        self.assertEqual(g['all'],dict(attempts=2,timeouts=1,full=0))
        self.assertEqual(g['some']['full'],1)
        self.assertEqual(g['none']['timeouts'],1)
        with self.assertRaises(ValueError):damage_groups(rows,8)

    def test_damage_log_control_keeps_fixture_and_rendered_damage(self):
        self.assertTrue(sim.Trial(64,[]).damage_log)
        trial=sim.Trial(64,[],damage_log=False)
        self.assertFalse(trial.damage_log)
        self.assertEqual(trial.owners,64)

    def test_cycle_samples_count_only_inside_matching_windows(self):
        from bridge_costs import cycle_intervals
        f=[dict(offered=100,outcome=3,members=0),dict(offered=200,outcome=2,members=1),
           dict(offered=500,outcome=3,members=0)]
        readings=[(x,x+1,x*6,x*2) for x in (99,101,104,108,111,113,200,204,208,211)]
        d=cycle_intervals(f,readings,1000,1)
        self.assertEqual(d['timeouts']['observed'],1)
        self.assertEqual(d['timeouts']['unknown'],1)
        self.assertEqual(d['timeouts']['thread_cycles'],20)
        self.assertEqual(d['full']['process_cycles'],66)
        with self.assertRaises(ValueError):cycle_intervals(f,readings+[(300,301,0,0)],1000,1)

    def test_export_observations_are_bounded_and_require_the_same_output(self):
        from bridge_costs import export_stages
        frames=[dict(frame=i,sequence=2,hash=7,offered=100,deadline=133,
                     outcome=3 if i<4 else 2,members=1) for i in range(1,5)]
        receipts=[(i,2,7,0,150,151,152,153,8) for i in (1,2,4)]
        events=[(99,0,1,1,2,7,8),(102,0,1,1,2,7,7),(106,0,1,1,2,7,8),
                (145,0,1,1,2,7,8),(151,0,1,1,2,7,8),(113,0,1,3,2,7,8),
                (125,1,1,4,2,7,8)]
        d=export_stages(frames,receipts,events,1000,1)
        self.assertEqual(d['timeouts']['observed_writing'],1)
        self.assertEqual(d['timeouts']['writing_after_deadline'],1)
        self.assertEqual(d['timeouts']['first_seen_ms'],6)
        self.assertEqual(d['timeouts']['observed_span_ms'],39)
        self.assertEqual(d['timeouts']['unknown'],2)
        self.assertEqual(d['full']['first_seen_ms'],25)
        self.assertEqual(d['full']['observed_span_ms'],0)

    def test_export_watch_requires_costs(self):
        with self.assertRaisesRegex(ValueError,'costs'):
            sim.Trial(1,[],watch_export=True)
        self.assertFalse(sim.Trial(1,[],costs=True).watch_export)

    def test_pack_observer_preserves_result_failure_and_restores_reader(self):
        from types import SimpleNamespace
        from bridge_costs import observe_pack
        def read(directory,ref,planes):
            if not planes:raise ValueError('bad planes')
            return ref
        module=SimpleNamespace(card_header=read)
        rows=[]
        with self.assertRaisesRegex(ValueError,'bad planes'):
            with observe_pack(module,rows):
                self.assertEqual(module.card_header(Path('unused'),'test','ok'),'test')
                module.card_header(Path('unused'),'test','')
        self.assertIs(module.card_header,read)
        self.assertEqual([r['success'] for r in rows],[True,False])
        self.assertTrue(all(r['cpu_ns']>=0 and r['elapsed_ns']>=0 for r in rows))

    def test_pack_observer_off_leaves_reader_untouched(self):
        from types import SimpleNamespace
        from bridge_costs import observe_pack
        m=SimpleNamespace(card_header=object())
        original=m.card_header
        with observe_pack(m,None):
            self.assertIs(original,m.card_header)
    def test_split_first_owner_and_later_submissions(self):
        from bridge_costs import split_commits
        commits=[(1,10000,100,140,0,20,24,3,110),(2,10000,100,140,1,20,24,3,108)]
        r=split_commits({1,2},commits,3)
        self.assertEqual(r['first_ms'],1)
        self.assertEqual(r['later_per_owner_ms'],1.5)
        self.assertEqual(r['valid'],1)
        with self.assertRaises(ValueError):split_commits({1},[(1,10000,100,140,0,20,24,3,141)],3)
    def test_sampler_enumerates_only_during_discovery(self):
        from bridge_sampler import Processes
        p=Processes.__new__(Processes)
        p.k=None
        calls=[]
        def empty(processes):
            calls.append(processes)
            return []
        p.snapshot=empty
        p.discover([3])
        for _ in range(5):
            self.assertEqual(p.thread_times([3]),{3:{}})
        self.assertEqual(calls,[False])
    def test_engine_counter_scoping(self):
        from bridge_sampler import by_process
        suffix='luid_0x00000000_0x000152cc_phys_0_eng_0_engtype_3d'
        counters=[('pid_4_'+suffix,210),('pid_44_'+suffix,600),('pid_7_'+suffix,3)]
        self.assertEqual(by_process(counters,[4,7]),{4:{suffix:210},7:{suffix:3}})
        with self.assertRaises(ValueError):by_process(counters*2,[7])

    def test_default_trial_keeps_cost_sampling_off(self):
        self.assertFalse(sim.Trial(2,[]).costs)
        with self.assertRaises(ValueError):sim.Trial(1,[(0,[])],matched=True)

    def test_settling_is_bounded_and_does_not_change_a_deadline(self):
        self.assertEqual(sim.Trial(1,[]).settle,0)
        self.assertEqual(sim.Trial(32,[],settle=12).settle,12)
        for value in (-1,31):
            with self.assertRaises(ValueError):sim.Trial(32,[],settle=value)

    def test_area_control_changes_depth_only(self):
        import struct
        for n in sim.COUNTS:
            rows=[[0]*96 for _ in range(n)]
            for i,row in enumerate(rows):
                row[1]=i+1
                for j in (49,54,59,64):
                    row[j]=sim.word(1)
            base=[r[:] for r in rows]
            sim.grid(base)
            sim.grid(rows,matched=True)
            for a,b in zip(rows,base):
                self.assertEqual(a[:19]+a[20:],b[:19]+b[20:])
                depth=struct.unpack('<f',struct.pack('<I',a[19]))[0]
                self.assertAlmostEqual(n*(310/depth)**2,16,places=4)

    def test_separate_engines_and_cpu_cores(self):
        from bridge_costs import utilization
        def sample(t):
            return dict(begin=t,end=t+1,counters=dict(ue=dict(pid=4,created=500,cpu=t*20000,
                        engines={'3d':t*5000,'copy':t*3000},threads={'render':t*7000})))
        samples=[sample(t) for t in range(0,1300,100)]
        # Both outside samples must be excluded, even if their CPU ticks are invalid.
        samples[0]['counters']['ue']['cpu']=10**12
        samples[-1]['counters']['ue']['cpu']=0
        stats=utilization(samples,1000,100,1101,50)
        self.assertEqual(stats['intervals'],10)
        r=stats['roles']['ue']
        self.assertAlmostEqual(r['cores'],2)
        self.assertAlmostEqual(r['cpu_ms_per_attempt'],40.04)
        self.assertEqual(r['engines_pct'],{'3d':50,'copy':30})
        self.assertEqual(r['threads_pct']['render'],70)
        samples[4]['counters']['ue']['created']=42
        with self.assertRaises(ValueError):utilization(samples,1000,100,1101,50)

    def test_drops_missing_or_reset_counters(self):
        from bridge_costs import utilization
        samples=[dict(begin=t,end=t,counters=dict(native=dict(pid=3,created=1,cpu=t*2,
                       engines={'3d':1000-t,'copy':t} if t!=500 else {'3d':1000-t},threads={})))
                 for t in range(0,1100,100)]
        r=utilization(samples,1000,0,1000,50)['roles']['native']
        self.assertEqual(r['engines_pct'],{})
        self.assertEqual(set(r['invalid_engines']),{'3d','copy'})
        with self.assertRaises(ValueError):utilization(samples[:2],1000,0,1000,50)
        with self.assertRaises(ValueError):utilization(samples[::-1],1000,0,1000,50)

    def test_stage_joins_and_timeout_classification(self):
        from bridge_costs import stages
        base=dict(start=100,offered=102,entered=103,ready=117,inserted=120,presented=121,
                  frame=7,sequence=11,hash=12,deadline=134,outcome=2,members=2)
        miss=dict(base,frame=8,ready=0,inserted=0,outcome=3,members=0)
        trace=(7,11,12,0,105,115,116,117,1)
        late=(8,11,12,0,110,136,138,139,2)
        r=stages([base,miss],[trace,late],1000,2)
        self.assertEqual(r['full']['offer_to_receive']['median'],3)
        self.assertEqual(r['full']['fence_wait']['median'],10)
        self.assertEqual(r['full']['ready_to_insert']['median'],3)
        self.assertEqual(r['timeouts']['ack_to_pool']['median'],1)
        self.assertEqual(r['first_late'],{'fence_observed':1})
        foreign=(8,11,1,0,110,136,138,139,2)
        r=stages([base,miss],[trace,foreign],1000,2)
        self.assertEqual(r['first_late'],{'unmatched':1})
        self.assertEqual(r['joined'],1)
        with self.assertRaises(ValueError):stages([base],[trace,trace],1000,2)
        with self.assertRaises(ValueError):stages([base],[(7,11,12,0,111,109,114,120,1)],1000,2)

    def test_unknown_fence_is_not_zero_time(self):
        from bridge_costs import stages
        miss=dict(start=100,offered=102,entered=103,ready=0,inserted=0,presented=140,
                  frame=8,sequence=11,hash=12,deadline=134,outcome=3,members=0)
        r=stages([miss],[(8,11,12,0,108,0,135,139,2)],1000,2)
        self.assertEqual(r['first_late'],{'ack_without_fence':1})
        self.assertNotIn('fence_wait',r['timeouts'])
        self.assertEqual(r['missing_fences'],1)
        with self.assertRaises(ValueError):
            stages([dict(miss,deadline=142)],[],1000,2)

    def test_gpu_timestamps_have_their_own_frequency(self):
        from bridge_costs import gpu_spans
        report=gpu_spans([1,2,3,4],[(1,30000,220,250,0),(2,30000,2,9,1),(3,0,0,0,0)])
        self.assertEqual(report,dict(valid=1,invalid=2,missing=1,median_ms=1,p95_ms=1))
        with self.assertRaises(ValueError):gpu_spans([1],[(1,20,5,7,0)]*2)
