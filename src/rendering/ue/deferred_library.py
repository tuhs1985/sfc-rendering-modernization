"""Optional v2 damage selection. Only worker threads touch the library or model files."""
from collections import deque
from dataclasses import dataclass
from functools import partial
import json
from types import SimpleNamespace
from threading import Lock

from background_preparation import PreparationPool


@dataclass(frozen=True)
class Binding:
    model: str
    lod: int
    family: int
    source: str
    layout: str
    atlas: str
    pack: str = ''
    stamps: tuple = ()
    lookup_key: str = ''
    planes: str = ''
    cells: tuple = ()
    relief: bool = False


def _custom(directory,ref,row,faces,relief=False,placement=None):
    import damage_library as lib
    import damage_lookup as lookup
    path=lib.safe(directory/(lib.checked(ref)+'.pack'))
    with path.open('rb') as stream:
        raw=stream.read(192*1024*1024+1)
    if not 4<len(raw)<=192*1024*1024 or lib.digest(raw)!=ref:
        raise ValueError('Invalid card cache')
    size=int.from_bytes(raw[:4],'little')
    if not 0<size<=lib.PAGE or 4+size>len(raw):
        raise ValueError('Invalid card header')
    header=raw[4:4+size]
    stamps=set()
    offset=4+size
    for name,width,height,tiers in json.loads(header):
        if not isinstance(name,str) or not name or name in stamps or len(tiers)!=3 or not (
                0<width<float('inf') and 0<height<float('inf')):
            raise ValueError('Invalid stamp')
        stamps.add(name)
        for h,w,alpha in tiers:
            if type(h)!=int or type(w)!=int or min(h,w)<1:
                raise ValueError('Invalid crop')
            lib.checked(alpha)
            offset+=h*w*32
    if offset!=len(raw):
        raise ValueError('Invalid payload length')
    pack=SimpleNamespace(shape=lib.digest(header),stamps=stamps,relief=relief,placement=placement)
    info,_,_=lookup.read_binding(directory,row,pack,faces)
    ids=tuple(info['ids'])
    cells={name:i+1 for i,name in enumerate(sorted(stamps))}
    return info['atlas'],ids,info['key'],tuple(cells[name] for name in ids)


def directory_for_session():
    import curved_layout
    return curved_layout.root()/'v2-library'


class LayoutChoices:
    """Session-local reservations. Only bookkeeping runs under the lock."""
    def __init__(self):
        self.lock=Lock()
        self.owners={}

    def choose(self,session,epoch,model,available,retired):
        key=(session,model)
        with self.lock:
            owners=self.owners.setdefault(key,{})
            if epoch in owners:
                return owners[epoch]
            counts=dict.fromkeys(available,0)
            for value in owners.values():
                if value in counts:
                    counts[value]+=1
            choice=min(counts,key=counts.get)
            if epoch not in retired:
                owners[epoch]=choice
            return choice

    def retire(self,session,retired):
        with self.lock:
            for key,owners in list(self.owners.items()):
                for epoch in list(owners):
                    if epoch in retired:
                        del owners[epoch]
                if not owners or key[0]!=session:
                    del self.owners[key]


def resolve(game,model,asset,family,profile,choose=None):
    """Return immutable references only. Keep atlas buffers out of the owner table."""
    directory=directory_for_session()
    if not (directory/'selected.json').is_file():
        return None
    import damage_library as lib
    import damage_lookup as lookup
    from damage_resources import PAIRS
    from damage_projection import METRES_PER_UNIT
    from sfc_mod_geometry import read,match,Geometry
    doc=lookup.selected(directory)
    name=lib.alias(model)
    if not name.startswith('assets/models/') or family not in (0,1):
        return None
    raw=lib.safe(game/name).read_bytes()
    lod=match(read(raw),Geometry(asset.positions,asset.polygons,asset.corners))
    source=lib.digest(raw)
    marker=doc['index']
    count=doc.get('variants',1) if family==0 and choose else 1
    if type(count)!=int or not 1<=count<=4:
        return None
    available={}
    for index in range(count):
        rows=list(lib.entries(directory,marker,lib.slot(name,lod,family,index)))
        if len(rows)==1 and rows[0]['source']==source:
            available[index]=rows[0]
    if not available:
        return None
    variant=choose(name,tuple(available)) if count>1 else 0
    row=available.get(variant)
    if row is None:
        return None
    images=[lib.digest(lib.safe(game/'Assets/Textures'/file).read_bytes())
            for pair in PAIRS for file in pair]
    packet=SimpleNamespace(model=name,positions=asset.positions,polygons=asset.polygons,corners=asset.corners)
    original=lookup.resolve(directory,marker,packet,source=source,lod=lod,family=family,
                            variant=variant,metres=METRES_PER_UNIT,images=images,profile=profile)
    if original is None:
        return None
    atlas=original[0]
    del original
    pack,stamps,lookup_key,planes,cells='',(),row['layout'],'',()
    if family==0 and doc.get('pack'):
        try:
            candidate=_custom(directory,doc['pack'],row,len(asset.polygons),doc.get('relief',False),doc.get('placement'))
            planes=lib.checked(doc['planes'])
            if lib.safe(directory/(planes+'.planes')).stat().st_size!=36*1024**2:
                raise ValueError('Incomplete damage planes')
            atlas,stamps,lookup_key,cells=candidate
            pack=doc['pack']
        except (OSError,ValueError,TypeError,IndexError,KeyError,OverflowError,RecursionError):
            pass  # Original atlas was verified independently.
    if lookup.selected(directory)!=doc:
        return None
    return Binding(name,lod,family,source,row['layout'],atlas,pack,stamps,lookup_key,planes,cells,bool(pack and doc.get("relief")))


def stage(binding,faces,folder):
    """Validate again before transfer. No artwork conversion or layout fitting here."""
    import damage_library as lib
    import damage_lookup as lookup
    import numpy as np
    directory=directory_for_session()
    tex,corners=lookup.read(directory,binding.lookup_key,faces,binding.atlas)
    folder.mkdir(parents=True,exist_ok=True)
    def store(raw,sha):
        target=lib.safe(folder/(sha+'.surfacebin'))
        if not target.exists():
            lib.atomic(target,raw)
    payload=dict(width=tex.shape[1],height=tex.shape[0])
    if binding.pack:
        if not binding.planes or not binding.cells or max(binding.cells)>16:
            raise ValueError('Reprepare this pack for material delivery')
        target=lib.safe(folder/(binding.planes+'.surfacebin'))
        if not target.exists():
            with lib.safe(directory/(binding.planes+'.planes')).open('rb') as stream:
                pixels=stream.read(36*1024**2+1)
            if len(pixels)!=36*1024**2 or lib.digest(pixels)!=binding.planes:
                raise ValueError('Invalid damage planes')
            store(pixels,binding.planes)
        payload['cards']=binding.planes
        # A tag identifies one chart, not one of the original three SFC regions.
        lut=np.repeat(np.asarray(binding.cells,dtype='<u2'),3)
        if binding.relief:
            active=tex[...,3]>0
            code=tex[...,2][active].astype(int)-17
            if (np.any(code<0) or np.any(code>=48*1024) or
                    not np.array_equal(code%16+1,lut[tex[...,3][active]-1])):
                raise ValueError('Invalid relief frame or stamp cell')
        else:
            tex=tex.copy()
            tex[...,2]=np.concatenate((np.zeros(1,'<u2'),lut))[tex[...,3]]
    raw=tex.tobytes()
    payload['lookup']=lib.digest(raw)
    store(raw,payload['lookup'])
    return SimpleNamespace(uv=corners.reshape(-1,2).tolist(),regions=[0]*(faces*3),
                           stats=dict(accepted=1),payload=payload)


class DeferredLibrary:
    """A separate bounded pool keeps slow reads away from base and ordinary damage."""
    def __init__(self,profile,folder=None):
        self.folder=folder
        self.maps={}
        self.shared={}
        self.awaiting={}
        self.completed=deque()
        self.profile=profile
        self.jobs=PreparationPool(2)
        self.queue=deque()
        self.ready={}
        self.retired_count=0
        self.choices=LayoutChoices()

    def enqueue(self,reader,meta,instance):
        damage=instance.get('damage') or {}
        rev=meta['asset']['revision']
        if meta['fragment']:return
        if (damage.get('qualified')!=1 or damage.get('family') not in (0,1)
                or damage.get('owner_epoch')!=meta['owner_epoch'] or damage.get('revision')!=rev):
            self.awaiting[rev]=meta
            return
        self.awaiting.pop(rev,None)
        name=reader.origins[rev].get('model_filename')
        if name:
            self.queue.append((meta,name,damage['family']))

    def observe(self,reader,instance,current):
        # The first pose may precede the first valid damage-family record.
        meta=self.awaiting.get(instance['revision'])
        if meta and current(reader,meta):
            self.enqueue(reader,meta,instance)

    def _read(self,meta,game,name,asset,family,retired):
        try:
            choose=partial(self.choices.choose,meta['session'],meta['owner_epoch'],retired=retired)
            binding=resolve(game,name,asset,family,self.profile,choose)
            if isinstance(binding,Binding) and self.folder:
                layout=stage(binding,len(asset.polygons),self.folder)
                try:
                    import prepared_break
                    prepared_break.stage(directory_for_session(),game,binding,layout)
                except Exception:
                    pass  # A missing or stale breakup cache cannot invalidate intact damage.
                return meta,binding,layout
            return meta,binding,None
        except Exception:
            # This optional lookup has no authority over ordinary damage or base admission.
            return meta,None,None

    def binding(self,reader,revision,current):
        entry=self.ready.get(revision)
        if entry and current(reader,entry[0]):
            return entry[1]
        return None

    def poll(self,reader,catalogue,current,allow_start):
        if self.retired_count!=len(reader.retired_epochs):
            self.retired_count=len(reader.retired_epochs)
            self.choices.retire(reader.session,reader.retired_epochs)
            for rev,meta in list(self.awaiting.items()):
                if not current(reader,meta):del self.awaiting[rev]
            for rev,(meta,_) in list(self.ready.items()):
                if not current(reader,meta):
                    del self.ready[rev]
        for rev,(meta,binding,layout) in self.jobs.ready():
            src=meta.get('source_binding')
            if (layout is not None and reader.session==meta['session'] and reader.source_pid==src['pid']
                    and reader.revisions.get(rev)==(meta['asset']['content'],meta['owner_epoch'],src['model'],src['source'])
                    and reader.origins[rev]['packet_sha256']==meta['source_packet_sha256']):
                # Retain only the lightweight corner mapping for already-retired fragment parents.
                key=(binding.lookup_key,binding.atlas,binding.planes)
                self.maps[rev]=self.shared.setdefault(key,layout)
                self.completed.append(rev)
            if binding and rev in catalogue and current(reader,meta):
                self.ready[rev]=(meta,binding)
        if not allow_start:
            return
        for _ in range(len(self.queue)):
            if len(self.jobs.pending)>=self.jobs.limit:
                break
            meta,name,family=self.queue.popleft()
            rev=meta['asset']['revision']
            if not current(reader,meta):
                continue
            if rev not in catalogue:
                self.queue.append((meta,name,family))
                continue
            asset=reader.assets[meta['asset']['content']]
            self.jobs.submit(rev,partial(self._read,meta,reader.game_root,name,asset,family,reader.retired_epochs))

    def close(self):
        self.queue.clear()
        self.jobs.close()
        self.ready.clear()
        self.maps.clear()
        self.shared.clear()
        self.awaiting.clear()
        self.completed.clear()
