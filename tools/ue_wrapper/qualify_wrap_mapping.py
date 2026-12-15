"""Offline local FCA crossing scar. No SFC, GPU or production source edits."""
from pathlib import Path
import json,sys,time
from collections import defaultdict
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
for part in ('src/rendering/ue','src/assets'):sys.path.insert(0,str(ROOT/part))
from damage_surface import Surface,SCARS,_shape_unfold,_shape_fit,_surface_frame,_basis
from damage_footprint import load
from wrap_mapping import qualify,fit_corner_field

OUT=ROOT/'artifacts/ue-foundation/wrap-proof-20261212'

def crossing():
    source=json.loads((OUT/'fca-join.input.json').read_text())
    proxy=json.loads((OUT/'fca-join.proxy.json').read_text())
    correspondence=qualify(source,proxy)
    raw=json.loads((OUT/'fca.input.json').read_text())
    original_faces=np.asarray(raw['positions'])[np.asarray(raw['triangles'])]
    subset=np.asarray(source['positions'])[np.asarray(source['triangles'])]
    assert np.array_equal(subset,original_faces[np.asarray(source['original_face_ids'])])
    topology=Surface(proxy['positions'],proxy['triangles'],source['metres_per_unit'])
    group=np.asarray(source['component_ids'])[np.asarray(proxy['source_face_ids'])]
    seam=[(edge,faces) for edge,faces in topology.edges.items() if len(faces)==2 and group[faces[0]]!=group[faces[1]]]
    xyz=np.asarray(proxy['positions'])*source['metres_per_unit']
    # Largest seam-neighbour faces first, stable face-ID tie break.
    def area(f):
        a,b,c=xyz[list(topology.faces[f])];return np.linalg.norm(np.cross(b-a,c-a))/2
    seeds=sorted({f for _,fs in seam for f in fs},key=lambda f:(-area(f),f))
    cfg=json.loads((ROOT/'artifacts/ue-foundation/appearance/profiles/surface-packing-proof-20261212.json').read_text())['values']
    manifest=ROOT/'artifacts/ue-foundation/Shipping/density-correction-20261211/deferred-gpu/delayed/damage-source.json'
    footprint=load(manifest,cfg['damage_feather_start_percent']/100,cfg['damage_feather_percent']/100)
    axes=_basis(tuple(cfg['damage_projection_rotation_'+a] for a in 'xyz'))
    found=None;best_score=-1.;reasons=defaultdict(int);trials=0;before=time.perf_counter()
    mask_atlas=textures()[0][:,:,19:20]
    probes=np.random.default_rng(17).dirichlet([1,1,1],32)
    tile=cfg['damage_projection_tile']
    for seed in seeds[:40]:
        for region in (0,2,1):
            trials+=1
            charts=_shape_unfold(topology,seed,region,tile,axes,footprint)
            try:patch,reason=_shape_fit(topology,charts,tile*SCARS[region][2]/256,region,tile,axes,set(),footprint)
            except np.linalg.LinAlgError:patch,reason={},'singular'
            if reason:reasons[reason]+=1;continue
            crossed=[edge for edge,fs in seam if all(f in patch for f in fs)]
            if not crossed:reasons['no_join_crossing']+=1;continue
            frame=_surface_frame(topology,seed,axes);center=(np.asarray(SCARS[region][:2])+.5)/256
            masses={int(g):0. for g in np.unique(group)}
            for face,coords in patch.items():
                points=coords@frame/tile+center
                pigment=float(sample(mask_atlas,probes@points,region).mean())
                masses[int(group[face])]+=area(face)*pigment
            score=min(masses.values())
            if score>best_score:
                best_score=score;found=(seed,region,patch,crossed)
    report=dict(scope='Offline isolated FCA join, diagnostic forced scar, no GPU/game or full ship proof',
                seam_edges=len(seam),trials=trials,fit_seconds=time.perf_counter()-before,rejections=dict(reasons),
                correspondence=correspondence.report)
    if found is None:
        report['result']='NO_QUALIFIED_CROSSING_SCAR'
        (OUT/'mapping-check.json').write_text(json.dumps(report,indent=2));print(report);return 1
    seed,region,patch,crossed=found
    uv=np.zeros((len(proxy['triangles']),3,2));regions=np.full((len(uv),3),-1,dtype=int)
    frame=_surface_frame(topology,seed,axes);center=(np.asarray(SCARS[region][:2])+.5)/256
    for face,coords in patch.items():uv[face]=coords@frame/tile+center;regions[face]=region
    corner=fit_corner_field(correspondence,uv,regions)
    field=dict(proxy_uv=uv.reshape(-1,2).tolist(),proxy_regions=regions.reshape(-1).tolist(),
               source_uv=corner['uv'],source_regions=corner['regions'],original_face_ids=source['original_face_ids'])
    (OUT/'crossing-field.json').write_text(json.dumps(field,separators=(',',':')))
    report.update(result='PROXY_SCAR_READY_TRANSFER_MASK_NOT_YET_QUALIFIED',seed=seed,region=region,
                  tile_metres=tile,selection='forced diagnostic maximizing paint on both joined parts',min_component_painted_m2=best_score,painted_proxy_faces=len(patch),crossed_edges=len(crossed),corner_fit=corner['report'])
    (OUT/'mapping-check.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='corner_fit'},indent=2));return 0

def sample(atlas,uv,region):
    pixel=uv*256-.5
    selected=np.where(pixel[...,0]+pixel[...,1]<135,0,np.where(pixel[...,0]-pixel[...,1]<-13,1,2))
    valid=(region>=0)&(selected==region)&(uv>=0).all(-1)&(uv<=1).all(-1)
    low=np.floor(pixel).astype(int);frac=pixel-low
    out=np.zeros((*uv.shape[:-1],atlas.shape[-1]))
    for x,y in ((0,0),(0,1),(1,0),(1,1)):
        w=(frac[...,0] if x else 1-frac[...,0])*(frac[...,1] if y else 1-frac[...,1])
        out+=atlas[(low[...,1]+y)%256,(low[...,0]+x)%256]*w[...,None]
    return out*valid[...,None]


def textures():
    from PIL import Image
    from damage_footprint import alpha
    manifest=json.loads((ROOT/'artifacts/ue-foundation/Shipping/density-correction-20261211/deferred-gpu/delayed/damage-source.json').read_text())
    cfg=json.loads((ROOT/'artifacts/ue-foundation/appearance/profiles/surface-packing-proof-20261212.json').read_text())['values']
    arrays=[]
    for row in manifest['pairs']:
        rgb=np.asarray(Image.open(Path(manifest['root'])/row['primary']).convert('RGB'))
        si=np.asarray(Image.open(Path(manifest['root'])/row['companion']).convert('RGB'))
        hi=rgb.max(2).astype(float);lo=rgb.min(2).astype(float)
        gray=cfg['damage_roughness_dark']+(cfg['damage_roughness_bright']-cfg['damage_roughness_dark'])*hi/255
        weights=rgb-lo[...,None];total=weights.sum(2)
        colour=(weights*np.array([cfg['damage_roughness_'+x] for x in ('red','green','blue')])).sum(2)/np.maximum(total,1)
        colour=np.where(total>0,colour,gray);sat=(hi-lo)/np.maximum(hi,1)
        rough=np.floor(np.clip(gray+(colour-gray)*sat,0,1)*255+.5)/255
        a=alpha(rgb,cfg['damage_feather_start_percent']/100,cfg['damage_feather_percent']/100)/255
        arrays.append(np.concatenate((rgb/255,a[...,None],si/255,rough[...,None]),axis=-1))
    return np.concatenate(arrays,axis=-1),cfg


def masked_channels(raw):
    value=raw.reshape(*raw.shape[:-1],9,8).copy();a=value[...,3]
    value[...,:3]*=a[...,None];value[...,4:]*=a[...,None]
    return value


def evaluate():
    source=json.loads((OUT/'fca-join.input.json').read_text());proxy=json.loads((OUT/'fca-join.proxy.json').read_text())
    c=qualify(source,proxy);field=json.loads((OUT/'crossing-field.json').read_text())
    puv=np.asarray(field['proxy_uv'],dtype=np.float32).reshape(-1,3,2);pr=np.asarray(field['proxy_regions']).reshape(-1,3)[:,0]
    uv=np.asarray(field['source_uv'],dtype=np.float32).reshape(-1,3,2);reg=np.asarray(field['source_regions']).reshape(-1,3)[:,0]
    atlas,cfg=textures();bary=np.random.default_rng(99).dirichlet([1,1,1],1024)
    xyz=c.proxy_positions[c.proxy_triangles]*source['metres_per_unit']
    areas=np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)/2
    active=np.flatnonzero((pr>=0)|(reg[c.source_face_ids]>=0))
    maximum=np.zeros((9,8));weighted=np.zeros((9,8));leak=np.zeros(9);miss=np.zeros(9)
    total=np.zeros(9);absolute=np.zeros(9)
    for k in range(0,len(active),8):
        cells=active[k:k+8];parent=c.source_face_ids[cells]
        expected_uv=np.einsum('sc,fcd->fsd',bary,puv[cells])
        original_bary=np.einsum('sc,fcd->fsd',bary,c.barycentric[cells])
        actual_uv=np.einsum('fsc,fcd->fsd',original_bary,uv[parent])
        expected=masked_channels(sample(atlas,expected_uv,pr[cells,None]))
        actual=masked_channels(sample(atlas,actual_uv,reg[parent,None]))
        diff=abs(actual-expected);maximum=np.maximum(maximum,diff.max((0,1)))
        weighted+=(diff.mean(1)*areas[cells,None,None]).sum(0)
        a,b=expected[...,3],actual[...,3]
        leak+=(((a<=1/255)&(b>1/255)).mean(1)*areas[cells,None]).sum(0)
        miss+=(((a>1/255)&(b<=1/255)).mean(1)*areas[cells,None]).sum(0)
        total+=(a.mean(1)*areas[cells,None]).sum(0)
        absolute+=(abs(a-b).mean(1)*areas[cells,None]).sum(0)
    topology=Surface(proxy['positions'],proxy['triangles'],source['metres_per_unit'])
    comps=np.asarray(source['component_ids'])[c.source_face_ids]
    edges=[];t=np.linspace(0,1,129)[:,None]
    for edge,faces in topology.edges.items():
        if len(faces)!=2 or comps[faces[0]]==comps[faces[1]]:continue
        ref=[];out=[]
        for f in faces:
            ids=[topology.faces[f].index(v) for v in edge]
            b=np.zeros((129,3));b[:,ids[0]]=1-t[:,0];b[:,ids[1]]=t[:,0]
            ref.append(masked_channels(sample(atlas,b@puv[f],pr[f])))
            sb=b@c.barycentric[f];out.append(masked_channels(sample(atlas,sb@uv[c.source_face_ids[f]],reg[c.source_face_ids[f]])))
        if max(x[...,3].max() for x in ref)<=1/255:continue
        edges.append(dict(edge=list(edge),max_proxy_channel_error=float(abs(ref[0]-ref[1]).max()),max_corner_channel_error=float(abs(out[0]-out[1]).max()),max_proxy_alpha_error=float(abs(ref[0][...,3]-ref[1][...,3]).max()),
                          max_corner_alpha_jump=float(abs(out[0][...,3]-out[1][...,3]).max())))
    report=dict(scope='Offline source-face constrained transfer,1024exterior samples/cell,129perseam;encoded channels not rendered PBR',
                evaluated_proxy_cells=len(active),positive_original_art_seam_edges=len(edges),
                max_proxy_alpha_jump=max((e['max_proxy_alpha_error'] for e in edges),default=0),
                max_proxy_channel_jump=max((e['max_proxy_channel_error'] for e in edges),default=0),
                max_corner_channel_jump=max((e['max_corner_channel_error'] for e in edges),default=0),
                max_corner_alpha_jump=max((e['max_corner_alpha_jump'] for e in edges),default=0),
                per_atlas=[dict(index=i,reference_alpha_m2=total[i],extra_area_m2=leak[i],missed_area_m2=miss[i],
                                alpha_absolute_error_m2=absolute[i],max_channel_errors=maximum[i].tolist(),
                                area_weighted_channel_errors=weighted[i].tolist()) for i in range(9)],edges=edges,
                untouched_geometry=True,global_FCA_skin_qualified=False,
                verdict='LOCAL_PROXY_CONTINUOUS;CORNER_TRANSFER_APPROXIMATE;NO_LIVE_ADOPTION')
    (OUT/'transfer-check.json').write_text(json.dumps(report,indent=2))
    print('positiveSeamEdges',len(edges),'proxyAlphaJump',report['max_proxy_alpha_jump'],
          'cornerAlphaJump',report['max_corner_alpha_jump'],'maxChannelError',maximum.max(),
          'extraArea',leak.max(),'missArea',miss.max(),flush=True)
    return report


if __name__=='__main__':
    if crossing():raise SystemExit(1)
    evaluate()
