"""Private preview maps. Source indices and the separate damage UV channel stay intact."""
import math

import numpy as np
from PIL import Image, ImageColor


def studio_sky(angle,contrast=0):
    """Linear BGRA, six 16x16 D3D cube faces in UE world space. SFC up is -X."""
    y,x=(np.indices((16,16))+.5)/8-1
    w=np.ones_like(x)
    dirs=np.array([(w,-y,-x),(-w,-y,x),(x,w,y),(x,-w,-y),(x,-y,w),(-x,-y,-w)])
    dirs/=np.linalg.norm(dirs,axis=1,keepdims=True)
    az=math.radians(135+angle)
    up,east,north=dirs.transpose(1,0,2,3)
    height=-up
    facing=(east*math.cos(az)+north*math.sin(az))*.8+height*.6
    # Continuous horizon gradient and a broad neutral window, no point sources.
    varied=.035+.17*(height+1)/2+.78*np.maximum(facing,0)**3
    luminance=.25*(1-contrast)+contrast*varied
    pixels=np.full((6,16,16,4),255,np.uint8)
    pixels[...,:3]=np.rint(luminance[...,None]*255)
    return pixels.tobytes()


def studio_lights(values,view,points):
    # SFC world coordinates at the inspector's zero heading. Both rig paths
    # subsequently rotate the lights or the hull and camera as one.
    def azimuth(angle):
        return (angle+view.get('studio_angle',0)+180)%360-180

    angle=view.get('softness',12)
    traced=not view.get('contact_shadows') and angle>0
    values.update(gi_method='Lumen',lumen_ray_lighting_mode='Hit Lighting',reflection_method='None',
                  sky_enabled=True,sky_intensity=view.get('sky_strength',1.6),sky_r=1,sky_g=1,sky_b=1,
                  light0_enabled=False,light1_enabled=bool(view.get('spotlight')),
                  light0_raytraced_shadows=False,light1_raytraced_shadows=False)
    if not view.get('spotlight'):
        return
    values.update(light1_r=1,light1_g=1,light1_b=1,light1_specular=1,light1_diffuse=1)
    p=np.asarray(points,float)
    x,y,z=((p.min(0)+p.max(0))*.5).tolist()
    distance=max(float(np.linalg.norm(np.ptp(p,axis=0))),.001)
    az=azimuth(view.get('spot_angle',45))
    el=view.get('spot_elevation',55)
    a,b=map(math.radians,(az,el))
    # LocalLightFlux multiplies by centimetres-per-source squared. Lux uses
    # square metres, so cancel the extra 100^2 before the native conversion.
    flux=2*math.pi*(1-math.cos(math.radians(35)))*(distance/100)**2*view.get('spot_strength',3)
    if flux>1e6 or distance*3>1e6:
        raise ValueError('Hull exceeds studio spotlight range. Reduce strength or disable spotlight.')
    values.update(light1_type='Spot',light1_azimuth=az,light1_elevation=el,light1_shadows=True,
                  light1_raytraced_shadows=traced,light1_inner_cone=12,light1_outer_cone=35,
                  light1_source_radius=min(10000,distance*math.tan(math.radians(angle/2))),
                  light1_intensity=flux,light1_attenuation=3*distance,
                  light1_x=-x+distance*math.cos(a)*math.cos(b),
                  light1_y=z+distance*math.sin(a)*math.cos(b),light1_z=y+distance*math.sin(b))


def add_ground(scene,folder,save_image):
    # Append after stamp/atlas correspondence checks. The viewer never picks this plane.
    if len(scene['groups'])>=256:
        raise ValueError('No free material slot for the studio floor.')
    p=np.asarray(scene['positions'],float)
    x,_,z=(p.min(0)+p.max(0))*.5
    size=float(np.linalg.norm(np.ptp(p,axis=0)))
    y=p[:,1].min()-size*.035
    ground=[(x+i*size,y,z+j*size) for i,j in ((-6,-6),(6,-6),(6,6),(-6,6))]
    face=(0,1,2,0,2,3)
    first=len(scene['corners'])
    scene['positions']=list(scene['positions'])+ground
    scene['corners']=list(scene['corners'])+[(len(p)+i,(0,1,0),(.5,.5)) for i in face]
    if 'damage_uv' in scene:
        scene['damage_uv'].extend([[-1.,-1.]]*6)
    slot=next(i for i in range(256) if str(i) not in scene['images'])
    scene['groups'].append(dict(first_index=len(scene['indices']),index_count=6,group=slot,flags=1,
                                primary=dict(filename=str(slot))))
    scene['indices'].extend(range(first,first+6))
    scene['images'][str(slot)]=save_image(folder,Image.new('RGB',(1,1),'#73777D'))


def prepare(data, request, settings):
    view=request.get('inspection',{})
    mode=view.get('mode','textured')
    if mode=='textured':
        return {}
    clay=mode in ('clay','clay_wireframe')
    settings['values'].update(shading='Lit' if clay else 'Reference',roughness_map_enabled=False)
    if clay:
        values=settings['values']
        values.update(roughness=view['roughness'],metallic=0,
                      specular=.1 if view.get('preset','matte')=='matte' else .32)
        if view.get('lighting','studio')=='studio':
            studio_lights(values,view,data['points'])
        else:
            if view.get('ambient_occlusion'):
                values['gi_method']='None'
            if view.get('contact_shadows'):
                values.update(light0_raytraced_shadows=False,light1_raytraced_shadows=False)
    palette={e['id']:ImageColor.getrgb(e['colour']) for e in request.get('legend',[])}
    corners=data['corners']
    normals=np.array([c[1] for c in corners],float)
    if view['shading']=='faceted' and (clay or mode=='normals'):
        xyz=np.asarray(data['points'],float)[[c[0] for c in corners]].reshape(-1,3,3)
        # Same reversed MOD winding as Hull.Build.
        normals=np.repeat(np.cross(xyz[:,2]-xyz[:,0],xyz[:,1]-xyz[:,0]),3,axis=0)
    length=np.linalg.norm(normals,axis=1,keepdims=True)
    valid=np.isfinite(length)&(length>1e-10)
    normals=np.divide(normals,length,out=np.zeros_like(normals),where=valid)
    uv=np.asarray([c[2] for c in corners],float)
    images={}
    for slot,material in enumerate(data['materials']):
        if not material['faces'] or request.get('solo',-1) not in (-1,slot):
            continue
        faces=np.array([f for f,(s,_) in enumerate(data['polygons']) if s==slot])
        starts=np.array([data['polygons'][f][1] for f in faces])
        if mode=='clay':
            image=Image.new('RGB',(1,1),view['clay_colour'])
        elif mode=='material_id':
            image=Image.new('RGB',(1,1),palette[slot])
        elif mode=='clay_wireframe':
            y,x=np.indices((128,128))
            rgb=np.full((128,128,3),ImageColor.getrgb(view['clay_colour']),np.uint8)
            rgb[(y<=3)|(x<=3)|(x+y>=124)]=(22,35,45)
            image=Image.fromarray(rgb)
            uv.reshape(-1,3,2)[faces]=np.array([[1.5,126.5],[126.5,1.5],[1.5,1.5]])/128
        elif mode in ('normals','break_pieces'):
            # An 8x8 tile per face interpolates the three model-space corner colours.
            side=math.ceil(math.sqrt(len(faces)))
            rgb=np.zeros((side*8,side*8,3),np.uint8)
            v,u=(np.indices((8,8))[...,None]-1)/5
            for j,(face,start) in enumerate(zip(faces,starts)):
                y,x=divmod(j,side)
                tile=rgb[y*8:y*8+8,x*8:x*8+8]
                if mode=='break_pieces':
                    tile[:]=palette[data['piece_ids'][face]]
                else:
                    cols=np.rint(127.5*(1+normals[start:start+3]))
                    cols[~valid[start:start+3,0]]=(255,0,255)
                    c,b,a=cols
                    tile[:]=np.clip(np.rint(a+(b-a)*u+(c-a)*v),0,255)
                uv[start:start+3]=(np.array([[1.5,6.5],[6.5,1.5],[1.5,1.5]])+[8*x,8*y])/(side*8)
            image=Image.fromarray(rgb)
        else:
            raise ValueError('Unsupported inspection mode')
        images[slot]=image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    data['corners']=[(c[0],n,t) for c,n,t in zip(corners,normals.tolist(),uv.tolist())]
    return images
