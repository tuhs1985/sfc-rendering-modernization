"""CPU original-triangle diagnostic renderer; never starts UE or SFC."""
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw
from qualify_wrap_mapping import OUT,textures,sample,qualify


def render(direction,size=640,isolated=False):
    source=json.loads((OUT/'fca-join.input.json').read_text());proxy=json.loads((OUT/'fca-join.proxy.json').read_text())
    raw=json.loads((OUT/'fca.input.json').read_text());c=qualify(source,proxy)
    f=json.loads((OUT/'crossing-field.json').read_text());atlas,cfg=textures()
    puv=np.asarray(f['proxy_uv']).reshape(-1,3,2);pr=np.asarray(f['proxy_regions']).reshape(-1,3)[:,0]
    suv=np.asarray(f['source_uv']).reshape(-1,3,2);sr=np.asarray(f['source_regions']).reshape(-1,3)[:,0]
    if isolated:raw=source
    triangles=np.asarray(raw['positions'])[np.asarray(raw['triangles'])]*source['metres_per_unit']
    skin=c.proxy_positions[c.proxy_triangles]*source['metres_per_unit']
    focus=skin[pr>=0].reshape(-1,3).mean(0)
    view=np.asarray(direction,dtype=float);view/=np.linalg.norm(view)
    up=np.array([1.,0,0]);up-=view*(up@view);up/=np.linalg.norm(up);right=np.cross(up,view)
    scale=size/130.;screen=np.stack(((triangles-focus)@right,(triangles-focus)@up),axis=-1)*scale+size/2
    screen[:,:,1]=size-screen[:,:,1];depth=(triangles-focus)@view
    img=np.full((3,size,size,3),16.,dtype=float);zbuffer=np.full((size,size),-np.inf)
    to_local={int(old):i for i,old in enumerate(source['original_face_ids'])}
    if isolated:to_local={i:i for i in range(len(source['triangles']))}
    cells={face:np.flatnonzero(c.source_face_ids==face) for face in range(len(c.source_triangles))}
    for face,xy in enumerate(screen):
        lo=np.maximum(0,np.floor(xy.min(0)).astype(int));hi=np.minimum(size-1,np.ceil(xy.max(0)).astype(int))
        if (lo>hi).any():continue
        matrix=(xy[1:]-xy[0]).T
        if abs(np.linalg.det(matrix))<1e-10:continue
        xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));pixels=np.stack((xx.ravel()+.5,yy.ravel()+.5),axis=1)
        q=(pixels-xy[0])@np.linalg.inv(matrix).T;bary=np.column_stack((1-q.sum(1),q))
        zz=bary@depth[face];keep=(bary.min(1)>=-1e-9)&(zz>zbuffer[yy.ravel(),xx.ravel()])
        if not keep.any():continue
        x,y=xx.ravel()[keep],yy.ravel()[keep];bary=bary[keep];zbuffer[y,x]=zz[keep]
        normal=np.cross(triangles[face,1]-triangles[face,0],triangles[face,2]-triangles[face,0]);normal/=max(np.linalg.norm(normal),1e-15)
        light=.45+.45*abs(normal@np.array([.2,.96,.2]));base=np.broadcast_to(np.array([145,150,158])*light,(len(x),3)).copy()
        rgb=np.broadcast_to(base,(3,len(x),3)).copy();local=to_local.get(face)
        if local is not None:
            values=np.zeros((len(x),atlas.shape[-1]));found=np.zeros(len(x),dtype=bool)
            for cell in cells[local]:
                weights=bary@c.inverse[cell];inside=(weights.min(1)>=-1e-8)&~found
                if not inside.any():continue
                values[inside]=sample(atlas,weights[inside]@puv[cell],pr[cell]);found|=inside
            rgba=values.reshape(-1,9,8)[:,2,:4]
            colour=rgba[:,:3]*255;alpha=rgba[:,3,None]
            rgb[1]=base*(1-alpha)+colour*alpha
            rgb[0]=rgb[1] if source['component_ids'][local]==0 else base
            approximate=sample(atlas,bary@suv[local],sr[local]).reshape(-1,9,8)[:,2,:4]
            rgb[2]=base*(1-approximate[:,3,None])+approximate[:,:3]*255*approximate[:,3,None]
        img[:,y,x]=rgb
    panels=[Image.fromarray(a.clip(0,255).astype('uint8')) for a in img]
    canvas=Image.new('RGB',(size*3,size+66),(24,24,24));draw=ImageDraw.Draw(canvas)
    for i,(panel,label) in enumerate(zip(panels,('Disconnected control','Wrap lookup on original triangles','Current corner approximation'))):
        canvas.paste(panel,(i*size,28));draw.text((i*size+10,8),label,fill='white')
    draw.text((10,size+38),'CPU diagnostic / original visible geometry / isolated FCA saucer-bridge join / not in-game shading',fill='white')
    return canvas

if __name__=='__main__':
    render((0,1,0)).save(OUT/'paint-top.png')
    render((.35,1,.4)).save(OUT/'paint-oblique.png')
    render((.35,1,.4),isolated=True).save(OUT/'paint-isolated-oblique.png')
    print('Saved original-mesh diagnostic comparisons')
