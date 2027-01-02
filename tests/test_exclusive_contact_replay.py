"""Opt-in v69 game lifetimes, versioned preparations and source correlation."""
from pathlib import Path
from types import SimpleNamespace
import struct
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import contact_replay as replay
import contact_trace as trace
import operation_trace as op
import review_contact
import source_maps as maps
from surface_routes import Targets


def native(scene,name,*words):
    return (scene,trace.NAMES.index(name),*words,*([0]*(8-len(words))))


def event(name,*args,frame=1,tick=1):
    return op.Event(tick,frame,maps.KINDS.index(name),*args,*([0]*(8-len(args))))


def stream(rows):
    frame=0
    for n,row in enumerate(rows,1):
        yield event(*row,frame=frame,tick=n)
        frame+=row[0]=='present'


class NativeDevices(unittest.TestCase):
    start=[('device_begin',),('create',1,1),('create',2,3),('clear',2),
           ('destroy',2),('device_end',),('destroy',1)]
    game=[('device_begin',),('create',3,1),('create',4,3),('buffer_map',3,4),
          ('copy',4,5),('present',5),('resolve',4,5),('present',5),
          ('buffer_unmap',3),('destroy',4),('device_end',),('destroy',3)]

    def test_real_late_callbacks_complete_a_single_device_at_a_time(self):
        rows=self.start+self.game
        report=maps.game_lifetimes(stream(rows),1)
        self.assertEqual([0,2],[d['presents'] for d in report['devices']])
        self.assertEqual((4,4,2,1,1,5),(report['created'],report['retired'],
            report['post_end_buffers'],report['maps'],report['late_closes'],report['external_display']))
        for audit in (True,False):
            with self.assertRaises(ValueError):
                maps.lifetimes(stream(rows),1,audit=audit)

    def test_reuse_open_map_implicit_retirement_and_foreign_work_fail(self):
        s,g=self.start,self.game
        bad=[s[:-1]+g,s+g[:-1],s+[('destroy',1)]+g,s[:2]+[('buffer_map',1,4)]+s[2:]+g,
             s[:4]+[('device_end',),('destroy',2),('destroy',1)]+g,
             s[:4]+[('draw',2)]+s[4:]+g,s[:4]+[('present',2)]+s[4:]+g,
             s+g[:1]+[('create',1,1)]+g[2:],s+g[:6]+[('draw',2)]+g[6:],
             s+g[:6]+[('buffer_unmap',1)]+g[6:],s+g[:6]+[('resolve',4,6)]+g[7:],
             s+g[:5]+[('clear',4)]+g[5:],s+g[:7]+[('present',7)]+g[8:],
             s+g[:8]+g[9:],s+g+s]
        for i,data in enumerate(bad):
            with self.subTest(case=i),self.assertRaises(ValueError):
                maps.game_lifetimes(stream(data),1)
        data=list(stream(s+g))
        data[7]=data[7]._replace(tick=1)
        with self.assertRaises(ValueError):
            maps.game_lifetimes(data,1)


class Preparations(unittest.TestCase):
    def setUp(self):
        self.view=('viewport',1,*struct.unpack('<6I',struct.pack('<6f',0,0,128,32,0,1)))
        self.draw=('draw',6,0,0,5,0,4,1)
        self.use=('indexed',10,11,0,6,0,6,1)
        self.create=[('create',5,3),('upload',5,0,1),('create',6,3),self.view,self.draw,
                     self.use,('present',9)]
        self.again=[('upload',5,0,1),self.view,self.draw,self.use,('present',9)]

    def check(self,data,versioned=True):
        book=Targets(versioned=versioned)
        for ordinal,row in enumerate([self.create,*data],1):
            for pos,r in enumerate(row,1):
                book.observe(event(*r,frame=ordinal),pos,
                             'texture' if r[0]=='draw' else 'main')
        return book.report()

    def test_prior_contents_and_physical_retirement_are_distinct(self):
        result=self.check([[self.use,('present',9)],self.again,[self.use,('destroy',6)]])
        self.assertEqual((2,1,1,4,2),tuple(result[k] for k in
                         ('count','resources','rewrites','bindings','later')))
        first,second=result['versions']
        self.assertEqual(first['superseded'],second['produced'])
        self.assertEqual(second['previous'],first['produced'])
        self.assertIsNone(first['retired'])
        self.assertIsNone(second['superseded'])
        self.assertEqual(second['retired'],[4,2])
        self.assertFalse(result['safe_to_suppress'])
        with self.assertRaises(ValueError):
            self.check([self.again,[('destroy',6)]],versioned=False)

    def test_stale_inputs_lost_consumers_and_late_writes_fail(self):
        a=self.again
        cases=[a[1:],[('upload',5,0,0),*a[1:]],a[:3]+a[4:],
               [a[0],('clear',5),*a[1:]],[a[0],('clear',6),*a[1:]],
               [a[0],(*self.view[:4],0,*self.view[5:]),*a[2:]],
               [('destroy',6),*a],a[:3]+[('indexed',10,11,0,5,0,6,1)],
               a+[('upload',6,0,1)],a+[('copy',6,10)],a+[('map',6,1)]]
        for i,data in enumerate(cases):
            with self.subTest(case=i),self.assertRaises(ValueError):
                self.check([data,[('destroy',6)]])
        with self.assertRaises(ValueError):
            self.check([a])


class Cuts(unittest.TestCase):
    def setUp(self):
        self.a=replay.Call(15,4,1,44,8,[(0,6,('owner',1,2,0))])
        self.b=replay.Call(27,4,1,44,8,[(0,3,('primitive',))])
        self.first=event('indexed',10,11,0,6,0,3,1,tick=12)
        self.last=self.first._replace(f=6,tick=28)

    def test_split_and_merge_are_predictions_only(self):
        check=replay.Alignment()
        check.check([self.a,self.b],[(self.first,1),(self.last,1)],10,29)
        stats=check.report()
        for k in ['merged_draws','mixed_primary_draws','interior_cuts']:
            self.assertEqual(stats[k],1)
        self.assertEqual(stats['elements'],9)
        self.assertFalse(stats['verified_gpu_execution'] or stats['verified_owner_spans']
                         or stats['suppression_allowed'])

    def test_bad_clocks_binding_changes_partial_primitive_or_truncation_fail(self):
        a,b=self.a,self.b
        d,e=self.first,self.last
        for first,last,other in [(d._replace(tick=16),e,b),(d,e._replace(tick=26),b),
             (d._replace(f=2),e._replace(f=7),b),(d._replace(op=1),e,b),
             (d,e._replace(f=3),b),(d,e._replace(f=9),b),(d,e._replace(d=8),b),
             (d,e,b._replace(content=9)),(d,e,b._replace(binding=2)),(d,e,b._replace(mode=1))]:
            with self.subTest(first=first,last=last,other=other),self.assertRaises(ValueError):
                replay.Alignment().check([a,other],[(first,1),(last,1)],10,29)
        self.assertEqual(replay.extend(3,0xfffffffe),0x100000003)

    def test_handle_rename_is_not_a_new_resource(self):
        match=replay.Alignment()
        match.texture(self.a,self.first,1)
        match.texture(self.a._replace(binding=2,content=9),self.first,2)
        for call,draw,version in [(self.a,self.first,2),(self.a,self.first,None),
                (self.a._replace(birth=88),self.first,1),(self.a,self.first._replace(d=8),1)]:
            with self.assertRaises(ValueError):
                match.texture(call,draw,version)


class EffectiveState(unittest.TestCase):
    def setUp(self):
        self.rows=[native(1,'open',0,0,10,1,1),
            native(1,'content',13,7,21,9,3,1,1,1),
            native(1,'state',11,0,0,7,0,9),
            native(1,'texture',1,7,0,0,1,0,21,3),
            native(1,'placed',1,1,1,5,6,0,1,8),
            native(1,'accepted',1,2,0,3,0,0,256,1),
            native(1,'device',1,1,4,3,3,1,1,1),
            native(1,'applied',1,88,0,1,7,0,1),
            native(1,'result',1,1,0,14),
            native(1,'closed',1,1,1,0,3,20,1)]

    def test_use_observed_slot_and_reject_unknown_payloads(self):
        row,=replay.source_scenes(self.rows)
        call,=row[3]
        self.assertEqual((call.birth,call.content,call.end),(21,3,(1<<32)+14))
        self.assertEqual(call.ranges,[(0,3,('owner',5,6,0))])
        for index,column in [(1,5),(1,6),(1,8),(2,7),(3,8),(3,9),(5,4),
                             (6,7),(7,6),(8,4),(8,5),(9,3)]:
            with self.subTest(index=index,column=column),self.assertRaises(ValueError):
                rows=self.rows.copy()
                changed=list(rows[index])
                changed[column]^=1 if index!=8 or column!=5 else 0x100
                rows[index]=tuple(changed)
                list(replay.source_scenes(rows))

    def test_preexisting_binding_remains_content_unknown(self):
        self.rows[3]=native(1,'texture',1,7,0,0,1,0,21,0)
        row,=replay.source_scenes(self.rows[:1]+self.rows[2:])
        self.assertEqual(row[3][0].content,0)
        with self.assertRaises(ValueError):
            list(replay.source_scenes(self.rows))


class Destinations(unittest.TestCase):
    def read(self,rows,version=trace.Contact.version):
        scene=SimpleNamespace(seq=1,frame=0,start=1,finish=4)
        rows=[native(1,'open',0,0,2,0,1),*rows,native(1,'closed',0,0,0,0,0,5)]
        return review_contact.analyze(rows,dict(version=version,events=len(rows),unresolved=0,
            prelude=0,other_thread=0,outstanding=0,untracked=4,lost=0),[(scene,0,0,[],0,0)])['text']

    def test_old_total_stays_unknown_and_new_misses_are_separate(self):
        old=self.read([],72)
        self.assertIsNone(old['key_lookup_failures'])
        self.assertEqual(old['legacy_combined'],4)
        possible=self.read([native(1,'retire',17,5,0,1),
                            native(1,'state',10,0,0,0,0,0)],72)
        self.assertEqual(possible['minimum_glyph_misses'],3)
        self.assertEqual(possible['possible_key_misses'],1)
        reject=native(1,'glyph_miss',27,4,1)
        new=self.read([reject])
        self.assertEqual((new['key_lookup_failures'],new['rejected']['pitch']),(4,1))
        with self.assertRaises(ValueError):
            self.read([reject],72)

    def test_generation_role_image_and_final_unlock(self):
        lock=native(1,'surface',14,2,1,7,0,1,3840)
        unlock=native(1,'surface',15,2,1,7,1,0,0)
        glyph=native(1,'glyph',28,2,1,7,30,3,4,4)
        self.assertEqual(self.read([lock,glyph,unlock])['details']['offset'],1)
        for rows in [[glyph],[lock,unlock,glyph],[lock,native(1,'image',2),glyph],
                     [lock,native(1,'glyph',27,2,1,8,0,0,1,1)],
                     [lock,native(1,'glyph',27,1,1,7,0,0,1,1)]]:
            with self.assertRaises(ValueError):
                self.read(rows)
