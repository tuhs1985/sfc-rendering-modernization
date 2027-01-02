"""Synthetic adversarial controls for the offline WORK reader. No game files needed."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import surface_routes as routes
import operation_trace as op
import numpy as np
import surface_correlations as other
from terminal_candidates import TerminalStudy
from types import SimpleNamespace


def event(kind,*args,frame=1):
    return op.Event(1,frame,op.OPS.index(kind),*args,*([0]*(8-len(args))))


def viewport(w=128,h=32):
    return event('viewport',1,*struct.unpack('<6I',struct.pack('<6f',0,0,w,h,0,1)))


def ix(ps,n=6,frame=1):
    return event('indexed',7,8,0,ps,0,n,1,frame=frame)


class Matching(unittest.TestCase):
    def test_repetition_and_extra_split(self):
        # Native material 1 appears twice. A translated split is legal within it.
        rows=[ix(5,3),ix(8,3),ix(8,6),ix(9),ix(8),ix(5)]
        self.assertEqual([(1,5,{1:8,2:9})],
                         routes.matches(rows,[(1,9),(2,6),(1,6)]))

    def test_equal_counts_do_not_prove_the_right_range(self):
        for rows in ([ix(5),ix(6),ix(7)],
                     [ix(5,9),ix(6,3),ix(5)],
                     [ix(5,3),ix(7,3),ix(6),ix(5)],
                     [ix(5),ix(6)._replace(op=1),ix(5)]):
            self.assertFalse(routes.matches(rows,[(1,6),(2,6),(1,6)]))

    def test_do_not_pick_first_or_join_across_nonindexed(self):
        rows=[ix(4),ix(5),ix(4)]
        self.assertEqual(2,len(routes.matches(rows,[(1,6),(2,6)])))
        self.assertFalse(routes.matches([rows[0],event('draw',7,8,0,1,0,6,1),rows[1]],
                                        [(1,6),(2,6)]))

    def test_a_second_role_in_the_middle_does_not_authorize_a_cut(self):
        # A single draw may have HUD before, after or inside ship geometry.
        self.assertFalse(routes.matches([ix(4,12)],[(1,6),(2,6)]))
        self.assertFalse(routes.matches([ix(4,12)],[(1,6)]))


class Supplement(unittest.TestCase):
    def test_clip_space_without_a_fullscreen_assumption(self):
        # Inside, straddling, outside, and a point exactly on the near plane.
        a=[-.5,-.5,.5,1]
        b=[.5,-.5,.5,1]
        c=[0,.5,.5,1]
        d=[0,2.,.5,1]
        triangles=np.array([[a,b,c],[a,b,d],[d,d,d],[a,[.5,-.5,0.,1],[0,.5,-.2,1]]])
        self.assertEqual({0:3,1:6,3:3},other.clipped_indices(triangles))

    def test_two_roles_same_count_and_partial_translator_cut(self):
        rows=[ix(42,3),ix(42,3),ix(41,6),ix(42,6)]
        self.assertEqual([[42,6],[41,6],[42,6]],other.grouped(rows))
        self.assertEqual((2,42),other.end_of_pass(rows,0,6))
        with self.assertRaises(ValueError):
            other.end_of_pass(rows,0,9)
        with self.assertRaises(ValueError):
            other.end_of_pass(rows,2,3)
        with self.assertRaises(ValueError):
            other.end_of_pass([event('draw',7,8,0,41,0,6,1)],0,6)

    def test_reordered_break_materials_use_their_names(self):
        mats=[(37,'a','ai'),(37,'b','bi')]
        rows=other.indexed_materials([1,0,0],mats,dict(a=101,b=102,ai=201,bi=202))
        self.assertEqual([(202,3),(201,6),(102,3),(101,6)],rows)
        with self.assertRaises(KeyError):
            other.indexed_materials([0],mats,dict(a=101,b=102,bi=202))

    def test_even_a_stable_bracketed_quad_remains_unverified(self):
        study=TerminalStudy()
        common=[ix(91,3),ix(92),ix(93,24),ix(94,36)]
        for f in range(1,5):
            draws=[e._replace(frame=f) for e in common]
            if f in (2,3):
                draws.append(ix(95,frame=f))
            calls=[SimpleNamespace(kind=1,owner=9,revision=2,pose=b'hold')]
            study.observe(draws,(SimpleNamespace(frame=f,primary=1),None,
                                 {'draw':(1,2,3,4,5,6)},calls,None,None),{})
        row,=study.report()['groups']
        self.assertTrue(row['same_prior_suffix'] and row['same_next_suffix'])
        self.assertEqual(1,row['unchanged_steps'])
        self.assertIs(study.report()['mark_verified'],False)

    def test_never_bridge_a_destructive_non_draw_event(self):
        start,end=ix(40),ix(41)
        routes.continuous([start,event('clear',100),end],start,end)
        for e in (event('clear',7),event('zclear',8),event('map',7,2),event('copy',7,42),
                  event('region',23,8),event('destroy',8),event('draw',44,8,0,0,0,4,1)):
            with self.subTest(event=e), self.assertRaises(ValueError):
                routes.continuous([start,e,end],start,end)


class Resources(unittest.TestCase):
    def setUp(self):
        self.prefix=[event('create',21,3,0),event('upload',21,0,1),event('create',51,3,0),
                     event('buffer_upload',89),event('ps',2,111),viewport(),
                     event('draw',51,0,0,21,89,4,1)]
        self.after=[event('ps',2),viewport(1920,1080),ix(51),event('present',9)]

    def feed(self,events,book=None):
        book=book or routes.Targets()
        for i,e in enumerate(events,1):
            book.observe(e,i,'texture' if e.op==1 else 'main')
        return book

    def test_lifetime_crosses_present_and_state_changes(self):
        rows=self.prefix+self.after+[ix(51,frame=2),event('destroy',51,frame=3)]
        t=self.feed(rows).report()
        self.assertEqual((1,2,1,1),(t['count'],t['bindings'],t['later'],t['reused']))
        row=t['targets'][0]
        self.assertEqual([128,32],row['viewport'])
        self.assertEqual([1,7],row['produced'])
        self.assertEqual([3,len(rows)],row['retired'])
        self.assertEqual([(0,21,'upload'),(1,89,'buffer_upload'),(2,111,'external')],
                         [(a['slot'],a['resource'],a['last']) for a in row['inputs']])
        self.assertTrue(row['boxed_upload'])
        self.assertIs(t['safe_to_suppress'],False)

    def test_carry_high_slots_across_present_and_report_second_binding(self):
        rows=self.prefix+self.after+[event('ps',122,0,0,0,0,0,51,frame=2),
                ix(2,frame=2),event('ps',122,frame=2),ix(2,frame=2),event('destroy',51,frame=3)]
        t=self.feed(rows).report()
        self.assertEqual({0:1,127:1},t['targets'][0]['slots'])

    def test_wrong_slot_first_use_or_missing_upload_cannot_be_excused_by_count(self):
        for rows in (self.prefix+[ix(33)._replace(e=51)]+self.after,
                     self.prefix+[event('present',8)]+self.after,
                     self.prefix[:1]+self.prefix[2:]+self.after,
                     self.prefix[:-1]+[event('destroy',21),self.prefix[-1]]+self.after,
                     self.prefix[:-1]+[self.prefix[-1]._replace(b=8)]+self.after,
                     self.prefix[:-1]+[self.prefix[-1]._replace(d=51)]+self.after):
            with self.subTest(sequence=rows), self.assertRaises(ValueError):
                self.feed(rows+[event('destroy',51,frame=2)]).report()

    def test_releasing_source_after_submission_does_not_retire_output(self):
        rows=self.prefix+[event('destroy',21)]+self.after+[event('destroy',51,frame=2)]
        self.assertEqual(1,self.feed(rows).report()['count'])

    def test_overwrites_and_stale_bindings_cannot_inherit_an_old_version(self):
        for invalid in (event('destroy',51),event('upload',51),event('clear',51),
                        event('region',22,51),event('map',51,2),event('create',51,3,0),
                        ix(3)._replace(a=51)):
            with self.subTest(event=invalid), self.assertRaises(ValueError):
                self.feed(self.prefix+self.after+[invalid,ix(51,frame=2),event('destroy',51,frame=3)]).report()

    def test_unknown_initial_contents_never_treated_as_a_complete_upload(self):
        rows=self.prefix[:3]+self.prefix[4:]+self.after+[event('destroy',51,frame=2)]
        t=self.feed(rows).report()
        self.assertEqual('external',t['targets'][0]['inputs'][1]['last'])
        self.assertIs(t['safe_to_suppress'],False)
        with self.assertRaises(ValueError):
            self.feed(rows[:-1]).report()


if __name__=='__main__':
    unittest.main()
