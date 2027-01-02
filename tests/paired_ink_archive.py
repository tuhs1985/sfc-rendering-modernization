"""B-ink timing challenge with recorded poses and synthetic scores. No game or writes."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
import ink_survey as ink
import review_ink
import review_ink_device3
import review_terminal as terminal
import stage_ink


def challenge(folder):
    # B-pause never collected private replays. Use the four offline controls,
    # keeping actual per-frame camera changes and observed draw sequence.
    archive=terminal.review(folder)
    if archive['hashes']['pause-counts.bin']!='acabe43f81c5951451e93526fe77e1a220e935e2ba805bc9d375fa986a63d660':
        raise ValueError('This regression uses the 175925 native recording')
    proof=review_ink_device3.verify()
    source=stage_ink.RUNS/proof['hidden']/'ink-counts.bin'
    controls=list(ink.RECORD.iter_unpack(source.read_bytes()))
    route=json.loads((folder/'layer-route.json').read_bytes())
    first=archive['runs'][0]['first_frame']
    original=review_ink.review_pause.review(folder)
    poses=list(review_ink.review_layers.read_poses(folder/'zoom-poses.bin'))
    start=original['first_ordinal']
    originals=ink.originals(folder)
    synthetic=[]
    data=bytearray()
    for item in originals:
        i=item['ordinal']-start
        pattern=terminal.classify(item)
        values=[item['ordinal'],item['draws'].count(ink.SIGNATURE)]+[0]*23
        if pattern=='terminal':
            if not 0<=i<len(poses):
                raise ValueError('Out of mission candidate')
            view=tuple(poses[i]['camera'][2][:4])
            j=list(ink.VIEWS.values()).index(view)
            values[2:]=controls[4+j][2:]
            values[2]=len(item['draws'])
            # Keep the consistency check between the two mock count streams.
            scores=tuple(v for k in (10,14) for v in [values[k]]*4+[0])
            item=dict(item,scores=scores)
        synthetic.append(item)
        data+=ink.RECORD.pack(*values)
    rows=ink.decode(data,synthetic)
    result=review_ink.assess(rows,poses,start,route['hz'])
    found=[(w['view'],w['first_frame'],w['last_frame']) for w in result['bracketed']]
    expected=[('normal',1252,1560),('hidden',1931,2190),
              ('fleet_normal',2449,2729),('fleet_hidden',3002,3247)]
    if first!=272 or found!=expected or result['can_replace'] or result['samples']!=519:
        raise ValueError('Camera motion, wrong window or incomplete trial')
    # Drop just one measured result. Neither half qualifies between valid controls.
    for name,a,b in expected:
        k=(start+a-poses[0]['frame']-1)//ink.pause.STRIDE
        fault=rows.copy()
        fault[k]=dict(rows[k],state='unmeasured')
        windows=review_ink.assess(fault,poses,start,route['hz'])['bracketed']
        if [w['view'] for w in windows]!=[v for v,_,_ in expected if v!=name]:
            raise ValueError(f'Missing data did not invalidate {name}')
    if terminal.review(folder)['hashes']!=archive['hashes']:
        raise ValueError('Source recording changed')
    return dict(simulated_only=True,accepted=found,moving_window_excluded=first,
                missing_control_checks=len(expected),can_replace=False)


def stills(folder):
    from PIL import Image
    # Score real screen positions, then estimate how far the pattern overlaps
    # adjacent probes. All off-label reads in the latter calculation are zero.
    anchors=[terminal.anchor(v) for v in ink.VIEWS.values()]
    votes=Counter()
    other=[0]*len(anchors)
    for path in [*folder.glob('StarFleetOP*.png'),*folder.glob('SCR*.BMP')]:
        with Image.open(path) as image:
            if image.size!=(1920,1080):
                continue
            green=image.getchannel('G')
            scores=[ink.pause.score(lambda u,v:green.getpixel((x+u,y+v))) for x,y in anchors]
            votes.update(scores)
            if max(scores)<64:
                continue
            left,top=anchors[scores.index(max(scores))]
            def read(u,v):
                return green.getpixel((left+u,top+v)) if 0<=u<128 and 0<=v<48 else 0
            for j,(x,y) in enumerate(anchors):
                for a,b in anchors:
                    if (a,b)!=(x,y):
                        other[j]=max(other[j],ink.pause.score(lambda u,v:read(u+a-x,v+b-y)))
    return dict(images=votes.total()//4,actual_histogram=dict(sorted(votes.items())),
                simulated_other_peak=dict(zip(ink.VIEWS,other)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--stills',type=Path)
    args=parser.parse_args()
    print(json.dumps(challenge(args.folder)))
    if args.stills:
        print(json.dumps(stills(args.stills)))
