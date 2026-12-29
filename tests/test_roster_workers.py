"""Admission, cancellation and reuse invariants for the explicit roster builder."""
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import prepare_damage_library as prep


class RosterWorkers(unittest.TestCase):
    def test_alpha_only_matches_individual_tiers_including_borders(self):
        import numpy as np
        from damage_cards import Stamp
        rng=np.random.default_rng(193)
        xy=np.vstack([rng.uniform(-3,3,(200,2)),[[2,1],[-2,-1],[0,0]]])
        for sizes in [(8,8,8),(8,16,32)]:
            stamp=Stamp(4.,2.,tuple(rng.random((n,n*2,8),dtype=np.float32) for n in sizes))
            expected=np.stack([stamp.sample(xy,t)[:,3] for t in range(3)],axis=1)
            np.testing.assert_array_equal(stamp.alpha_at(xy),expected)

    def test_stock_backup_reuses_faces_and_rotation_without_stretch(self):
        import numpy as np
        from types import SimpleNamespace
        import damage_selection as selection
        from damage_cards import Stamp
        from damage_surface import SCARS
        pack=SimpleNamespace(stamps={'a':Stamp(4.,2.,(np.ones((4,8,8)),)*3)})
        uv=np.array([[.5,.5],[.5,1.],[.25,.5]])
        chart=dict(key='a',age=1,rows=[(2,np.eye(3),uv)])
        data=selection.fallback_charts([chart]*3,pack,3)
        for region,scar in enumerate(data['charts']):
            self.assertEqual(scar['region'],region)
            face,bary,coords=scar['rows'][0]
            self.assertEqual(face,2)
            np.testing.assert_array_equal(bary,np.eye(3))
            origin,a,b=np.array(coords)*256
            np.testing.assert_allclose(origin,np.array(SCARS[region][:2])+.5)
            np.testing.assert_allclose(a-origin,[0.,origin[0]-b[0]])
            self.assertGreater(a[1],origin[1])

    def test_memory_admission(self):
        for free, expected in [(None,1),(3,1),(5,1),(6,2),(128,2)]:
            self.assertEqual(prep.worker_count(None if free is None else free*2**30),expected)
        with self.assertRaises(MemoryError):
            prep.worker_count(512*2**20)

    def test_two_hulls_and_deterministic_join(self):
        barrier=threading.Barrier(2,timeout=5)
        def job(i,abort):
            if i<2: barrier.wait()
            return i
        with patch.object(prep,'available_memory',return_value=8*2**30):
            self.assertEqual(prep.schedule(range(5),job),list(range(5)))

    def test_pressure_reduces_admission(self):
        def job(i,abort):
            self.assertEqual(threading.current_thread().name,first[0] if first else threading.current_thread().name)
            first.append(threading.current_thread().name)
            return i
        first=[]
        with patch.object(prep,'available_memory',return_value=None):
            self.assertEqual(prep.schedule(range(3),job),[0,1,2])

    def test_running_worker_checks_pressure_and_cancel(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as temp:
            stop=Path(temp)/'cancel'
            session=prep.HullWorker(None,Path(temp),stop,threading.Event())
            with patch.object(prep,'available_memory',return_value=512*2**20):
                with self.assertRaises(MemoryError):
                    session.check()
                stop.touch()
                with self.assertRaises(InterruptedError):
                    session.check()

    def test_projection_budget_and_invalidation(self):
        import library_layout
        import numpy as np
        cache=library_layout.VariantGeometry()
        cache.bind('a')
        values=np.zeros((1,3,3))
        rows=[(np.array([1]),np.ones((1,3)))]
        with patch.object(library_layout.b,'samples',return_value=rows) as project:
            cache.free=1
            self.assertEqual(len(list(cache.project(values,(1,2,3)))),1)
            self.assertFalse(cache.projections)
            cache.free=128
            for _ in range(2):
                list(cache.project(values,(1,2,3)))
            self.assertEqual(project.call_count,2)
            cache.bind('b')
            self.assertFalse(cache.projections)

    def test_failure_stops_peer(self):
        barrier=threading.Barrier(2,timeout=5)
        stopped=threading.Event()
        def job(i,abort):
            barrier.wait()
            if i==0: raise RuntimeError('injected')
            if abort.wait(3): stopped.set()
        with patch.object(prep,'available_memory',return_value=8*2**30):
            with self.assertRaisesRegex(RuntimeError,'injected'):
                prep.schedule(range(3),job)
        self.assertTrue(stopped.is_set())


if __name__=='__main__':
    unittest.main()
