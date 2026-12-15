"""CPU-only image of a local surface scar. Not UE/native or gameplay evidence."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from types import SimpleNamespace

from damage_surface_spike import Surface, reconcile


def inspect(scene, textures, output, *, seed=4007, radius=35., tile=100., layout=False,
            view=(.8,1.,.7)):
    data = json.loads(scene.read_text())
    surface = Surface.from_scene(data, 305/15.897722721099854)
    stamp = surface.unfold(seed, radius*1.15)
    stamp.uv={f:tuple(tuple(.5+1.15*(x-.5) for x in p) for p in uv)
              for f,uv in stamp.uv.items()}
    fitted = reconcile(surface,stamp,fit_gradients=True)
    points = np.array(data['positions'])*305/15.897722721099854
    faces = np.array([[data['corners'][i][0] for i in data['indices'][j:j+3]]
                      for j in range(0,len(data['indices']),3)])
    center = points[faces[seed]].mean(0)
    positions = points[faces]
    regions=None
    if layout:
        field=data['ue_surface_damage']
        corner_uv=np.array(field['uv']);corner_regions=np.array(field['regions'])
        indices=np.array(data['indices']).reshape(-1,3)
        fitted=SimpleNamespace(uv={i:corner_uv[row] for i,row in enumerate(indices)})
        regions=corner_regions[indices[:,0]]
        center=(points.min(0)+points.max(0))/2
        radius=np.linalg.norm(points.max(0)-points.min(0))/2.3
    # Fixed synthetic camera, never described as a captured game view.
    view = np.array(view,dtype=float); view /= np.linalg.norm(view)
    right = np.cross([0,1,0],view); right /= np.linalg.norm(right)
    up = np.cross(view,right)
    xy = np.stack(((positions-center)@right,(positions-center)@up),-1)
    size = 800
    pixels = xy * (size/(radius*2.8)) + size/2
    pixels[:,:,1] = size-pixels[:,:,1]
    depth = (positions-center)@view
    zbuffer = np.full((size,size), -np.inf)
    image = np.full((size,size,3),24.,float)
    rgb = np.array(Image.open(textures/'heavy damage.bmp').convert('RGB'))/255.
    height,width = rgb.shape[:2]
    yy,xx=np.indices((height,width))
    # Original right-hand scar. Keep other scars outside this patch.
    support = (xx+yy>=135)&(xx-yy>=-13)
    brightness=rgb.max(2)
    alpha=np.clip((brightness-.01)/.06,0,1)
    alpha=(alpha*alpha*(3-2*alpha))*(1 if layout else support)
    def sample(array, uv):
        x=uv[:,0]; y=uv[:,1]
        x0=np.floor(x).astype(int);y0=np.floor(y).astype(int)
        fx=x-x0;fy=y-y0
        result=np.zeros((len(uv),)+array.shape[2:])
        for a,b in ((0,0),(1,0),(0,1),(1,1)):
            weight=(fx if a else 1-fx)*(fy if b else 1-fy)
            if array.ndim==3:weight=weight[:,None]
            result+=array[np.clip(y0+b,0,height-1),np.clip(x0+a,0,width-1)]*weight
        return result
    for face,(p,d) in enumerate(zip(pixels,depth)):
        low=np.maximum(p.min(0).astype(int),0)
        high=np.minimum(np.ceil(p.max(0)).astype(int),size-1)
        if np.any(high<low):continue
        e=np.column_stack((p[1]-p[0],p[2]-p[0]))
        if abs(np.linalg.det(e))<1e-10:continue
        y,x=np.mgrid[low[1]:high[1]+1,low[0]:high[0]+1]
        q=np.stack((x.ravel()+.5,y.ravel()+.5),1)
        b=(q-p[0])@np.linalg.inv(e).T
        bary=np.c_[1-b.sum(1),b]
        good=(bary>=0).all(1)
        x=x.ravel()[good];y=y.ravel()[good];bary=bary[good]
        z=bary@d;good=z>zbuffer[y,x]
        x=x[good];y=y[good];bary=bary[good];z=z[good]
        if not len(x):continue
        normal=np.cross(positions[face,1]-positions[face,0],positions[face,2]-positions[face,0])
        normal/=max(np.linalg.norm(normal),1e-20)
        light=.45+.55*abs(normal@view)
        colour=np.full((len(x),3),.65*light)
        if face in fitted.uv:
            uv=bary@np.array(fitted.uv[face])
            source=uv*[width,height]-.5 if layout else (uv-.5)*(2*radius)/(tile/width)+[194,131]
            a=sample(alpha,source)
            if layout:
                selected=np.where(source[:,0]+source[:,1]<135,0,np.where(source[:,0]-source[:,1]<-13,1,2))
                a*=((regions[face]>=0)&(selected==regions[face])&(uv>=0).all(1)&(uv<=1).all(1))
            else:
                a*=((source[:,0]>=0)&(source[:,0]<width)&(source[:,1]>=0)&(source[:,1]<height)&(((uv-.5)**2).sum(1)<.25))
            damage=sample(rgb,source)*light
            colour=colour*(1-a[:,None])+damage*a[:,None]
        image[y,x]=255*colour
        zbuffer[y,x]=z
    output.mkdir(parents=True,exist_ok=True)
    Image.fromarray(image.clip(0,255).astype('uint8')).save(output/'surface-preview.png')
    report=dict(scope='CPU synthetic orthographic inspection, diffuse only; no UE or gameplay qualification',
                saved_layout=layout,view=view.tolist(),
                seed=seed,radius_m=radius,tile_m=tile,faces=len(stamp.uv),
                continuous=stamp.continuous,cuts=len(stamp.cuts),boundaries=len(stamp.boundaries),
                ambiguous=len(stamp.ambiguous),max_length_error_m=stamp.max_length_error_m,
                fitted_edge_ratio=None if layout else fitted.edge_ratio,fitted_area_ratio=None if layout else fitted.area_ratio,
                fitted_flipped=None if layout else len(fitted.flipped_or_collapsed),fitted_uncovered=None if layout else len(fitted.uncovered),
                note='continuous above refers to exact unfolding; fitted shared vertices have continuous UV but introduce measured distortion')
    if layout:
        report.update(faces=len(fitted.uv),continuous=None,cuts=None,boundaries=None,
                      ambiguous=None,max_length_error_m=None,
                      note='Published layout reconstruction only. Topology and deformation are qualified separately; these are not metrics of the single seed patch.')
    (output/'preview.json').write_text(json.dumps(report,indent=2))
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for field in ('scene','textures','output'):p.add_argument(field,type=Path)
    p.add_argument('--seed',type=int,default=4007)
    p.add_argument('--radius',type=float,default=35.)
    p.add_argument('--tile',type=float,default=100.)
    p.add_argument('--layout',action='store_true')
    p.add_argument('--view',nargs=3,type=float,default=(.8,1.,.7))
    print(inspect(**vars(p.parse_args())))
