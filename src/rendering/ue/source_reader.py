"""Renderer-independent view of the existing source transport.

The receiver owns packet validation and acknowledgements. This facade keeps
source geometry, original images and coherent frame identities for a UE consumer.
It performs no Remix coordinate or material conversions.
"""
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
from threading import Lock, local
from background_preparation import PreparationPool,ImageCache

ROOT = Path(__file__).resolve().parents[3]
for part in ('src/assets', 'src/transport', 'tools/remix_ingest', 'tools/m1_component'):
    sys.path.insert(0, str(ROOT / part))

from scene_bundle import resolve_image, texture
from asset_budget import AssetBudget, DEFAULT_BUDGET, ScratchBudget
from analyze_live_camera import native_matrix
from multi_scene import frame_snapshot, FRAME_BYTES, OFFSET, MAGIC, STORE_BYTES
from source_damage import state as damage_state,projected_uv


@dataclass(frozen=True)
class Image:
    filename: str
    original_sha256: str
    decoded_sha256: str
    width: int
    height: int
    bgra: bytes


@dataclass(frozen=True)
class Asset:
    content: str
    model: str
    positions: tuple
    corners: tuple
    polygons: tuple
    groups: tuple
    geometry_content: str = ''
    secondary_evidence: tuple = ()
    damage_uv: tuple = ()
    indices_by_group: tuple = ()


class AssetUnavailable(ValueError):
    """Validated transfer whose required base resources cannot be prepared."""


class SourceReader:
    def __init__(self, receiver, game_root, source_pid, *, enhancements=None):
        if not source_pid:
            raise ValueError('Explicit source process required')
        if receiver.retain_assets:
            raise ValueError('Source reader requires ownership of decoded assets')
        self.receiver = receiver
        self.asset_budget = getattr(receiver, 'asset_budget', DEFAULT_BUDGET)
        if not isinstance(self.asset_budget, AssetBudget):raise ValueError('Invalid source asset budget')
        self._scratch = ScratchBudget(self.asset_budget.preparation_bytes)
        self._worker = local()
        self.game_root = Path(game_root)
        self.enhancements = enhancements
        self.source_pid = source_pid
        self.session = receiver.name
        self.session_words = tuple(int(self.session[-32:][i:i+8],16) for i in range(0,32,8))
        self.images = {}
        self.assets = {}
        self.revisions = {}
        self.origins = {}
        self.image_bytes = 0
        self.asset_bytes = 0
        self.last_sequence = 0
        self.retired_epochs = {}
        self.owner_slots = {}
        self.pending_retirements = []
        self.unavailable_assets = {}
        self.preparation = None
        self.fragment_jobs = set()
        self._image_cache = ImageCache()
        self._frame_checksum = self._mesh_checksum = None
        self._budget_lock = Lock()
        self._definition_observations = {}

    def enable_native_checksums(self):
        """Verify the packaged helper once during passive startup, before polling."""
        if self._frame_checksum is not None:
            return
        from mesh_checksum import asset_identity, calculate
        from owner_rebind import fnv
        probe = b'SFC\x00'
        if asset_identity(probe) != fnv(probe):
            raise ValueError('Native frame checksum mismatch')
        self._frame_checksum, self._mesh_checksum = asset_identity, calculate

    def _image(self, filename):
        return self._image_cache.get(filename,lambda:self._load_image(filename))

    def warm_break_image(self, filename):
        # Reuse the live path (resolution, source check, decode and image
        # single-flight). Never spend a capped session budget speculatively.
        if self.asset_budget.image_session_bytes or self.asset_budget.source_session_bytes:
            return
        try:
            self._image(filename)
        except (OSError,ValueError):
            pass  # ImageCache evicts failed reads. Live admission can retry.

    def _load_image(self, filename):
        from PIL import Image as PillowImage
        path = resolve_image(self.game_root, filename,max_encoded_bytes=self.asset_budget.encoded_image_bytes)
        with path.open('rb') as stream:
            # BufferedReader allocates its requested buffer even for small BMPs.
            # Bind the bounded read to the opened file, preserving change detection.
            size = os.fstat(stream.fileno()).st_size
            if not 0 < size <= self.asset_budget.encoded_image_bytes:
                raise ValueError('Original image byte budget')
            if self.enhancements:
                # Verify the original, even when a different image is selected.
                # The normal miss path retains its own bounded read and checks.
                source = hashlib.file_digest(stream, 'sha256').hexdigest()
                stream.seek(0)
                def reserve(length):
                    return self._scratch.reserve(length, wait=getattr(self._worker, 'preparing', False))
                hit = self.enhancements.image(filename, source, self.asset_budget.decoded_image_bytes, reserve)
                if hit:
                    pixels, desc = hit
                    return self._retain_image(filename, source, desc, pixels)
            # Lazy header inspection preserves Pillow's decompression protection;
            # no pixel load/conversion occurs before this single reservation.
            position = stream.tell()
            try:
                with PillowImage.open(stream) as header:
                    decoded_size = header.width * header.height * 4
                    if header.width<=0 or header.height<=0 or decoded_size>self.asset_budget.decoded_image_bytes:
                        raise ValueError('Decoded image byte budget')
            finally:
                stream.seek(position)
            # Source pixels, RGBA conversion and output BGRA bytes are charged.
            # Pillow/native header and allocator overhead is not a peak-RSS cap.
            amount = size + 3*decoded_size
            with self._scratch.reserve(amount, wait=getattr(self._worker, 'preparing', False)):
                raw = stream.read(size + 1)
                if len(raw) != size:
                    raise ValueError('Original image changed while reading')
                return self._decode_reserved_image(filename, raw, decoded_size)

    def _decode_reserved_image(self, filename, raw, decoded_size):
        # Recheck against the probed extent: a same-size concurrent header edit
        # cannot inflate the pixel allocation beyond its reservation.
        description, decoded = texture(raw,max_decoded_bytes=decoded_size)
        return self._retain_image(filename, hashlib.sha256(raw).hexdigest(), description, decoded)

    def _retain_image(self, filename, source, description, decoded):
        image = Image(filename, source,
                      hashlib.sha256(decoded).hexdigest(),
                      description['width'], description['height'], decoded)
        with self._budget_lock:
            if self.asset_budget.image_session_bytes and self.image_bytes + len(decoded) > self.asset_budget.image_session_bytes:
                raise ValueError(f'Decoded image session budget: used={self.image_bytes}, incoming={len(decoded)}, limit={self.asset_budget.image_session_bytes}')
            if self.asset_budget.source_session_bytes and self.asset_bytes + self.image_bytes + len(decoded) > self.asset_budget.source_session_bytes:
                raise ValueError('Retained source memory budget')
            self.images[filename] = image
            self.image_bytes += len(decoded)
        return image

    def _prepare_decoded(self, mesh):
        resources = {item['id']: item['filename'] for item in mesh['refs']['resources']}
        # Primary images are the current base renderer's required resources.
        # Prepare them before spending retained memory on optional secondary data.
        primaries = {}
        for group in mesh['groups']:
            primary = resources.get(group['primary'])
            if primary is None:
                raise AssetUnavailable(f"Unresolved primary image for group {group['group']}")
            if primary not in primaries:
                try: primaries[primary] = self._image(primary)
                except (OSError, ValueError) as error:
                    raise AssetUnavailable(f'Primary image {primary}: {error}') from error
        groups = []
        unresolved = []
        for group in mesh['groups']:
            primary = resources.get(group['primary'])
            active_secondary = bool(group['flags'] & 0x20)
            secondary = resources.get(group['secondary']) if active_secondary and group['secondary'] else None
            first = primaries[primary]
            second = None
            reason = None
            status = 'unresolved'
            if not active_secondary:
                if group['secondary']:
                    status = 'inactive'
                    reason = 'Secondary texture flag 0x20 is clear; raw fields are inactive'
            elif group['secondary']:
                if secondary is None:
                    reason = 'Resource absent from captured reference table'
                else:
                    try: second = self._image(secondary)
                    except (OSError, ValueError) as error: reason = str(error)
            if reason is not None:
                unresolved.append(dict(group=group['group'],resource_id=group['secondary'],
                    name_offset=group.get('secondary_name_offset'),filename=secondary,status=status,reason=reason[:512]))
            groups.append((group['group'], group['flags'], first.filename,
                           first.original_sha256, second.filename if second else secondary,
                           second.original_sha256 if second else None,
                           mesh['refs'].get('secondary_role')))
        # Native unresolved IDs belong to each binding, not portable content identity.
        geometry=mesh['geometry_sha256'];damage_uv=mesh.get('damage_uv',())
        if damage_uv:
            geometry=hashlib.sha256(bytes.fromhex(geometry)+b'sfc.damage-uv.v1'+b''.join(struct.pack('<2f',*uv) for uv in damage_uv)).hexdigest()
        binding = json.dumps(groups, separators=(',', ':')).encode()
        identity = hashlib.sha256(bytes.fromhex(geometry) + binding).hexdigest()
        return Asset(identity, mesh['refs']['model_filename'],tuple(mesh['points']),
                     tuple(mesh['corners']),tuple(mesh['polygons']),tuple(groups),geometry,tuple(unresolved),damage_uv,
                     mesh.get('indices_by_group',()))

    def _admit_prepared(self, revision, mesh, asset):
        if mesh['header'][4] in self.retired_epochs:return
        if not isinstance(asset, AssetUnavailable):
            try:self._install_prepared(revision,mesh,asset)
            except AssetUnavailable as error:asset=error
        if isinstance(asset, AssetUnavailable):
            self.unavailable_assets[revision] = dict(owner_epoch=mesh['header'][4],
                model=mesh['refs']['model_filename'],reason=str(asset)[:512])

    def _install_prepared(self, revision, mesh, asset):
        # Only the parent poller publishes live bindings and acknowledges IPC.
        if mesh['header'][4] in self.retired_epochs:return
        with self._budget_lock:
            if asset.content not in self.assets:
                if self.asset_budget.source_session_bytes and self.asset_bytes + mesh['memory_bytes'] + self.image_bytes > self.asset_budget.source_session_bytes:
                    raise AssetUnavailable('Retained source asset budget')
                self.assets[asset.content] = asset
                self.asset_bytes += mesh['memory_bytes']
        self.revisions[revision] = (asset.content, mesh['header'][4],mesh['header'][10],mesh['header'][12])
        fragment = None
        if mesh.get('source_kind') == 'break_piece':
            # Per-binding provenance must not come from a shared cached asset.
            # The source supplies unique child epochs, not a visual-lifetime token.
            fragment = dict(mesh['piece'],visual_identity=mesh['header'][9],visual_epoch=None)
            if mesh.get('break_damage'):fragment['damage']=dict(mesh['break_damage'])
        self.origins[revision] = dict(packet_sha256=mesh['packet_sha256'],packet_bytes=mesh['header'][2],fragment=fragment,
                                      model_filename=mesh['refs']['model_filename'])
        if mesh.get('prepared_model'):
            self.origins[revision]['prepared_model']=mesh['prepared_model']
        if asset.secondary_evidence:
            self.origins[revision]['secondary_evidence'] = asset.secondary_evidence

    def _prepare_transfer(self, owner, mesh, refs):
        self._worker.preparing = True
        try:return self._prepare_worker_transfer(owner,mesh,refs)
        finally:self._worker.preparing = False

    def _prepare_worker_transfer(self, owner, mesh, refs):
        # The verified native FNV32 helper covers one legacy slot. Larger
        # negotiated packets keep the decoder's exact Python checksum.
        from mesh_decode import STRIDE
        checksum = self._mesh_checksum if len(mesh) <= STRIDE else None
        options = {}
        if self.enhancements:
            from functools import partial
            from prepared_geometry import live
            options['prepared'] = partial(live, self.enhancements, self.game_root)
        if self.receiver.break_models:
            from break_scene import decode_runtime_mesh
            data=decode_runtime_mesh(mesh,refs,allow_break=True,checksum=checksum,max_bytes=self.asset_budget.mesh_bytes,**options)
        else:
            from live_scene import decode_mesh
            data=decode_mesh(mesh,refs,max_bytes=self.asset_budget.mesh_bytes,checksum=checksum,**options)
        if data['header'][4]!=owner:raise ValueError('Asset transfer owner mismatch')
        if 'prepared_uv' in data:
            data['damage_uv']=data.pop('prepared_uv')
            if data.get('source_kind')=='break_piece' and not data.get('break_damage'):
                data['damage_uv']=()
            data['memory_bytes']+=40*len(data['corners'])
        else:
            data['damage_uv']=projected_uv(data,mesh)
        data['memory_bytes']+=112*len(data['damage_uv'])
        digest=hashlib.sha256();digest.update(mesh);digest.update(refs)
        try: prepared = self._prepare_decoded(data)
        except AssetUnavailable as error: prepared = AssetUnavailable(str(error))
        return digest.hexdigest(),data,prepared

    def enable_background(self):
        if self.preparation is None:self.preparation=PreparationPool(4)

    def close(self):
        self._definition_observations.clear()
        self._scratch.close()
        if self.preparation is not None:self.preparation.close()

    def admit(self):
        if self.preparation is None:
            for revision,mesh in self.receiver.drain(collect=True):
                if revision not in self.revisions and revision not in self.unavailable_assets:
                    try: prepared = self._prepare_decoded(mesh)
                    except AssetUnavailable as error: prepared = error
                    self._admit_prepared(revision,mesh,prepared)
            return
        if self.source_header() is None:return
        for (slot,generation,revision),(identity,mesh,prepared) in self.preparation.ready():
            self.fragment_jobs.discard(revision)
            if self.source_header() is None:return
            previous=self.receiver.revisions.get(revision)
            if previous is not None and previous!=identity:raise ValueError('Reused asset revision')
            if revision not in self.revisions and revision not in self.unavailable_assets:
                self._admit_prepared(revision,mesh,prepared)
            self.receiver.revisions[revision]=identity
            self.receiver.channel.acknowledge(slot,generation)
        occupied={key[0] for key in self.preparation.pending}
        for slot in range(4):
            if slot in occupied:continue
            transfer=self.receiver.channel.asset_transfer(slot)
            if transfer is None:continue
            generation,revision,owner,mesh,refs=transfer
            # Bytes copied from a stable transport slot; workers never read IPC.
            submitted=self.preparation.submit((slot,generation,revision),
                lambda owner=owner,mesh=mesh,refs=refs:self._prepare_transfer(owner,mesh,refs))
            if submitted and owner & 0x80000000:
                self.fragment_jobs.add(revision)

    def source_header(self):
        if self.receiver.name != self.session:
            raise ValueError('Source session changed')
        header = struct.unpack('<16I', self.receiver.channel.read(OFFSET,64))
        if header[0] == 0:
            return None
        if header[:3] != (MAGIC,3,STORE_BYTES):
            raise ValueError('Source layout changed')
        if header[4:8] != self.session_words:
            raise ValueError('Source process stopped or changed')
        if not header[3]:return None # Parent may start UE before the native source attaches.
        if header[3] != self.source_pid or header[8]:
            raise ValueError('Source process stopped or changed')
        return header

    def observe_owners(self):
        if self.source_header() is None:return []
        rows=[]
        def retire(owner,revision,frame):
            if owner in self.retired_epochs:return
            self._definition_observations.pop(owner,None)
            self.retired_epochs[owner]=frame
            self.pending_retirements.append(dict(session=self.session,owner_epoch=owner,revision=revision,source_frame=frame))
        for index in self.receiver.channel.owner_indices():
            row=self.receiver.channel.sample_owner(index)
            # A publisher can be between guard writes. A single missed active
            # row can switch the scheduling anchor during an in-flight frame.
            # Retry once, accepting only a fresh coherent read, never the cache.
            previous=self.owner_slots.get(index)
            if row is None and previous and previous[0] not in self.retired_epochs:
                row=self.receiver.channel.sample_owner(index)
            if not row or row[45]!=index or not row[1] or not row[2] or row[4] not in (1,2):continue
            if previous and previous[0]!=row[1]:retire(*previous,row[2])
            self.owner_slots[index]=(row[1],row[7])
            if row[4]==2:retire(row[1],row[7],row[2])
            rows.append(row)
        return rows

    def snapshot(self,*,owners_observed=False,include_lights=False):
        if self.source_header() is None:return None
        if not owners_observed:self.observe_owners()
        # The existing transport validates the sealed frame and checksum.
        snapshot = frame_snapshot(self.receiver.channel, checksum=self._frame_checksum,
                                  include_identities=False)
        if snapshot is None:
            return None
        number, _, raw = snapshot
        if len(raw) != FRAME_BYTES:
            raise ValueError('Source frame layout changed')
        sequence, offered, frame, anchor, revision, count = struct.unpack_from('<QQ4I', raw)
        if sequence <= self.last_sequence:
            return None
        # Retirement may be newer than the last sealed frame. Keep its receipt
        # queued while the independent owner scan selects a live next anchor.
        if anchor in self.retired_epochs and frame <= self.retired_epochs[anchor]:
            return None
        instances = []
        unprepared = []
        invalid_preparation = []
        retirements = list(self.pending_retirements)
        camera = None
        seen = set()
        anchor_seen = False
        for index in range(count):
            row = struct.unpack_from('<96I', raw, 32 + index * 384)
            if row[2] != frame or row[4] != 1 or not row[48] or row[1] in seen:
                raise ValueError('Incoherent source owner')
            seen.add(row[1])
            if row[1] == anchor:
                if row[7] != revision or (row[94] | (row[95] << 32)) != sequence:
                    raise ValueError('Source anchor sequence mismatch')
                anchor_seen = True
            if row[1] in self.retired_epochs:
                if row[2] <= self.retired_epochs[row[1]]:
                    continue
                raise ValueError('Retired owner epoch reappeared')
            if any(row[42:45]):
                continue
            current_camera = (native_matrix(row[49:66]), native_matrix(row[66:83]),
                              struct.unpack('<6f', struct.pack('<6I', *row[83:89])))
            x, y, width, height, half_width, half_height = current_camera[2]
            if (not all(math.isfinite(v) for v in current_camera[2]) or min(x, y) < 0
                    or not 1 <= width <= 4096 or not 1 <= height <= 4096
                    or abs(width-2*half_width) > .001 or abs(height-2*half_height) > .001):
                raise ValueError('Invalid source viewport')
            if camera is not None and current_camera != camera:
                raise ValueError('Source cohort camera changed within frame')
            camera = current_camera
            damage=damage_state(struct.unpack_from('<5I',raw,32+((FRAME_BYTES-40)//404)*384+index*20),row[1],row[7])
            if row[7] not in self.revisions:
                try:pose=native_matrix(row[8:25])
                except ValueError:
                    invalid_preparation.append(row[1])
                    continue
                unprepared.append((row[1],row[7],row[5],row[6],pose,row[94] | (row[95] << 32),damage))
                continue
            content, owner, model, source = self.revisions[row[7]]
            if (row[1], row[5], row[6]) != (owner, model, source):
                raise ValueError('Cross-associated source asset')
            instances.append(dict(session=self.session, owner_epoch=owner, revision=row[7],
                                  asset=content, model=native_matrix(row[8:25]),
                                  owner_sequence=row[94] | (row[95] << 32),damage=damage))
        if not anchor_seen:
            raise ValueError('Source anchor missing')
        self.pending_retirements.clear()
        self.last_sequence = sequence
        result=dict(session=self.session, source_pid=self.source_pid, frame=number,
                    anchor=anchor, anchor_revision=revision,
                    sequence=sequence, offered=offered, camera=camera, instances=instances,
                    cohort_hash=struct.unpack_from('<Q',raw,len(raw)-8)[0], retirements=retirements)
        # Retain only preparation metadata, after the entire sealed frame passed
        # validation. This never becomes a fresh frame or an output pose.
        for instance in instances:
            self._definition_observations.pop(instance['owner_epoch'],None)
        for owner in invalid_preparation:self._definition_observations.pop(owner,None)
        context={key:result[key] for key in ('session','source_pid','frame','sequence',
                                            'anchor','anchor_revision','camera')}
        for owner,rev,model,source,pose,owner_sequence,damage in unprepared:
            self._definition_observations[owner]=(context,rev,model,source,pose,owner_sequence,damage)
        if include_lights:
            from effect_light_source import read
            result['effect_lights']=read(self.receiver.channel,self.source_pid,number)
        return result

    def take_definition_requests(self):
        """Release living observations after decode, without consuming a frame."""
        if not self._definition_observations or self.source_header() is None:return []
        requests=[]
        for owner,observation in list(self._definition_observations.items()):
            context,revision,model,source,pose,owner_sequence,damage=observation
            if owner in self.retired_epochs or revision in self.unavailable_assets:
                del self._definition_observations[owner]
                continue
            binding=self.revisions.get(revision)
            if binding is None:continue
            del self._definition_observations[owner]
            if (context['session']!=self.session or context['source_pid']!=self.source_pid
                    or binding[1:]!=(owner,model,source)):continue
            instance=dict(session=self.session,owner_epoch=owner,revision=revision,
                          asset=binding[0],model=pose,owner_sequence=owner_sequence,damage=damage)
            requests.append((dict(context,instances=[instance]),instance))
        return requests
