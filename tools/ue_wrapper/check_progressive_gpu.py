"""Standalone two-owner FCA replay. Never touches the launcher's selection."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import damage_selection as selection
import deferred_library
import qualify_native_gate as gate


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
    print('UE progressive artwork verified',histories)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--label',required=True)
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
                 args.output,cohort=True,replacement=True,owners=2,damage_check=True,appearance_profile=args.profile)
    verify(args.output,doc)
