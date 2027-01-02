"""One-way copy of already sealed telemetry. Never read or acknowledge the game's queues."""
import json
import struct
import time

from zoom_timing import MAGIC, HEADER, OWNER

STALE_MS = 250
MAX_OWNERS = 256


class PoseMirror:
    def __init__(self, slot, session, mode, hz):
        self.slot, self.session, self.mode, self.hz = slot,session,mode,hz
        self.previous = None
        self.pos, self.records, self.events = len(MAGIC),0,0
        self.mission = self.number = self.epoch = self.view = 0
        self.bounds = self.display = self.first_seen_ns = None
        self.invalid = False
        self.seen_frame = self.seen_sequence = self.seen_sample = 0
        self.changes = self.omissions = 0

    def _roster(self, events):
        if not self.events<=len(events)<=128:
            raise ValueError('Missing roster history')
        for index in range(self.events,len(events)):
            e = events[index]
            if e['kind']=='first intact' and not self.mission and self.epoch<e['epoch']<0x80000000:
                self.number += 1
                self.mission = self.number
                self.epoch = e['epoch']
            elif e['kind']=='empty' and self.mission and self.epoch<=e['last_epoch']<0x80000000:
                self.epoch = e['last_epoch']
                self.mission = 0
            else:
                raise ValueError('Ambiguous roster sequence')
        self.events = len(events)

    def _sample(self, trace):
        if trace.records<self.records or self.pos>len(trace.data):
            raise ValueError('Capture changed')
        payload = b''
        frame = seq = when = None
        while self.records<trace.records:
            start = self.pos
            frame, seq, when, _, n, *mat = HEADER.unpack_from(trace.data,start)
            self.pos += HEADER.size+n*OWNER.size
            if (self.pos>len(trace.data) or n>MAX_OWNERS or frame<=self.seen_frame or
                    seq<=self.seen_sequence or when<=self.seen_sample):
                raise ValueError('Incomplete or stale offer')
            self.records += 1
            self.seen_frame,self.seen_sequence,self.seen_sample = frame,seq,when
            if self.records==trace.records:
                self.bounds = tuple(mat[32:36])
                payload = bytes(trace.data[start:self.pos])
            else:
                self.omissions += 1
        if self.pos!=len(trace.data):
            raise ValueError('Partial offer')
        return payload,frame,seq,when

    def sample(self, trace, roster, state, truncated=False, *, damage=()):
        if self.slot.disconnected.value or self.invalid:
            return
        source = state['latestShown']
        # Focus and a restored control route can change even on the same image.
        # Carry those changes in the view ID across skipped publications.
        route = (bool(state['hostActive']),bool(state.get('nativeActive')),bool(state['controlReady']),
                 state.get('inputReleases',0),state.get('transitionCount',0),state.get('transitionResumed',0))
        stamp = (trace.records,len(roster),source,state['generation'],state['transitionPhase'],
                 state['hostActive'],state['controlReady'],state['width'],state['height'],
                 state['stop'],state['error'],trace.errors,trace.dropped,truncated,route,state.get('held',0))
        if stamp==self.previous:
            return
        prior = self.previous
        observed_ns = time.perf_counter_ns()
        if not source:
            self.first_seen_ns = None
        elif not prior or source!=prior[2]:
            self.first_seen_ns = observed_ns
        self.previous = stamp
        self.changes += 1
        self.invalid = bool(state['error'] or state['stop'] or trace.errors or trace.dropped or truncated)
        payload = b''
        frame = seq = when = None
        if not self.invalid:
            try:
                self._roster(roster)
                if prior and source<prior[2]:
                    raise ValueError('Source went backwards')
                payload,frame,seq,when = self._sample(trace)
            except (ValueError,KeyError,TypeError,IndexError,OverflowError,struct.error):
                self.invalid = True
        if self.invalid:
            stage = 'incomplete'
        elif state['transitionPhase']:
            stage = 'waiting panel'
        elif not source:
            stage = 'loading'
        elif not self.mission:
            stage = 'outside roster'
        else:
            stage = 'native offer' if payload else 'display counters'
        if stage!='native offer':
            payload = b''
            frame = seq = when = None
        changed = (self.mission,state['generation'],state['width'],state['height'],
                   self.bounds,state['transitionPhase'],route)
        if self.display!=changed:
            self.view += 1
            self.display = changed
        head = dict(session=self.session,mode=self.mode,mission=self.mission or None,view=self.view,
                    observed_ns=observed_ns,stage=stage,source_image=source or None,
                    source_first_observed_ns=self.first_seen_ns,held=state.get('held',0),
                    transition_phase=state['transitionPhase'],transition_count=state.get('transitionCount'),
                    transition_resumed=state.get('transitionResumed'),
                    source_changed=bool(source and (not prior or source!=prior[2])),
                    generation=state['generation'],extent=[state['width'],state['height']],
                    frame=frame,sequence=seq,offer_qpc=when,frequency_hz=self.hz,
                    repeats=state['repeats'],host_active=bool(state['hostActive']),
                    input_route_ready=bool(state['controlReady']),skipped_offers=self.omissions,
                    incomplete=self.invalid,capture_count=self.changes)
        if self.mode in ('synthetic','synthetic-gpu') and payload and damage:
            # Synthetic telemetry carries an exact pose key. Never extrapolate to a later frame.
            head['damage'] = [d for d in damage if d['frame']==frame and d['sequence']==seq][:MAX_OWNERS]
        self.slot.put(json.dumps(head,separators=(',',':')).encode('ascii'),payload)
