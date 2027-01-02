"""Origin evidence can identify a draw, never create actors or fill revisions."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
from test_exclusive_models import trace,sample
from test_exclusive_observation import record
from test_exclusive_visibility import IDENTITY
from test_exclusive_fleet import expand
import draw_visibility as dv
import review_models as rm


def v65(scene):
    return b'SFCROW65'+expand(scene)[8:]


def origin(parent=0,piece=0,first=0,pieces=0,epoch=0,total=30,digest=77):
    return struct.pack('<6I2Q28x',12,total,parent,piece,first,pieces,digest,epoch)


class Provenance(unittest.TestCase):
    def test_known_alternate_is_not_an_indexed_ship(self):
        scene,calls=trace(1,True)
        rec=sample(route=4,flags=121,name=origin())
        result=rm.compare(v65(scene),calls,rec)
        self.assertEqual(1,result['origins']['alternate'])
        self.assertEqual({},result['basenames'])
        self.assertFalse(result['visibility_proven'] or result['suppression_allowed'])
        for bad in (origin(total=29),origin(digest=0),origin(parent=12),origin(epoch=3),origin()[:-1]+b'x'):
            with self.assertRaises(ValueError):
                rm.compare(v65(scene),calls,sample(route=4,flags=121,name=bad))
        with self.assertRaises(ValueError):
            rm.compare(expand(scene),calls,rec)

    def test_indexed_ranges_require_real_birth_and_pair(self):
        scene,calls=trace(2)
        def check(a,b,order=(5,6)):
            return rm.compare(v65(scene),calls,sample(route=order[0],flags=121,name=a)+
                              sample(2,route=order[1],flags=121,name=b))
        data=origin(22,1,12,2,9,42)
        proof=check(data,data)
        self.assertEqual((1,1,1),tuple(proof['origins'][k] for k in ('indexed','overlay','matched_pairs')))
        self.assertFalse(proof['suppression_allowed'])
        self.assertEqual(0,check(data,data,(6,5))['origins']['matched_pairs'])
        self.assertEqual(0,check(data,origin(22,1,12,2,10,42))['origins']['matched_pairs'])
        for bad in (origin(),origin(22,2,12,2,9,42),origin(22,1,13,2,9,42),
                    origin(22,1,12,2,0,42),origin(22,1,12,2,9,42,78)):
            with self.assertRaises(ValueError):
                check(data,bad)

    def test_matching_uses_full_position_stream_and_indexed_range(self):
        from review_origins import geometry_key,candidates
        xyz=struct.pack('<9f',-2,1,0,0,2,1,3,0,-1)
        key=geometry_key(xyz,3)
        parts=((0,1),(1,2))
        index={key:[('x_brk.mod',0,parts)]}
        self.assertEqual(candidates(index,key,(1,1,2,2)),[['x_brk.mod',0]])
        self.assertEqual([],candidates(index,key,(1,0,2,2)))
        self.assertEqual([],candidates(index,geometry_key(xyz[:-1]+b'X',3)))
        index[key].append(('different_skin.mod',0,parts))
        self.assertEqual(2,len(candidates(index,key)))

    def test_pending_geometry_never_becomes_a_current_revision(self):
        def read(flags=10,revision=0,size=12+(30<<32),digest=77,scene=v65(record())):
            detail=dv.DETAIL.pack(1,10,1,2,revision,1,1,flags,105,size,digest,IDENTITY,0)
            detail+=dv.DETAIL.pack(1,10,6,0,0,0,0,0,109,0,0,bytes(68),0)
            return dv.reconcile(scene,detail,[],[])
        result=read()
        self.assertEqual((1,1), (result['missing_revision'],result['capture_slot_used']))
        for kwargs in (dict(flags=2),dict(revision=1),dict(size=3),dict(digest=0),dict(scene=expand(record()))):
            with self.assertRaises(ValueError):
                read(**kwargs)


class FleetMatches(unittest.TestCase):
    def test_library_match_without_publication_is_not_an_owner_asset(self):
        from review_origins import pending_geometry
        key=(12,30,77)
        raw=b''.join(dv.DETAIL.pack(1,10,1,i,0,i,1,10,105,12+(30<<32),77,IDENTITY,0)
                     for i in (2,3))
        ref={(2,key):{7}}
        index={key:[('fighter.mod',0,((0,30),))]}
        counts,unmatched=pending_geometry(raw,ref,index)
        self.assertEqual({'matches_saved':1,'unmatched':1},counts)
        self.assertEqual([dict(owner=3,first=10,last=10,calls=1,vertices=12,polygons=30,
                               position_fnv64='000000000000004d',matches=[['fighter.mod',0]])],unmatched)
        index[key].append(('sibling.mod',1,()))
        self.assertEqual(2,len(pending_geometry(raw,ref,index)[1][0]['matches']))
        self.assertEqual(ref,{(2,key):{7}})

    def test_overlay_pairing_is_separate_from_fragment_identity(self):
        from review_origins import fragment_groups
        def draw(route,child=5,first=22,match='ship_brk.mod'):
            return dict(route=route,parent=7,parent_name='ship.mod',child_epoch=child,first=first,
                        last=23,range=(1,5,3,2),calls=2,matches=[[match,0]],vertices=3,
                        polygons=8,position_fnv64='000000000000004d')
        base,overlay=draw('indexed'),draw('overlay')
        report=fragment_groups([base,overlay],2)
        self.assertEqual(1,len(report))
        self.assertEqual([5],report[0]['children'])
        self.assertEqual([1],report[0]['visible_pieces'])
        self.assertEqual(2,report[0]['declared_pieces'])
        self.assertEqual(2,report[0]['pairs'])
        for bad in ([base], [base,draw('overlay',child=6)],
                    [base,draw('overlay',first=23)], [base,overlay,base,overlay]):
            with self.assertRaises(ValueError):
                fragment_groups(bad,2)
        with self.assertRaises(ValueError):
            fragment_groups([base,overlay],1)

if __name__=='__main__':
    unittest.main()
