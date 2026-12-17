"""Offline 4.4 audit. Only use a fresh, isolated v2 cache label."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

import damage_selection as selection
import roster_census

prep=selection.prep
lib=selection.lib


def run(args):
    import damage_lookup as lookup
    root=prep.output(args.label)
    if any(root.iterdir()):
        raise ValueError('Supply a fresh test label')
    if shutil.disk_usage(root).free<8*1024**3:
        raise OSError('Insufficient audit scratch space')
    settings=json.loads(args.profile.read_bytes())
    images=prep.artwork(args.game)
    roster,excluded=roster_census.inventory(args.game)
    disk={p.relative_to(args.game).as_posix().casefold() for p in (args.game/'Assets/Models').rglob('*.mod')}
    assert not set(roster).intersection(excluded) and disk==set(roster)|set(excluded)
    (root/'inventory.json').write_bytes(lib.encode(dict(roster=roster,excluded=excluded)))
    start=time.monotonic()
    jobs={}
    for name,roles in roster.items():
        source=prep.source(args.game,name)
        family=int('station' in roles)
        for lod,g in enumerate(prep.mod.read(source)):
            key=lib.layout_key(g,lod,prep.METRES_PER_UNIT,family,images,0,settings)
            jobs[key]=(dict(path=name,source=lib.digest(source),lod=lod,key=key,images=images,
                            profile=settings,family=family,variant=0),len(g.polygons))
    stop=root/'cancel'
    def prime(job):
        req,faces=job
        try:
            result=prep.run_one(args,root,req,stop)
            if 'unsupported' in result:
                return dict(path=req['path'],**result)
            sha=result['sha']
            lib.read_layout(root,req['key'],sha,faces)
            lib.atomic(root/('done-'+req['key']),sha.encode('ascii'))
            atlas=prep.run_one(args,root,dict(req,layout=sha),stop)
            if 'atlas' in atlas:
                lookup.read(root,sha,faces,atlas['atlas'])
                lib.atomic(root/('atlas2-'+sha),atlas['atlas'].encode('ascii'))
            return dict(path=req['path'],layout=result,atlas=atlas)
        except Exception as exc:
            return dict(path=req['path'],error=str(exc))
    with (root/'workers.jsonl').open('w') as output, ThreadPoolExecutor(args.workers) as pool:
        futures=[pool.submit(prime,job) for job in sorted(jobs.values(),key=lambda x:-x[1])]
        for future in as_completed(futures):
            record=future.result()
            print(json.dumps(dict(elapsed=time.monotonic()-start,**record)),file=output,flush=True)
            if 'error' in record:
                print(record,flush=True)
    if stop.exists():
        raise InterruptedError()
    command=[sys.executable,'-B',selection.__file__,'prepare','--game',str(args.game),
             '--profile',str(args.profile),'--scope','roster','--label',args.label,'--pack',str(args.pack)]
    for phase in ('cold','warm'):
        with (root/(phase+'.jsonl')).open('w') as output:
            subprocess.run(command,stdout=output,check=True)
        now=time.monotonic()
        marker=selection.selected(root)
        print(phase,now-start,marker,flush=True)
        (root/(phase+'.json')).write_bytes(lib.encode(dict(selection=marker,seconds=now-start)))
        start=now


def audit(args):
    '''Reopen from the disk models. Reconcile both runs, including any local fallbacks.'''
    from collections import Counter
    from types import SimpleNamespace
    root=prep.output(args.label)
    def records(name):
        return [json.loads(line) for line in (root/(name+'.jsonl')).read_bytes().splitlines()]
    inventory=json.loads((root/'inventory.json').read_bytes())
    roster,excluded=roster_census.inventory(args.game)
    assert inventory==dict(roster=roster,excluded=excluded)
    cold,warm=[json.loads((root/(phase+'.json')).read_bytes()) for phase in ('cold','warm')]
    doc=selection.selected(root)
    assert doc==cold['selection']==warm['selection']
    assert doc['stamps']==len(json.loads(args.pack.read_bytes())['stamps']) and doc['scope']=='roster'
    rows=list(lib.entries(root,doc['index']))
    events=records('warm')
    assert not any(e['state'] in ('building','rasterizing','built','rasterized') for e in events)
    assert all(e['result']=='reused' for e in events if e['state']=='cards')
    cards=[e for e in events if e['state']=='cards']
    assert len(cards)==doc['custom']==cards[-1]['completed']==cards[-1]['total']
    assert all(e.get('cached') for e in events if e['state']=='unsupported' and e['reason']=='Atlas overflow')
    for phase in ('cold','warm'):
        assert Counter(e['path'] for e in records(phase) if e['state']=='model')==Counter(roster.keys())
    failures={e['path']:e['reason'] for e in events if e['state']=='unsupported'}
    assert {r['path'] for r in rows}|failures.keys()==roster.keys()
    jobs=records('workers')
    assert not any('error' in j for j in jobs)
    settings=json.loads(args.profile.read_bytes())
    images=prep.artwork(args.game)
    summary=Counter()
    result=[]
    for name,roles in sorted(roster.items()):
        raw=prep.source(args.game,name)
        role,=set(roles)
        family=int(role=='station')
        for lod,g in enumerate(prep.mod.read(raw)):
            asset=SimpleNamespace(model=name,positions=g.points,corners=g.corners,polygons=g.polygons)
            response=selection.resolve(root,asset,source=lib.digest(raw),lod=lod,family=family,
                                       variant=0,images=images,metres=prep.METRES_PER_UNIT,profile=settings)
            status=response['art'] if response else 'fallback'
            if not response:
                assert name in failures,name
            elif family:
                assert status=='original'
            else:
                assert status=='custom',name
            summary[role+' '+status]+=1
            result.append(dict(model=name,role=role,lod=lod,status=status,reason=failures.get(name)))
    assert len(rows)==sum(r['status']!='fallback' for r in result)
    assert sum(r['status']=='custom' for r in result)==doc['custom']
    assert len(failures)==doc['unsupported']
    assert len(rows)+sum(r['status']=='fallback' for r in result)==len(result)
    stats=dict(cold=cold['seconds'],warm=warm['seconds'],counts=dict(summary),
               excluded=dict(Counter(excluded.values())),worker_jobs=len(jobs),
               total_bytes=sum(p.stat().st_size for p in root.iterdir() if p.is_file() and p.name!='report.json'),
               warm_reuse=sum(e['state']=='reuse' for e in events),custom_reuse=doc['custom'])
    print(json.dumps(stats))
    (root/'report.json').write_bytes(lib.encode(dict(summary=stats,models=result)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('game','profile','pack'):
        p.add_argument('--'+name,required=True,type=Path)
    p.add_argument('--label',required=True)
    p.add_argument('--workers',type=int,choices=range(1,9),default=4)
    p.add_argument('--audit-only',action='store_true')
    args=p.parse_args()
    if args.label.lower()=='library':
        p.error('Do not audit in the active library')
    if not __debug__:
        p.error('The audit requires Python assertions')
    if not args.audit_only:
        run(args)
    audit(args)
