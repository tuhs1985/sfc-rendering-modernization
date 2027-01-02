"""Read one reviewed snapshot, maintaining separate offer, image and sampling clocks."""
import bisect
from collections import Counter
import hashlib
import json
import math
import secrets
import sys

from . import catalog

PAIRING = catalog.ROOT/'tools/ue_wrapper/pairing'
if str(PAIRING) not in sys.path:
    sys.path.insert(0,str(PAIRING))
import audit_missions as missions
import audit_zoom
import paired_compare
import paired_delivery
import paired_review as review
import pairing_timing as timing
import zoom_timing as zoom


def require(condition):
    if not condition:
        raise ValueError('Inconsistent retained evidence')


def rows(values):
    return [list(values[i:i+4]) for i in range(0,16,4)]


def camera(parts):
    view, projection, bounds = parts
    return dict(view=view,projection=projection,viewport=list(bounds[:4]),half_extent=list(bounds[4:]))


def read_offers(raw, trace, *, poses=True):
    """Use the application trace ABI on sealed bytes. Large fleet calls live in a separate journal."""
    require(raw.startswith(zoom.MAGIC) and len(raw)==trace['bytes'] and
            not trace['dropped'] and not trace['errors'] and 0 < trace['records'] <= 32768)
    pos = len(zoom.MAGIC)
    result = []
    while pos<len(raw):
        require(pos+zoom.HEADER.size <= len(raw))
        frame, seq, stamp, digest, count, *mat = zoom.HEADER.unpack_from(raw,pos)
        pos += zoom.HEADER.size
        require(frame and seq and stamp and count<=256 and pos+count*zoom.OWNER.size<=len(raw)
                and all(map(math.isfinite,mat)) and mat[34]>0 and mat[35]>0)
        instances = []
        if poses:
            for i in range(count):
                owner, revision, *model = zoom.OWNER.unpack_from(raw,pos+i*zoom.OWNER.size)
                require(owner and revision and all(map(math.isfinite,model)))
                instances.append(dict(owner_epoch=owner,revision=revision,model=rows(model)))
        pos += count*zoom.OWNER.size
        result.append(dict(frame=frame,sequence=seq,offered=stamp,cohort_hash=digest,instances=instances,
                           camera=(rows(mat),rows(mat[16:]),tuple(mat[32:]))))
    require(len(result)==trace['records'])
    return audit_zoom.ordered(result,('frame','sequence','offered'))


def resources(files, result, frequency):
    data = files['performance/samples.jsonl']
    summary = json.loads(files['performance/summary.json'])
    targets = json.loads(files['performance/targets.json'])
    samples = [json.loads(row) for row in data.splitlines()]
    require(summary['schema']=='sfc.performance.v1' and not summary['error']
            and summary['stop_reason']=='stop' and summary['bytes']==len(data)
            and summary['samples']==len(samples) and targets['sfc']==result['target_pid'])
    ticks = [review.stamp(s,frequency) for s in samples]
    require(ticks and all(a<b for a,b in zip(ticks,ticks[1:])))
    for role in ('sfc','ue'):
        seen = set()
        exited = False
        for sample in samples:
            p = sample['processes'].get(role)
            if not p:
                continue
            require(p['pid']==targets.get(role))
            if p.get('exited') is True:
                require(bool(seen))
                exited = True
                continue
            require(not exited and p['creation_ticks']>0)
            seen.add(p['creation_ticks'])
        require(len(seen)==int(role in targets))
    return samples,ticks,targets


class Recording:
    def __init__(self, source):
        run, files = catalog.snapshot(source)
        self.source, self.run = source, run
        self.session = secrets.token_hex(12)
        manifest = json.loads(files['manifest.json'])
        result = json.loads(files['result.json'])
        trace = json.loads(files['zoom-poses.json'])
        require(result['probe']==manifest['probe'] and result['target_pid']>0 and
                all(result.get(k) is True for k in ('normal_game_exit','launcher_settings_unchanged',
                      'broad_proxy_restored','original_critical_unchanged','final_report_complete')))
        self.offers = read_offers(files['zoom-poses.bin'],trace,poses=source!='fleet-005')
        self.events = {}
        self.images = []
        self.fleet = self.work = None
        arm = run.arm
        self.stage = {'A':'enhanced offer recorded before effects','B':'native SFC presentation',
                      'C':'native SFC images presented in UE','005':'native primary draw observation',
                      'WORK':'native graphics and primary draw observation'}[arm]
        self.report = dict(disposition=result['result'],stage=self.stage,
                           control_id=hashlib.sha256(json.dumps(manifest['launcher_settings_before'],
                                                               sort_keys=True).encode()).hexdigest(),
                           recorded_poses=len(self.offers),first_offer_frame=min(self.offers),
                           last_offer_frame=max(self.offers),boundary=dict(enhanced_reset=None),
                           pixels=False,visibility='unknown',damage=None,delivery=None,
                           missing=['retained game pixels','display scanout','independent visual confirmation',
                                    'damage level on these pose records'])
        if arm=='A':
            self._enhanced(files,manifest,result,trace)
        else:
            self._presentation(files,manifest,result,trace)
        self.report['frequency_hz'] = self.hz
        self.report['sampled_foreground'] = dict(Counter(s['zoom']['foreground'] for s in self.samples))
        self.report['focus_changes'] = sum(a['zoom']['foreground']!=b['zoom']['foreground']
                                           for a,b in zip(self.samples,self.samples[1:]))
        self.report['focus_expected'] = self.role

    def _monitor(self, files, result, hz, role):
        require(type(hz) is int and hz>0)
        self.hz, self.role = hz, role
        self.samples,self.ticks,targets = resources(files,result,hz)
        self.focus = review.focus_windows(self.samples,role,hz)
        return targets

    def _enhanced(self, files, manifest, result, trace):
        require(manifest.get('mission_timing') is True and not result.get('error')
                and manifest['performance_monitor'].get('zoom') is True)
        meta = json.loads(files['NATIVE-GATE-001.json'])
        h = meta['header']
        require(result['probe']=='UE-COHORT-REPLACEMENT-001' and result['native_output'] is True
                and h==result['native_gate']['header'] and h['pid']==result['target_pid'] and h['policy']==2
                and not any(h[k] for k in ('error','invalid','partial','active','dropped'))
                and meta['raw_records']==result['native_gate']['raw_records'])
        targets = self._monitor(files,result,h['frequency'],'sfc')
        missions.match_samples(self.samples,targets,h)
        missions.match_summary(result['performance_monitor'],json.loads(files['performance/summary.json']),
                               len(files['performance/samples.jsonl']),len(self.samples))
        offers = missions.counted(files['NATIVE-GATE-001.bin'],h,meta['raw_records'])
        profile = files['ue-source/appearance-profile.json']
        values = json.loads(profile)['values']
        self.report.update(profile_sha256=hashlib.sha256(profile).hexdigest(),
                           quality={k:values[k] for k in ('quality_scale','quality_aa','quality_sampling',
                                                           'quality_interior_aa')})
        self.report['missing'].append('display return times')
        self.events = {row['frame']:row for row in offers}
        require(len(self.events)==len(offers))
        if self.source=='enhanced-two':
            # Use the same counted requests, retirement, clocks and join rules as the
            # independent control audit, solely over these sealed in-memory inputs.
            source = result['source_inspection']
            native = source['native_owner_counters']
            labels = {(r['owner_epoch'],r['revision']):r['model'] for r in native['owners']}
            boundary = missions.budgets(self.offers,trace,offers,self.hz,native=native)
            summaries = boundary.pop('missions')
            cut = boundary['retired_frame']
            for idx,summary in enumerate(summaries,1):
                rows = [row for row in offers if (row['frame']<=cut)==(idx==1)]
                require(len(rows)==summary['startup_offers']+summary['steady_offers'])
                relevant = [self.offers[r['frame']] for r in rows if r['frame'] in self.offers]
                active = paired_compare.focus_intersections(review.timeline(relevant),self.focus)
                summary.update(missions.delivery(rows,self.offers,labels,self.hz),mission=idx,
                               last_frame=rows[-1]['frame'],focused_seconds=sum(y-x for x,y in active)/self.hz,
                               focused_resources=review.resources(self._periods(active),False),
                               fallbacks=summary['startup_fallbacks']+summary['steady_fallbacks'])
            self.report.update(boundary=dict(boundary,trial='A',disposition=result['result']),
                               missions=summaries,packed=source['packed_images'],presentation=source['ue_presentation'],
                               scope='Two measured direct replacement windows. Counts are cohort offers, not flashes.')
            return

        startup = audit_zoom.single_mission(offers,self.hz)
        for item in offers:
            require(item['policy']==2 and item['start']<=item['offered']<=item['presented'])
            audit_zoom.join(item,self.offers)
        summary = missions.delivery(offers,self.offers,{},self.hz)
        active = paired_compare.focus_intersections(review.timeline(list(self.offers.values())),self.focus)
        summary.update(mission=1,first_frame=offers[0]['frame'],last_frame=offers[-1]['frame'],
                       startup_offers=sum(startup),steady_offers=len(offers)-sum(startup),
                       fallbacks=sum(x['outcome']!=2 for x in offers),
                       unmatched_poses=sum(x['frame'] not in self.offers for x in offers),
                       resources=review.resources(self._periods(active),False))
        self.report.update(missions=[summary],
                           scope='Single measured offer window. Fallback counts are not visible flashes.')
        self.report['missing'].append('second measured mission')

    def _periods(self, spans):
        return [[s for s,t in zip(self.samples,self.ticks) if a<=t<=b] for a,b in spans]

    def _presentation(self, files, manifest, result, trace):
        doc = json.loads(files['presentation.json'])
        arm = self.run.arm
        if arm=='WORK':
            from . import work
            work.verify_trial(manifest,result,result['layer_route'],files)
            role = work.TRIAL
        else:
            role = 'B-passive-origins' if arm=='005' else arm
        native = arm!='C'
        prefix = '' if native else 'presentation/'
        controls = manifest['paired_control']
        require(manifest['presenter_trial']==result['presenter_trial']==role and
                controls==result['paired_control'] and controls['tactical_pose_capture'] is True
                and manifest['native_output'] is False and manifest['original_suppressed'] is False and
                doc['final']==result['presenter_counters'] and not doc['final']['error'])
        targets = self._monitor(files,result,doc['timing']['frequency'],'sfc' if native else 'ue')
        require(targets['coordinator']==doc['final']['controlPid'])
        if not native:
            require(targets['ue']==doc['host_pid'] and targets['sfc']==doc['native_pid'])
        raw = files[prefix+'image-timing.bin']
        state = dict(doc['final'],native_only=native)
        summary = timing.summarize(raw,state,self.hz)
        require(summary['complete'] and dict(summary,frequency=self.hz)==doc['timing'])
        self.images = list(timing.ROW.iter_unpack(raw))
        self.report['extent'] = controls['extent']
        self.report['missing'].extend(['exact pose to displayed image identity','enhanced admission decisions'])
        if arm=='WORK':
            self.report['boundary'].update(trial=role,missions=1,disposition=result['result'])
        elif self.source!='fleet-005':
            result_boundary = missions.boundaries(self.offers,trace,self.hz)
            self.report['boundary'] = dict(result_boundary,trial=role,disposition=result['result'])
        self.report['delivery'] = dict(source_events=len(self.images),unique=None,repeats=summary['repeats'],
                                       drops=summary['dropped'],startup_panels=summary.get('loading_outputs',0),
                                       transition_panels=state.get('transitionPanels',0))
        if arm in ('WORK','005'):
            if arm=='005':
                require(result['probe']=='EXCLUSIVE-SCENE-005')
            from .primary import Primary
            self.fleet = Primary(files,result['target_pid'],self.hz,self.report['boundary'],
                                 result['layer_route'],self.images,self.offers)
            self.report.update(self.fleet.summary)
            self.report['missing'].append('independent return times for '+arm)
            if arm=='WORK':
                self.work = work.WorkLog(files,result['layer_route'],result['work_trace'],self.fleet,
                                         retired_buffers=self.run.retired_buffers)
                if self.run.retired_buffers:
                    self.report['missing'].append('strict graphics qualification and initial buffer maps')
                self.report['graphics'] = self.work.summary
                self.report['missing'].extend(['raw inputs','pause and UI intent','GPU execution',
                                               'draw ownership and pixel visibility'])
            return

        require(result['probe']=='PAIRED-NATIVE-001' and controls['timing_check'] is True
                and controls['timing_receipt'])
        self.blob = files[prefix+'delivery.bin']
        verified = paired_delivery.analyze(raw,self.blob,state,self.hz)
        require(verified['complete'] and not verified['fixture'] and
                verified==doc['delivery']==json.loads(files[prefix+'delivery.json']))
        self.report['delivery'].update(unique=verified['unique'],pending=verified['pending'])
        self.report['transition'] = review.transition_report(doc,controls,self.images,self.hz)
        if arm=='C':
            self.report['missing'].append('ordered final retirement receipt')
        # These particular retained sessions have a complete monotonic sequence
        # of unique present returns. A bracket is temporal context, never identity.
        self.return_ticks = [self._image(i+1)['output_return_qpc'] for i in range(len(self.images))]
        require(all(self.return_ticks) and all(x<y for x,y in zip(self.return_ticks,self.return_ticks[1:])))
        self.interval_counts = Counter(bisect.bisect_right(self.return_ticks,o['offered'])
                                       for o in self.offers.values())
        inside = [n for i,n in self.interval_counts.items() if 0<i<len(self.return_ticks)]
        self.report['clock_context'] = dict(offers_between_returns=sum(inside),
                shared_intervals=sum(n>1 for n in inside),offers_without_both_sides=len(self.offers)-sum(inside),
                basis='SFC present returns' if native else 'UE present returns',matched=False)
        segments = review.timeline(list(self.offers.values()))
        require(len(segments)==2 and [x[0] for x in segments]==[
            self.offers[f]['offered'] for f in self.report['boundary']['first_intact_frames']])

        def measure(parts):
            spans = paired_compare.focus_intersections(parts,self.focus)
            return dict(review.delivery_window(spans,self.images,self.blob,self.hz,native),
                        resources=paired_compare.burden(self._periods(spans),self.hz,native))
        active = measure(segments)
        self.report.update(tactical=active,missions=[dict(mission=i,**measure([s]))
                                                    for i,s in enumerate(segments,1)],
                           outside_or_boundary=len(self.images)-active['source'],
                           scope='Focused tactical spans. CPU return times, no enhanced deadline applied.')

    def _adjacent(self, tick):
        if self.run.arm not in ('B','C'):
            return None
        pos = bisect.bisect_right(self.return_ticks,tick)
        def entry(index):
            if not 0<=index<len(self.return_ticks):
                return None
            stamp = self.return_ticks[index]
            return dict(image=index+1,qpc=stamp,delta_ms=(stamp-tick)*1000/self.hz)
        return dict(matched=False,at_or_before=entry(pos-1),after=entry(pos),
                    offers_in_interval=self.interval_counts[pos] if 0<pos<len(self.return_ticks) else None)

    def info(self):
        return dict(source=self.source,session=self.session,run=self.run.name,mode='recorded',
                    arm=self.run.arm,stage=self.stage,control=False,live=False,pixels=False,
                    graphics_work=self.work is not None,
                    freshness='archived',missing=self.report['missing'],damage=False,
                    limits=dict(page=32,images=len(self.images),first_offer=self.report['first_offer_frame'],
                                last_offer=self.report['last_offer_frame']))

    def _sample(self, tick):
        pos = bisect.bisect_left(self.ticks,tick)
        if not 0<pos<len(self.ticks) or self.ticks[pos]-self.ticks[pos-1]>self.hz//3:
            return None
        index = min((pos-1,pos),key=lambda i:abs(self.ticks[i]-tick))
        sample = self.samples[index]
        gpu = sample['gpus'][0] if len(sample['gpus'])==1 else {}
        return dict(qpc=self.ticks[index],offset_ms=(self.ticks[index]-tick)*1000/self.hz,
                    focus=sample['zoom']['foreground'],sampled_only=True,**{
                    k:gpu.get(k) for k in ('graphics_mhz','gpu_percent','vram_used_bytes')})

    def _image(self, image):
        reply = dict(image=image,frame=None,mission=None,pixels=None,status='unavailable',
                     reason='No pixels retained. Image sequence and ship frame are different clocks.')
        if not 0<image<=len(self.images):
            reply['reason'] = 'No such source image in this recording.'
            return reply
        row = self.images[image-1]
        reply.update(source_qpc=row[0],extent=self.report['extent'],output_return_qpc=None)
        if self.run.arm in ('B','C'):
            entry = paired_delivery.DETAIL.unpack_from(self.blob,
                          paired_delivery.HEAD.size+(image-1)*paired_delivery.DETAIL.size)
            reply.update(entered_qpc=entry[0],output_return_qpc=entry[1 if self.run.arm=='B' else 4] or None)
        return reply

    def query(self, name, args):
        common = dict(source=self.source,session=self.session,stage=self.stage,mode='recorded',
                      frequency_hz=self.hz,freshness='archived',status='observed')
        if name=='get_trial_report':
            return {**common,**self.report}
        if name=='get_graphics_work':
            if not self.work:
                return dict(common,status='unavailable',reason='No native operation log in this recording.')
            return {**common,**self.work.query(args)}
        if name=='get_game_frame':
            return {**common,**self._image(args['image'])}
        if name=='get_performance' and 'frame' not in args:
            return dict(common,missions=self.report['missions'],delivery=self.report['delivery'],
                        tactical=self.report.get('tactical'),focus_changes=self.report['focus_changes'])
        frame = args['frame']
        common.update(frame=frame,mission=None)
        offer = self.offers.get(frame)
        cut = self.report['boundary'].get('retired_frame')
        actual = self.fleet.views.get(frame) if self.fleet else None
        event = self.events.get(frame)
        if not (offer or actual or event):
            return dict(common,status='unavailable',reason='No observation for this exact frame.')
        if actual or offer or event:
            common['mission'] = 2 if cut and frame>cut else 1
        if actual and actual['native_interval']:
            common['native_interval'] = actual['native_interval']
        common.update(stage=self.stage if not actual else 'native primary model submission',
                      qpc=actual['tick'] if actual else (offer or event)['offered'],
                      sequence=offer['sequence'] if offer else None,
                      offer_qpc=offer['offered'] if offer else None)
        if name=='get_performance':
            admission = None
            if event:
                admission = dict(outcome='inserted' if event['outcome']==2 else 'fallback',
                                 reason=event['reason'],budget_us=event['adaptive_budget_us'],
                                 offer_qpc=event['offered'],elapsed_ms=(event['presented']-event['start'])*1000/self.hz)
            return dict(common,sample=self._sample(common['qpc']),admission=admission,
                        adjacent_returns=self._adjacent(common['qpc']))
        if self.fleet:
            if not actual:
                return dict(common,status='unavailable',reason='No primary view for this frame.')
            return self.fleet.observe(name,args,common)
        if not offer:
            return dict(common,status='unavailable',reason='No matching offer pose.')
        if name=='get_camera':
            return dict(common,camera=camera(offer['camera']))
        ships = [dict(owner=i['owner_epoch'],revision=i['revision'],kind='ship' if missions.intact(
                      i['owner_epoch']) else 'fragment',model=i['model'],visible=None,damage=None)
                 for i in offer['instances']]
        return page(common,ships,args.get('offset',0),'prepared offer members')


def page(common, items, offset, scope):
    if offset>len(items):
        return dict(common,status='unavailable',reason='Page outside observation.')
    end = min(offset+32,len(items))
    return dict(common,scope=scope,total=len(items),items=items[offset:end],
                next_offset=end if end<len(items) else None)
