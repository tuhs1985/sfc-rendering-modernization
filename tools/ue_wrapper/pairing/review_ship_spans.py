"""Offline consistency check for paired, indexed passes. No owner or suppression authority."""
import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
from itertools import accumulate,groupby
import json
from pathlib import Path
import sys

import numpy as np

import review_ink
import review_layers
import review_pause

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from src.assets.mesh_decode import decode_mesh

# Only the observed two-pass pattern. Ignore texture size class, not depth or blend.
SOLID,BLENDED=0x18001,0x19187


@dataclass(frozen=True)
class Signature:
    count:int
    secondary:frozenset
    primary:frozenset


def check_source(mesh,owner,thread,frame):
    epoch,producer,created=mesh['header'][4:7]
    if not owner or epoch!=owner or not thread or thread!=producer or created>frame:
        raise ValueError('Incompatible packet owner, producer thread or capture frame')


def geometry(mesh,packet):
    # Polygon order in the exported list matters. The native flat normal is
    # stored as three IEEE floats in header words 2..4 of each MeshPolygon.
    groups={r['group']:r for r in mesh['groups']}
    heads=[mesh['corners'][offset][0] for _,offset in mesh['polygons']]
    layers=np.array([[groups[g][role] for g,_ in mesh['polygons']]
                     for role in ('secondary','primary')],dtype=np.int64)
    # Decode only after the shared reader has validated the entire packet.
    offsets=256+12*len(mesh['points'])
    normals=np.frombuffer(packet,'<f4',count=9*len(heads),offset=offsets).reshape(-1,9)[:,2:5]
    return np.asarray(mesh['points'])[heads],normals,layers


def predict(data,model_view):
    points,normals,layers=data
    if not np.isfinite(model_view).all() or not np.array_equal(model_view[3],[0,0,0,1]):
        raise ValueError('Non-affine camera')
    try:
        eye=np.linalg.solve(model_view,[0.,0.,0.,1.])[:3]
    except np.linalg.LinAlgError as exc:
        raise ValueError('Invalid camera') from exc
    distances=np.einsum('ij,ij->i',normals,eye-points)
    if not np.isfinite(distances).all():
        raise ValueError('Nonfinite plane')
    facing=distances>0
    def cuts(ids):
        return frozenset((np.flatnonzero(np.diff(ids[facing]))+1)*3)
    return Signature(int(facing.sum())*3,cuts(layers[0]),cuts(layers[1]))


def pairs(draws):
    """Preserve adjacency. Never join drawing passes over an unknown operation."""
    if any(state>>31 for _,state in draws):
        raise ValueError('Untrusted context')
    groups=[(mode,[n for n,_ in group])
            for mode,group in groupby(draws,lambda d:d[1]&0x1ffff)]
    selected=[i for i,(mode,_) in enumerate(groups) if mode in (SOLID,BLENDED)]
    if not selected or len(selected)%2:
        raise ValueError('Unpaired passes')
    result=[]
    for i,j in zip(selected[::2],selected[1::2]):
        first,a=groups[i]
        last,b=groups[j]
        if (j!=i+1 or first!=SOLID or last!=BLENDED or sum(a)!=sum(b)
                or any(n<=0 or n%3 for n in a+b)):
            raise ValueError('Unexpected indexed sequence')
        result.append(Signature(sum(a),frozenset(accumulate(a[:-1])),frozenset(accumulate(b[:-1]))))
    return result


def compare(predictions,observations):
    # Do not use owner order, force a best fit, or assign contested blocks.
    candidates={k:[i for i,d in enumerate(observations)
                   if p.count==d.count and p.secondary<=d.secondary and p.primary<=d.primary]
                for k,p in predictions.items()}
    claims=Counter(i for hits in candidates.values() for i in hits)
    singles={k:hits[0] for k,hits in candidates.items() if len(hits)==1 and claims[hits[0]]==1}
    if any(len(x)>1 for x in candidates.values()) or any(n>1 for n in claims.values()):
        return 'ambiguous',singles
    if not singles or len(singles)!=len(observations) or len(singles)!=len(predictions):
        return 'unmatched',singles
    return 'consistent',singles


def review(folder):
    label=json.loads((folder/'manifest.json').read_bytes())['presenter_trial']
    if label=='B-ink':
        base=review_ink.review(folder,segments=True)
        spans=base['segments']
    elif label=='B-pause':
        base=review_pause.review(folder)
        spans=[base]
    else:
        raise ValueError('Need a measured native pause or replay trial')
    read=lambda name:(folder/name).read_bytes()
    route=json.loads(read('layer-route.json'))
    layer=review_pause.layers
    rows=[layer.Packet(*r) for r in layer.ROW.iter_unpack(read('layer-route.bin'))]
    items=review_pause.check_counts(read('pause-counts.bin'),rows,route)
    poses=list(review_layers.read_poses(folder/'zoom-poses.bin'))
    if any(hashlib.sha256(read(k)).hexdigest()!=v for k,v in base['hashes'].items()):
        raise ValueError('Recording changed during review')
    by_frame={p['frame']:p for p in poses}
    samples={x['ordinal']:x for x in items}
    cache={}
    sources={}
    totals=Counter()
    by_owner={}
    exceptions=[]
    for span in spans:
        previous=None
        for ordinal in range(span['first_ordinal'],span['last_ordinal']+1):
            if ordinal not in samples:
                continue
            item=samples[ordinal]
            frame=span['first_frame']+ordinal-span['first_ordinal']
            pose=by_frame[frame]
            totals['sampled']+=1
            if item['state']!='ready' or item['overflow']:
                previous=None
                totals['unusable']+=1
                continue
            try:
                blocks=pairs(item['draws'])
            except ValueError:
                previous=None
                totals['other_pattern']+=1
                continue
            predictions={}
            for inst in pose['instances']:
                k,r=inst['owner_epoch'],inst['revision']
                if k in predictions or not r:
                    raise ValueError('Duplicate owner or missing revision')
                if r not in cache:
                    prefix=f'gate/LIVE-SCENE-001-asset-{r}'
                    packet,refs=read(prefix+'.bin'),read(prefix+'.json')
                    mesh=decode_mesh(packet,refs)
                    cache[r]=mesh,geometry(mesh,packet)
                    sources[r]=dict(packet=mesh['packet_sha256'],refs=hashlib.sha256(refs).hexdigest())
                mesh,data=cache[r]
                check_source(mesh,k,route['thread'],frame)
                predictions[k]=predict(data,np.asarray(pose['camera'][0])@inst['model'])
            status,hits=compare(predictions,blocks)
            totals[status]+=1
            if status!='consistent' and len(exceptions)<12:
                exceptions.append(dict(frame=frame,status=status,owners=list(predictions),
                                       pass_counts=[v.count for v in blocks]))
            totals['observed_pairs']+=len(blocks)
            totals['predicted']+=len(predictions)
            totals['singles']+=len(hits)
            # Deliberate negative control. Even a complete match of ALL cuts
            # can be reproduced by a prior pose with a different transform.
            if previous is not None:
                old,prior=previous
                if set(prior)==set(predictions) and (old['camera']!=pose['camera'] or
                        old['instances']!=pose['instances']):
                    totals['changed_since_previous_sample']+=1
                    if compare(prior,blocks)[0]=='consistent':
                        totals['prior_also_fits']+=1
            previous=pose,predictions
            for k,j in hits.items():
                p,d=predictions[k],blocks[j]
                stats=by_owner.setdefault(k,Counter())
                stats['samples']+=1
                stats['secondary_changes']+=len(p.secondary)
                stats['primary_changes']+=len(p.primary)
                stats['additional_cuts']+=len(d.secondary-p.secondary)+len(d.primary-p.primary)
                if p.primary<=d.secondary and p.secondary<=d.primary:
                    stats['reversed_roles_also_fit']+=1
    return dict(trial=label,hashes=base['hashes'],sources=sources,missing=base.get('gaps',[]),
                totals=dict(totals),owners={k:dict(v) for k,v in by_owner.items()},exceptions=exceptions,
                can_replace=False,ownership_proven=False,
                scope='Camera-facing counts and texture-change boundaries only. No primitive identity.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    print(json.dumps(review(parser.parse_args().folder),indent=2))
