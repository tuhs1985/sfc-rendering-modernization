"""Keep resident GPU timings distinct from end-to-end presentation."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import world_costs as costs


def lines():
    return [f'meter {i} 1 2 3 4 5 6 1 22 2 25' for i in range(8,32)]+['local 15']


class Meter(unittest.TestCase):
    def test_gpu_intervals_do_not_stack_with_wall_clock(self):
        samples,memory=costs.decode('\n'.join(lines()))
        self.assertEqual(memory,15)
        self.assertEqual(costs.stats(samples)['gpu_span'],[21.,21.,21.])
        self.assertEqual(costs.stats(samples)['wall_to_packed'],[25.,25.,25.])

    def test_exclusive_resolve_changes_only_owner_dispatch(self):
        source=costs.SHADER.read_text(encoding='utf8')
        result=costs.scene_shader(source)
        self.assertIn('if(!match)discard;',result)
        self.assertIn('sourceOwner(q)!=resolvedOwner',result)
        self.assertEqual(result.count(',resolvedOwner,d)'),4)
        self.assertIn('crease(q,target,slot,o.color.rgb,match)',result)
        self.assertNotIn('owner!=match',result)
        self.assertIn('match=original;z=sourceDepth(q);',result)
        self.assertEqual(source.split('float3 crease')[0],result.split('float3 crease')[0])
        # Refuse to generate a stale variant if the upstream shader evolves.
        for text in (source+'\n',source.replace('owner!=match','match!=owner')):
            with self.assertRaises(ValueError):
                costs.scene_shader(text)

    def test_comparison_includes_samples_and_resolved_image(self):
        p=(b'colour',dict(sample_sha256='1'*64))
        costs.require_parity(b'colour',b'colour',p,p)
        for bad in ((b'colour',dict(sample_sha256='2'*64)),(b'other',p[1])):
            with self.assertRaises(ValueError):
                costs.require_parity(b'colour',b'colour',p,bad)

    def test_real_sample_rounding_and_depth_are_independent_of_exact_parity(self):
        # Three real samples yielded 97 in the hardware resolve on this control.
        import numpy as np
        rows=np.zeros((1,4,2,2,2),dtype='<u4')
        z=rows[...,1].view('<f4')
        z[:]=1
        z[0,:3,0,0]=.25
        rows[0,:3,0,0,0]=0xff112233
        alpha=np.array([[97,0]],dtype='u1')
        d=costs.check_samples(rows,alpha)
        self.assertEqual(d,dict(covered_samples=3,largest_rounding_eighths=11))
        with self.assertRaises(ValueError):
            costs.check_samples(rows,alpha[:,::-1])
        for bad in (float('nan'),1.,-.5):
            z[0,0,0,0]=bad
            with self.assertRaises(ValueError):
                costs.check_samples(rows,alpha)

    def test_incomplete_and_invalid_meters(self):
        for bad in (lines()[1:],lines()[:-1],lines()*2,
                    [*lines()[:-1],'local 0'],[lines()[1],*lines()[1:]]):
            with self.assertRaises(ValueError):
                costs.decode('\n'.join(bad))
        for bad in ('1 22 -1 22','1 22 NaN 25','1 22 2 24','1 22 2'):
            with self.assertRaises(ValueError):
                costs.decode('\n'.join(lines()).replace('1 22 2 25',bad,1))
