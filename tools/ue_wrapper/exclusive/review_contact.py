"""Read sealed, copied-client observations only. No write path, live attach or MCP enrolment."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

from contact_trace import (PROBE, LEGACY_PROBE, TRIAL, NAMES, PACKED, Contact,
                           GLYPH_MISSES, ROW, decode, WorldContact, WORLD_PROBE, EffectsContact, EFFECTS_PROBE)
from world_commands import Samples
import contact_replay
from draw_visibility import journal
import fleet_storage as storage
from operation_trace import demand
import source_maps as graphics
from stage_contact import HERE, ROOT
sys.path.insert(0,str(HERE.parent))
from gameplay_mcp import catalog, primary, recording, work

ISSUES=('reserved image manager pairing placement count unaccounted indices device site '
        'stage surface map source reset overlapping content depth untracked scope return').split()


def analyze(rows,meta,scenes,*,samples=None):
    """Join by scene and draw ordinal. A batch may cross a list, pass or owner boundary."""
    kinds=Counter()
    issues=Counter()
    stats=Counter()
    calls=Counter()
    sites=Counter()
    gates=Counter()
    examples=[]
    surfaces={}
    glyphs=Counter()
    misses=Counter()
    version=meta.get('version',Contact.version)
    effects=version==EffectsContact.version
    extra=effects or version==WorldContact.version
    demand(version in (72,Contact.version,WorldContact.version,EffectsContact.version) and
           (samples is None or (extra and samples.effects==effects)),
           'Unknown command source')
    if extra and samples is None:
        samples=Samples(effects=effects)
    zero_keys=0
    def gap(reason,seq):
        issues[reason]+=1
        if len(examples)<10:
            examples.append([seq,reason])

    current=desired=None
    device=selected=None
    draws=total=next_call=width=0
    valid_span=True
    last=previous_close=0
    scenes=iter(scenes)
    for seq,kind,*a in rows:
        demand(0<kind<len(NAMES),'Unknown contact record')
        name=NAMES[kind]
        if extra:
            samples.incoming(seq,name,a)
        elif kind>26:
            raise ValueError('Sample in an earlier journal')
        kinds[name]+=1
        if version==72:
            # The only two v72 increments of 'late' were a missed glyph or
            # a failed key() probe. Every failed lookup emitted a zero here.
            # BindNull always passes a literal null (no table lookup).
            if name=='image':
                zero_keys+=a[1:7].count(0)
            elif name=='applied':
                zero_keys+=not a[6]
            elif name=='state' and a[0]!=10:
                zero_keys+=not a[5]
            elif name=='content':
                zero_keys+=not a[3]
            elif name=='retire' and a[0]==17:
                zero_keys+=a[1:3].count(0)
        if name=='open':
            if current is not None:
                gap('missing_close',current.seq)
            item=next(scenes,None)
            demand(item is not None,'Extra OP scene')
            current,_,_,desired,_,_=item
            demand((seq,a[0],a[4])==(current.seq,current.frame,current.seq),
                   'Different scene sequence')
            # Scene journal brackets entry to Begin and entry to End. The new
            # close clock is the return from End, before the next Begin.
            if not previous_close<=current.start<=a[2]+(a[3]<<32)<=current.finish:
                gap('open_clock',seq)
            draws=total=next_call=0
            if width:
                gap('orphan_ranges',seq)
                width=0
            valid_span=True
        elif name=='closed':
            if not current or current.seq!=seq:
                gap('extra_close',seq)
                continue
            if draws!=a[1] or total!=a[4]:
                gap('device_count',seq)
            if next_call!=len(desired):
                gap('missing_placement',seq)
            if width:
                gap('range_without_draw',seq)
                width=0
            previous_close=a[5]+(a[6]<<32)
            if previous_close<current.finish:
                gap('close_clock',seq)
            stats['accepted_fans']+=a[2]
            stats['rejected_fans']+=a[3]
            current=desired=None
        elif name=='placed':
            if not current or current.seq!=seq or next_call>=len(desired):
                gap('extra_placement',seq)
                continue
            call=desired[next_call]
            next_call+=1
            demand((a[0],a[2])==(call.ordinal,call.kind),'Different draw ordinal')
            bound=bool(a[3] and a[4] and a[7]>a[6])
            if bound and not a[5]:
                demand(a[3]==call.owner and (not call.revision or a[4]==call.revision),
                       'Different intact owner')
            stats['linked' if bound else 'unresolved_placements']+=1
            stats['fragment_placements']+=bool(bound and a[5])
        elif name=='world_cue':
            demand(effects and current and next_call and call.kind==1 and call.owner and
                   call.revision and call.outcome==1 and not call.flags and
                   a[0]==call.ordinal and not bound,'Not a local primary')
        elif name=='listed':
            stats['lists_returned']+=bool(a[1])
            stats['lists_linked']+=bool(a[4])
        elif name=='pass':
            if selected is not None:
                gap('overlap_pass',seq)
            selected=(seq,a[0],a[1])
        elif name=='selected':
            if selected!=(seq,a[0],a[1]):
                gap('pass_end',seq)
            selected=None
            stats['pass_failures']+=not a[2]
            stats['pass_attempts']+=a[3]
            stats['pass_accepted']+=a[4]
        elif name=='accepted':
            if a[2]!=width or not a[3]:
                valid_span=False
            width+=a[3]
            stats['range_units']+=a[3]
        elif name=='device':
            demand(a[0]==last+1 and 1<=a[1]<=9 and a[2] in (1,2,4),'Wrong device sequence')
            last=a[0]
            if device:
                gap('missing_result',seq)
            device=(seq,a[0],a[1])
            sites[str(a[1])]+=1
            size=a[4] if a[2]==4 else a[3]
            stats['indices' if a[2]==4 else 'direct_vertices']+=size
            if not valid_span or width!=size or not size:
                gap('range_extent',seq)
            else:
                stats['matched_extents']+=1
            width=0
            valid_span=True
            if current and seq==current.seq and a[7]:
                draws+=1
                total+=size
            else:
                stats['outside_scene']+=1
        elif name=='applied':
            if not device or device[:2]!=(seq,a[0]):
                gap('state_owner',seq)
            stats['two_known_stages']+=a[3]==3
        elif name=='result':
            if device!=(seq,a[0],a[1]):
                gap('unbound_result',seq)
            calls[f'{a[2]:08x}']+=1
            device=None
        elif name=='texture':
            stats['bind_api_failed']+=bool(a[5]&0x80000000)
            stats['bind_wrapper_true']+=bool(a[4])
            stats['bind_unobserved']+=a[3]>1
        elif name=='content' and a[0]==13:
            stats['upload_copy_attempts']+=a[7]
        elif name=='image' or (name=='gate' and a[0]==26):
            surfaces.clear()
        elif name=='surface':
            stats['lock_depth_changes']+=a[4]!=a[5]
            role,image,generation,before,depth,pitch=a[1:7]
            last_map=surfaces.get(role)
            if before!=(last_map[2] if last_map else 0):
                gap('lock_entry',seq)
            if depth:
                demand(role in (1,2) and image and generation and 0<pitch<=131072,
                       'Unidentified active surface')
                surfaces[role]=(image,generation,depth,pitch)
            else:
                surfaces.pop(role,None)
        elif name=='glyph':
            writer,role,image,generation,x,y,w,h=a
            current_map=surfaces.get(role)
            demand(writer in (27,28) and current_map and current_map[:2]==(image,generation)
                   and w and h,'Glyph outside a live surface generation')
            glyphs['front' if role==1 else 'back']+=1
            glyphs['555' if writer==27 else '565']+=1
            glyphs['offset']+=bool(x or y)
            glyphs['negative_coordinate']+=bool((x|y)&0x80000000)
        elif name=='glyph_miss':
            demand(version in (Contact.version,WorldContact.version,EffectsContact.version) and a[0] in (27,28) and
                   0<a[1]<len(GLYPH_MISSES) and not any(a[3:]),'Invalid text rejection')
            misses[GLYPH_MISSES[a[1]]]+=1
        elif name=='gate':
            gates[str(a[0])]+=1
        elif name=='invalid':
            demand(0<a[0]<len(ISSUES),'Invalid source reason')
            gap('source_'+ISSUES[a[0]],seq)
    demand(kinds['open'] and next(scenes,None) is None and sum(kinds.values())==meta['events'] and
           kinds['invalid']==meta['unresolved'],'Missing OP events or scene')
    if current is not None or device or selected or width:
        gap('unfinished',last)
    legacy=version==72
    text=dict(destinations=kinds['glyph'],details=glyphs,rejected=misses,
              legacy_combined=meta['untracked'] if legacy else None,
              key_lookup_failures=None if legacy else meta['untracked'],
              verified_pixel_writes=False)
    if legacy and not any(meta[k] for k in ('other_thread','outstanding','lost')):
        # Some observed zeros can be genuine nulls. This is a lower bound,
        # never a reconstructed set of destinations or pixel writes.
        text['possible_key_misses']=min(zero_keys,meta['untracked'])
        text['minimum_glyph_misses']=meta['untracked']-text['possible_key_misses']
    return dict(events=kinds,counts=stats,device_sites=sites,returns=calls,gates=gates,text=text,
                gaps=issues,examples=examples,
                limits={k:meta[k] for k in ('prelude','other_thread','outstanding','untracked','lost')},
                suppression_allowed=False,**(dict(commands=samples.report()) if extra else {}))


def views(folder,route,two):
    """Reuse the MCP primary reader. Keep the recording out of the server's allowlist."""
    files={}
    for name in catalog.Run(folder.name,'005','').required():
        path=folder/name
        demand(path.resolve()==path and path.stat().st_size<=128*1024**2,'Unexpected reader input')
        files[name]=path.read_bytes()
    trace=json.loads(files['zoom-poses.json'])
    offers=recording.read_offers(files['zoom-poses.bin'],trace)
    hz=route['hz']
    boundary=recording.missions.boundaries(offers,trace,hz) if two else dict(missions=1)
    images=list(recording.timing.ROW.iter_unpack(files['image-timing.bin']))
    fleet=primary.Primary(files,route['pid'],hz,boundary,route,images,offers)
    return dict(scenes=len(fleet.views),summary=fleet.summary,camera=work.camera_summary(fleet,hz),
                boundary=boundary,enrolled=False)


def review(folder,*,samples=None):
    """Require the same clean exit and receipt before reading the three independent logs."""
    from verify_contact import record, identity
    def load(name):
        path=folder/(name+'.json')
        demand(path.resolve()==path and path.stat().st_size<=4*1024**2,'Unexpected metadata')
        return json.loads(path.read_bytes())
    result,manifest=load('result'),load('manifest')
    route,outer=load('layer-route'),load('outer-scenes')
    meta,translated=load('source-ops'),load('graphics-ops')
    proof=identity(record(result['layer_observer']['receipt'],archive=True))
    effects=manifest['probe']==EFFECTS_PROBE
    extra=effects or manifest['probe']==WORLD_PROBE
    expected=EFFECTS_PROBE if effects else WORLD_PROBE if extra else LEGACY_PROBE if proof['native_version']==72 else PROBE
    version=proof.get('effects_version' if effects else 'world_version') if extra else proof['native_version']
    missions=result['scene_missions']
    demand(type(missions) is int and missions==manifest['scene_missions'] and
           ((missions==2 and not extra) or (missions==1 and expected!=LEGACY_PROBE)),'Unexpected mission plan')
    demand(meta['version']==version==manifest['source_version'] and
           result['probe']==manifest['probe']==expected and result['presenter_trial']==TRIAL and
           result['layer_observer']==manifest['layer_observer']==proof and
           manifest['contact_component']==result['contact_component']==proof['contact'] and
           result['normal_game_exit'] and not result['error'] and result['broad_proxy_restored'] and
           result['original_critical_unchanged'] and result['launcher_settings_unchanged'] and
           not result['can_replace'] and not result['native_output'] and
           not result['original_suppressed'] and not result['suppression_allowed'] and
           not result['separation_qualified'] and not route['fixture'] and
           result['target_pid']==meta['pid'] and result['source_trace']==meta and
           result['outer_scenes']==outer and result['work_trace']==translated and
           result['layer_route']==route and all(meta[k]>0 and meta[k]==route[k]==translated[k]==outer[k]
             for k in ('pid','thread','hz')),'Unbound or partial contact session')
    path=folder/'source-ops.z'
    demand(path.resolve()==path and path.stat().st_size==meta['compressed']<=PACKED,'Bad source extent')
    raw=decode(path.read_bytes(),meta)
    scene_data=storage.load(folder,'outer-scenes'),storage.load(folder,'owner-draws')
    source=analyze(ROW.iter_unpack(raw),meta,journal(*scene_data),samples=samples)
    data=dict(source=source,receipt=proof['receipt'],suppression_allowed=False,unverified={})
    def pair(rows,closed,initial,tail):
        demand(not meta['other_thread'] and not meta['outstanding'] and
               not (set(source['gaps'])-{'source_placement'}),'Incomplete source intervals')
        return contact_replay.replay(rows,closed,initial,tail,ROW.iter_unpack(raw),journal(*scene_data))
    for name,check in (('translated',lambda:graphics.inspect(folder,route,replay=pair)),
                       ('mcp',lambda:views(folder,route,missions==2))):
        try:
            data[name]=check()
        except (ValueError,AssertionError,KeyError,OSError) as exc:
            data['unverified'][name]=str(exc) or type(exc).__name__
    return data


if __name__=='__main__':
    if len(sys.argv)!=2 or not re.fullmatch(r'\d{8}-\d{6}-\d{6}-in-game',sys.argv[1]):
        raise SystemExit('Usage: review_contact.py <closed run name>')
    path=ROOT/'artifacts/remix-runtime/runs'/sys.argv[1]
    demand(path.resolve()==path,'Unexpected run path')
    report=review(path)
    print(json.dumps(report,indent=2))
    if report['unverified']:
        raise SystemExit(1)
