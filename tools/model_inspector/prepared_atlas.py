"""Read the local gameplay selection without preparing or activating any assets."""
import hashlib
import json
import math
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
from PIL import Image

# Only trusted development code may supply the adapter. Never import from artwork.
ENGINE_ROOT = Path(__file__).resolve().parents[3]/'SFC-Modernize Engine'


def weights(stage):
    if not 0 <= stage <= 3:
        raise ValueError('Expected stage 0..3')
    base = int(stage)
    t = stage-base
    blend = t*t*(3-2*t)
    return [(level, w) for level,w in ((base-1,1-blend),(base,blend)) if level>=0 and w]


def check_codes(active, data):
    order = sorted(data['stamps'])
    cells = np.array([order.index(key) for key in data['ids']])
    first = np.asarray(data['metrics']['first'])
    if first.shape != cells.shape or not np.isin(first,[0,1,2]).all():
        raise ValueError('Missing or invalid first-hit schedule')
    code = active[:,2].astype(int)-17
    chart = (active[:,3].astype(int)-1)//3
    if (not len(code) or code.min()<0 or code.max()>=48*1024 or
            not np.array_equal(code%48,(cells+16*first)[chart])):
        raise ValueError('Atlas sheet cell, relief or scar age mismatch')


def resolve(path,variant=0,*,folder=None):
    adapter = str(ENGINE_ROOT/'tools/ue_wrapper')
    if adapter not in sys.path:
        sys.path.insert(0,adapter)
    import damage_selection as selection
    prep = selection.prep
    folder = folder or prep.BASE/'v2-library'
    doc = selection.selected(folder)
    count = doc.get('variants',1)
    if type(count)!=int or type(variant)!=int or not 0<=variant<count<=4:
        raise ValueError('Layout outside the prepared range')
    if not doc.get('relief') or not doc.get('planes'):
        raise ValueError('Select a prepared progressive pack with relief and sheets')
    profiles = prep.ROOT/'artifacts/ue-foundation/appearance/profiles'
    file = (profiles/doc['profile']).resolve()
    if file.parent != profiles.resolve() or file.suffix != '.json':
        raise ValueError('Invalid selection profile')
    profile = json.loads(file.read_bytes())
    model = Path(path).resolve()
    if not model.is_relative_to((selection.GAME/'Assets/Models').resolve()):
        raise ValueError('Open the matching MOD under the test copy Assets/Models')
    name = model.relative_to(selection.GAME.resolve()).as_posix().lower()
    raw = model.read_bytes()
    source = prep.lib.digest(raw)
    g = prep.mod.read(raw)[0]
    asset = SimpleNamespace(model=name,positions=g.points,corners=g.corners,polygons=g.polygons)
    data = selection.resolve(folder,asset,lod=0,family=0,variant=variant,source=source,
                             images=prep.artwork(selection.GAME),metres=prep.METRES_PER_UNIT,profile=profile)
    if not data or data['art']!='custom' or not data.get('metrics'):
        raise ValueError('No matching prepared atlas for '+name+' in '+doc['name']+'. Check model, layout and pack.')
    sha = prep.lib.checked(doc['planes'])
    with prep.lib.safe(folder/(sha+'.planes')).open('rb') as stream:
        pixels = stream.read(36*1024**2+1)
    if len(pixels)!=36*1024**2 or prep.lib.digest(pixels)!=sha or selection.selected(folder)!=doc:
        raise ValueError('Changed selection or invalid material sheets')
    tex = data['atlas']
    check_codes(tex[tex[...,3]>0],data)
    digest = hashlib.sha256(json.dumps([doc,profile,source,data['ids']],sort_keys=True).encode())
    digest.update(tex.tobytes())
    digest.update(data['corners'].tobytes())
    seconds = float(profile['values']['damage_transition_seconds'])
    if not math.isfinite(seconds) or seconds<0:
        raise ValueError('Invalid transition duration')
    info = dict(variant=variant,variants=count,name=doc['name'],key=digest.hexdigest(),source=source,planes=sha,
                layout=doc['index']['root'],pack=doc['pack'],profile=doc['profile'],
                seconds=seconds,ids=data['ids'],first=data['metrics']['first'])
    return info,data,np.frombuffer(pixels,np.uint8).reshape(3,3,1024,1024,4),g

def frames(g, corners, shape):
    # Convert gameplay's retained hull tangent frame to the inspector's UV frame.
    from damage_relief import orientations
    xyz = np.asarray(g.points)[[c[0] for c in g.corners]].reshape(-1,3,3)
    normals = np.array([c[1] for c in g.corners]).reshape(-1,3,3)
    orient = orientations(xyz,normals)
    result = np.zeros(shape,np.int32)
    for face in np.flatnonzero(corners[:,0,0]>=0):
        xy = corners[face]*shape[::-1]
        x,y = np.rint(xy.min(0)).astype(int)-2
        w,h = np.ceil(xy.max(0)-[x,y]-.001).astype(int)+2
        yy,xx = np.mgrid[y:y+h,x:x+w]
        bary = np.stack([xx+.5,yy+.5,np.ones_like(xx)],-1) @ np.linalg.inv(np.c_[xy,np.ones(3)])
        result[y:y+h,x:x+w] = orient(face,np.eye(3),xy,bary.reshape(-1,3)).reshape(h,w)
    return result


def _srgb_table():
    code = np.arange(256,dtype=np.float32)/255
    return np.where(code<=.04045,code/12.92,((code+.055)/1.055)**2.4)


SRGB_TO_LINEAR = _srgb_table()


def _encode_srgb(linear):
    return 255*np.where(linear<=.0031308,12.92*linear,1.055*linear**(1/2.4)-.055)


def material(tex, sheets, basis, stage):
    # Resolve at lookup texel centres. Interpolate premultiplied linear channels.
    out = np.zeros((*tex.shape[:2],11),np.uint8)
    out[:,:,8:] = (128,128,255)
    if stage==0:
        return out
    for start in range(0,len(tex),128):
        block = tex[start:start+128]
        mask = (block[...,3]>0) & (((block[...,2].astype(np.int32)-17)%48//16)<stage)
        if not mask.any():
            continue
        active = block[mask]
        code = active[:,2].astype(np.int32)-17
        first,cell = code%48//16,code%16
        frame = code//48
        local = basis[start:start+128][mask]
        angle = ((frame%512-local%512)*(2*np.pi/512)).astype('f')
        sn,cs = np.sin(angle),np.cos(angle)
        xy = np.clip(active[:,:2].astype('f')*(256/65535)-.5,0,255)
        x,y = xy.astype(int).T
        fx,fy = xy.T-[x,y]
        acc = np.zeros((len(active),11),np.float32)
        for level,weight in weights(stage):
            tier = np.maximum(0,level-first)
            p = np.zeros((len(active),3,4),np.float32)
            for dx,dy in ((0,0),(1,0),(0,1),(1,1)):
                u = cell%4*256+np.minimum(x+dx,255)
                v = cell//4*256+np.minimum(y+dy,255)
                factor = (fx if dx else 1-fx)*(fy if dy else 1-fy)
                # UE decodes only colour and emission RGB before filtering.
                # Alpha, packed height bytes, roughness and normals stay linear.
                tap = sheets[tier,:,v,u]
                values = tap.astype(np.float32)
                values[:,:2,:3] = SRGB_TO_LINEAR[tap[:,:2,:3]]
                p += values*factor[:,None,None]
            color,emission,detail = p.transpose(1,0,2)
            alpha = weight*(level>=first)[:,None]*color[:,3:4]/255
            depth = np.clip(1-(detail[:,3:4]*256+emission[:,3:4])/32768,0,1)
            a,b = np.clip((detail[:,[1,0]]-128)/127,-1,1).T
            b *= np.where(frame>=512,-1,1)
            acc[:,0:3] += alpha*color[:,2::-1]*(1-.22*depth)
            acc[:,3:4] += alpha
            acc[:,4:7] += alpha*emission[:,2::-1]
            acc[:,7:8] += alpha*detail[:,2:3]
            acc[:,8] += alpha[:,0]*(cs*a-sn*b)
            acc[:,9] += alpha[:,0]*(sn*a+cs*b)*np.where(local>=512,-1,1)
            acc[:,10] += alpha[:,0]*np.sqrt(np.maximum(1-a*a-b*b,1e-5))
        opacity = acc[:,3].copy()
        acc /= np.maximum(opacity[:,None],1e-8)
        acc[:,3] = opacity*255
        acc[:,0:3] = _encode_srgb(acc[:,0:3])
        acc[:,4:7] = _encode_srgb(acc[:,4:7])
        acc[:,8:] = 128+127*acc[:,8:]
        out[start:start+128][mask] = np.clip(np.rint(acc),0,255)
    return out


def add_atlas(scene,folder,request,save):
    info,data,sheets,g = resolve(request['model'],request['atlas'].get('variant',0))
    if info['key']!=request['atlas']['key'] or scene['source_packet_sha256']!=info['source']:
        raise ValueError('Prepared selection changed. Reload the atlas.')
    if not np.array_equal(g.points,scene['positions']) or not np.array_equal(
            [c[0] for c in g.corners],[c[0] for c in scene['corners']]):
        raise ValueError('Atlas geometry mismatch')
    tex,uv = data['atlas'],data['corners']
    stage = request['atlas']['stage']
    if type(stage) is not int or not 0 <= stage <= 3:
        raise ValueError('Expected Pristine, Light, Medium or Heavy')
    scene['inspector_stage'] = stage
    scene['damage_uv'] = uv.reshape(-1,2).tolist()
    scene['damage_mapping_policy'] = 'sfc.polygon-normal-projection.v1'
    scene['inspector'] = {}
    # Lossless low/high byte planes travel through the existing RGBA8 upload.
    # The UE adapter reverses rows. Material sheets arrive in BGRA order.
    for key,shift in [('AtlasLow',0),('AtlasHigh',8)]:
        pixels = (tex[::-1] >> shift).astype(np.uint8)
        scene['inspector'][key] = save(folder,Image.fromarray(pixels))
    for i,key in enumerate(('DamageTexture0','DamageEmissionTexture0','DamageRoughnessTexture0')):
        pixels = sheets[:,i].reshape(3072,1024,4)
        scene['inspector'][key] = save(folder,Image.fromarray(pixels[::-1][...,[2,1,0,3]]))


if __name__=='__main__':
    try:
        print(json.dumps(resolve(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 0)[0]))
    except Exception as error:
        sys.exit('Prepared atlas unavailable: '+str(error))
