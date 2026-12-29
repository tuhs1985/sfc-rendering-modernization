"""Score paired 3Y sparse changes against retained 16-sample references."""
import base64
import json

import numpy as np
from check_depth_blend import ART, CASES, LAB
from score_internal_smaa import BOW, REGIONS, interiors, receipt

OUT = ART/'rim28/replay/guarded'


def pair(case, scale, tick):
    _, folder = CASES[case]
    prefix = 'd3d' if case in ('match','bright') else 'large-' if scale == 200 else 'internal-'
    with np.load(folder/f'{prefix}{tick}.npz') as data, np.load(OUT/f'{case}-{scale}-{tick}.npz') as diff:
        packed = data['packed']
        rgb = data['adaptive']
        if 'idx' in diff:
            rgb[diff['idx']] = diff['control']
        both = np.stack([rgb,rgb],axis=1)
        assert np.all((packed[diff['i']]>>24)==8)
        both[diff['i'],1] = diff['rgb']
        return packed & 0xffffff, both


def rms(x):
    return np.mean(x.astype('f8')**2,axis=(0,2))**.5


def rim(case):
    frames, errors = [], []
    for tick in range(64,68):
        pi, both = pair(case,200,tick)
        with np.load(CASES[case][1]/f'band-{tick}.npz') as d:
            idx = d['b']*1920+d['u']
            m = np.searchsorted(pi,idx)
            np.testing.assert_array_equal(pi[m],idx)
            np.testing.assert_array_equal(both[m,0],d['adaptive'])
            baseline = d['alone']
            errors.append(both[m]-d['ref'][:,None,:])
        # AA-off uses its own visibility mask. 'base' still includes Geometry AA.
        tile = np.zeros((1080*1920,3,3),'u1')
        with np.load(CASES[case][1]/f'd3d{tick}.npz') as raw:
            tile[raw['alonepack'] & 0xffffff,0] = raw['alone']
        tile[pi,1:] = both
        np.testing.assert_array_equal(tile[idx,0],baseline)
        crop = tile.reshape(1080,1920,3,3)[571:614,1090:1340]
        frames.append([base64.b64encode(a.tobytes()).decode() for a in crop.transpose(2,0,1,3)])
    print(case,'band',rms(np.concatenate(errors)),'motion',rms(np.concatenate(np.diff(errors,axis=0))))
    return frames


def held(case):
    lab, folder = CASES[case]
    bow = case=='bow'
    meta = receipt(folder,bow)
    reference = LAB/('bow-ref' if bow else 'ref16')
    results = {}
    previous = {}
    for tick in (64,65,66,67,69,70):
        idx, ids, _, ref, _ = interiors(lab,folder,reference,tick,meta)
        y,x = divmod(idx,1920)
        for scale in (150,200):
            pi,both = pair(case,scale,tick)
            m = np.searchsorted(pi,idx)
            np.testing.assert_array_equal(pi[m],idx)
            e = both[m]-ref[:,None,:]
            def add(name,error):
                results.setdefault((scale,name),[]).append(error)
            add('all',e)
            if tick<=67:
                for name,(l,t,r,b) in (BOW if bow else REGIONS).items():
                    add(name,e[(x>=l)&(x<r)&(y>=t)&(y<b)])
            if tick not in (64,69):
                old,who,last = previous[scale]
                _,a,b = np.intersect1d(old,idx,assume_unique=True,return_indices=True)
                add('motion',(e[b]-last[a])[ids[b]==who[a]])
            previous[scale] = idx,ids,e
    for key,blocks in results.items():
        values = np.concatenate(blocks)
        if len(values):
            print(case,*key,len(values),*rms(values))


if __name__=='__main__':
    frames = [rim(c) for c in ('match','bright')]
    template = (ART.parents[0]/'tests/ue_depth_review.html').read_text(encoding='utf8')
    (OUT/'compare.html').write_text(template.replace('/*FRAMES*/',json.dumps(frames)),encoding='utf8')
    for case in ('aft','bow'):
        held(case)
