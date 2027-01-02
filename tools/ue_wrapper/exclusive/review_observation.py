"""Reconcile a closed native run with its independent pose and display evidence."""
import json
import re
import sys

from observation import ROOT,read_poses,review
from observe_scene import SceneObservation,outcome
from verify_observation import LAB,key,sha
from review_layers import projected_centres,review as check_layers


def bind(meta,result,summary,actual):
    proof=meta['passive_scene']
    if (result['scene_observer']!=proof or proof['suppression'] or
            proof['observer']!=meta['gate_build_hashes']['m1_light_component.dll'].lower() or
            proof['parent']==proof['observer'] or result['visibility_proven'] or
            result['suppression_allowed'] or not result['target_pid'] or
            summary['pid']!=result['target_pid'] or summary['hz']!=result['layer_route']['hz'] or
            result['outer_scenes']!=summary or any(summary[k]!=v for k,v in actual.items())):
        raise ValueError('Mismatched observer, session or outer scene trace')


def audit(folder):
    meta=json.loads((folder/'manifest.json').read_bytes())
    from review_delivery import review as check_delivery
    probe=meta['probe']
    legacy=probe=='EXCLUSIVE-SCENE-001'
    if legacy:
        baseline=check_layers(folder,probe_id=probe,trial_label='B-passive-scene',segments=True)
    elif probe in ('EXCLUSIVE-SCENE-002','EXCLUSIVE-SCENE-003','EXCLUSIVE-SCENE-004','EXCLUSIVE-SCENE-005'):
        label={'002':'B-passive-draws','003':'B-passive-models','004':'B-passive-fleet','005':'B-passive-origins'}
        baseline=check_delivery(folder,probe,label[probe[-3:]])
    else:
        raise ValueError('Unknown passive scene version')
    result=json.loads((folder/'result.json').read_bytes())
    summary=json.loads((folder/'outer-scenes.json').read_bytes())
    actual=review(folder)
    schema=int(probe[-1])
    if (('draws' in actual)!=('draws' in summary) or ('draws' in actual)==legacy or
            ('models' in actual)!=('models' in summary) or ('models' in actual)!=(schema>=3) or
            (folder/'model-draws.bin').exists()!=(schema==3) or
            (folder/'fleet-storage.json').exists()!=(schema>=4) or
            (schema>=4 and json.loads((folder/'fleet-storage.json').read_bytes())['version']!=60+schema) or
            meta['passive_scene']['schema']!=schema):
        raise ValueError('Mismatched draw evidence or observer version')
    bind(meta,result,summary,actual)
    proof=result['scene_observer']
    digest=proof['receipt']
    if not re.fullmatch('[0-9a-f]{64}',digest):
        raise ValueError('Missing observer identity')
    record=json.loads((LAB/'receipts'/(digest+'.json')).read_bytes())
    if (key(record)!=digest or any(proof[k]!=record['inputs'][k] for k in
            ('parent','observer','mode','client','schema','suppression')) or
            result['outer_status']!=outcome(summary)):
        raise ValueError('Mismatched trial receipt')
    return dict(outer=summary,trace_status=outcome(summary),display=baseline,
                visibility_proven=False,suppression_allowed=False)


def references():
    # A projected centre is context for selecting a test, never a visibility test.
    path=LAB/'control/references.json'
    if sha(path)!='fc29a554f1dc50da1c2475b0619c8157c41ac654aa23fd96d709268f18d7dec2':
        raise ValueError('Control references changed')
    counts={}
    for name,digest in json.loads(path.read_bytes())['pinned'].items():
        if not name.endswith('/zoom-poses.bin'):
            continue
        if sha(ROOT/name)!=digest:
            raise ValueError('Historical pose file changed')
        records=outside=none=0
        for pose in read_poses(ROOT/name):
            centres=projected_centres(pose)
            inside=sum(x is not None and abs(x)<=1 and abs(y)<=1 for _,x,y in centres)
            records+=1
            outside+=inside<len(centres)
            none+=not inside
        counts[(ROOT/name).parent.name]=dict(records=records,any_outside=outside,none_inside=none)
    return counts


if __name__=='__main__':
    if sys.argv[1:]==['--references']:
        print(json.dumps(references(),indent=2))
    elif len(sys.argv)==2 and re.fullmatch(r'\d{8}-\d{6}-\d{6}-in-game',sys.argv[1]):
        print(json.dumps(audit(ROOT/'artifacts/remix-runtime/runs'/sys.argv[1]),indent=2))
    else:
        raise SystemExit('Usage: review_observation.py --references | <in-game folder name>')
