"""Independent CPU-source reference for bounded native cohort GPU samples."""
import copy,json,struct
from pathlib import Path
import numpy as np
from qualify_stream import reference,fnv

def definitions(folder):
    result={}
    for path in folder.glob('*.json'):
        data=json.loads(path.read_text(encoding='utf-8-sig'))
        if 'asset_reference' in data:
            asset=json.loads((folder/data['asset_reference']).read_text(encoding='utf-8-sig'))
            for name in ('positions','corners','indices','groups','images'):data[name]=asset[name]
            if 'ue_image_pack' in asset:
                if data['asset']['content']!=asset['asset']['content']:
                    raise ValueError('Packed asset identity mismatch')
                data['ue_image_pack']=asset['ue_image_pack']
        result[data['owner_epoch'],data['asset']['revision']]=data
    return result

def expected(raw,assets,folder,width,height):
    sequence,offered,frame,anchor,revision,count=struct.unpack_from('<QQ4I',raw)
    if len(raw)!=40+404*256 or not 0<count<=6 or fnv(raw[:-8])!=struct.unpack_from('<Q',raw,len(raw)-8)[0]:
        raise ValueError('Independent oracle source layout/checksum')
    colour=np.zeros((height,width,3),np.uint8);depth=np.full((height,width),np.inf)
    owner=np.zeros((height,width),np.uint32);stable=np.zeros((height,width),bool)
    for index in range(count):
        row=struct.unpack_from('<96I',raw,32+384*index)
        data=copy.deepcopy(assets[row[1],row[7]])
        if data['source_binding']['model']!=row[5] or data['source_binding']['source']!=row[6] or row[2]!=frame:
            raise ValueError('Independent oracle source/asset association')
        pose=dict(owner=row[1],revision=row[7],active=1)
        for offset,key in ((8,'model'),(49,'view'),(66,'projection')):
            values=struct.unpack('<16f',struct.pack('<16I',*row[offset:offset+16]))
            pose[key]=[list(values[n:n+4]) for n in range(0,16,4)]
        viewport=struct.unpack('<4f',struct.pack('<4I',*row[83:87]));pose['viewport']=list(viewport)
        data['frames']=[pose]
        rgb,covered,interior,z=reference(data,folder,include_depth=True)
        x,y,w,h=map(int,viewport)
        if x<0 or y<0 or x+w>width or y+h>height:raise ValueError('Independent oracle viewport')
        area=np.s_[y:y+h,x:x+w];take=covered&(z>=0)&(z<1)&(z<depth[area])
        colour[area][take]=rgb[take];depth[area][take]=z[take]
        owner[area][take]=row[1];stable[area][take]=interior[take]
    return dict(frame=frame,sequence=sequence,colour=colour,depth=depth,owner=owner,stable=stable)

def compare(sample,images,width,height):
    rgb=np.fromfile(str(images)+'-0.raw',np.uint8).reshape(height,width,4)[:,:,[2,1,0]]
    z=np.fromfile(str(images)+'-1.raw','<f4').reshape(height,width)
    ids=np.fromfile(str(images)+'-2.raw','<u4').reshape(height,width)
    mask=sample['stable'];n=int(mask.sum())
    if n<100:raise ValueError('Independent oracle insufficient source interiors')
    delta=np.abs(rgb.astype(np.int16)-sample['colour'].astype(np.int16)).max(-1)
    metrics=dict(pixels=n,colour=float(np.mean(delta[mask]<=3)),
        owner=float(np.mean(ids[mask]==sample['owner'][mask])),
        depth=float(np.mean(np.abs(z[mask]-sample['depth'][mask])<2e-6)))
    metrics['accepted']=metrics['colour']>=.97 and metrics['owner']>=.99 and metrics['depth']>=.99
    return metrics

def qualify(folder,definition_folder,width,height):
    folder=Path(folder);definition_folder=Path(definition_folder);assets=definitions(definition_folder)
    sources=[folder/f'{i}-source.bin' for i in (0,1)]
    samples=[expected(p.read_bytes(),assets,definition_folder,width,height) for p in sources]
    checks=[dict(frame=s['frame'],sequence=s['sequence'],**compare(s,folder/str(i),width,height)) for i,s in enumerate(samples)]
    if not all(s['accepted'] for s in checks):raise ValueError(f'Independent current-source pixels failed: {checks}')
    stale=compare(samples[1],folder/'0',width,height)
    if stale['accepted']:raise ValueError('Independent oracle did not reject stale previous pixels')
    result=dict(samples=checks,stale_previous_image=stale,stale_rejected=True)
    (folder/'independent-pixels.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result
