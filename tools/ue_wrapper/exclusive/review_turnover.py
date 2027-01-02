"""Post-exit audit of two *passive* battles in one game process.

The supervisor must witness the roster retiring. Neither missing models nor a
long render/reset interval implies a new mission or another second of grace.
"""
from draw_visibility import PRIMARY,PUBLISHED,require
from review_models import ROW,provenance
from audit_missions import boundaries,intact


def turnover(rows,stamps,entries,models,poses,trace,hz):
    from review_delivery import delivery
    by_frame={p['frame']:p for p in poses}
    require(len(by_frame)==len(poses),'Duplicate sampled frame')
    boundary=boundaries(by_frame,trace,hz)
    cut,old=boundary['retired_frame'],boundary['last_epoch']
    batches=[[],[]]
    publications=[[],[]]
    first_draw=[{},{}]
    draws={}
    idle=[]
    previous=0
    for f,ids,cam,calls,staged,end in entries:
        require(f.seq==previous+1,'Missing outer scene at transition')
        previous=f.seq
        second=int(f.frame>cut)
        owners=set(ids)|set(staged)
        require(all(intact(k) and (k>old)==bool(second) for k in owners),
                'An owner crossed the retirement boundary')
        if not f.primary:
            if batches[0] and not batches[1]:
                idle.append((f,owners))
            continue
        require(f.seq not in draws and (not second or batches[0]) and
                (second or not batches[1]),'Unordered mission scenes')
        draws[f.seq]=f.frame
        batches[second].append((f,ids,cam))
        for call in calls:
            if call.kind==PRIMARY:
                first_draw[second].setdefault(call.owner,(f.seq,call.ordinal))
        if end.outcome==PUBLISHED:
            require(f.start<=end.tick<=f.finish,'Unbound publication')
            publications[second].append((f.frame,end.tick))
    require(all(batches) and idle and any(not ids and not f.faults for f,ids in idle),
            'Missing independent menu interval')
    a=batches[0][-1][0]
    b=batches[1][0][0]
    require(a.frame<=cut<b.frame and a.finish<b.start and b.epoch>=a.epoch and
            b.seq==a.seq+1+len(idle),'Unordered retirement or generation')
    # A change of the observed device tuple is not proof of a driver reset.
    generation=a.epoch
    for f,_ in idle:
        require(f.faults in (0,64) and generation<=f.epoch<=b.epoch and
                (f.epoch==generation)==(f.faults==0),
                'Unresolved transition fault or device regression')
        generation=f.epoch
    require(generation==b.epoch,'Generation changed without a device observation')
    for row in ROW.iter_unpack(models):
        if row[3] not in (5,6):
            continue
        parent=provenance(row[-1],row[4],row[3])[2]
        prior=first_draw[int(row[1]>cut)].get(parent)
        require(draws.get(row[0])==row[1] and prior is not None and prior<(row[0],row[2]),
                'Fragment has no prior primary draw in the current mission')

    reports=[]
    for i,batch in enumerate(batches):
        subset=[p for p in poses if int(p['frame']>cut)==i]
        report=delivery(rows,stamps,batch,subset,hz)
        offers=publications[i]
        offer_by_frame=dict(offers)
        require(offers and offers[-1][1]-offers[0][1]>=hz and
                all(a[1]<b[1] for a,b in zip(offers,offers[1:])) and
                all(offer_by_frame.get(p['frame'])==p['offered'] for p in subset),
                'Need matching startup and steady publications in each mission')
        first=offers[0][1]
        report.update(mission=i+1,first_frame=batch[0][0].frame,last_frame=batch[-1][0].frame,
                      first_scene=batch[0][0].seq,last_scene=batch[-1][0].seq,
                      device=batch[0][0].epoch,submitted_owners=len(first_draw[i]),first_offer=first,
                      startup_publications=sum(t-first<hz for _,t in offers),
                      first_steady_frame=next(frame for frame,t in offers if t-first>=hz))
        reports.append(report)
    menu=reports[1]['first_ordinal']-reports[0]['last_ordinal']-1
    require(menu>0,'No displays observed between the missions')
    return dict(missions=reports,boundary=boundary,menu_displays=menu,
                intervening_outer_scenes=len(idle),device_generation_changed=a.epoch!=b.epoch,
                device_loss_proven=False,can_replace=False,
                scope='Two native tactical intervals. First offers anchor offline replay only.',
                **{k:sum(r[k] for r in reports) for k in ('linked_scenes','numbered','linked_poses')})
