import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
from qualify_wrap_skin import box,geometry_digest,topology
from compare_wrap_controls import inspect,probe_control


def fixture(positions,triangles):
    d=dict(positions=positions,triangles=triangles,units='sfc-native',metres_per_unit=19.18513773014775,
           packet_sha256='',operation='test',compute_ok=True,valid=True,elapsed_seconds=0)
    d.update(topology(positions,triangles))
    d['geometry_sha256']=d['input_sha256']=geometry_digest(d)
    return d


class ApproximateWrapControls(unittest.TestCase):
    def setUp(self):
        a,t=box((0,0,0),(1,1,1));b,u=box((1.1,.1,.1),(1.2,.9,.9))
        self.source=fixture(a+b,t+[[i+8 for i in f] for f in u])

    def test_separate_solids_preserve_gap_and_both_parts(self):
        self.assertTrue(inspect('gap-practical',self.source,self.source)['control_geometry_passed'])

    def test_deleted_thin_part_cannot_pass_empty_gap_only(self):
        d=copy.deepcopy(self.source);d['triangles']=d['triangles'][:12]
        self.assertFalse(inspect('gap-practical',self.source,d)['control_geometry_passed'])

    def test_closed_bridge_is_not_valid_gap(self):
        a,t=box((0,0,0),(1.2,1,1));d=dict(self.source,positions=a,triangles=t)
        self.assertFalse(inspect('gap-practical',self.source,d)['control_geometry_passed'])

    def test_identity_mismatch_rejected(self):
        d=dict(self.source,packet_sha256='other-session-resource')
        with self.assertRaises(ValueError):inspect('gap-practical',self.source,d)

    def test_false_floor_detected_on_closed_open_sheet(self):
        a,t=box((0,0,0),(1,1,1));closed=fixture(a,t);opened=fixture(a,t[2:])
        self.assertTrue(all(p['passed'] for p in probe_control('open',opened,opened)))
        self.assertFalse(all(p['passed'] for p in probe_control('open',opened,closed)))


if __name__=='__main__':unittest.main()
