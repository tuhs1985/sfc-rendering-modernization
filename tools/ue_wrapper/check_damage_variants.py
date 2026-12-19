"""Offline two-layout parity check using captured FCA geometry and two sets of pieces."""
import argparse
from functools import partial
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import damage_selection as selection
import deferred_library as library

ROOT=selection.prep.ROOT
for part in ('tools/model_inspector','src/runtime','src/transport'):
    sys.path.insert(0,str(ROOT/part))
import prepared_atlas
import prepared_break
from scene_definition import DefinitionPublisher
from damage_projection import ProjectionFrames
from damage_surface_preparation import SurfacePreparation
from source_reader import SourceReader


def check(folder,capture,output,reader):
    doc=selection.selected(folder)
    profile=json.loads((ROOT/'artifacts/ue-foundation/appearance/profiles'/doc['profile']).read_bytes())
    scene=json.loads((ROOT/'artifacts/ue-foundation/source-reader/fca-input/scene.json').read_bytes())

    def decode(path):
        refs=path.with_suffix('.json').read_bytes()
        return reader._prepare_worker_transfer(json.loads(refs)['owner_epoch'],path.read_bytes(),refs)

    _,_,ship=decode(ROOT/scene['source_packet'])
    choices=library.LayoutChoices()
    projection=ProjectionFrames()
    surface=SurfacePreparation(profile)
    parents={}
    for owner in (1,2):
        choose=partial(choices.choose,reader.session,owner,retired=reader.retired_epochs)
        binding=library.resolve(selection.GAME,ship.model,ship,0,profile,choose)
        assert binding and binding.relief
        stage=library.stage(binding,len(ship.polygons),output)
        info,data,sheets,_=prepared_atlas.resolve(selection.GAME/binding.model,owner-1,folder=folder)
        assert np.array_equal(data['corners'].reshape(-1,2),stage.uv)
        assert info['ids']==list(binding.stamps)
        for key,array in (('lookup',data['atlas']),('cards',sheets)):
            assert (output/(stage.payload[key]+'.surfacebin')).read_bytes()==array.tobytes()
        prepared_break.stage(folder,selection.GAME,binding,stage)
        parents[owner]=stage
        reader.revisions[owner]=(ship.content,owner,0,0)
        reader.origins[owner]={}
        reader.assets[ship.content]=ship
        print('FCA',owner,len(binding.stamps),stage.payload['lookup'][:12],data['metrics']['exposed'])
    assert len({s.payload['lookup'] for s in parents.values()})==2
    reader.retired_epochs.update({1:100,2:100})
    choices.retire(reader.session,reader.retired_epochs)
    publisher=DefinitionPublisher(output,appearance=profile,deferred_surface=True,packed_images=True)
    pieces={}
    for rev in range(4,12):
        _,mesh,piece=decode(capture/f'LIVE-SCENE-001-asset-{rev}.bin')
        reader._admit_prepared(rev,mesh,piece)
        frame=projection.frame(reader,rev)
        assert frame['qualified'],frame
        owner=reader.origins[rev]['fragment']['parent_owner_epoch']
        assert frame['parent_revision']==owner
        result=surface.prepare(reader,rev,frame,parents[owner])
        assert result['lookup']==parents[owner].payload['lookup']
        content,epoch,_,_=reader.revisions[rev]
        instance=dict(revision=rev,owner_epoch=epoch,session=reader.session,asset=content,model=[])
        snapshot=dict(session=reader.session,source_pid=reader.source_pid,instances=[instance],
                      camera=([],[],[0,0,1920,1080]),frame=1,sequence=1)
        path=publisher.publish(reader,snapshot,instance,((owner,parents[owner]),))
        first=json.loads(path.read_bytes())
        if 'asset_reference' in first:
            assert 'ue_surface_damage' not in json.loads((output/first['asset_reference']).read_bytes())
        assert first['ue_damage_projection']['parent_revision']==owner
        assert first['ue_surface_damage']['lookup']==result['lookup']
        assert np.array_equal(first['ue_surface_damage']['uv'],result['uv'])
        assert prepared_break.initial(reader.assets[content],first,[(1,parents[1]),(2,parents[2])]) is None
        first['fragment']['first']+=1
        assert prepared_break.initial(reader.assets[content],first,[(owner,parents[owner])]) is None
        pieces.setdefault(reader.origins[rev]['fragment']['index'],{})[owner]=result
    assert len(pieces)==4
    for pair in pieces.values():
        assert pair[1]['uv']!=pair[2]['uv']
    print('Both retired parents, four distinct paired piece mappings verified')
    for variant in (0,1):
        info,data,_,_=prepared_atlas.resolve(selection.GAME/'Assets/Models/LPFT/LPFT.mod',variant,folder=folder)
        print('LPFT',variant+1,len(info['ids']),info['key'][:12],data['metrics']['exposed'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label',required=True)
    parser.add_argument('--capture',required=True,type=Path)
    args=parser.parse_args()
    folder=selection.prep.output(args.label)
    reader=SourceReader(SimpleNamespace(retain_assets=False,break_models=True,
                        name='Local\\SFCBridge_'+'a'*32),selection.GAME,42)
    try:
        with tempfile.TemporaryDirectory(dir=folder) as tmp, patch.object(
                library,'directory_for_session',return_value=folder):
            check(folder,args.capture,Path(tmp),reader)
    finally:
        reader.close()
