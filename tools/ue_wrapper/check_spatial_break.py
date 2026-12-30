"""Offline check of the prepared BRK files, per-variant atlas and fragment admission."""
import argparse
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace

import numpy as np

import damage_selection as selection
import deferred_library
import prepared_break
from sfc_mod_geometry import read


def verify(directory, doc, profile, game, scratch):
    selected = SimpleNamespace(damage=doc, library=SimpleNamespace(marker=directory/'selected.json'))
    for row in selection.lib.entries(directory, doc['index']):
        if row['family']:
            continue
        name = row['path']
        path = game/name
        brk = path.with_name(path.stem+'_brk.mod')
        if not brk.is_file():
            continue
        lod, variant = row['lod'], row['variant']
        parent = read(path.read_bytes())[lod]
        child, groups = prepared_break.decode(brk.read_bytes(), lod)
        asset = SimpleNamespace(positions=parent.points, polygons=parent.polygons, corners=parent.corners)
        binding = deferred_library.resolve(game, name, asset, 0, profile, lambda *_: variant, selection=selected)
        if not binding or binding.layout!=row['layout'] or (doc.get('pack') and binding.pack!=doc['pack']):
            raise ValueError(f'Unexpected parent layout or artwork for {name} variant {variant}')
        with tempfile.TemporaryDirectory(dir=scratch) as tmp:
            atlas = deferred_library.stage(binding,len(parent.polygons),Path(tmp),directory=directory)
            prepared_break.stage(directory,game,binding,atlas)
        if not hasattr(atlas,'breakup'):
            raise ValueError(f'No prepared transfer for {name}')
        data = atlas.breakup
        if data['total']!=len(groups):
            raise ValueError('BRK triangle count changed')
        key = prepared_break.cache_path(directory,binding.source,lod,selection.lib.digest(brk.read_bytes()))
        recipe = json.loads(key.read_bytes()[64:])
        src = np.asarray([parent.points[c[0]] for c in parent.corners])
        dst = np.asarray([child.points[c[0]] for c in child.corners])*data['scale']+data['offset']
        uv = np.asarray(atlas.uv)
        tolerance = np.ptp(src,axis=0).max()*1.0001e-6
        pieces = []
        for i,piece in enumerate(data['pieces']):
            first,count = piece['first'],piece['count']
            sl = slice(3*first,3*(first+count))
            if groups[first:first+count]!=[i]*count:
                raise ValueError('Changed BRK partition')
            fragment = dict(owner_epoch=100+i,parent_owner_epoch=1,index=i,piece_count=len(data['pieces']),
                            first=first,count=count,total=len(groups))
            meta = dict(owner_epoch=100+i,session='test',asset=dict(revision=i+2,geometry_content='test'),
                        fragment=fragment)
            geom = SimpleNamespace(positions=child.points,corners=child.corners[sl])
            result = prepared_break.initial(geom,meta,[(1,atlas)])
            if bool(result)!=any(corner>=0 for corner in recipe['pieces'][i]['indices']):
                raise ValueError('Unexpected live qualification')
            if result:
                body = result['ue_surface_damage']
                if body['uv']!=piece['uv'] or any(body[k]!=v for k,v in atlas.payload.items()):
                    raise ValueError('Fragment changed the selected atlas')
            actual = np.asarray(piece['uv'])
            indices = np.asarray(recipe['pieces'][i]['indices'])
            known = indices>=0
            if known.sum()!=3*piece['matched'] or np.any(actual[~known]!=-1):
                raise ValueError('Incorrect coverage of unmatched faces')
            expected = uv[indices].copy()
            points = src[indices].copy()
            for start,weights in recipe['pieces'][i].get('weights',()):
                local = slice(start,start+3)
                points[local] = weights @ points[local]
                expected[local] = weights @ expected[local] if (expected[local]>=0).all() else -1
            np.testing.assert_allclose(actual[known],expected[known],atol=1e-12,rtol=0)
            np.testing.assert_allclose(dst[sl][known],points[known],atol=tolerance,rtol=0)
            pieces.append(dict(matched=piece['matched'],total=count,admitted=bool(result),
                               mapped_uv=int((actual[:,0]>=0).sum())//3))
        yield dict(model=path.stem,lod=lod,variant=variant,lookup=atlas.payload['lookup'],
                   preload=bool(getattr(atlas,'preload',None)),pieces=pieces)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--directory',type=Path,required=True)
    cli.add_argument('--manifest',type=Path,required=True)
    cli.add_argument('--profile',type=Path,required=True)
    cli.add_argument('--game',type=Path,default=selection.GAME)
    cli.add_argument('--scratch',type=Path,required=True)
    args = cli.parse_args()
    for result in verify(args.directory.resolve(),json.loads(args.manifest.read_bytes()),
                         json.loads(args.profile.read_bytes()),args.game,args.scratch):
        print(json.dumps(result),flush=True)
