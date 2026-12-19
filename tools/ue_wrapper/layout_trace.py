"""Opt-in observer of actual reservations. Never reads assets or writes in the frame loop."""
import json
from threading import Lock
from time import perf_counter_ns

LIMIT=1024*1024


class LayoutTrace:
    def __init__(self,service):
        self.session=service.reader.session
        self.data=bytearray()
        self.dropped=0
        self.error=None
        self.guard=Lock()
        self.seen=set()
        self.bound=set()
        self.last_sequence=None
        self.last_ns=None
        self.frame=None
        self.retired_count=0
        if not service.surfaces:
            raise ValueError('Select a Surface stamps profile for this checkout')
        lib=service.surfaces.library
        self.original=lib.choices
        lib.choices=self

    def record(self,event,**fields):
        try:
            row=dict(event=event,session=self.session,observed_ns=perf_counter_ns(),**fields)
            raw=(json.dumps(row,separators=(',',':'))+'\n').encode()
            if len(self.data)+len(raw)>LIMIT:
                self.dropped+=1
            else:
                self.data.extend(raw)
        except Exception as exc:
            self.error=str(exc)[:160]

    def choose(self,session,epoch,model,available,retired):
        # Serialize the observation with the real decision. Never make a second choice.
        with self.guard:
            group=(session,model)
            prior=self.original.owners.get(group,{})
            repeated=epoch in prior
            used=set(prior.values())
            chosen=self.original.choose(session,epoch,model,available,retired)
            reserved=self.original.owners[group].get(epoch)==chosen
            self.record('choice',owner=epoch,model=model,layout=chosen+1,
                        available=[i+1 for i in available],unused=[i+1 for i in available if i not in used],
                        repeated=repeated,reserved=reserved,compatible=chosen in available)
            return chosen

    def retire(self,session,retired):
        with self.guard:
            released=[(model,owner,value) for (_,model),owners in self.original.owners.items()
                      for owner,value in owners.items() if owner in retired]
            self.original.retire(session,retired)
            for model,owner,value in released:
                self.record('released',owner=owner,model=model,layout=value+1,frame=retired[owner])

    def observe(self,service):
        if self.error or self.dropped:return
        try:
            snap=service.last
            reader=service.reader
            lib=service.surfaces.library
            if snap and self.last_sequence!=snap['sequence']:
                now=perf_counter_ns()
                with self.guard:
                    if self.last_ns and now-self.last_ns>2_000_000_000:
                        self.record('snapshot_gap',seconds=(now-self.last_ns)/1e9,
                                    previous_frame=self.frame,frame=snap['frame'])
                    self.last_ns=now
                    self.frame=snap['frame']
                    self.last_sequence=snap['sequence']
                    for item in snap['instances']:
                        owner=item['owner_epoch']
                        rev=item['revision']
                        if (owner,rev) in self.seen:continue
                        self.seen.add((owner,rev))
                        origin=reader.origins.get(rev,{})
                        fragment=origin.get('fragment') or {}
                        self.record('first_scene',owner=owner,revision=rev,frame=self.frame,
                                    sequence=self.last_sequence,model=origin.get('model_filename'),
                                    parent=fragment.get('parent_owner_epoch'))
            if self.retired_count!=len(reader.retired_epochs):
                with self.guard:
                    for owner in reader.retired_epochs.keys()-getattr(self,'retired',set()):
                        self.record('retired',owner=owner,frame=reader.retired_epochs[owner])
                    self.retired=set(reader.retired_epochs)
                    self.retired_count=len(self.retired)
            for rev,(meta,binding) in lib.ready.items():
                if rev in self.bound or rev not in lib.maps:continue
                self.bound.add(rev)
                with self.guard:
                    self.record('staged',owner=meta['owner_epoch'],revision=rev,model=binding.model,
                                lookup=lib.maps[rev].payload['lookup'],custom=bool(binding.pack))
        except Exception as exc:
            self.error=str(exc)[:160]

    def save(self,folder):
        with self.guard:
            try:
                (folder/'layout-events.jsonl').write_bytes(self.data)
            except OSError as exc:
                self.error=str(exc)[:160]
            return dict(bytes=len(self.data),limit=LIMIT,dropped=self.dropped,error=self.error)
