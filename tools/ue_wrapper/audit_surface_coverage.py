"""CPU original-art coverage audit for saved neutral packets. Never starts SFC."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
for part in ('src/rendering/ue','src/assets'):
    sys.path.insert(0,str(ROOT/part))
from damage_projection import METRES_PER_UNIT
from damage_projection_alignment import Mesh
from damage_surface import build, Surface
from mesh_decode import decode_mesh


def coverage(path,texture,options,start,stop,baseline_definition=None,samples_per_face=96):
    if type(samples_per_face) is not int or not 1<=samples_per_face<=16384:
        raise ValueError('samples per face must be1..16384')
    raw=path.read_bytes();refs=path.with_suffix('.json').read_bytes()
    before=time.perf_counter()
    data=decode_mesh(raw,refs,max_bytes=max(len(raw),2*1024*1024))
    triangles=tuple(tuple(data['corners'][first+i][0] for i in range(3)) for _,first in data['polygons'])
    mesh=Mesh(tuple(map(tuple,data['points'])),triangles)
    decoded=time.perf_counter()
    if baseline_definition:
        saved=json.loads(baseline_definition.read_text())
        assert saved['source_packet_sha256']==hashlib.sha256(raw).hexdigest()
        field=saved['ue_surface_damage']
        layout=SimpleNamespace(uv=field['uv'],regions=field['regions'],stats=field['stats'])
    else:layout=build(mesh,**options)
    prepared=time.perf_counter()
    if not baseline_definition:assert build(mesh,**options) is layout
    cached=time.perf_counter()
    uv=np.asarray(layout.uv,dtype=np.float32).reshape(-1,3,2)
    regions=np.array(layout.regions).reshape(-1,3)
    assert np.all(regions==regions[:,:1]),'Region must be constant over each face'
    tex=np.array(Image.open(texture).convert('RGB'))
    height,width=tex.shape[:2]
    assert (width,height)==(256,256),'Standard atlas qualification only'
    from damage_footprint import alpha as original_alpha
    alpha=original_alpha(tex,start,stop).astype(float)/255
    def sample(coords,region):
        pixel=coords*np.array([width,height])-.5
        selected=np.where(pixel[...,0]+pixel[...,1]<135,0,np.where(pixel[...,0]-pixel[...,1]<-13,1,2))
        valid=(region>=0)&(selected==region)&(coords>=0).all(-1)&(coords<=1).all(-1)
        low=np.floor(pixel).astype(int);fraction=pixel-low
        result=np.zeros(coords.shape[:-1])
        for x,y in ((0,0),(1,0),(0,1),(1,1)):
            weight=(fraction[...,0] if x else 1-fraction[...,0])*(fraction[...,1] if y else 1-fraction[...,1])
            result+=alpha[(low[...,1]+y)%height,(low[...,0]+x)%width]*weight
        return result*valid
    # Fixed area-uniform barycentric samples. Report approximate painted area,
    # never equate assigned chart faces with visible pigment.
    bary=np.random.default_rng(792).dirichlet([1,1,1],samples_per_face)
    points=np.array(mesh.positions)[np.array(triangles)]*METRES_PER_UNIT
    areas=np.linalg.norm(np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0]),axis=1)/2
    resources={x['id']:x['filename'] for x in data['refs']['resources']}
    groups={x['group']:resources.get(x['primary'],'unresolved') for x in data['groups']}
    totals=defaultdict(lambda:dict(faces=0,assigned=0,painted_faces=0,area_m2=0.,painted_m2=0.))
    pigment_area=np.zeros(len(triangles))
    for first in range(0,len(triangles),max(1,min(512,262144//samples_per_face))):
        last=min(first+max(1,min(512,262144//samples_per_face)),len(triangles))
        pigment=sample(np.einsum('sc,fcd->fsd',bary,uv[first:last]),regions[first:last,0,None])
        for i,row in enumerate(pigment,first):
            total=totals[groups[data['polygons'][i][0]]]
            total['faces']+=1;total['assigned']+=int(regions[i,0]>=0)
            total['painted_faces']+=int((row>.05).any())
            pigment_area[i]=areas[i]*row.mean()
            total['area_m2']+=float(areas[i]);total['painted_m2']+=float(pigment_area[i])
    topology=Surface(mesh.positions,mesh.triangles,METRES_PER_UNIT)
    parents=list(range(len(triangles)))
    def root(i):
        while parents[i]!=i:
            parents[i]=parents[parents[i]];i=parents[i]
        return i
    hits=cuts=0;max_error=0.
    t=np.linspace(0,1,101)[:,None]
    for edge,faces in topology.edges.items():
        if len(faces)!=2:continue
        samples=[]
        for f in faces:
            ids=topology.faces[f]
            a,b=(uv[f,ids.index(v)] for v in edge)
            samples.append(sample(a*(1-t)+b*t,regions[f,0]))
        left,right=faces
        if regions[left,0]>=0 and regions[left,0]==regions[right,0]:
            a=np.array([uv[left,topology.faces[left].index(v)] for v in edge])
            b=np.array([uv[right,topology.faces[right].index(v)] for v in edge])
            if abs(a-b).max()<1e-10:parents[root(right)]=root(left)
        if max(map(np.max,samples))>.05:
            hits+=1
            error=float(abs(samples[0]-samples[1]).max())
            max_error=max(max_error,error)
            if error>1e-5:cuts+=1
    masses=defaultdict(float)
    for i,mass in enumerate(pigment_area):
        if regions[i,0]>=0:masses[root(i)]+=float(mass)
    ranked=sorted(masses.values(),reverse=True)
    active=np.flatnonzero(pigment_area>0)
    e0=points[active,1]-points[active,0];e1=points[active,2]-points[active,0]
    length=np.linalg.norm(e0,axis=1)
    local=np.zeros((len(active),2,2))
    local[:,0,0]=length;local[:,1,0]=(e0*e1).sum(1)/length
    local[:,1,1]=2*areas[active]/length
    derivative=np.linalg.solve(local,uv[active,1:]-uv[active,:1])
    singular=np.linalg.svd(derivative,compute_uv=False)
    ratio=singular[:,0]/singular[:,1]
    total_paint=float(pigment_area.sum())
    distortion={str(limit):float(pigment_area[active][ratio>limit].sum()/total_paint) if total_paint else 0.
                for limit in (1.2,1.5)}
    return dict(model=data['refs'].get('model_filename'),packet=str(path),
                packet_sha256=hashlib.sha256(raw).hexdigest(),triangles=len(triangles),
                decode_seconds=decoded-before,layout_seconds=prepared-decoded,
                cached_seconds=cached-prepared,stats=layout.stats,materials=dict(totals),
                painted_shared_edges=hits,painted_edge_disagreements=cuts,max_edge_alpha_error=max_error,
                continuous_chart_painted_m2=ranked,
                largest_five_painted_fraction=sum(ranked[:5])/total_paint if total_paint else 0.,
                pigment_fraction_above_axis_ratio=distortion,
                scope=f'CPU selected original atlas, {samples_per_face} area samples per face and 101 per shared edge; FP32 UVs. Not exhaustive raster proof, UE pixels or gameplay.')


def run(packets,profile,texture,output,baseline_definition=None,damage_manifest=None,samples_per_face=96):
    original=profile.read_bytes();cfg=json.loads(original)['values']
    options=dict(tile=cfg['damage_projection_tile'],rotation=tuple(cfg['damage_projection_rotation_'+s] for s in 'xyz'),
                 offset=tuple(cfg['damage_projection_offset_'+s] for s in 'xyz'),variation=cfg['damage_projection_variation'],
                 density=cfg.get('damage_surface_density',1),scar_scale=cfg.get('damage_surface_scar_scale',1))
    footprint=None
    if damage_manifest:
        from damage_footprint import load
        footprint=load(damage_manifest,cfg['damage_feather_start_percent']/100,cfg['damage_feather_percent']/100)
        options['footprint']=footprint
    results=[]
    for path in packets:
        result=coverage(path,texture,options,cfg['damage_feather_start_percent']/100,cfg['damage_feather_percent']/100,baseline_definition,samples_per_face)
        results.append(result)
        print(result['model'],result['layout_seconds'],result['stats'],
              'ink edges/cuts',result['painted_shared_edges'],result['painted_edge_disagreements'],flush=True)
    assert profile.read_bytes()==original
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x',encoding='utf8') as f:json.dump(dict(options={k:v for k,v in options.items() if k!='footprint'},footprint_digest=footprint.digest if footprint else None,profile_unchanged=True,results=results),f,indent=2)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('profile',type=Path);p.add_argument('texture',type=Path);p.add_argument('output',type=Path)
    p.add_argument('packets',type=Path,nargs='+')
    p.add_argument('--baseline-definition',type=Path)
    p.add_argument('--damage-manifest',type=Path)
    p.add_argument('--samples-per-face',type=int,default=96)
    run(**vars(p.parse_args()))
