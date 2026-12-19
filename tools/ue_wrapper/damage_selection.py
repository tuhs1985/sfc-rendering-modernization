"""Explicit offline preparation and v2 selection. No game startup dependency."""
import argparse
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

import prepare_damage_library as prep
import damage_library as lib
import damage_lookup as lookup
import library_cards as cards

from damage_lookup import SCHEMA, BINDING, binding_key, read_binding, selected
GAME=prep.ROOT.parent/'SFC-Remix-Return-Test'


def check_stop(stop):
    if stop.exists():
        raise InterruptedError('Cancelled. Previous selection retained.')


def disable(directory):
    lib.safe(directory/'selected.json').unlink(missing_ok=True)


def bind(directory,row,g,pack,profile,stop):
    import numpy as np
    import card_placement as placement
    pack.placement=lookup.DIRECT
    faces=len(g.polygons)
    try:
        info,_,_=read_binding(directory,row,pack,faces)
        return 'reused'
    except (OSError,ValueError,TypeError,KeyError,IndexError):
        pass
    from damage_projection_alignment import Mesh
    indices=[[g.corners[start+i][0] for i in range(3)] for _,start in g.polygons]
    xyz=np.asarray(g.points)[indices]*prep.METRES_PER_UNIT
    normals=np.asarray([[g.corners[start+i][1] for i in range(3)] for _,start in g.polygons])
    values=profile['values']
    scale=lib.scar_factor(np.ptp(xyz,axis=(0,1)).max(),row['family'])*values.get('damage_surface_scar_scale',1)
    skin=placement.exterior.skin(Mesh(list(g.points),indices),96)
    tex,corners,ids,metrics=placement.prepare(skin,xyz,normals,pack,profile,row,scale,
                                              lambda:check_stop(stop))
    check_stop(stop)
    key=binding_key(row,pack)
    raw=lookup.encode(key,tex,corners)
    prep.reserve(directory,len(raw))
    atlas=lib.digest(raw)
    lib.atomic(directory/(atlas+'.atlas'),raw)
    info=lib.store(directory,lib.encode(dict(key=key,ids=ids,atlas=atlas,placement=lookup.DIRECT,metrics=metrics)))
    lib.atomic(directory/('binding-'+key),info.encode('ascii'))
    read_binding(directory,row,pack,faces)
    return 'mapped'


def resolve(directory,asset,**query):
    """Offline reader. Retain validated original artwork if a custom binding fails."""
    errors=(ValueError,KeyError,OSError,IndexError,TypeError,OverflowError,RecursionError)
    try:
        doc=selected(directory)
        marker=doc['index']
        original=lookup.resolve(directory,marker,asset,**query)
    except errors:
        return None
    if original is None:
        return None
    if doc.get('pack') and query['family']==0:
        try:
            pack=cards.restore(directory,doc['pack'])
            pack.relief=doc.get('relief',False)
            pack.placement=doc.get('placement')
            row,=lib.entries(directory,marker,lib.slot(asset.model,query['lod'],0,query['variant']))
            info,tex,corners=read_binding(directory,row,pack,len(asset.polygons))
            return dict(art='custom',atlas=tex,corners=corners,ids=info['ids'],stamps=pack.stamps,
                        metrics=info.get('metrics'))
        except errors:
            pass
    return dict(art='original',atlas=original[1],corners=original[2])


def roster(game,scope):
    import roster_census
    entries,excluded=roster_census.inventory(game)
    families={path:int('station' in roles) for path,roles in entries.items()}
    if scope=='pair':
        names=['assets/models/fca/fca.mod','assets/models/lpft/lpft.mod']
        return {k:families[k] for k in names}
    prep.emit(state='inventory',excluded=len(excluded),total=len(families))
    return dict(sorted(families.items()))


def activate(args,directory,stop):
    from damage_surface_preparation import SurfacePreparation
    check_stop(stop)
    profile=json.loads(lib.safe(args.profile).read_bytes())
    feather=SurfacePreparation(profile)._feather
    pack=cards.Pack(args.pack,feather) if args.pack else None
    families=roster(args.game,args.scope)
    args.models=list(families)
    marker,settings,images,files,rejected=prep.prepare(args,directory,families=families,stop=stop)
    if settings!=profile:
        raise ValueError('Profile changed during preparation')
    import prepared_break
    for row in lib.entries(directory,marker):
        if row['family'] or row['variant']:
            continue
        check_stop(stop)
        name=row['path']
        try:
            parent=prep.mod.read(prep.source(args.game,name))[row['lod']]
            pieces=prepared_break.prepare(directory,args.game,row,parent)
            if pieces:
                prep.emit(state='breakup',path=name,pieces=pieces)
        except (OSError,ValueError,IndexError,ArithmeticError) as exc:
            prep.emit(state='breakup-fallback',path=name,reason=str(exc))
    ref=None
    custom=0
    if pack:
        check_stop(stop)
        prep.reserve(directory,sum(map(len,pack.parts))+lib.PAGE+36*1024**2)
        ref=pack.store(directory)
        if cards.restore(directory,ref).material!=pack.material:
            raise ValueError('Artwork verification failed')
        ships=[row for row in lib.entries(directory,marker) if row['family']==0]
        from card_placement import Unsupported
        for index,row in enumerate(ships):
            check_stop(stop)
            name=row['path']
            g=prep.mod.read(prep.source(args.game,name))[row['lod']]
            try:
                result=bind(directory,row,g,pack,profile,stop)
            except Unsupported as exc:
                prep.emit(state='unsupported',path=name,reason=str(exc)+'. Using SFC damage.')
                rejected.add(name)
                continue
            custom+=1
            prep.emit(state='cards',path=name,variant=row['variant'],result=result,completed=index+1,total=len(ships))
        final=cards.Pack(args.pack,feather)
        if (final.material,final.relief_hash)!=(pack.material,pack.relief_hash):
            raise ValueError('Artwork changed during preparation')
    if (json.loads(args.profile.read_bytes())!=profile or prep.artwork(args.game)!=images or
            any(lib.digest(prep.source(args.game,k))!=v for k,v in files.items())):
        raise ValueError('Inputs changed before selection')
    doc=dict(schema=SCHEMA,variants=getattr(args,"variants",1),index=marker,pack=ref,placement=lookup.DIRECT if pack else None,stamps=len(pack.stamps) if pack else 0,
             name=args.pack.parent.name if pack else 'Original SFC',scope=args.scope,
             profile=args.profile.name,custom=custom,unsupported=len(rejected),
             relief=bool(pack and pack.relief),planes=pack.planes(directory) if pack else None)
    check_stop(stop)
    lib.atomic(directory/'selected.json',lib.encode(doc))
    prep.emit(state='selected',**doc)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','disable'])
    p.add_argument('--game',type=Path,default=GAME)
    p.add_argument('--label',default='library')
    p.add_argument('--scope',choices=['pair','roster'],default='pair')
    p.add_argument('--profile',type=Path)
    p.add_argument('--pack',type=Path)
    p.add_argument('--variants',type=int,choices=range(1,5),default=1)
    p.set_defaults(reserve=0,variant=0)
    args=p.parse_args()
    if args.pack:
        args.pack=Path(os.path.abspath(args.pack))
    directory=prep.output(args.label)
    if args.action=='disable':
        disable(directory)
        prep.emit(state='disabled')
        return
    if not args.profile:
        p.error('Select a saved appearance profile')
    stop=directory/('cancel-'+uuid4().hex)
    prep.emit(state='start',cancel=str(stop))
    try:
        activate(args,directory,stop)
    finally:
        stop.unlink(missing_ok=True)


if __name__=='__main__':
    try:
        main()
    except InterruptedError as error:
        prep.emit(state='cancelled',reason=str(error))
        sys.exit(2)
    except Exception as error:
        prep.emit(state='failed',reason=str(error)[-450:])
        sys.exit(1)
