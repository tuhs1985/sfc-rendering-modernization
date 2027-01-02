"""Reconstruct the extra model submissions in the closed CONTACT-003 battle.

These are scene-local links for replay only. An independently observed caller
does not repair a missing native list proof or authorize dropping a draw.
"""
from collections import Counter, defaultdict
import hashlib
import json
import shutil
import struct
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import world_session as session
from world_session import C,commands,scenery,world,sky,require
import world_ordnance
import draw_visibility as d

RUN='20270102-170546-584746-in-game'
SOURCE='1ff3ed0f27f0cbf40c0df237d32db7eb97a1673907c009615b5417e0e729146e'
MODELS={'missile.mod':(1,30,world_ordnance.MODEL),
        'xmn.mod':(2,198,'a326da3e412f8e45c1d1b26d075cb694274e0be331c62085f2271c79559139e4'),
        'xwp.mod':(2,8,'43e86e680ecf9286da65a68a959c77c3029d6322413b10ad3ba1b3178fa9e34e')}
# Slots identify occurrences inside one pose. They do not follow a physical object.
SLOTS={'missile.mod':(5,),'xmn.mod':(7,8),'xwp.mod':(9,10)}
WAYPOINTS='xwp.mod'


class Contact(commands.Samples):
    """Extend the read-only observer review without changing its classifications."""
    def __init__(self):
        super().__init__()
        self.lists={}
        self.accepted=defaultdict(list)
        self.binding=None
        self.families=Counter()
        self.scenes=defaultdict(set)
        self.sources={}

    def incoming(self,seq,name,a):
        super().incoming(seq,name,a)
        if name=='placed':
            key=seq,a[0]
            require(key not in self.lists and a[1]==1,'Ambiguous list occurrence')
            self.lists[key]=tuple(a[2:])
        elif name=='accepted':
            if a[6]&256:
                key=seq,a[0]
                require(key in self.lists and a[3]>0,'No recorded list for this range')
                if not self.lists[key][1] and self.lists[key][0]!=d.ALTERNATE:
                    self.accepted[key].append(a[3])
            elif a[7] in commands.TAGS:
                kind=commands.TAGS[a[7]]
                self.families[kind]+=1
                self.scenes[kind].add(seq)
        elif name=='image' or (name=='retire' and a[0]==30):
            self.binding=None
        elif name=='texture':
            self.binding=a
        elif name=='world_draw' and self.pending:
            require(self.binding and self.binding[0]==self.draw[5] and
                    self.binding[1]==self.applied[4],'Changed effect binding')
            # Object birth and upload attempt. Neither proves the sampled bytes.
            self.pending['binding']=tuple(self.binding[6:])
            kind=self.pending['kind']
            require(self.sources.setdefault(kind,self.pending['binding'])==self.pending['binding'],
                    'Mixed texture identities for sampled family')


def match(t,placement,ranges,earlier):
    require(t.kind==d.PRIMARY and t.owner and t.revision and t.outcome==1 and not t.flags
            and d.model(t.pose) and placement[0]==d.PRIMARY,'Invalid ship evidence')
    _,owner,revision,piece,first,end=placement
    if owner:
        require((owner,revision)==(t.owner,t.revision) and not piece and first<end and not earlier,
                'Unexplained linked list or identity mismatch')
        return 'native_link'
    require(placement[1:]==(0,)*5 and earlier in ('xmn.mod','xwp.mod') and
            ranges and all(n>0 and n%3==0 for n in ranges),'Unexplained missing primary link')
    return earlier


def index(folder,review):
    require(folder.name==RUN and world.sha(folder/'source-ops.z')==SOURCE,
            'Re-qualify alternate models and bindings for a different recording')
    samples={}
    for row in scenery.review_models.ROW.iter_unpack(C.storage.load(folder,'model-draws')):
        seq,frame,ordinal,route,faces,flags,tick,packed,name=row
        if route==4:
            continue
        kind=name.rstrip(b'\0').decode('ascii').lower()
        require((seq,ordinal) not in samples and kind in MODELS and
                MODELS[kind][:2]==(route,faces) and flags==63 and d.model(packed),'Invalid tactical model')
        samples[seq,ordinal]=kind,row
    counts=Counter()
    reasons=Counter()
    unresolved=set()
    seen=set()
    models=defaultdict(list)
    earlier=None
    extra=False
    scene=0
    for event in d.DETAIL.iter_unpack(C.storage.load(folder,'owner-draws')):
        t=d.Event(*event)
        if t.kind==d.ROSTER:
            continue
        if t.kind==d.SEAL:
            require(t.flags==(130 if extra else 0) and (not scene or scene==t.scene),'Unexpected scene issue')
            scene=0
            earlier=None
            extra=False
            continue
        scene=scene or t.scene
        key=t.scene,t.ordinal
        require(t.scene==scene and key not in seen and key in review.lists and
                review.lists[key][0]==t.kind,'Changed scene or ordinal')
        seen.add(key)
        if t.kind==d.ALTERNATE:
            counts['sky']+=1
            continue
        spans=review.accepted.get(key,())
        if t.kind==d.PRIMARY:
            reason=match(t,review.lists[key],spans,earlier)
            reasons[reason]+=1
            if reason!='native_link':
                counts['recovered_for_replay']+=1
                counts['unlinked_ranges']+=len(spans)
                counts[f'owner_{t.owner}']+=1
                unresolved.add(scene)
        else:
            require(t.kind==d.UNRESOLVED and key in samples and not t.owner and not t.revision and
                    t.outcome==3 and review.lists[key][1:]==(0,)*5 and spans and
                    all(n%3==0 for n in spans),'Unknown extra submission')
            kind,row=samples.pop(key)
            require(t.frame==row[1] and t.tick==row[6],'Different model clock')
            earlier=kind
            extra=True
            models[t.frame].append((kind,row))
            counts[kind]+=1
    require(not samples and not scene and seen==review.lists.keys(),'Unmatched journal entries')
    counts['affected_scenes']=len(unresolved)
    return models,dict(counts=counts,primary=reasons,primitives=review.families,
                       primitive_scenes={k:len(v) for k,v in review.scenes.items()},
                       bindings=review.sources,native_list_proof=False,suppression_allowed=False)

def add(view,draws,camera):
    x,y,w,h=view['viewport']
    expected=tuple(sum(view['view']+view['projection'],[])+[x,y,w,h,w/2,h/2])
    require(camera==expected and view['mission']==1,'Different camera or mission')
    counts=Counter()
    excluded=[]
    staged=view['draws'].copy()
    for kind,row in draws:
        require(row[:2]==(view['scene'],view['frame']) and row[3:6]==(*MODELS[kind][:2],63)
                and row[-1].rstrip(b'\0').decode('ascii').lower()==kind,'Different model key')
        pose=d.model(row[-2])
        require(pose and row[2]>1,'Invalid supplemental pose')
        require(counts[kind]<len(SLOTS[kind]),'Unexpected concurrent models')
        slot=SLOTS[kind][counts[kind]]
        counts[kind]+=1
        staged.append(dict(owner=slot,revision=slot,ordinal=row[2],model=world.matrix(pose),role=kind))
    require(len(staged)==len({s['owner'] for s in staged}) and
            len(staged)+len(excluded)==len({s['ordinal'] for s in staged+excluded}),'Conflicting placement')
    view['draws']=sorted(staged,key=lambda p:p['ordinal'])
    return excluded


def material_colours(table):
    """The MOD reader consumes RGBA bytes for solid colours. Lighting is unverified."""
    require(len(table)==84,'Unexpected waypoint material table')
    rgba=[]
    for flags,r,g,b,a,*tail in struct.iter_unpack('<I4B5I',table):
        require(flags==4 and a==255 and not any(tail),'Unknown or non-solid colour')
        rgba.append((r,g,b,a))
    return rgba


def auxiliary(defs,session_name,views,kind):
    solid=kind==WAYPOINTS
    require(solid or kind=='xmn.mod','Unexpected supplemental asset')
    model_hash=MODELS[kind][2]
    paths=list(scenery.MODELS.rglob(kind))
    require(len(paths)==1 and paths[0].resolve()==paths[0] and world.sha(paths[0])==model_hash,
            'Changed or ambiguous auxiliary model')
    path=paths[0]
    mesh=scenery.materials.inspect(path)
    colours=material_colours(scenery.materials.tables(path.read_bytes())[0]) if solid else None
    require(world.sha(path)==model_hash and len(mesh['polygons'])==MODELS[kind][1] and
            [g['faces'] for g in mesh['materials']]==([4,2,2] if solid else [60,84,54]),
            'Changed auxiliary geometry')
    pack=bytearray()
    groups,indices,images,secondary,offsets=[],[],{},{},{}
    for i,g in enumerate(mesh['materials']):
        first=len(indices)
        for group,start in mesh['polygons']:
            if group==i:
                indices.extend(range(start,start+3))
        require(len(indices)==first+3*g['faces'],'Wrong material section')
        material=dict(group=i,flags=g['flags'],first_index=first,index_count=len(indices)-first)
        if solid:
            require(g['flags']==4 and not g['diffuse'] and not g['illumination'],'Expected solid')
            r,gc,b,a=colours[i]
            base=bytes((b,gc,r,a))
            sha=hashlib.sha256(base).hexdigest()
            primary=f'xwp-solid-{i}'
            pimage=dict(width=1,height=1,file=sha+'.bgra',sha256=sha,original_sha256=model_hash)
            resources=[(primary,images,pimage,base)]
        else:
            require(g['flags']==35,'Unexpected mine material')
            primary,pimage,base=sky.texture(path.parent,g['diffuse'])
            light,limage,emit=sky.texture(path.parent,g['illumination'])
            resources=[(primary,images,pimage,base),(light,secondary,limage,emit)]
            material.update(secondary_filename=light,secondary_sha256=limage['original_sha256'],
                            ue_emission_image=light)
        for name,table,img,buf in resources:
            table[name]=img
            if img['file'] not in offsets:
                offsets[img['file']]=len(pack)
                pack.extend(buf)
        material['primary']=dict(filename=primary)
        groups.append(material)
    content=hashlib.sha256(bytes.fromhex(model_hash)+pack).hexdigest()
    with (defs/(content+'.sfcimg')).open('xb') as fp:
        fp.write(pack)
    files=[]
    for slot in SLOTS[kind]:
        frames=[world.frame_for(v,p) for v in views for p in v['draws'] if p['owner']==slot]
        require(frames,'Need a view with each occurrence')
        item=dict(proof_schema='sfc.ue5.offline-proof.v1',session=session_name,owner_epoch=slot,
                  source_scope='Single-view occurrence only',source_packet_sha256=model_hash,
                  source_binding=dict(pid=1,model=slot,source=slot),
                  asset=dict(content=content,revision=slot,model='assets/models/'+path.relative_to(scenery.MODELS).as_posix()),
                  frames=frames)
        if files:
            item['asset_reference']=files[0]
        else:
            item.update(positions=mesh['points'],corners=mesh['corners'],indices=indices,groups=groups,
                        images=images,ue_image_pack=dict(version=1,bytes=len(pack),offsets=offsets))
            if secondary:
                item.update(ue_emission=secondary,ue_emission_policy='active-secondary-original.v1')
        name=f'{content}-{slot}-{slot}.json'
        with (defs/name).open('x',encoding='utf8') as f:
            json.dump(item,f,separators=(',',':'),allow_nan=False)
        files.append(name)
    return files


def include(defs,session_name,views,models,skies):
    omitted={}
    counts={}
    for v in views:
        k=v['frame']
        skipped=add(v,models.get(k,()),skies[k]['draw'])
        if skipped:
            omitted[k]=skipped
        counts[v['scene']]=len(v['draws'])
    for path in defs.glob('*.json'):
        data=json.loads(path.read_bytes())
        require(data['session']==session_name and data['owner_epoch'] in (1,2),'Unexpected ship')
        for item in data['frames']:
            item['count']=counts[item['source_sequence']]
        path.write_text(json.dumps(data,separators=(',',':'),allow_nan=False),encoding='utf8')
    files=world_ordnance.definitions(defs,session_name,views,slots=(5,))
    for kind in ('xmn.mod',WAYPOINTS):
        files.extend(auxiliary(defs,session_name,views,kind))
    items=[json.loads((defs/name).read_bytes()) for name in files]
    return {item['owner_epoch']:item for item in items},omitted

def isolated_waypoints(tmp,assets,views):
    """Use the same asset and transform, once per occurrence with no other objects."""
    r=session.render
    reference=assets[SLOTS[WAYPOINTS][0]]
    pack=reference['asset']['content']+'.sfcimg'
    paths={}
    for slot in SLOTS[WAYPOINTS]:
        source=assets[slot]
        require(source['asset']['content']==reference['asset']['content'],'Waypoint asset changed')
        subset=[dict(v,draws=[d]) for v in views for d in v['draws'] if d['owner']==slot]
        require(subset and len(subset)==len(source['frames']),'Missing waypoint poses')
        folder=tmp/f'marker-{slot}'
        folder.mkdir()
        inputs=folder/'inputs'
        out=folder/'planes'
        inputs.mkdir()
        out.mkdir()
        shutil.copyfile(tmp/'definitions'/pack,inputs/pack)
        item={**reference,**source,'frames':[world.frame_for(v,v['draws'][0]) for v in subset]}
        item.pop('asset_reference',None)
        with (inputs/'isolated.json').open('x',encoding='utf8') as f:
            json.dump(item,f,separators=(',',':'),allow_nan=False)
        original=r.inventory_files(inputs)
        code=r.launch(inputs,out)
        r.outcome(code,{p.name for p in out.iterdir()},subset)
        require(original==r.inventory_files(inputs),'Isolated asset changed')
        for v in subset:
            stem=f"scene-{v['scene']}"
            r.receipt(v,(out/(stem+'.txt')).read_text(encoding='utf8'),0)
            paths.setdefault(v['scene'],{})[slot]=out/(stem+'.depth.z')
    return paths


if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit('Usage: world_encounter.py sample-NNN')
    session.run(RUN,sys.argv[1],encounter=True)
