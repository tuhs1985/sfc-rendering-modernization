"""Read-only recheck of the January 2 offline source experiments.

This command never loads a captured program or opens the game. The original
WORK-001 rejection and the synthetic origin of the fixtures are requirements.
"""
import hashlib
import json
import re

import operation_trace as op
from operation_trace import demand
import source_budget as budget
import source_delta as delta
import stage_source as maps
import stage_source_async as deferred
import stage_source_burst as burst
import stage_source_equality as equality
import stage_source_hal as hardware
import stage_source_ink as ink
import stage_source_load as bench
import stage_source_order as order
import stage_source_recovered as recovered
import stage_source_stream as stream
import stage_source_texture as texture

CASES={
    'maps':'20270102-013042-921853-source-fixture',
    'hal':'test-v3rcx44i',
    'equality':'test-21jpl_gs',
    'texture':'test-aumg971v',
    'order':'test-zduj0ofn',
    'stream':'test-udy25lxw',
    'async':'test-5g_5dn4z',
    'load':'test-_2jsw_ft',
    'compact':'test-4llly5rt',
    'burst':'test-r5rvxkxm',
    'gather':'test-ipn_lyd6',
    'sample':'test-0xgh8uf7',
    'recovered':'test-zumyzbm0',
    'ink':'test-54ju6rzv'
}
PROJECTION='2f68f9b89ee709c9b6588145f2b11fd18c970347bf1382767f1704ddf2d95fb0'
SCHEDULE='0dfa073f4c70e1878d48ac23cddfab4e607ad244d140f75ae7296c895c04c30c'


def read(path):
    return json.loads(path.read_bytes())


def same(expected,actual,reason):
    # JSON converts numeric keys to strings. Match that representation but do
    # not accept true for 1 or false for zero.
    def stable(obj):
        return json.dumps(json.loads(json.dumps(obj,allow_nan=False)),sort_keys=True)
    demand(stable(expected)==stable(actual),'Results changed: '+reason)


def locate(names):
    demand(set(names)==set(CASES),'Incomplete source experiment set')
    folders={}
    for key,name in names.items():
        hidden=key=='maps'
        pattern=r'\d{8}-\d{6}-\d{6}-source-fixture' if hidden else 'test-[a-z_0-9]{8}'
        demand(type(name) is str and re.fullmatch(pattern,name),'Invalid test ID')
        folders[key]=(maps.RUNS if hidden else maps.LAB/key)/name
    return folders


def decoded(folder):
    info=read(folder/'source.json')
    blob=bench.expand((folder/'source.z').read_bytes(),info['bytes'])
    demand(hashlib.sha256(blob).hexdigest()==info['sha256'],'Changed source archive')
    demand(info['version'] in (70,71),'Unknown source version')
    return delta.decode(blob) if info['version']==71 else blob


def compare_pixels(original,current):
    def planes(folder):
        return hardware.hal.results(hardware.hal.unpack_results((folder/'hal.z').read_bytes()))
    baseline=planes(original)
    after=planes(current)
    demand(len(after)==len(baseline)==90 and all(a[1]==b[1] for a,b in zip(baseline,after)),
           'Recovered functions changed colour, depth or packed UI on '+current.name)
    return len(after)


def verify(names=CASES):
    folders=locate(names)
    for path in folders.values():
        demand(path.is_dir() and path.resolve()==path,'Missing or redirected fixture '+path.name)
    demand(folders['order']==stream.REFERENCE,'Bound reference changed')
    demand(maps.sha(texture.REPLAY)==SCHEDULE,'Changed WORK schedule')
    projection=maps.LAB/'projection.json'
    demand(maps.sha(projection)==PROJECTION,'Changed storage projection')
    maps.verify_source()
    folder=folders['maps']
    v69=maps.inspect(folder,read(folder/'observation.json')['route'])
    same(read(folder/'source-check.json'),v69,'map scope')
    results={}
    for case,check in (('hal',hardware.check),('equality',equality.check),('texture',texture.review),
                       ('order',order.check),('stream',stream.check),('async',deferred.check),
                       ('recovered',recovered.check),('ink',ink.check)):
        folder=folders[case]
        results[case]=check(folder)
        same(read(folder/'result.json'),results[case],case)
    # Each negative receipt is checked against its own point of rejection.
    same(results['stream']['source']['join'],results['async']['source']['join'],'bounded join')
    original=results['order']
    replay=results['recovered']['order']
    demand((original['calls'],original['draws'],original['merged'])==(459,315,144) and
           (replay['calls'],replay['draws'],replay['merged'])==(459,324,135) and
           original['triangles']==replay['triangles']==1008,'Unexpected order controls')
    demand((folders['ink']/'lifetime.bin').read_bytes()==(folders['equality']/'lifetime.bin').read_bytes(),
           'Text changed surface lifetimes')
    recovered_frames=compare_pixels(folders['order'],folders['recovered'])
    ink_frames=compare_pixels(folders['equality'],folders['ink'])
    reference=decoded(folders['load'])
    costs={}
    for case,check in (('load',bench.validate),('compact',bench.validate),('burst',burst.check),
                       ('gather',burst.Local.check),('sample',burst.Sample.check)):
        folder=folders[case]
        stats=check(folder)
        same(read(folder/'metrics.json'),stats,case)
        demand(decoded(folder)==reference,'Source rows changed for '+case)
        costs[case]=[row['ms']['elapsed_delta']['median_ms'] for row in stats['groups']]
    return dict(game=False,suppression_allowed=False,fixtures=len(folders),timing_ms=costs,
                draws=results['order']['draws'],triangles=results['order']['triangles'],
                joined=results['async']['source']['join'],lifetime=results['texture']['lifetime'],
                reference=results['recovered']['source'],recovered_images=recovered_frames,
                text_images=ink_frames,clip_cases=results['ink']['source']['clip_cases'],
                work=work_facts(read(projection)))


def work_facts(projection):
    """Measure this exact control's queue sizes and timing. IDs are local to WORK-001."""
    import numpy as np
    import work_join
    from gameplay_mcp.primary import survey,storage,dv

    folder=budget.CONTROL
    meta=read(folder/'result.json')['work_trace']
    route=read(folder/'layer-route.json')
    outer=read(folder/'outer-scenes.json')
    for label in ('pid','thread','hz'):
        demand(meta[label] and meta[label]==route[label]==outer[label],'Mismatched recording clocks')
    raw=op.unpack((folder/'graphics-ops.z').read_bytes(),meta['bytes'])
    demand(hashlib.sha256(raw).hexdigest()==budget.REFERENCE==meta['sha256']==projection['sha256'],
           'Different control')
    closed=memoryview(raw)[:meta['closed']]
    tail=memoryview(raw)[meta['closed']:]
    try:
        op.review_tail(closed,tail,projection['frames'],False)
    except ValueError as error:
        demand(str(error)=='Unbound work after last display','Unexpected rejection')
    else:
        raise ValueError('Lost the original shutdown rejection')
    route_data=(folder/'layer-route.bin').read_bytes()
    demand(hashlib.sha256(route_data).hexdigest()==route['sha256'],'Changed route')
    packets=[survey.Packet(*row) for row in survey.ROW.iter_unpack(route_data)]
    demand(len(packets)==route['records']==projection['frames'],'Missing display')
    journal=dv.journal(storage.load(folder,'outer-scenes'),storage.load(folder,'owner-draws'))
    scopes=work_join.correlate(packets,journal)
    stamps={idx+1:scope.finish for idx,scope in scopes.items() if scope.ticks}
    data=np.frombuffer(closed,dtype=[('tick','<u8'),('frame','<u4'),('op','<u4'),('arg','<u4',(8,))])
    sel=np.isin(data['arg'][:,0],[43,51]) & (data['arg'][:,1]==44)
    ix=np.flatnonzero(sel & (data['op']==op.OPS.index('indexed')))
    draws=data[ix]
    ranges=data[ix-1]
    lengths=draws['arg'][:,5]
    demand(len(ix)==projection['indexed'] and ix[0]>0 and np.all(ranges['op']==op.OPS.index('range'))
           and np.all(draws['arg'][:,6]==1) and np.all((lengths>0)&(lengths%3==0)) and
           int(lengths.sum())==projection['indices'],'Changed indexed workload')
    keys=np.column_stack((draws['frame'],ranges['arg'][:,:3],draws['arg'][:,:6],draws['arg'][:,7]))
    _,multiplicity=np.unique(keys,axis=0,return_counts=True)
    last=np.flatnonzero(np.r_[np.diff(draws['frame'])!=0,True])
    demand(list(draws['frame'][last])==sorted(stamps),'Cannot join observed scopes')
    ends=np.array([stamps.get(i,0) for i in range(len(packets)+1)])
    remaps=data[ix[last]+1]
    demand(np.all(remaps['op']==op.OPS.index('buffer_map')),'Changed buffer reuse')
    per=np.bincount(draws['frame'],weights=lengths)
    stats=dict(scopes=len(last),draws=len(ix),identical_pairs=int(np.sum(multiplicity==2)),
               max_repeat=int(multiplicity.max()),after_end=int(np.sum(draws['tick']>ends[draws['frame']])),
               peak_bytes=int(per.max())*32,total_bytes=int(per.sum())*32,unbound_shutdown=True)
    demand(list(stats.values())==[4794,611359,5,2,0,847488,3256952160,True],
           'Different WORK-001 findings')
    return stats


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
