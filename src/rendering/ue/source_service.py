"""Explicit read-only UE backend service; no Remix preparation or game output."""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
from dataclasses import asdict
from asset_budget import DEFAULT_BUDGET
from source_reader import SourceReader
from background_preparation import PreparationPool
from scene_definition import DefinitionPublisher
from deferred_surface import DeferredSurface
import multi_scene as wire
from owner_rebind import fnv


def source_environment(inherited,session,source,game):
    prefixes=('SFC_REMIX_','SFC_D3D9_','SFC_NATIVE_','SFC_LIGHT_','SFC_REPLACEMENT_','SFC_DAMAGE_','SFC_BREAK_','SFC_PERSISTENT_','SFC_LIFECYCLE_')
    env={key:value for key,value in inherited.items() if not key.startswith(prefixes)}
    env.pop('SFC_UE_STAGE_TRACE',None)  # Only an explicit checkout may opt in.
    env.update(SFC_REMIX_RETURN_SESSION=session,SFC_REMIX_EXPECTED_IMAGE=str(game),SFC_REMIX_PRELOAD_REQUIRED='1',
        SFC_REMIX_CALIBRATION_SCENE=source,SFC_PLAY_SESSION='1',SFC_PIPELINE_MODE='performance',
        SFC_D3D9_SOURCE_TIMING='1',SFC_D3D9_LIVE_TIMING='1',SFC_PERSISTENT_SCENE='1',SFC_D3D9_MULTISCENE='1',
        SFC_D3D9_PLAYER_REPLACEMENT='0',SFC_NATIVE_INSERTION_ALL_SHIPS='0',SFC_NATIVE_INSERTION_GATE='0',
        SFC_D3D9_GAME_OUTPUT='0',SFC_DAMAGE_TEXTURES='0',SFC_BREAK_SCENE='0')
    return env


def supports_image_pack(executable):
    from runtime_context import CONTEXT
    if CONTEXT.release and CONTEXT.package_root.name=='SFCUE':
        from release_manifest import load, verified_role
        manifest=load(CONTEXT.package_root)
        return Path(executable).resolve()==verified_role(CONTEXT,manifest,'renderer')
    windows=Path(executable).resolve().parent
    if windows.parts[-3:]==('SFCUEWrapper','Binaries','Win64'):
        windows=windows.parents[2]
    receipt=windows.parent.parent/'build-receipt.json'
    try:
        build=json.loads(receipt.read_text(encoding='utf-8-sig'))
        if not isinstance(build,dict) or build.get('image_pack_version')!=1:
            return False
        if 'renderer_sha256' not in build:
            # Older development receipts are valid only at their original location.
            return isinstance(build.get('package'),str) and Path(build['package']).resolve()==windows
        if windows.parts[-2:]!=('package','Windows'):
            return False
        binary=windows/'SFCUEWrapper/Binaries/Win64'
        name='SFCUEWrapper-Win64-Shipping.exe' if build.get('configuration','Shipping')=='Shipping' else 'SFCUEWrapper.exe'
        direct=binary/name
        if Path(executable).resolve() not in (windows/'SFCUEWrapper.exe',direct):
            return False
        with direct.open('rb') as stream:
            return hashlib.file_digest(stream,'sha256').hexdigest()==build['renderer_sha256']
    except (OSError,ValueError):
        return False


class SourceService:
    surfaces=None
    triangles=None

    def __init__(self,receiver,game,pid,folder,executable,*,environment=None):
        from appearance_profile import snapshot_from_environment
        self.appearance_snapshot=snapshot_from_environment(environment if environment is not None else os.environ,folder)
        from curved_layout import root as layout_root
        from prepared_materials import open_selected
        enhancements=open_selected(layout_root().parents[1])
        self.receiver=receiver;self.reader=SourceReader(receiver,game,pid,enhancements=enhancements)
        self.reader.enable_background()
        self.reader.enable_native_checksums()
        self.folder=Path(folder);self.folder.mkdir(exist_ok=True)
        from appearance_profile import load as load_appearance
        appearance=load_appearance(self.appearance_snapshot) if self.appearance_snapshot else None
        self.publisher=DefinitionPublisher(self.folder/'definitions',deferred_surface=True,enhancements=enhancements,
            packed_images=supports_image_pack(executable),appearance=appearance)
        if getattr(receiver,'break_models',False):
            self.publisher.warm_break_image=self.reader.warm_break_image
        if self.publisher.deferred_surface:
            self.surfaces=DeferredSurface(self.publisher,self.reader.session)
        self.process=None;self.executable=Path(executable);self.published=set();self.last=None
        self.frames=0;self.anchor=None;self.environment=environment
        self.damage_manifest=None
        if (environment or {}).get('SFC_DAMAGE_TEXTURES')=='1':
            from damage_resources import manifest
            from prepared_damage import references
            refs=references(enhancements.snapshot,appearance['values']) if enhancements and appearance else None
            self.damage_manifest=manifest(game,self.folder,prepared=refs)
        if self.damage_manifest and self.publisher.surface:
            # Names only at startup. The optional surface worker derives the
            # artwork footprint lazily; base definitions never wait for it.
            self.publisher.surface.set_manifest(self.damage_manifest)
        self.definition_jobs=PreparationPool(1);self.discarded_definitions=set()
        self.definition_queue={}
        if any((environment or {}).get(k)=='1' for k in ('SFC_UE_TRIANGLE_COVERAGE','SFC_UE_LIVE_AA')):
            from triangle_geometry import GeometryPool
            self.triangles=GeometryPool(self.reader.session,self.reader.source_pid)

    def arguments(self):
        args=[str(self.executable),'-windowed','-ResX=1280','-ResY=800','-nosound','-nolog',
            f'-SFCSourceMap={self.reader.session}',f'-SFCSourcePID={self.reader.source_pid}',
            f'-SFCParentPID={os.getpid()}',f'-SFCDefinitionDirectory={self.publisher.folder}']
        if getattr(self,'appearance_snapshot',None):args.append(f'-SFCAppearance={self.appearance_snapshot}')
        if getattr(self,'damage_manifest',None):args.append(f'-SFCDamageManifest={self.damage_manifest}')
        if (getattr(self,'environment',None) or {}).get('SFC_D3D9_SHARED_LIGHTS')=='1':
            args.append('-SFCSourceEffectLights')
        from appearance_profile import live_channel
        channel=live_channel(getattr(self,'environment',None) if getattr(self,'environment',None) is not None else os.environ)
        if channel:
            if not getattr(self,'appearance_snapshot',None):raise ValueError('Live appearance requires a launch profile')
            args.append(f'-SFCAppearanceLive={channel}')
        if getattr(self,'environment',None) and self.environment.get('SFC_UE_PLAYER')=='1':
            args.extend([f'-UserDir={self.folder / "user"}','-unattended','-nosplash','-NoCrashDialog'])
        return args+[f'-SFCAsset_{key}={value}' for key,value in asdict(getattr(self.reader,'asset_budget',DEFAULT_BUDGET)).items()]
    def start(self):
        self.process=subprocess.Popen(self.arguments(),env=self.environment,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

    def choose_anchor(self,candidates):
        return next((r for r in candidates if (r[1],r[7])==self.anchor),candidates[0] if candidates else None)

    def poll_interval(self):
        # Drain decode and definition completions without two full idle
        # intervals. Workers stay off the IPC thread and never block it.
        if self.reader.fragment_jobs or any(self.reader.origins.get(rev,{}).get('fragment')
                                            for rev in self.definition_jobs.pending):
            return .0005
        return .005

    def poll(self):
        if self.process is not None and self.process.poll() is not None:
            raise RuntimeError('UE inspection window closed; SFC drawing is unchanged')
        self.reader.admit()
        # Existing native cohort publication needs one scheduling anchor. This
        # never selects a player for suppression: all native drawing stays on.
        rows=self.reader.observe_owners()
        for revision,_ in self.definition_jobs.ready():
            if self.reader.revisions[revision][1] in self.reader.retired_epochs:
                self.discarded_definitions.add(revision)
            else:self._publish_catalogue(revision)
        candidates=[r for r in rows if r and r[4]==1 and r[7] in self.reader.revisions and
            self.reader.revisions[r[7]][1:]==(r[1],r[5],r[6])]
        chosen=self.choose_anchor(candidates)
        if chosen is not None and self.anchor!=(chosen[1],chosen[7]):
            self.anchor=chosen[1],chosen[7]
            # Same aligned x64 supervisor store used by the existing native host.
            C.c_uint64.from_address(self.receiver.channel.view+10*1024*1024+32).value=chosen[1]|(chosen[7]<<32)
        snapshot=self.reader.snapshot(owners_observed=True)
        if snapshot is not None:
            self.frames+=1;self.last=snapshot
            for instance in snapshot['instances']:
                revision=instance['revision']
                if self.surfaces and self.surfaces.library.awaiting:
                    self.surfaces.library.observe(self.reader,instance,self.surfaces._current)
                if revision in self.published or revision in self.discarded_definitions:continue
                if revision in self.definition_jobs.pending or revision in self.definition_queue:continue
                # Value identities are captured once. Keep living offscreen
                # requests; their base asset does not depend on a fresh pose.
                self.definition_queue[revision]=(snapshot,instance,self.reader.revisions[revision],
                                                 self.reader.origins[revision]['packet_sha256'])
        for observed,instance in self.reader.take_definition_requests():
            revision=instance['revision']
            if (revision in self.published or revision in self.discarded_definitions
                    or revision in self.definition_jobs.pending or revision in self.definition_queue):continue
            self.definition_queue[revision]=(observed,instance,self.reader.revisions[revision],
                                             self.reader.origins[revision]['packet_sha256'])
        self._dispatch_definition()
        if self.surfaces:
            # Drain completed layouts even during arrivals. Start new CPU work
            # only after known base assets have cleared both preparation queues.
            prep=getattr(self.reader,'preparation',None)
            busy=self.definition_queue or self.definition_jobs.pending or (prep and prep.pending)
            self.surfaces.poll(self.reader,self.receiver.channel,allow_start=not busy)

    def _definition_current(self,request):
        snapshot,instance,binding,packet=request
        revision=instance['revision']
        return (self.reader.session==snapshot['session'] and self.reader.source_pid==snapshot['source_pid']
                and instance['owner_epoch'] not in self.reader.retired_epochs
                and self.reader.revisions.get(revision)==binding
                and self.reader.origins.get(revision,{}).get('packet_sha256')==packet)

    def _dispatch_definition(self):
        # There remains one writer. Drain pending assets even when snapshot()
        # reports no new frame, without waiting for another game submission.
        for revision,request in list(self.definition_queue.items()):
            if not self._definition_current(request):
                del self.definition_queue[revision];self.discarded_definitions.add(revision)
        if not self.definition_queue or len(self.definition_jobs.pending)>=self.definition_jobs.limit:return
        snapshot=self.last or {}
        anchor=(snapshot.get('anchor'),snapshot.get('anchor_revision'))
        if not all(anchor):anchor=self.anchor
        revision=next((r for r,(_,i,_,_) in self.definition_queue.items()
                       if (i['owner_epoch'],r)==anchor),next(iter(self.definition_queue)))
        snapshot,instance,_,_=self.definition_queue[revision]
        fragment=self.reader.origins[revision].get('fragment')
        args=()
        if fragment and self.surfaces:
            # Snapshot only staged bindings for this exact parent epoch on the poller.
            parents=tuple((r,layout) for r,layout in self.surfaces.library.maps.items()
                          if r in self.reader.revisions and self.reader.revisions[r][1]==fragment['parent_owner_epoch'])
            if parents:args=(parents,)
        if not self.definition_jobs.submit(revision,
                lambda:self.publisher.publish(self.reader,snapshot,instance,*args)):return
        del self.definition_queue[revision]
        if self.surfaces:self.surfaces.enqueue(self.reader,snapshot,instance)

    def _publish_catalogue(self,revision):
        content,owner,model,source=self.reader.revisions[revision]
        origin=self.reader.origins[revision];asset=self.reader.assets[content]
        images={g[2] for g in asset.groups}
        image_bytes=sum(len(self.reader.images[name].bgra) for name in images)
        # Keep shared-memory catalogue writes on its original owning poller.
        image_identity=fnv(b''.join(bytes.fromhex(self.reader.images[name].decoded_sha256) for name in sorted(images)))
        raw=wire.ASSET.pack(revision,revision,owner,revision,model,source,origin['packet_bytes'],image_bytes,
            bytes.fromhex(content),int.from_bytes(bytes.fromhex(origin['packet_sha256'])[:8],'little') or 1,image_identity or 1,0)
        packet=raw[:-8]+struct.pack('<Q',fnv(raw[:-8]))
        wire.publish(self.receiver.channel,revision,packet)
        if self.surfaces:self.surfaces.catalogue[revision]=packet
        self.published.add(revision)
        if self.triangles:self.triangles.submit(content,asset)

    def stop(self):
        self.receiver.channel.write(wire.OFFSET+32,struct.pack('<I',1))
        self.definition_queue.clear()
        # Stop jobs before receiver mapping/resource teardown. No worker owns IPC.
        self.definition_jobs.close()
        self.publisher.close_fragment_views()
        if self.surfaces:self.surfaces.close()
        if self.triangles:self.triangles.close()
        self.reader.close()
        if self.process is not None and self.process.poll() is None:
            try:self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:self.process.terminate();self.process.wait(timeout=5)

    def summary(self):
        selected=getattr(self.reader,'enhancements',None)
        return dict(appearance_profile=str(self.appearance_snapshot) if self.appearance_snapshot else None,
            packed_images=self.publisher.packed_images,
            triangle_meshes=self.triangles.ready if self.triangles else 0,
            triangle_failures=self.triangles.failed if self.triangles else 0,
            enhancement_generation=selected.snapshot.key if selected else None,
            enhancement_counts=dict(selected.counts) if selected else {},
                    source_frames=self.frames,definitions=len(self.published),assets=len(self.reader.assets),
            asset_budget=asdict(self.reader.asset_budget),
            original_images=len(self.reader.images),image_bytes=self.reader.image_bytes,asset_bytes=self.reader.asset_bytes,
            last_frame=self.last['frame'] if self.last else None,last_sequence=self.last['sequence'] if self.last else None,
            original_suppressed=False,native_output=False,diagnostic_images=False,
            ue_exit=self.process.poll() if self.process else None,
            preparation_workers=4,definition_workers=1,
            preparation_jobs=self.reader.preparation.completed if self.reader.preparation else 0,
            preparation_total_seconds=self.reader.preparation.total_seconds if self.reader.preparation else 0,
            preparation_max_seconds=self.reader.preparation.maximum_seconds if self.reader.preparation else 0,
            definition_total_seconds=self.definition_jobs.total_seconds,
            definition_max_seconds=self.definition_jobs.maximum_seconds,
            surface_notifications=self.surfaces.notified if self.surfaces else 0,
            atlas_hits=self.surfaces.library.hits if self.surfaces else 0,
            atlas_misses=self.surfaces.library.misses if self.surfaces else 0,
            preload_errors=dict(getattr(self.surfaces,"preload_errors",{})),
            surface_failures=dict(self.surfaces.failures) if self.surfaces else {},
            surface_unqualified=dict(self.surfaces.unqualified) if self.surfaces else {},
            surface_total_seconds=self.surfaces.jobs.total_seconds if self.surfaces else 0,
            unavailable_assets=dict(self.reader.unavailable_assets),
            secondary_evidence={revision:list(origin['secondary_evidence'])
                for revision,origin in self.reader.origins.items() if origin.get('secondary_evidence')})
