"""Optional surface worker. Only the poller owns the catalogue and job queue."""
from collections import deque
from copy import deepcopy
from dataclasses import dataclass
import json
import os
import time
from types import MappingProxyType

from background_preparation import PreparationPool
import multi_scene as wire


@dataclass(frozen=True)
class SurfaceInputs:
    session: str
    revisions: object
    assets: object
    origins: object


def capture(reader,revision):
    """Copy just the binding and possible parents. SourceReader.Asset is frozen."""
    fragment=reader.origins[revision].get('fragment')
    rows={revision:reader.revisions[revision]}
    if fragment:
        root=fragment['parent_owner_epoch']
        rows.update((r,v) for r,v in reader.revisions.items()
                    if v[1]==root and not reader.origins[r].get('fragment'))
    assets={v[0]:reader.assets[v[0]] for v in rows.values()}
    origins={r:dict(fragment=deepcopy(reader.origins[r].get('fragment'))) for r in rows}
    return SurfaceInputs(reader.session,MappingProxyType(rows),MappingProxyType(assets),MappingProxyType(origins))


class DeferredSurface:
    """One fitter owns all layout/proof caches. At most one request per revision."""
    def __init__(self,publisher,session):
        self.publisher=publisher
        self.session=session
        from deferred_library import DeferredLibrary
        enhanced=getattr(publisher,'enhancements',None)
        self.library=DeferredLibrary(publisher.surface.profile,publisher.folder,
                                     enhanced.snapshot if enhanced else None)
        self.ordinary={}
        self.upgrades=deque()
        self.jobs=PreparationPool(1)
        self.queue=deque()
        self.waiting={}
        self.ready={}
        self.catalogue={}
        self.revision_count=0
        self.failures={}
        self.unqualified={}
        self.notified=0
        self.warm={}
        self.preload_errors={}

    def enqueue(self,reader,snapshot,instance):
        if self.jobs.closed or reader.session!=self.session:return
        # Called once, only after the base worker accepts this revision.
        metadata=deepcopy(self.publisher.metadata(reader,snapshot,instance))
        self.queue.append(metadata)
        self.library.enqueue(reader,metadata,instance)

    def _current(self,reader,meta):
        rev=meta['asset']['revision']
        owner=meta['owner_epoch']
        binding=meta['source_binding']
        return (reader.session==self.session==meta['session'] and reader.source_pid==binding['pid']
                and owner not in reader.retired_epochs
                and reader.revisions.get(rev)==(meta['asset']['content'],owner,binding['model'],binding['source'])
                and reader.origins[rev]['packet_sha256']==meta['source_packet_sha256'])

    def _start(self,reader):
        # A prepared model can display its base immediately. Give its optional
        # atlas the first chance instead of generating a competing layout. A
        # lookup for one owner never stalls another ship or the main channel.
        for _ in range(len(self.queue)+len(self.upgrades)):
            if self.jobs.pending:break
            meta,atlas=(self.queue.popleft(),None) if self.queue else self.upgrades.popleft()
            if not self._current(reader,meta):continue
            revision=meta['asset']['revision']
            if revision in getattr(self.publisher,"initial_surfaces",()):continue
            if not atlas and self.library.prefer_atlas(revision):
                self.queue.append(meta)
                continue
            inputs=capture(reader,revision)
            if not atlas and not self.library.checking.isdisjoint(inputs.revisions):
                self.queue.append(meta)
                continue
            if meta['fragment'] and len(inputs.revisions)==1:
                self.waiting[revision]=meta
                self.unqualified[revision]='Missing parent revision'
                continue
            if not atlas and not meta['fragment'] and revision in self.library.maps:
                atlas=(revision,self.library.maps[revision])
            # The worker qualifies the exact parent (there may be several LODs).
            # Snapshot staged maps here so it never reads the poller's live catalogue.
            candidates={r:self.library.maps[r] for r in inputs.revisions
                        if r!=revision and r in self.library.maps} if not atlas else {}
            self.jobs.submit(revision,lambda:self._prepare(inputs,meta,atlas,candidates))

    def _prepare(self,inputs,meta,atlas=None,candidates=None):
        revision=meta['asset']['revision']
        target=None
        try:
            frame=self.publisher.projection.frame(inputs,revision)
            if not frame['qualified']:return meta,inputs,'retry',frame['reason']
            target=frame.get('parent_revision') if meta['fragment'] else revision
            if candidates and target in candidates:
                atlas=(target,candidates[target])
            if atlas and atlas[0]!=target:
                return meta,inputs,'failed','Changed parent mapping'
            surface=(self.publisher.surface.prepare(inputs,revision,frame,atlas[1]) if atlas else
                     self.publisher.surface.prepare(inputs,revision,frame))
            if not surface:
                reason=getattr(self.publisher.surface,'footprint_error',None) or 'No surface mapping'
                raise ValueError(reason)
            stem=f"{meta['asset']['content']}-{meta['owner_epoch']}-{revision}"
            patch=dict(meta,asset_reference=stem+'.json',ue_damage_projection=frame,ue_surface_damage=surface)
            if atlas and not meta['fragment'] and getattr(atlas[1],'preload',None):
                try:
                    import break_preload
                    content=meta['asset']['content']
                    if content not in self.warm:
                        self.warm[content]=break_preload.publish(self.publisher.folder,stem,meta,
                                                                inputs.assets[content],atlas[1],self.publisher)
                    patch['ue_break_preload']=self.warm[content]
                except Exception as exc:
                    self.preload_errors[revision]=str(exc)[:160]
            path=self.publisher.folder/(stem+'.surface.json')
            path.parent.mkdir(parents=True,exist_ok=True)
            pending=path.with_suffix('.pending')
            pending.write_text(json.dumps(patch,separators=(',',':')),encoding='utf-8')
            # Windows can deny replacement during UE's short read of the first
            # sidecar. Retry on this optional worker only, with a fixed bound.
            for delay in (0,.005,.015,.035,.075,.15):
                if delay:time.sleep(delay)
                try:
                    os.replace(pending,path)
                    break
                except PermissionError:
                    if delay==.15:
                        pending.unlink(missing_ok=True)
                        raise
            return meta,inputs,'ready',None if atlas else target
        except Exception as error:
            # Optional detail cannot take down base delivery. Keep evidence.
            message=f'{type(error).__name__}: {error}'
            if not atlas and target is not None:
                return meta,inputs,'ordinary_failed',(target,message)
            return meta,inputs,'failed',message

    def _request_upgrade(self,meta,target):
        if target in self.library.maps:
            self.upgrades.append((meta,(target,self.library.maps[target])))
        else:
            self.ordinary.setdefault(target,[]).append(meta)

    def poll(self,reader,channel,*,allow_start=True):
        if self.jobs.closed:return
        if len(reader.revisions)!=self.revision_count:
            self.revision_count=len(reader.revisions)
            self.queue.extend(self.waiting.values())
            self.waiting.clear()
        for revision,(meta,inputs,status,reason) in self.jobs.ready():
            if not self._current(reader,meta):continue
            self.unqualified.pop(revision,None)
            if status=='failed':
                self.failures[revision]=reason
            elif status=='ordinary_failed':
                target,self.failures[revision]=reason
                self._request_upgrade(meta,target)
            elif status=='retry':
                self.unqualified[revision]=reason
                if capture(reader,revision).revisions!=inputs.revisions:self.queue.append(meta)
                else:self.waiting[revision]=meta
            else:self.ready[revision]=(meta,inputs,reason)
        for revision,(meta,inputs,target) in list(self.ready.items()):
            if not self._current(reader,meta):
                del self.ready[revision]
                continue
            if revision not in self.catalogue:continue
            del self.ready[revision]
            if meta['fragment'] and capture(reader,revision).revisions!=inputs.revisions:
                # Parent candidates changed during fitting. No worker is active
                # for this revision; re-evaluate before exposing the file.
                self.queue.append(meta)
                continue
            try:wire.notify_definition(channel,revision,self.catalogue[revision])
            except ValueError as error:self.failures[revision]=str(error)
            else:
                self.notified+=1
                self.failures.pop(revision,None)
                if target is not None:self._request_upgrade(meta,target)
        if allow_start:self._start(reader)
        self.library.poll(reader,self.catalogue,self._current,allow_start)
        while self.library.completed:
            target=self.library.completed.popleft()
            for meta in self.ordinary.pop(target,()):
                self.upgrades.append((meta,(target,self.library.maps[target])))

    def prepared_binding(self,reader,revision):
        """Poller-only lookup. Never wait or return a previous owner's atlas."""
        return self.library.binding(reader,revision,self._current)

    def close(self):
        self.queue.clear()
        self.ordinary.clear()
        self.upgrades.clear()
        self.waiting.clear()
        self.ready.clear()
        self.jobs.close()
        self.library.close()
