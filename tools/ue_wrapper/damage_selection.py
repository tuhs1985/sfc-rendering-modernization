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


def fallback_charts(charts,pack,faces):
    """Reuse surface triangles and rotation, centring one stock patch on each hit."""
    import numpy as np
    from damage_surface import SCARS
    from card_placement import footprint
    output=[]
    for i,chart in enumerate(charts):
        region=i%len(SCARS)
        x,y,radius=SCARS[region]
        dims,pivot,extent,_=footprint(pack.stamps[chart['key']],1.,chart['age'])
        rows=[]
        for face,bary,uv in chart['rows']:
            # One uniform metre-to-pixel scale preserves aspect on long stamps.
            pixel=((uv-.5)*dims-pivot)*(radius/extent)+[x+.5,y+.5]
            rows.append([face,bary.tolist(),(pixel/256).tolist()])
        output.append(dict(region=region,rows=rows))
    return dict(faces=faces,charts=output,residual=0)


def bind(directory,row,g,pack,profile,stop,*,cache=None,winning=None):
    import numpy as np
    import card_placement as placement
    pack.placement=lookup.DIRECT
    faces=len(g.polygons)
    if winning is None:
        try:
            read_binding(directory,row,pack,faces)
            return 'reused'
        except (OSError,ValueError,TypeError,KeyError,IndexError):
            pass
    from damage_projection_alignment import Mesh
    indices=[[g.corners[start+i][0] for i in range(3)] for _,start in g.polygons]
    xyz=np.asarray(g.points)[indices]*prep.METRES_PER_UNIT
    normals=np.asarray([[g.corners[start+i][1] for i in range(3)] for _,start in g.polygons])
    values=profile['values']
    scale=lib.scar_factor(np.ptp(xyz,axis=(0,1)).max(),row['family'])*values.get('damage_surface_scar_scale',1)
    skin=cache.skin if cache is not None else None
    if skin is None:
        skin=placement.exterior.skin(Mesh(list(g.points),indices),96)
        if cache is not None:
            cache.skin=skin
    tex,corners,ids,metrics=placement.prepare(skin,xyz,normals,pack,profile,row,scale,
                                              lambda:check_stop(stop),winning=winning)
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
            if doc.get('card_index')==1:
                pack=lookup.card_index(directory,doc['pack'],doc['planes'],doc.get('relief',False),doc.get('placement'))
            else:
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
    import layout_inputs as roster_census
    entries,excluded=roster_census.inventory(game)
    families={path:int('station' in roles) for path,roles in entries.items()}
    if scope=='pair':
        names=['assets/models/fca/fca.mod','assets/models/lpft/lpft.mod']
        return {k:families[k] for k in names}
    prep.emit(state='inventory',excluded=len(excluded),total=len(families))
    return dict(sorted(families.items()))


def activate(args,directory,stop,*,publish=True,families=None,progress=None,full_materials=False):
    report=progress or prep.emit
    from damage_surface_preparation import SurfacePreparation
    check_stop(stop)
    profile=json.loads(lib.safe(args.profile).read_bytes())
    feather=SurfacePreparation(profile)._feather
    pack=cards.Pack(args.pack,feather) if args.pack else None
    if families is None:
        families=roster(args.game,args.scope)
    args.models=list(families)
    status={}
    if pack:
        pack.placement=lookup.DIRECT
    marker,settings,images,files,rejected=prep.prepare(args,directory,families=families,
        stop=stop,progress=progress,custom=(pack,status) if pack else None)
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
                report(state='breakup',path=name,pieces=pieces)
        except (OSError,ValueError,IndexError,ArithmeticError) as exc:
            report(state='breakup-fallback',path=name,reason=str(exc))
    ref=planes=None
    custom=0
    if pack:
        check_stop(stop)
        compact=getattr(args,'compact_cards',False) and len(pack.stamps)<=16 and all(
            p.shape[:2]==(256,256) for stamp in pack.stamps.values() for p in stamp.tiers)
        prep.reserve(directory,(0 if compact else sum(map(len,pack.parts)))+lib.PAGE+36*1024**2)
        planes=pack.planes(directory)
        ref=pack.store(directory,planes=planes if compact else None)
        if compact:
            if not planes or lookup.card_index(directory,ref,planes,bool(pack.relief),lookup.DIRECT).shape!=pack.shape:
                raise ValueError('Damage index verification failed')
        elif cards.restore(directory,ref).material!=pack.material:
            raise ValueError('Artwork verification failed')
        ships=[row for row in lib.entries(directory,marker) if row['family']==0]
        report(state='artwork',completed=0,total=len(ships))
        for index,row in enumerate(ships):
            check_stop(stop)
            name=row['path']
            result=status[name,row['lod'],row['variant']]
            if not result:
                rejected.add(name)
                continue
            custom+=1
            report(state='cards',path=name,variant=row['variant'],result=result,completed=index+1,total=len(ships))
        final=cards.Pack(args.pack,feather)
        if (final.material,final.relief_hash)!=(pack.material,pack.relief_hash):
            raise ValueError('Artwork changed during preparation')
    if (json.loads(args.profile.read_bytes())!=profile or prep.artwork(args.game)!=images or
            any(lib.digest(prep.source(args.game,k))!=v for k,v in files.items())):
        raise ValueError('Inputs changed before selection')
    doc=dict(schema=SCHEMA,variants=getattr(args,"variants",1),index=marker,pack=ref,placement=lookup.DIRECT if pack else None,stamps=len(pack.stamps) if pack else 0,
             name=args.pack.parent.name if pack else 'Original SFC',scope=args.scope,
             profile=args.profile.name,custom=custom,unsupported=len(rejected),
             relief=bool(pack and pack.relief),planes=planes)
    if not full_materials:
        import break_materials
        rows = (r for r in lib.entries(directory,marker) if not r['family'] and not r['variant'])
        key = break_materials.prepare(directory,args.game,rows,profile,lambda:check_stop(stop),
                                      lambda reason:report(state='break-material-fallback',reason=reason))
        if key:
            doc['break_materials']=key
    if pack and compact:
        doc['card_index']=1
    check_stop(stop)
    if publish:
        lib.atomic(directory/'selected.json',lib.encode(doc))
        report(state='selected',**doc)
    return doc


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
