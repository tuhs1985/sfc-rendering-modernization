"""Replay the WORK-001 breakup with the recorded child transforms and current UE materials."""
import itertools
import json
from pathlib import Path
import re
import struct
import sys
import tempfile
from types import SimpleNamespace

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
import render_world as render
import world_replay as world
import world_scenery as scenery
import review_surface_routes as surfaces
import break_preload
import prepared_break
import stage_world
from runtime_context import CONTEXT
from source_reader import SourceReader
from world_replay import require, sha

C=world.contact
FRAMES=(4533,4534,4535,4540,4590,4655,4789,4790)
BRK='25751e698c1da8b89780cf954756ae88845e68808b96f1e67e88d439cad3c924'


def compile_pieces(files):
    path=scenery.MODELS/'kff/kff_brk.mod'
    require(path.resolve()==path and sha(path)==BRK,'Unexpected KFF breakup file')
    raw=path.read_bytes()
    child,labels=prepared_break.decode(raw,0)
    key=scenery.origins.geometry_key(b''.join(struct.pack('<3f',*p) for p in child.points),len(labels))
    pieces=[]
    first=0
    for label,group in itertools.groupby(labels):
        count=len(tuple(group))
        require(label==len(pieces),'Disordered BRK face groups')
        pieces.append(dict(first=first,count=count))
        first+=count
    owners={}
    events=C.primary.storage.load(C.primary.Snapshot(files),'model-draws')
    seen=0
    for row in scenery.review_models.ROW.iter_unpack(events):
        if row[3]!=5:
            continue
        n,m,parent,index,start,total,fingerprint,epoch=scenery.review_models.provenance(row[-1],row[4],5)
        require(key==(n,m,fingerprint) and parent==1 and total==len(pieces)==5 and
                pieces[index]==dict(first=start,count=row[4]) and 0<epoch<2**31 and
                owners.setdefault(epoch,index)==index,'Unmatched geometry, parent, or piece range')
        seen+=1
    require(seen==1285 and len(owners)==5 and set(owners.values())==set(range(5)),
            'Missing or duplicated piece identity')
    return owners,json.loads(break_preload.compile_mesh(raw,0,child,pieces))


def merge(primary,children,owners):
    draws=list(primary)
    for child,parent,index,ordinal,pose in children:
        require(parent==1 and owners.get(child)==index and ordinal>0,'Unverified child')
        owner=0x80000000|child
        draws.append(dict(owner=owner,revision=owner,ordinal=ordinal,
                          model=world.matrix(C.primary.dv.model(pose)),child=child,piece=index))
    require(len({d['owner'] for d in draws})==len({d['ordinal'] for d in draws})==len(draws)
            and not (children and any(p['owner']==1 for p in primary)),'Ambiguous child or duplicate parent')
    return sorted(draws,key=lambda d:d['ordinal'])


def timeline(files,owners):
    route=json.loads(files['layer-route.json'])
    offers=C.recording.read_offers(files['zoom-poses.bin'],json.loads(files['zoom-poses.json']))
    timing=list(C.recording.timing.ROW.iter_unpack(files['image-timing.bin']))
    # WORK-001 is the separate one-mission observation.
    fleet=C.primary.Primary(files,route['pid'],route['hz'],{},route,timing,offers)
    require([k for k,v in fleet.views.items() if v['pieces']]==list(range(4534,4791)),
            'Unexpected breakup interval')
    views=[]
    for k in range(4533,4791):
        row=fleet.views[k]
        require(row['native_interval'] and row['pose'] and row['pieces']==(0 if k==4533 else 5),
                'Unobserved camera or fragment')
        # Reuse the primary checks, then merge the separately witnessed children.
        sample=world.samples(fleet,[k])[0]
        v=world.select([sample],4790,{1:1,2:2},expected_pieces=0 if k==4533 else 5)[0]
        children=[C.primary.PIECE.unpack_from(fleet.pieces,row['piece_byte']+j*C.primary.PIECE.size)
                  for j in range(row['pieces'])]
        v['draws']=merge(v['draws'],children,owners)
        if k in FRAMES:
            views.append(v)
    return route,views


def definitions(folder,files,route,owners,compiled,views):
    session=json.loads(files['manifest.json'])['source_session']
    reader=SourceReader(SimpleNamespace(name=session,retain_assets=False,break_models=False),
                        CONTEXT.game_root,route['pid'])
    assets={}
    try:
        run=world.RUN.parent/'20270101-181415-254161-in-game'
        parents={}
        for epoch,pins in surfaces.ASSETS.items():
            prefix=run/'gate'/f'LIVE-SCENE-001-asset-{epoch}'
            parts=[prefix.with_suffix('.'+ext) for ext in ('bin','json')]
            require(all(p.resolve()==p and sha(p)==pin for p,pin in zip(parts,pins,strict=True)),
                    'Unverified hull packet')
            _,mesh,asset=reader._prepare_transfer(epoch,*(p.read_bytes() for p in parts))
            require(mesh['header'][5]==route['thread'] and asset.content==world.CONTENTS[epoch-1],
                    'Changed ship revision')
            reader._admit_prepared(epoch,mesh,asset)
            parents[epoch]=asset
        for name in world.publish(folder,reader,{1:1,2:2},route,session,views):
            doc=json.loads((folder/name).read_bytes())
            assets[doc['owner_epoch']]=doc
        parent=assets[1]
        meta={k:parent[k] for k in ('proof_schema','session','asset','source_binding','source_scope')}
        generated=list(break_preload.definitions(compiled,parent,parents[1],meta))
        require(len(generated)==5,'Missing warm definition')
        for child,index in owners.items():
            owner=0x80000000|child
            content,data=generated[index]
            data.update(owner_epoch=owner,source_packet='local:kff_brk.mod',source_packet_sha256=BRK,
                        fragment=dict(schema='sfc.break.piece.v1',parent_owner_epoch=1,owner_epoch=owner,
                                      index=index,piece_count=5,visual_epoch=child),
                        frames=[world.frame_for(v,d) for v in views for d in v['draws'] if d['owner']==owner])
            data['asset']['revision']=owner
            name=folder/(content+'-piece.json')
            with name.open('x',encoding='utf8') as f:
                json.dump(data,f,separators=(',',':'),allow_nan=False)
            assets[owner]=data
        return assets
    finally:
        reader.close()

def project(asset,view,draw):
    # A BRK uses its parent's entire point buffer. Only referenced corners
    # determine this piece's screen extent. Other pieces may hide some of it.
    points=[asset['positions'][asset['corners'][i][0]] for i in asset['indices']]
    return render.project(dict(positions=points),view,draw)


def check(v,assets,planes,pixels):
    depth,rows=(np.frombuffer(p,'<f4').reshape(2160,3840) for p in planes[1:])
    x,y,w,h=v['viewport']
    p=v['projection'][2]
    with np.errstate(divide='ignore',invalid='ignore'):
        z=-p[2]+np.float32(p[3]*30500./15.897722721099854)/depth
    valid=np.isfinite(depth)&(depth>0)&(z>=0)&(z<1)
    valid[h*2:]=False
    valid[:,w*2:]=False
    image=np.frombuffer(pixels,'<u4').reshape(1080,1920)
    active=(image&0xffffff)!=0
    remaining=active.copy()
    results=[]
    require(np.isin(rows[valid],range(len(v['draws']))).all(),'Invalid cohort row')
    for index,d in enumerate(v['draws']):
        lo,hi=project(assets[d['owner']],v,d)
        covered=valid&(rows==index)
        yy,xx=np.nonzero(covered)
        item=dict(owner=d['owner'],piece=d.get('piece'),ordinal=d['ordinal'],samples=len(xx))
        if len(xx):
            actual=np.r_[xx.min(),yy.min(),xx.max()+1,yy.max()+1]
            require(np.all(actual[:2]>=lo[:2]-2) and np.all(actual[2:]<=hi[:2]+2) and
                    depth[covered].min()>=lo[2]-2 and depth[covered].max()<=hi[2]+2,
                    f"Pose/owner mismatch at frame {v['frame']} row {index}")
            item.update(box=actual.tolist(),lit=int(active[y+yy//2,x+xx//2].sum()))
            l,t,r,b=actual
            remaining[max(y,y+t//2-1):min(y+h,y+(b+1)//2+1),
                      max(x,x+l//2-1):min(x+w,x+(r+1)//2+1)]=False
        results.append(item)
    require(not remaining.any(),'Unexpected resolved colour outside cohort')
    return results


def isolate(temp,folder,asset,views):
    """Re-render the nearly hidden piece alone. Compare the same sample locations."""
    owner=asset['owner_epoch']
    out=folder/'isolated'
    out.mkdir()
    subset=[]
    for v in views:
        draws=[d for d in v['draws'] if d['owner']==owner]
        if draws:
            subset.append(dict(v,draws=draws))
    require(len(subset)==7 and all(len(v['draws'])==1 for v in subset),'Missing isolated pose')
    frames=[world.frame_for(v,v['draws'][0]) for v in subset]
    inputs=temp/'isolated'
    inputs.mkdir()
    pack=asset['ue_image_pack']['parent_content']+'.sfcimg'
    require(pack==world.CONTENTS[0]+'.sfcimg','Unexpected parent texture pack')
    import shutil
    shutil.copyfile(temp/'definitions'/pack,inputs/pack)
    with (inputs/'piece.json').open('x',encoding='utf8') as f:
        json.dump(dict(asset,frames=frames),f,separators=(',',':'),allow_nan=False)
    code=render.launch(inputs,out)
    render.outcome(code,{p.name for p in out.iterdir()},subset)
    results=[]
    for v in subset:
        stem=f"scene-{v['scene']}"
        render.receipt(v,(out/(stem+'.txt')).read_text(encoding='utf8'),0)
        def plane(directory,kind):
            return np.frombuffer(render.unpack((directory/f'{stem}.{kind}.z').read_bytes()),'<f4').reshape(2160,3840)
        alone=plane(out,'depth')
        full=plane(folder/'planes','depth')
        ids=plane(folder/'planes','ids')
        original=next(t for t in views if t['frame']==v['frame'])
        index=next(i for i,d in enumerate(original['draws']) if d['owner']==owner)
        result=depth_test(v,alone,full,ids,index)
        results.append(dict(frame=v['frame'],piece=v['draws'][0]['piece'],**result))
    return results


def depth_test(v,alone,full,ids,index):
    _,_,w,h=v['viewport']
    p=v['projection'][2]
    def active(d):
        with np.errstate(divide='ignore',invalid='ignore'):
            z=-p[2]+np.float32(p[3]*30500./15.897722721099854)/d
        hit=np.isfinite(d)&(d>0)&(z>=0)&(z<1)
        hit[h*2:]=False
        hit[:,w*2:]=False
        return hit
    mask=active(alone)
    front=active(full)
    visible=front&(ids==index)
    lost=mask&~visible
    require(mask.any(),'Isolated piece did not render')
    return dict(isolated=int(mask.sum()),visible=int(visible.sum()),hidden=int(lost.sum()),
                nearer=int((lost&front&(full<alone)).sum()),
                ties=int((lost&front&(full==alone)).sum()),
                holes=int((mask&~front).sum()),
                extra=int((visible&~mask).sum()),
                farther=int((lost&front&(full>alone)).sum()),
                changed=int((visible&mask&(full!=alone)).sum()))


def run(name):
    require(re.fullmatch('break-[0-9]{3}',name),'Usage: world_break.py break-NNN')
    folder=world.LAB/name
    require(folder.resolve()==folder and not folder.exists(),'Use a new lab folder')
    world.preflight(680*1024**2)
    host=stage_world.verify()
    helper=sha(render.RESOLVE)
    recording,files=C.catalog.snapshot('work-001')
    require(recording.name=='20270101-181415-254161-in-game','Changed WORK identity')
    owners,compiled=compile_pieces(files)
    route,views=timeline(files,owners)
    folder.mkdir()
    out=folder/'planes'
    out.mkdir()
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        defs=Path(tmp)/'definitions'
        assets=definitions(defs,files,route,owners,compiled,views)
        inventory=render.inventory_files(defs)
        code=render.launch(defs,out)
        render.outcome(code,{p.name for p in out.iterdir()},views)
        require(inventory==render.inventory_files(defs),'Changed fragment inputs')
        control=isolate(Path(tmp),folder,assets[next(0x80000000|k for k,i in owners.items() if i==3)],views)
        for item in control:
            print('occlusion',item)
            require(item['nearer']==item['hidden'] and not (item['extra'] or item['changed']),
                    'Unexplained missing or displaced fragment depth')
    reports=[]
    with render.geometry(assets) as header:
        for v in views:
            stem=f"scene-{v['scene']}"
            attempts=render.receipt(v,(out/(stem+'.txt')).read_text(encoding='utf8'),0)
            planes=[render.unpack((out/f'{stem}.{k}.z').read_bytes()) for k in ('bgra','depth','ids')]
            pixels=render.resolve(header,assets,v,planes)
            image=folder/f"frame-{v['frame']}.png"
            Image.frombytes('RGB',(1920,1080),pixels,'raw','BGRX').save(image)
            items=check(v,assets,planes,pixels)
            reports.append(dict(frame=v['frame'],scene=v['scene'],attempts=attempts,owners=items,image=sha(image)))
            print(v['frame'],[(s['piece'],s['samples'],s.get('lit')) for s in items])
    require(stage_world.verify()==host and sha(render.RESOLVE)==helper and sha(world.PROFILE)==world.PROFILE_SHA,
            'Break control changed')
    world.preflight()
    with (folder/'results.json').open('x',encoding='utf8') as f:
        json.dump(dict(run=recording.name,digest=recording.digest,inputs=inventory,host=host,resolve=helper,
                       brk=BRK,owners=owners,damage=None,lights=None,results=reports,occlusion=control),f,indent=2)


if __name__=='__main__':
    run(sys.argv[1] if len(sys.argv)==2 else '')
