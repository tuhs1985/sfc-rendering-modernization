"""Timed trial only. Observe the two returned slots without waiting or modifying IPC."""
import json
import struct
import time

from cohort_diagnostics import COHORT_OFFSET, CELL_BYTES, OWNERS


class BreakTrace:
    def __init__(self):
        self.fragments = {}
        self.queued = {}
        self.outputs = []
        self.guards = [0,0]
        self.origins = 0
        self.until_ns = 0
        self.error = None

    def observe(self,service):
        if self.error or len(self.outputs)>=128:
            return
        try:
            self._observe(service)
        except (OSError,ValueError,KeyError,struct.error) as exc:
            self.error = str(exc)[:160]

    def _observe(self,service):
        now = time.perf_counter_ns()
        # First observed after a successful decode queue submission. One
        # event may cover several revisions or arrive while already polling.
        channel=service.receiver.channel
        for revision in getattr(service.reader,'fragment_jobs',()):
            if len(self.queued)>=64:break
            if revision not in self.queued:
                self.queued[revision]=dict(queued_ns=now,
                    wakes_at_queue=getattr(channel,'fragment_wakes',0),
                    timer_available=bool(getattr(channel,'fragment_timer',None)))
        origins = service.reader.origins
        if self.origins!=len(origins):
            self.origins = len(origins)
            for revision,origin in origins.items():
                fragment = origin.get('fragment')
                if fragment and revision not in self.fragments and len(self.fragments)<64:
                    self.fragments[revision] = dict(index=fragment['index'],observed_ns=now,
                                                    **self.queued.get(revision,{}))
                    self.until_ns = now+500_000_000
        if now>=self.until_ns:
            return
        for revision,item in self.fragments.items():
            if revision in service.published:
                item.setdefault('published_ns',now)
        read = service.receiver.channel.read
        for slot in range(2):
            # Cell guard + padding, then the v3 Manifest header and 52-byte members.
            pos = COHORT_OFFSET+64+(1+slot)*CELL_BYTES
            header = read(pos,64)
            guard, = struct.unpack_from('<I',header)
            if not guard or guard&1 or guard==self.guards[slot]:
                continue
            frame,anchor,revision,count,sequence,digest = struct.unpack_from('<4IQQ',header,24)
            if not frame or not 0<count<=OWNERS:
                continue
            members = read(pos+64,52*count)
            if read(pos,4)!=header[:4]:
                continue
            self.guards[slot] = guard
            self.outputs.append(dict(frame=frame,sequence=sequence,hash=digest,
                observed_ns=now,slot=slot,anchor=(anchor,revision),
                members=[struct.unpack_from('<II',members,52*i) for i in range(count)]))

    def save(self,path):
        path.write_text(json.dumps(dict(fragments=self.fragments,outputs=self.outputs,queued=self.queued,
            error=self.error,limit_reached=len(self.outputs)>=128)),encoding='utf-8')
