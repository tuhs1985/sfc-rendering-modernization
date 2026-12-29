"""Original damage derivatives. The live renderer retains its BMP fallback."""
import enhancement_store as store
from asset_budget import DEFAULT_BUDGET
from damage_resources import PAIRS

ALPHA = ('damage_feather_start_percent', 'damage_feather_percent')
ROUGH = tuple('damage_roughness_'+name for name in ('dark','bright','red','green','blue'))


def request(name, sha, channel, values):
    keys = ALPHA if channel=='primary' else ROUGH if channel=='roughness' else ()
    return store.recipe('damage','assets/textures/'+name,sha,part=channel,
                        options={k:float(values[k]) for k in keys})


def references(snapshot, values):
    """Only pass recipe matches. UE checks both hashes on its original worker."""
    if snapshot is None or not values:
        return None
    channels={}
    for i,(primary,companion) in enumerate(PAIRS):
        for channel,name in (('primary',primary),('companion',companion),('roughness',primary)):
            try:
                r=request(name,'0'*64,channel,values)
                row=snapshot.entries.get(store.address(r))
                if not row:
                    continue
                r['source']=store.checked(row['recipe']['source'])
                if r!=row['recipe']:
                    continue
                w,h=row['info']['width'],row['info']['height']
                if type(w)!=int or type(h)!=int or min(w,h)<1 or w*h*4!=row['size']:
                    continue
                channels[f'{i}.{channel}']=dict(source=r['source'],sha=store.checked(row['sha']),
                    width=w,height=h,options=r['options'])
            except store.INVALID:
                continue
    if channels:
        return dict(schema='sfc.damage-prepared.v1',root=str(snapshot.library.root/'objects'),
                    channels=channels)


def roughness(rgb, values):
    """Encoded RGB reference for damage_roughness.h, including half-up rounding."""
    import numpy as np
    dark,bright,red,green,blue = (values[k] for k in ROUGH)
    a = rgb.astype(np.float64)
    hi, lo = a.max(2), a.min(2)
    gray = dark+(bright-dark)*(hi/255)
    r,g,b = (a-lo[...,None]).transpose(2,0,1)
    weights = r+g+b
    hue = np.divide(r*red+g*green+b*blue,weights,out=gray.copy(),where=weights>0)
    saturation = np.divide(hi-lo,hi,out=np.zeros_like(hi),where=hi>0)
    return np.floor(np.clip(gray+(hue-gray)*saturation,0,1)*255+.5).astype('u1')


def prepare(build, game, values, observed, check):
    import numpy as np
    from scene_bundle import texture
    from damage_footprint import alpha
    for pair in PAIRS:
        for index, name in enumerate(pair):
            check()
            path=store.local(game,'assets/textures/'+name)
            raw=store.read(path,DEFAULT_BUDGET.encoded_image_bytes)
            sha=observed[path]=store.digest(raw)
            bgra=None
            for channel in (('companion',) if index else ('primary','roughness')):
                r=request(name,sha,channel,values)
                if build.reuse(r):
                    continue
                if bgra is None:
                    desc,pixels=texture(raw,max_decoded_bytes=DEFAULT_BUDGET.decoded_image_bytes)
                    info=dict(width=desc['width'],height=desc['height'])
                    bgra=np.frombuffer(pixels,'u1').reshape(info['height'],info['width'],4)
                output=bgra.copy()
                rgb=bgra[:,:,2::-1]
                if channel=='primary':
                    output[:,:,3]=alpha(rgb,*(values[k]/100 for k in ALPHA))
                elif channel=='roughness':
                    output[:,:,:3]=roughness(rgb,values)[...,None]
                build.put(r,output.tobytes(),info)
