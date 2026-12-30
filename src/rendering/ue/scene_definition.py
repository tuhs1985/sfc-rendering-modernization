"""One-time UE base definitions from admitted neutral assets, never templates.

Frame updates stay on existing shared memory. This is the existing local proof
input schema, not a replacement source protocol or a public plugin API.
"""
import json
import os
from pathlib import Path


class DefinitionPublisher:
    def __init__(self,folder,*,appearance=None,deferred_surface=False,packed_images=False,enhancements=None):
        self.packed_images=packed_images
        from roughness_preparation import RoughnessPreparation
        self.enhancements=enhancements
        self.roughness=RoughnessPreparation(appearance,enhancements=enhancements)
        self.emission=bool(appearance and appearance['values']['shading']=='Lit')
        self.folder=Path(folder)
        self.published={}
        self.images=set()
        self.session=None
        self.asset_definitions={}
        self.initial_surfaces=set()
        self.fragment_views=[]

        self.surface=None
        if appearance and appearance['values'].get('damage_projection_mode')=='Surface stamps':
            from damage_surface_preparation import SurfacePreparation
            self.surface=SurfacePreparation(appearance)
        self.deferred_surface=deferred_surface and self.surface is not None
        if self.deferred_surface:
            self.surface.curved_enabled=True
        self.projection=None
        if appearance and appearance['values'].get('damage_projection_mode','SFC-derived')!='SFC-derived':
            from damage_projection import ProjectionFrames
            self.projection=ProjectionFrames()
            if self.surface:
                self.surface.pending_alignment=self.projection.pending_alignment

    @staticmethod
    def binding(reader,snapshot,instance):
        revision=instance['revision']
        if (snapshot['session']!=reader.session or instance['session']!=reader.session
                or snapshot['source_pid']!=reader.source_pid or instance not in snapshot['instances']
                or revision not in reader.revisions):
            raise ValueError('Source definition session/revision association')
        content,owner,model,source=reader.revisions[revision]
        if instance['owner_epoch']!=owner or instance['asset']!=content:
            raise ValueError('Source definition owner/asset association')
        if len(content)!=64 or any(c not in '0123456789abcdef' for c in content):
            raise ValueError('Invalid source content identity')
        return content,owner,model,source

    def close_fragment_views(self):
        for view in self.fragment_views:
            view.close()
        self.fragment_views.clear()

    def _resident_fragment(self,session,owner,revision,payload):
        # A fresh session and immutable revision disambiguate concurrently
        # visible copies. Older readers and cold assets use the file as usual.
        if os.name!='nt' or len(payload)>65536-36:
            return
        import mmap,hashlib,struct
        try:
            name=f'{session}_BRK1_{owner}_{revision}'
            view=mmap.mmap(-1,65536,tagname=name)
            view.write(struct.pack('<I',len(payload))+hashlib.sha256(payload).digest()+payload)
            self.fragment_views.append(view)
            if len(self.fragment_views)>16:
                self.fragment_views.pop(0).close()
        except (OSError,ValueError):
            pass

    @classmethod
    def metadata(cls,reader,snapshot,instance,binding=None):
        revision=instance['revision']
        content,owner,model,source=binding or cls.binding(reader,snapshot,instance)
        asset=reader.assets[content];origin=reader.origins[revision]
        if snapshot['camera'] is None:raise ValueError('Missing coherent source camera')
        view,projection,viewport=snapshot['camera']
        frame=dict(owner=owner,revision=revision,model=instance['model'],view=view,projection=projection,
            viewport=list(viewport[:4]),active=1,source_frame=snapshot['frame'],source_sequence=snapshot['sequence'])
        definition=dict(proof_schema='sfc.ue5.offline-proof.v1',session=reader.session,owner_epoch=owner,
            fragment=origin.get('fragment'),asset=dict(content=content,revision=revision,model=asset.model,
                geometry_content=getattr(asset,'geometry_content','') or content),
            source_packet=f'ipc:{reader.session}/asset/{revision}',source_packet_sha256=origin['packet_sha256'],
            source_binding=dict(pid=reader.source_pid,model=model,source=source),
            source_scope='Definition assembled from supplied neutral snapshot; caller controls live/replay admission',frames=[frame])
        return definition

    def publish(self,reader,snapshot,instance,parents=()):
        revision=instance['revision']
        if self.session is not None and reader.session!=self.session:
            raise ValueError('Source publisher belongs to another session; create a fresh working directory')
        binding=self.binding(reader,snapshot,instance)
        content,owner,_,_=binding
        key=(reader.session,owner,revision)
        if key in self.published:
            previous,path=self.published[key]
            if previous!=content:raise ValueError('Source revision changed content')
            return path
        asset=reader.assets[content];origin=reader.origins[revision]
        definition=self.metadata(reader,snapshot,instance,binding)
        if self.projection and not self.deferred_surface:
            definition['ue_damage_projection']=self.projection.frame(reader,revision)
            if self.surface:
                prepared=self.surface.prepare(reader,revision,definition['ue_damage_projection'])
                if prepared:definition['ue_surface_damage']=prepared
        initial=None
        if parents and definition['fragment'] and self.deferred_surface:
            try:
                from prepared_break import initial as prepared
                initial=prepared(asset,definition,parents,encoded=True)
            except Exception:
                pass  # Unknown geometry follows ordinary deferred qualification.
        payloads={}
        if origin.get('secondary_evidence'):
            definition['secondary_evidence']=list(origin['secondary_evidence'])
        # A full neutral file remains readable if UE has not finished warming this exact hash.
        if initial and (self.folder/(content+'.warm')).is_file():
            self.asset_definitions[content]=content+'.warm'
        if content in self.asset_definitions:
            definition['asset_reference']=self.asset_definitions[content]
        else:
            groups=[];indices=[];images={};payloads={};roughness={};emission={}
            prepared_indices=dict(getattr(asset,'indices_by_group',()))
            for group,flags,primary,_,secondary,secondary_hash,role in asset.groups:
                first=len(indices)
                if prepared_indices:
                    indices.extend(prepared_indices.get(group,()))
                else:
                    for polygon_group,start in asset.polygons:
                        if polygon_group==group:indices.extend((start,start+1,start+2))
                if len(indices)==first:continue
                image=reader.images[primary];filename=image.decoded_sha256+'.bgra'
                if len(image.decoded_sha256)!=64 or any(c not in '0123456789abcdef' for c in image.decoded_sha256):
                    raise ValueError('Invalid original image identity')
                images[primary]=dict(file=filename,width=image.width,height=image.height,
                    sha256=image.decoded_sha256,original_sha256=image.original_sha256)
                payloads[filename]=image.bgra
                derived=self.roughness.derive(image)
                if derived:
                    descriptor,raw=derived;roughness[primary]=descriptor;payloads[descriptor['file']]=raw
                groups.append(dict(group=group,flags=flags,first_index=first,index_count=len(indices)-first,
                    primary=dict(filename=primary),secondary_filename=secondary,secondary_sha256=secondary_hash,
                    secondary_role_evidence=role))
                # Backend interpretation of an active captured association. The
                # original role evidence remains untouched, including UNPROVEN.
                second=reader.images.get(secondary) if self.emission and flags&0x20 else None
                if second is not None and secondary_hash and second.original_sha256==secondary_hash:
                    name=second.decoded_sha256+'.bgra'
                    emission[secondary]=dict(file=name,width=second.width,height=second.height,
                        sha256=second.decoded_sha256,original_sha256=second.original_sha256)
                    payloads[name]=second.bgra
                    groups[-1]['ue_emission_image']=secondary
            if not groups:raise ValueError('Missing source groups')
            definition.update(positions=asset.positions,corners=asset.corners,indices=indices,groups=groups,images=images)
            if getattr(asset,'damage_uv',()):
                definition.update(damage_uv=asset.damage_uv,damage_mapping_policy='sfc.polygon-normal-projection.v1')
            if roughness:definition['ue_roughness']=roughness
            if emission:definition.update(ue_emission=emission,ue_emission_policy='active-secondary-original.v1')
        self.folder.mkdir(parents=True,exist_ok=True)
        if self.packed_images and payloads:
            # Session-local file. Publish the index only after the stream closes.
            pack=self.folder/(content+'.sfcimg')
            pending=pack.with_suffix('.sfcimg.pending')
            offsets={}
            with pending.open('xb') as stream:
                for filename,pixels in payloads.items():
                    offsets[filename]=stream.tell()
                    stream.write(pixels)
                size=stream.tell()
            os.replace(pending,pack)
            definition['ue_image_pack']=dict(version=1,bytes=size,offsets=offsets)
        else:
            for filename,pixels in payloads.items():
                if filename in self.images:continue
                path=self.folder/filename
                # The session parent owns this fresh working directory. Publish the
                # definition only after every required base image is completely written.
                try:
                    with path.open('xb') as stream:stream.write(pixels)
                except FileExistsError:
                    # The deferred BRK worker may already have atomically published
                    # this same loose image for another ship. Verify before sharing.
                    with path.open('rb') as stream:
                        if stream.read(len(pixels)+1)!=pixels:
                            raise ValueError('Conflicting session texture')
                self.images.add(filename)
        path=self.folder/f'{content}-{owner}-{revision}.json'
        if initial:
            # A reference must never copy a previous owner's surface from the base file.
            if content not in self.asset_definitions:
                neutral=self.folder/(content+'.base')
                neutral.write_text(json.dumps(definition,separators=(',',':')),encoding='utf-8')
                self.asset_definitions[content]=neutral.name
            definition.update(initial)
            self.initial_surfaces.add(revision)
        pending=path.with_suffix('.pending')
        surface=definition.get('ue_surface_damage')
        if isinstance(surface,bytes):
            # Internal canonical JSON from prepared_break.stage, never a raw
            # input file. Keep the on-disk schema identical for cold loaders.
            del definition['ue_surface_damage']
            header=json.dumps(definition,separators=(',',':')).encode()
            payload=header[:-1]+b',"ue_surface_damage":'+surface+b'}'
            pending.write_bytes(payload)
        else:
            pending.write_text(json.dumps(definition,separators=(',',':')),encoding='utf-8')
        os.replace(pending,path)
        if isinstance(surface,bytes) and definition.get('asset_reference')==content+'.warm':
            self._resident_fragment(reader.session,owner,revision,payload)
        self.published[key]=(content,path)
        self.asset_definitions.setdefault(content,path.name)
        self.session=reader.session
        return path
