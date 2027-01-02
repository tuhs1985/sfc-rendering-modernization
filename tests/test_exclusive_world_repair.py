"""Historical damage changes can exercise a fixed view, never supply a pose."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import world_repair as trial


class Repair(unittest.TestCase):
    def setUp(self):
        self.src=[]
        self.applied=[]
        for frame,level,bits in zip(trial.FRAMES,(-1,0,1,2,1),(0,1041119460,1054168406,1059294777,1058362710)):
            item=dict(frame=frame,sequence=frame-12,owner=34,revision=26)
            self.src.append(dict(item,damage=dict(qualified=1,raw_words=[34,26,bits,0,1],
                      owner_epoch=34,revision=26,scalar_bits=bits,severity=level,family=0)))
            self.applied.append(dict(item,scalar_bits=bits,surface_bound=True,surface_layout_key='k',
                           qualified=True,native_fixed_heavy=False,applied_family=0,applied_tier=level))

    def test_ordered_decrease(self):
        rows=trial.transitions(self.src,self.applied,'k')
        self.assertEqual([trial.damage.tier(words[2]) for _,_,words in rows],[-1,0,1,2,1])

    def test_original_identity_checked_and_retained_before_slot_remap(self):
        asset=dict(owner_epoch=34,asset=dict(revision=26),ue_damage_projection=dict(revision=26))
        rows=trial.transitions(self.src,self.applied,'k')
        views=[dict(frame=f,words=hit,draws=[dict(owner=34,revision=26)]) for f,_,hit in rows]
        slot,subset=trial.occurrence(asset,views)
        self.assertEqual(slot['asset']['revision'],34)
        self.assertEqual(slot['ue_damage_projection']['revision'],34)
        self.assertEqual(asset['asset']['revision'],26)
        self.assertEqual(len(subset),4)
        self.assertEqual(subset[-1]['original'],views[-1]['words'])
        self.assertEqual(subset[-1]['words'],(34,34,*views[-1]['words'][2:]))
        views[3]['draws'][0]['revision']=25
        with self.assertRaises(ValueError):
            trial.occurrence(asset,views)

    def test_no_later_substitution(self):
        self.src[-1]['frame']+=1
        self.src[-1]['sequence']+=1
        with self.assertRaises(ValueError):
            trial.transitions(self.src,self.applied,'k')

    def test_no_stale_or_cross_owner_material(self):
        for patch in (dict(owner=35),dict(revision=27),dict(scalar_bits=0),
                      dict(surface_layout_key='other'),dict(native_fixed_heavy=True),dict(qualified=False)):
            change=[*self.applied[:-1],dict(self.applied[-1],**patch)]
            with self.assertRaises(ValueError):
                trial.transitions(self.src,change,'k')
