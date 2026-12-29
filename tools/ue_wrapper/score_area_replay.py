"""Compare full-motion 150% D3D11 area replays against the archived player return."""
import argparse
import json
from pathlib import Path

import numpy as np

from audit_ship_quality import BASE, LAB, integrate
from score_internal_smaa import KEYS, interiors, read_input, receipt, scores

PAIRS = (('stock', 'adaptive'), ('area', 'base'), ('area', 'adaptive'),
         ('area', 'creases'), ('stock', '200-adaptive'))


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def check_still(scene, folder, ref, area, crop):
    metadata = receipt(folder, scene != BASE)
    trial = area, {(r['tick'],r['level']):r for r in rows(area/'verification.jsonl')}
    idx, _, changed, _, _ = interiors(scene, folder, ref, 64, metadata, trial)
    other, _, old, _, _ = interiors(scene, folder, ref, 64, metadata)
    np.testing.assert_array_equal(idx, other)
    target, z, mask = integrate(np.load(crop/'reference.npy'), idx, 4, scene != BASE)
    for s, tol in ((150,1),(200,.1)):
        raw, depth, valid = integrate(read_input(scene,s,64), idx, s/100)
        mask &= valid & (2015.3*np.abs(depth-z)<=tol*z)
        if s==150:
            # Not all valid source footprints have continuous native geometry.
            # Allow one 8-bit code for render target and resolve rounding.
            match = np.max(np.abs(changed[:,0]-raw),axis=1)<=1.0001
    altered = np.any(old[:,0]!=changed[:,0],axis=1)
    if mask.sum()<10000 or not (mask & altered).any() or not match[mask & altered].all():
        raise ValueError('Check crop alignment or area weights')
    frames = dict(stock=old,area=changed)
    return [int(mask.sum()), int((mask & altered).sum()),
            *[float(np.mean((frames[k][mask,KEYS.index(m)]-target[mask])**2)**.5)
              for k,m in PAIRS]]


def compare(root, name):
    scene, ref, pose = (BASE, LAB/'ref16', 'aft') if name=='aft' else (LAB/'bow',LAB/'bow-ref','bow')
    folder, area = LAB/name, root/name
    results = {}
    for key, path in [('stock',None),('area',area)]:
        run = scores(scene,folder,ref,path)
        results[key] = run['summary']
        if path:
            print(name, {k:sum(x['full'][k] for x in run['frames'].values())
                         for k in ('protected','changed')})
    for metric, baseline in results['stock'].items():
        current = results['area'][metric]
        if baseline['count']!=current['count'] or baseline['rms']['200-adaptive']!=current['rms']['200-adaptive']:
            raise ValueError('Unpaired baseline')
    results['still'] = check_still(scene,folder,ref,area,BASE.parent/'ue-quality-audit/regions'/pose)
    print(name, results['still'],flush=True)
    (area/'comparison.json').write_text(json.dumps(results,indent=2),encoding='utf8')


def report(root):
    data = [json.loads((root/name/'comparison.json').read_text()) for name in ('aft','forward')]
    print(PAIRS)
    for label in ('all.pixels','all.detail','all.motion','solo.motion','fleet.motion','letters.detail',
                  'digits.detail','rings.detail','bridge.detail','nacelle.detail','crossing.detail','strut.detail'):
        pool = [d for d in data if label in d['stock']]
        if not pool:
            continue
        print(label, *[round(np.average([d[k][label]['rms'][m]**2 for d in pool],
                                        weights=[d[k][label]['count'] for d in pool])**.5,3) for k,m in PAIRS])
    for k,m in PAIRS:
        samples = [r for name in ('aft','forward') for r in rows(root/f'{name}-{k}/timings.jsonl') if r['mode']==m]
        for tick in (64,69):
            group = [r for r in samples if r['tick']==tick]
            times = np.array([r['return_ms'] for r in group])
            if times.shape!=(6,48):
                raise ValueError('Incomplete timings')
            print(k,m,tick,np.round(np.percentile(times,[50,95]),3),
                  round(max(r['peak_bytes'] for r in group)/2**20,1))


def gallery(root):
    """Export original native buffers to a private copy of the comparison viewer."""
    from review_internal_smaa import emit
    from score_internal_smaa import load_frame, TICKS, MODES
    output = root/'viewer'
    output.mkdir(exist_ok=True)
    pairs = dict(zip(('base','raw','adaptive','creases','200-adaptive'),PAIRS))
    stats = {}
    for view,name in (('bow','forward'),('stern','aft')):
        path = root/name
        dest = output/view
        dest.mkdir(exist_ok=True)
        report = json.loads((path/'comparison.json').read_text())
        stats[view] = {metric:{key:report[k]['all.'+metric]['rms'][m]
                               for key,(k,m) in pairs.items()} for metric in ('detail','motion')}
        old = receipt(LAB/name,view=='bow')
        new = {(r['tick'],'internal'):r for r in rows(path/'verification.jsonl') if r['level']==101}
        for tick in TICKS:
            for folder,meta,mode,method in ((LAB/name,old,'internal','stock'),
                                            (path,new,'internal','area'),(LAB/name,old,'large','stock')):
                packed,rgb = load_frame(folder,tick,mode,meta)
                for key,(k,m) in pairs.items():
                    if method==k and (mode=='large')==m.startswith('200-'):
                        emit(dest/f'{tick}-{key}.png',packed,rgb[:,MODES.index(m.removeprefix('200-'))])
    html = Path(__file__).with_name('internal_smaa.html').read_text(encoding='utf8')
    html = html.replace('<option value="orbit">Orbit • overlap</option>', '')
    html = html[:html.index('<footer>')] + """<footer>All views use triangle coverage. Area weights apply only on continuous surfaces.
    Scores measure the entire view. Lower is better. The enlarged crop uses nearest pixels.<br>""" + html[html.index('</footer>'):]
    html = html.replace('const $=id', """Object.assign(labels,{base:'150% · Current Adaptive',
    raw:'150% · Area only', adaptive:'150% · Area + Adaptive',creases:'150% · Area + Bends only'});
    const $=id""")
    (output/'compare.html').write_text(html.replace('__RESULTS__',json.dumps(dict(keys=list(pairs),scores=stats))),encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('--score',choices=('aft','forward'))
    parser.add_argument('--gallery',action='store_true')
    args = parser.parse_args()
    if args.gallery:
        gallery(args.root)
    elif args.score:
        compare(args.root,args.score)
    else:
        report(args.root)
