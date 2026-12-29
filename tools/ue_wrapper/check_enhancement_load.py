"""Compare saved mixed fleet inputs and actual GPU admission without touching SFC.

Pass the original run directory, the two intact transfer revisions in that
capture, a disposable prepared wrapper, a saved profile and a new output folder.
"""
import argparse
from collections import Counter
from contextlib import contextmanager, ExitStack, redirect_stdout
import hashlib
import json
from pathlib import Path
from threading import Lock
import time
from unittest.mock import patch

import qualify_native_gate as gate
import break_preload
import curved_layout
from damage_surface_preparation import SurfacePreparation
import enhancement_store as store
import mesh_decode
import native_gate
import roughness_maps
import source_reader
from source_service import SourceService

BASE=gate.ROOT/'artifacts/ue-foundation'


@contextmanager
def count_work():
    counts=Counter()
    lock=Lock()
    def watch(fn,key):
        def measure(*args,**kw):
            with lock:
                counts[key]+=1
            return fn(*args,**kw)
        return measure
    with ExitStack() as stack:
        for mod,fn,key in ((mesh_decode,'_decode_arrays','mesh'),(source_reader,'texture','image'),
                           (roughness_maps,'pixels','roughness'),(SurfacePreparation,'_layout','layout'),
                           (break_preload,'compile_mesh','breakup')):
            stack.enter_context(patch.object(mod,fn,watch(getattr(mod,fn),key)))
        yield counts


def scene(capture,rev,folder):
    path=capture/f'gate/LIVE-SCENE-001-asset-{rev}.bin'
    definition,=[f for f in (capture/'ue-source/definitions').glob(f'*-{rev}.json')
                 if not f.name.endswith('.surface.json')]
    data=json.loads(definition.read_bytes())
    if data['asset']['revision']!=rev:
        raise ValueError('Wrong captured asset')
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if data['source_packet_sha256']!=digest:
        raise ValueError('Changed captured input')
    data.update(source_packet=str(path.resolve()))
    name=folder/f'input-{rev}.json'
    name.write_bytes(store.encode(data))
    return name


def gpu(args,folder,enabled,*,late=False,unavailable=False):
    folder.mkdir()
    output=folder/'native-replay'
    a,b=(scene(args.run,rev,folder) for rev in args.revisions)
    root=args.wrapper if enabled else folder
    renderer=BASE/'Shipping/package/Windows/SFCUEWrapper.exe'
    receiver=BASE/'gpu-exchange/ue_output_receiver.exe'
    if gate.CONTEXT.release:
        from release_manifest import verify,verified_role
        manifest=verify(gate.CONTEXT)
        renderer=verified_role(gate.CONTEXT,manifest,'renderer')
        receiver=verified_role(gate.CONTEXT,manifest,'output_receiver')
    started=None
    publication=[]
    first_commit=None
    base=SourceService._publish_catalogue
    feed=gate.FixtureFeed.__call__
    def begin(obj):
        nonlocal started,first_commit
        if started is None:
            started=time.perf_counter()
        if first_commit is None:
            raw=obj.channel.read(native_gate.OFFSET,256)
            if any(raw[:4]) and native_gate.header(raw)['commits']>0:
                first_commit=round((time.perf_counter()-started)*1000,1)
        return feed(obj)
    def record(obj,*p,**kw):
        result=base(obj,*p,**kw)
        if started:
            publication.append(round(1000*(time.perf_counter()-started),2))
        return result
    with (patch.object(curved_layout,'root',return_value=root/'data/curved-layouts'),
          patch.object(gate.FixtureFeed,'__call__',begin),patch.object(SourceService,'_publish_catalogue',record),
          count_work() as calls,(folder/'driver.log').open('w') as log,redirect_stdout(log)):
        gate.run(renderer,a,receiver,
                 BASE/'gpu-exchange/ue_native_gate_fixture.exe',output,replacement=True,cohort=True,
                 owners=6,damage_check=True,secondary_scene=b,late_member=late,appearance_profile=args.profile,
                 unavailable_member=unavailable,passive_ms=3000)
    raw=json.loads((output/'qualified.json').read_bytes())
    source=raw['service']
    registry=json.loads((output/'registry-admission.json').read_bytes())
    first={}
    bound=set()
    for line in (output/'applied-damage.jsonl').read_bytes().splitlines():
        event=json.loads(line)
        first.setdefault(event['owner'],event['observed_seconds'])
        if event['surface_bound']:
            bound.add(event['owner'])
    if first_commit is None or len(first)!=6:
        raise ValueError('Missing native or UE timing evidence')
    result=dict(enabled=enabled,late=late,unavailable=unavailable,work=dict(calls),publication_ms=publication,
                hits=source['enhancement_counts'],atlases=source['atlas_hits'],misses=source['atlas_misses'],
                first_commit_ms=raw['first_commit_ms'],commits=raw['commits'],owners=raw['seen_owners'],
                after_release_ms=first_commit,registry=registry,bound_owners=len(bound),
                ue_first_to_last_ms=round((max(first.values())-min(first.values()))*1000,1),
                partial=raw['partial'],invalid=raw['invalid'],damage=raw['damage_check'],
                asset_bytes=source['asset_bytes'],image_bytes=source['image_bytes'])
    (folder/'measured.json').write_bytes(store.encode(result))
    print(folder.name,first_commit,publication,dict(calls),result['hits'],len(bound),flush=True)
    if raw['partial'] or raw['invalid'] or not raw['commits'] or raw['seen_owners']!=6:
        raise ValueError('Mixed owner replay failed')
    # The seventh, deliberately invalid packet must attempt its own fallback
    # exactly once. No other member should need conversion.
    expected={'mesh':1} if unavailable else {}
    if enabled and (calls!=expected or source['atlas_hits']!=6 or len(bound)!=6
                    or source['enhancement_counts'].get('hit.mesh')!=6
                    or not source['enhancement_generation']):
        raise ValueError('Unexpected generation work or missing prepared owners')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('run','wrapper','profile','output'):
        p.add_argument(name,type=Path)
    p.add_argument('--revisions',type=int,nargs=2,required=True)
    p.add_argument('--cases',nargs='+',choices=('prepared','ordinary','late','unavailable'),default=['ordinary','prepared','prepared','ordinary'])
    args=p.parse_args()
    args.wrapper=args.wrapper.resolve()
    args.profile=args.profile.resolve()
    args.output=args.output.resolve()
    if not args.output.is_relative_to(BASE.resolve()):
        p.error('Use an isolated UE evidence folder')
    library=store.Library(args.wrapper)
    if not library.open():
        p.error('A separately prepared wrapper is required')
    original=args.profile.read_bytes(),library.marker.read_bytes()
    from evidence_storage import require_ue_space
    results=[]
    for i,mode in enumerate(args.cases):
        require_ue_space(BASE.parent)
        if not i:
            args.output.mkdir(exist_ok=False)
        row=gpu(args,args.output/f'{i}-{mode}',mode!='ordinary',
                late=mode=='late',unavailable=mode=='unavailable')
        if original!=(args.profile.read_bytes(),library.marker.read_bytes()):
            raise ValueError('Profile or selection changed during replay')
        results.append(row)
        pending=args.output/'summary.tmp'
        pending.write_bytes(store.encode(results))
        pending.replace(args.output/'summary.json')


if __name__=='__main__':
    main()
