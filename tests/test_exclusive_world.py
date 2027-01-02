"""Independent UE scene replay uses current draw membership, never the roster."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper/exclusive'))
import world_replay as world

I = (1.,0.,0.,0.,0.,1.,0.,0.,0.,0.,1.,0.,0.,0.,0.,1.)
CAM = I + I + (200.,30.,1720.,1020.,860.,510.)

def sample(frame, owners, camera=CAM, pieces=0):
    return SimpleNamespace(frame=frame, scene=frame+456, camera=camera, pieces=pieces,
        placements=[(k,k,i+1,I,0.,0.) for i,k in enumerate(owners)])


class ShipViews(unittest.TestCase):
    def test_startup_motion_visibility_and_mission(self):
        rows = [sample(0,[1]),sample(3,[1,2]),sample(76,[2]),sample(331,[1,2]),
                sample(2239,[2,1]),sample(6197,[3]),sample(6199,[3,4])]
        views=world.select(rows,6006,{k:k for k in range(1,5)})
        self.assertEqual([[p['owner'] for p in v['draws']] for v in views],
                         [[1],[1,2],[2],[1,2],[2,1],[3],[3,4]])
        self.assertEqual([v['mission'] for v in views],[1,1,1,1,1,2,2])
        self.assertEqual(views[-1]['viewport'],[200,30,1720,1020])
        self.assertEqual(views[0]['frame'],0)
        self.assertEqual(views[2]['draws'][0]['model'][0],[1.,0.,0.,0.])

    def test_do_not_silently_fill_gaps(self):
        for invalid in (sample(6197,[2]),sample(3,[3]),sample(4,[1,1]),sample(4,[1],None),
                        sample(4,[]),sample(5,[1],pieces=1),sample(4,[9]),sample(4,[1],I+I+(0,0,2000,0,0,0))):
            with self.subTest(row=invalid),self.assertRaises(ValueError):
                world.select([invalid],6006,{1:1,2:2,3:3,4:4})
        for invalid in ([sample(4,[1]),sample(4,[1])],[sample(6,[1]),sample(5,[2])]):
            with self.assertRaises(ValueError):world.select(invalid,6006,{1:1,2:2})
        with self.assertRaises(ValueError):world.select([sample(4,[1])],6006,{1:2,2:1})

    def test_missing_frame_is_never_a_neighbour(self):
        with self.assertRaises(ValueError):
            world.samples(SimpleNamespace(views={}),[6007])


class WorldOutputs(unittest.TestCase):
    def setUp(self):
        import render_world
        self.check=render_world.receipt
        self.view=world.select([sample(0,[1,2])],6006,{1:1,2:2})[0]

    def test_exact_receipt_required_even_on_normal_exit(self):
        record='0 456 1 3840 2160 3 0 1 1 1 2 2 2'
        self.assertEqual(self.check(self.view,record,0),3)
        for bad in ('', record+' 1', record.replace('0 456','0 457'), record.replace('3840','1920'),
                    record.replace('1 1 1','1 2 1'),record.replace('2 2 2','2 2 1'), record.replace('3 0','3 2')):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                self.check(self.view,bad,0)

    def test_bounded_readback(self):
        import render_world
        import zlib
        ok=zlib.compress(b'abcd')
        self.assertEqual(render_world.unpack(ok,4),b'abcd')
        for bad in (ok[:-2],ok+b'junk',zlib.compress(b'a'*300),zlib.compress(b'a'),b'invalid'):
            with self.assertRaises(ValueError):render_world.unpack(bad,4)

    def test_wrong_output_set_and_quiet_failure(self):
        import render_world
        expected=render_world.expected([self.view])
        self.assertEqual(expected,{'scene-456.'+s for s in ('bgra.z','depth.z','ids.z','txt')})
        for code,names in ((0,set()),(0,{'rejected.txt'}),(0,expected|{'rejected.txt'}),(1,expected)):
            with self.assertRaises(ValueError):render_world.outcome(code,names,[self.view])

class DamageState(unittest.TestCase):
    def test_never_backdate_or_cross_owner(self):
        import world_damage as damage
        good=dict(owner=4,revision=4,frame=10,sequence=5,damage=dict(
            raw_words=[4,4,1044102076,0,1],scalar_bits=1044102076,severity=0))
        offers={5:dict(frame=10,instances=[dict(owner_epoch=4,revision=4)])}
        self.assertEqual(damage.states([good],offers,4),{5:(4,4,1044102076,0,1)})
        for bad in (dict(frame=9),dict(sequence=7),dict(revision=1),
                    dict(damage=dict(good['damage'],raw_words=[7,4,0,0,1])),
                    dict(damage=dict(good['damage'],severity=1))):
            with self.assertRaises(ValueError):damage.states([dict(good,**bad)],offers,4)
        with self.assertRaises(ValueError):damage.states([good,good],offers,4)
        self.assertEqual(damage.states([good],offers,6),{})

    def test_use_recorded_tier_and_last_observed_state(self):
        import world_damage as damage
        rows={7:(4,4,0,0,1),9:(4,4,1044102076,0,1)}
        with self.assertRaises(ValueError):damage.at(rows,6)
        self.assertEqual(damage.at(rows,8)[2],0)
        self.assertEqual(damage.at(rows,10)[2],1044102076)
        with self.assertRaises(ValueError):damage.tier(0x7f800000)
        self.assertEqual(damage.tier(0x3e000000),0)
        self.assertEqual(damage.tier(0x3ec00000),1)
        self.assertEqual(damage.tier(0x3f200000),2)

class BreakupChecks(unittest.TestCase):
    def test_missing_alone_is_not_a_visibility_pass(self):
        import world_break as pieces
        import numpy as np
        view=dict(viewport=[0,0,3,2],projection=[[],[],[0,0,0,.1]])
        empty=np.zeros((4,6),dtype=np.float32)
        with self.assertRaises(ValueError):pieces.depth_test(view,empty,empty,empty,0)
        alone=empty.copy()
        alone[1,:5]=1000
        full=empty.copy()
        full[1,:4]=[1000,500,1000,1500]
        ids=empty.copy()
        ids[1,0]=1
        result=pieces.depth_test(view,alone,full,ids,1)
        self.assertEqual(result,dict(isolated=5,visible=1,hidden=4,nearer=1,ties=1,holes=1,farther=1,
                                     extra=0,changed=0))

    def test_piece_order_and_identity(self):
        import world_break as pieces
        from unittest.mock import patch
        ships=[dict(owner=2,ordinal=12)]
        with patch.object(pieces.C.primary.dv,'model',return_value=[1.]*16):
            parts=[(4,1,3,6,None),(2,1,1,4,None)]
            mapping={4:3,2:1}
            rows=pieces.merge(ships,parts,mapping)
            self.assertEqual([r['owner'] for r in rows],[0x80000002,0x80000004,2])
            for bad in (parts+parts,[(4,1,2,6,None)],[(4,1,3,12,None)],[(2,2,1,4,None)]):
                with self.assertRaises(ValueError):pieces.merge(ships,bad,mapping)
            with self.assertRaises(ValueError):pieces.merge([dict(owner=1,ordinal=1)],parts,mapping)
