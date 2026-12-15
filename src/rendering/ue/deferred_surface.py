"""Optional surface worker. Only the poller owns the catalogue and job queue."""
from collections import deque
from copy import deepcopy
from dataclasses import dataclass
import json
import os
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
        self.jobs=PreparationPool(1)
        self.queue=deque()
        self.waiting={}
        self.ready={}
        self.catalogue={}
        self.revision_count=0
        self.failures={}
        self.unqualified={}
        self.notified=0

    def enqueue(self,reader,snapshot,instance):
        if self.jobs.closed or reader.session!=self.session:return
        # Called once, only after the base worker accepts this revision.
        metadata=deepcopy(self.publisher.metadata(reader,snapshot,instance))
        self.queue.append(metadata)

    def _current(self,reader,meta):
        rev=meta['asset']['revision']
        owner=meta['owner_epoch']
        binding=meta['source_binding']
        return (reader.session==self.session==meta['session'] and reader.source_pid==binding['pid']
                and owner not in reader.retired_epochs
                and reader.revisions.get(rev)==(meta['asset']['content'],owner,binding['model'],binding['source'])
                and reader.origins[rev]['packet_sha256']==meta['source_packet_sha256'])

    def _start(self,reader):
        while self.queue and not self.jobs.pending:
            meta=self.queue.popleft()
            if not self._current(reader,meta):continue
            revision=meta['asset']['revision']
            inputs=capture(reader,revision)
            if meta['fragment'] and len(inputs.revisions)==1:
                self.waiting[revision]=meta
                self.unqualified[revision]='Missing parent revision'
                continue
            self.jobs.submit(revision,lambda:self._prepare(inputs,meta))

    def _prepare(self,inputs,meta):
        revision=meta['asset']['revision']
        try:
            frame=self.publisher.projection.frame(inputs,revision)
            if not frame['qualified']:return meta,inputs,'retry',frame['reason']
            surface=self.publisher.surface.prepare(inputs,revision,frame)
            if not surface:
                reason=getattr(self.publisher.surface,'footprint_error',None) or 'No surface mapping'
                return meta,inputs,'failed',reason
            stem=f"{meta['asset']['content']}-{meta['owner_epoch']}-{revision}"
            patch=dict(meta,asset_reference=stem+'.json',ue_damage_projection=frame,ue_surface_damage=surface)
            path=self.publisher.folder/(stem+'.surface.json')
            path.parent.mkdir(parents=True,exist_ok=True)
            pending=path.with_suffix('.pending')
            pending.write_text(json.dumps(patch,separators=(',',':')),encoding='utf-8')
            os.replace(pending,path)
            return meta,inputs,'ready',None
        except Exception as error:
            # Optional detail cannot take down base delivery. Keep evidence.
            return meta,inputs,'failed',f'{type(error).__name__}: {error}'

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
            elif status=='retry':
                self.unqualified[revision]=reason
                if capture(reader,revision).revisions!=inputs.revisions:self.queue.append(meta)
                else:self.waiting[revision]=meta
            else:self.ready[revision]=(meta,inputs)
        for revision,(meta,inputs) in list(self.ready.items()):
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
            else:self.notified+=1
        if allow_start:self._start(reader)

    def close(self):
        self.queue.clear()
        self.waiting.clear()
        self.ready.clear()
        self.jobs.close()
