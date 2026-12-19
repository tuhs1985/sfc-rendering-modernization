"""Standalone two-owner FCA replay. Never touches the launcher's selection."""
import argparse
import time
import json
from pathlib import Path
from unittest.mock import patch

import damage_selection as selection
import deferred_library
import qualify_native_gate as gate


class FirstApplied:
    """Hold the newcomer until UE reports the incumbent custom layout."""
    def __init__(self,output,owner):
        self.output=output
        self.owner=owner
        self.next_check=0

    def __call__(self):
        now=time.monotonic()
        if now<self.next_check:return False
        self.next_check=now+.025
        try:
            events=(self.output/'applied-damage.jsonl').read_text(encoding='utf-8-sig').splitlines()
            for line in reversed(events):
                event=json.loads(line)
                if event['owner']!=self.owner:continue
                if not event['surface_bound']:return False
                for file in (self.output/'service'/'definitions').glob('*.surface.json'):
                    side=json.loads(file.read_bytes())
                    if (side['owner_epoch'],side['asset']['revision'])!=(self.owner,event['revision']):continue
                    layout=side['ue_surface_damage']
                    return bool(layout.get('cards') and layout.get('lookup') and
                                layout['geometry_key']==event['surface_layout_key'])
                break
        except (OSError,json.JSONDecodeError):
            pass  # Writer may still be publishing.
        return False


def verify(output,doc):
    events=[json.loads(line) for line in (output/'applied-damage.jsonl').read_text(
        encoding='utf-8-sig').splitlines()]
    keys={}
    for file in (output/'service'/'definitions').glob('*.surface.json'):
        sidecar=json.loads(file.read_bytes())
        layout=sidecar['ue_surface_damage']
        if layout.get('cards')==doc['planes'] and layout.get('lookup'):
            keys[sidecar['owner_epoch']]=layout['geometry_key']
    if len(keys)!=2:
        raise ValueError('Both FCA owners must receive the selected artwork')
    if doc.get('variants',1)>1 and len(set(keys.values()))!=2:
        raise ValueError('Identical ships were assigned the same layout')
    print('Bound FCA layouts',{owner:key[:12] for owner,key in keys.items()})
    histories={}
    for event in events:
        owner=event['owner']
        if owner not in keys:
            continue
        if event['surface_bound'] and event['surface_layout_key']==keys[owner]:
            histories.setdefault(owner,[]).append(event['applied_tier'])
        elif owner in histories:
            raise ValueError('Owner reverted to earlier artwork')
    cycle=[0,1,2,1,0,-1]
    if histories.keys()!=keys.keys() or not any(
            tiers[i:i+len(cycle)]==cycle for tiers in histories.values() for i in range(len(tiers))):
        raise ValueError('Missing bound owner or damage and repair cycle')
    report=json.loads((output/'qualified.json').read_bytes())
    late=report.get('late_member_release')
    if late:
        newcomer=late['owner']
        incumbent,=set(keys)-{newcomer}
        before=late['frame']
        if not (any(e['owner']==incumbent and e['frame']<=before and
                    e['surface_layout_key']==keys[incumbent] for e in events)
                and any(e['owner']==incumbent and e['frame']>before and
                        e['surface_layout_key']==keys[incumbent] for e in events)
                and any(e['owner']==newcomer and e['revision']==late['revision'] and
                        e['frame']>before and e['surface_layout_key']==keys[newcomer] for e in events)):
            raise ValueError('Need incumbent before and after release plus bound newcomer')
        trace=report['layout_trace']
        if trace['error'] or trace['dropped']:
            raise ValueError('Incomplete layout telemetry')
        rows=[json.loads(line) for line in (output/'service/layout-events.jsonl').read_bytes().splitlines()]
        choices={row['owner']:row for row in rows if row['event']=='choice' and not row['repeated']}
        if not all(choices[k]['reserved'] and choices[k]['layout'] in choices[k]['unused'] for k in keys):
            raise ValueError('Expected unused layouts for both ships')
        if choices[incumbent]['layout']==choices[newcomer]['layout'] or choices[incumbent]['layout'] in choices[newcomer]['unused']:
            raise ValueError('First owner did not retain reservation')
        print('Delayed admission verified',late)
    print('UE progressive artwork verified',histories)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--label',required=True)
    parser.add_argument('--late',action='store_true')
    parser.add_argument('--profile',required=True,type=Path)
    args=parser.parse_args()
    if args.label=='library':
        parser.error('Use a separate proof selection')
    directory=selection.prep.output(args.label)
    doc=selection.selected(directory)
    if not doc.get('planes'):
        parser.error('Prepare a progressive selection first')
    base=selection.prep.ROOT/'artifacts/ue-foundation'
    with patch.object(deferred_library,'directory_for_session',return_value=directory):
        gate.run(base/'Shipping/package/Windows/SFCUEWrapper.exe',base/'source-reader/fca-input/scene.json',
                 base/'gpu-exchange/ue_output_receiver.exe',base/'gpu-exchange/ue_native_gate_fixture.exe',
                 args.output,cohort=True,replacement=True,owners=2,damage_check=True,late_member=args.late,appearance_profile=args.profile)
    verify(args.output,doc)
