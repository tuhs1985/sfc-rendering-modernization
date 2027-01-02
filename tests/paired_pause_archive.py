"""Test the pause reader on an older passive mission. Synthetic signals stay in memory."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
import layer_survey as layers
import pause_survey as pause
import review_counter
import review_layers
import review_pause
import stage_pause


def challenge(folder):
    source=review_layers.review(folder)
    proof=review_counter.verify()
    controls=stage_pause.RUNS/proof['hidden']/'pause-counts.bin'
    samples=list(pause.RECORD.iter_unpack(controls.read_bytes()))
    poses=list(review_layers.read_poses(folder/'zoom-poses.bin'))
    rows=[layers.Packet(*r) for r in layers.ROW.iter_unpack((folder/'layer-route.bin').read_bytes())]
    route=json.loads((folder/'layer-route.json').read_bytes())
    observed={}
    for case,stage in enumerate(('scene','cpu_interval','later'),1):
        data=bytearray()
        for row in rows[::pause.STRIDE]:
            relative=row.ordinal-source['first_ordinal']
            # A known stationary 1080p interval in the 152125 recording.
            k=case if 125<=relative<305 else 0
            scores=samples[2*k+1][4:14]
            total=max(0,row.draws-2)
            count=min(total,pause.MAX_DRAWS)
            draws=[j for i in range(count) for j in (6,int(i<row.indexed))]
            padding=[0]*((pause.MAX_DRAWS-count)*2)
            flags=pause.READY if layers.paired(row) else 0
            data.extend(pause.RECORD.pack(row.ordinal,flags,count,total-count,*scores,*draws,*padding))
        temporary=dict(route,pause=pause.report(data,rows,route['pid'],route['thread']))
        items=review_pause.check_counts(data,rows,temporary)
        info=review_pause.assess(items,poses,source['first_ordinal'],route['hz'])
        events=info['normal']['bracketed']
        if (len(events)!=1 or events[0]['stage']!=stage or info['hidden']['bracketed']
                or info['write_intent_known'] or info['can_replace']):
            raise ValueError('Synthetic interval not correctly isolated')
        observed[stage]=[events[0]['first_frame'],events[0]['last_frame']]
    if review_layers.review(folder)['hashes']!=source['hashes']:
        raise ValueError('Underlying passive session changed')
    return dict(synthetic=observed,combat_samples=info['combat_samples'],total_samples=len(items),
                combat_overflows=sum(bool(r['overflow']) for r in items
                    if source['first_ordinal']<=r['ordinal']<=source['last_ordinal']),
                other_viewports=info['other_viewport'],can_replace=False)


def stills(folder):
    from PIL import Image
    # Only analyze already-saved screenshots and output pooled counts.
    votes=Counter()
    for path in [*folder.glob('StarFleetOP*.png'),*folder.glob('SCR*.BMP')]:
        with Image.open(path) as img:
            if img.size!=(1920,1080):
                continue
            green=img.crop((896,516,1124,564)).convert('RGB').getchannel('G')
            for offset in (0,100):
                votes[pause.score(lambda x,y:green.getpixel((offset+x,y)))]+=1
    return dict(images=votes.total()//2,score_histogram=dict(sorted(votes.items())))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('passive',type=Path)
    parser.add_argument('--stills',type=Path)
    args=parser.parse_args()
    print(json.dumps(challenge(args.passive)))
    if args.stills:
        print(json.dumps(stills(args.stills)))
