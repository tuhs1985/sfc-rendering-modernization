"""Join actual Device3 HRESULTs with independent translated indices in the two offline applications."""
import argparse
from bisect import bisect_left,bisect_right
from collections import Counter,namedtuple
from itertools import accumulate
import json
import re
import shutil
import struct
import boundary_operations as control
from stage_operations import preflight, sha, freeze
from operation_trace import demand
import recorded_operations as ships

LAB=ships.BIN.parent/'accepted'
ORIGINAL=LAB/'original'
SWAPPED=LAB/'swapped'
ROW=struct.Struct('<12IiQQ')
Return=namedtuple('Return','parts seq epoch frame command start count capacity n0 r0 n1 r1 status first end')
WORLD,UI=1,2


def selection(row,seq):
    demand(row.seq==seq and row.first>0 and row.end>=row.first and row.epoch and row.frame and
           row.command and row.status==0 and row.parts in (1,2) and
           row.capacity==row.n0+row.n1 and 0<row.capacity<=222 and
           row.count>0 and row.start>=0 and row.start+row.count<=row.capacity and
           not (row.count%3 or row.start%3 or row.n0%3 or row.n1%3) and
           row.r0 in (WORLD,UI) and row.n0>0 and
           ((row.parts==1 and row.n1==row.r1==0) or
            (row.parts==2 and row.n1>0 and row.r1 in (WORLD,UI) and row.r0!=row.r1)),
           'Unsuccessful or incomplete source range')
    # This fixture submits either a whole original list or one intact typed span.
    demand((row.start,row.count) in ((0,row.capacity),(0,row.n0),(row.n0,row.n1)),
           'Partially identified source range')
    return [(role,n) for offset,n,role in [(0,row.n0,row.r0),(row.n0,row.n1,row.r1)]
            if n and offset>=row.start and offset+n<=row.start+row.count]


def normalized(runs):
    out=[]
    for role,n in runs:
        demand(n>0 and not n%3 and role in (WORLD,UI),'Unknown work')
        if out and out[-1][0]==role:
            out[-1]=(role,n+out[-1][1])
        else:
            out.append((role,n))
    return out


def plan(owners,front,flipped):
    parts=[[(WORLD,min(216,owner['vertices']-i))] for owner in owners
           for i in range(0,owner['vertices'],216)]
    mixed=parts[0 if front else -1]
    mixed.insert(int(front==flipped),(UI,6))
    return parts+[[(WORLD,6)],[(UI,6)],[(UI,6)]]


def issued(parts,kind):
    if kind==1:
        return [(k,0,6) for k in (1,2,3)]
    if kind!=2:
        return [(k,0,sum(n for _,n in row)) for k,row in enumerate(parts,1)]
    return [(k,sum(n for _,n in row[:j]),count) for k,row in enumerate(parts,1)
            for j,(tag,count) in enumerate(row) if tag==UI]


def app(flipped):
    raw=control.generate()['twin.cpp'] if flipped else (control.TESTS/'exclusive_recorded.cpp').read_text(encoding='utf8')
    start=raw.index('                    return SUCCEEDED(dev->DrawIndexedPrimitive(')
    end=raw.index('                };',start)
    statement=raw[start:end]
    demand(statement.rstrip().endswith('));') and statement.count(';')==1,'Device3 call changed')
    call=statement.strip()[len('return SUCCEEDED('):-2]
    issue=f"""                    const auto first=now();
                    const HRESULT result={call};
                    const auto end=now();
                    accepted::returns.add(identity,input.frame,i+1,p.plan,base,n,result,first,end);
                    return SUCCEEDED(result);
"""
    raw=raw[:start]+issue+raw[end:]
    demand(raw.count('#include "exclusive_span.h"')==raw.count('    test.close();')==1,'App source changed')
    return raw.replace('#include "exclusive_span.h"','#include "exclusive_span.h"\n#include "exclusive_accepted.h"').replace(
        '    test.close();','    test.close();\n    accepted::returns.save();')


def prepare(build=False):
    pin=control.check()
    preflight(140*1024**2 if build else 0)
    addon=control.ORIGINAL/'Split.addon32'
    if build:
        demand(LAB.resolve()==LAB,'Wrong private lab')
        LAB.mkdir(exist_ok=True)
    for folder in (ORIGINAL,SWAPPED):
        demand(folder.resolve()==folder,'Wrong test path')
        f=folder/'app.cpp'
        p=folder/addon.name
        src=app(folder==SWAPPED)
        if build:
            folder.mkdir(exist_ok=True)
            if not f.exists():
                f.write_text(src,encoding='utf8')
            if not p.exists():
                shutil.copyfile(addon,p)
        demand(f.read_text(encoding='utf8')==src and sha(p)==sha(addon),'Different private inputs')
        if not build:
            data=json.loads((folder/'app.deps.json').read_bytes())['Data']
            demand(data['Source'].casefold()==str(f).casefold() and
                   any(path.casefold()==str(control.TESTS/'exclusive_accepted.h').casefold() for path in data['Includes']),
                   'Recorder missing from build')
    return pin


def groups(data):
    demand(data[:8]==b'SFCBAPI1' and len(data)>=16,'Unknown source')
    count,lost=struct.unpack_from('<II',data,8)
    demand(0<count<=8192 and not lost and len(data)==16+count*ROW.size,'Missing source record')
    result=[]
    prev=0
    for i,values in enumerate(ROW.iter_unpack(data[16:]),1):
        row=Return(*values)
        selection(row,i)
        if len(result)+1==row.epoch:
            result.append([])
        demand(row.epoch==len(result) and row.first>=prev and
               (not result[-1] or result[-1][-1].command<row.command),'Operator sequence error')
        result[-1].append(row)
        prev=row.end
    demand(len(result)==40,'Incomplete interval record')
    return result


def audit(folder,payload,views):
    frames,expanded,r=control.cases(folder,payload,views,accepted=True)
    results=groups((folder/'accepted.bin').read_bytes())
    stats=Counter()
    positions=[]
    for i,(events,calls,expected) in enumerate(zip(frames,results,r['values'],strict=True)):
        group,kind=divmod(i,5)
        runs=[pair for call in calls for pair in selection(call,call.seq)]
        draws=[e for e in events if e.op==2]
        demand(all(c.frame==expected['frame'] for c in calls) and
               sum(n for _,n in runs)==expected['source_indices']==sum(e.f for e in draws)
               and events[-1].tick>=calls[-1].end and
               (not i or frames[i-1][-1].tick<=calls[0].first),'Bad cross-clock identity')
        pieces=normalized(runs)
        parts=plan(views[group]['owners'],bool(group%2),folder.parent==SWAPPED)
        demand([(c.command,c.start,c.count) for c in calls]==issued(parts,kind),'Wrong source cuts')
        for c in calls:
            wanted=[(UI,6)] if kind==1 else parts[c.command-1]
            demand([(c.r0,c.n0),(c.r1,c.n1)][:c.parts]==wanted,'Mismatched source command')
        accepted=sum(x.count for x in calls)
        if kind in (1,2):
            demand(pieces==[(UI,18)] and len(calls)==3,'World indices survived')
        else:
            first=pieces[0][1] if pieces[0][0]==WORLD else 0
            demand(first==expanded[group*3]['starts'],'Receipt and observed triangles disagree')
            if not kind:
                positions.append(first)
        hook=control.spans(runs,[e.f for e in draws])
        stats.update(returns=len(calls),draws=len(draws),indices=accepted,
                     mixed_source=sum(c.parts==2 and c.count==c.capacity for c in calls),
                     mixed_destination=sum(len(set(v))>1 for v in hook),
                     accepted_ui_indices=sum(n for tag,n in runs if tag==UI))
        # Consider only ordered index ranges. Do not join a flush by time.
        ends=list(accumulate(c.count for c in calls))
        boundaries=set(ends)
        target=set(accumulate(e.f for e in draws))
        stats.update(split=len(target-boundaries),merged=len(boundaries-target))
        p=0
        for e in draws:
            last=p+e.f
            start=bisect_right(ends,p)
            stop=bisect_left(ends,last)
            demand(start<=stop<len(calls),'Translation passed call stream')
            if any(c.first<=e.tick<=c.end for c in calls[start:stop+1]):
                stats['overlaps_a_contributor']+=1
            elif any(c.first<=e.tick<=c.end for c in calls):
                stats['overlaps_different_call']+=1
            else:
                stats['outside_calls']+=1
            p=last
    return dict(folder=folder.name,starts=positions,counts=dict(stats),samples=r['matched_color_depth_samples'],
                files={x.name:sha(x) for x in folder.iterdir() if x.is_file()})


def run(a,b):
    pin=prepare()
    payload,views=ships.recorded()
    if not a:
        a,b=[ships.hal.fixture(x,{},payload) for x in (ORIGINAL,SWAPPED)]
    demand(a.parent==ORIGINAL and b.parent==SWAPPED,'Mismatched fixtures')
    left,right=[audit(x,payload,views) for x in (a,b)]
    demand(all(x!=y for x,y in zip(left['starts'],right['starts'],strict=True)) and
           len(left['starts'])==8 and pin==control.check(),'Source order not distinguished')
    result=dict(original=left,swapped=right,receipt=pin,
                purpose='Fixture roles only. Successful Device3 calls and independently verified index order.',
                suppression_allowed=False)
    output=LAB/(a.name+'-'+b.name+'.json')
    if not output.exists():
        freeze(output,result)
    demand(json.loads(output.read_bytes())==result,'Evidence changed')
    print(output.name,left['counts'],right['counts'])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['stage','run','review'])
    p.add_argument('names',nargs='*')
    args=p.parse_args()
    if args.action=='stage':
        prepare(True)
    elif args.action=='run':
        run(None,None)
    else:
        demand(len(args.names)==2 and all(re.fullmatch(r'test-[a-z_0-9]{8}',v) for v in args.names),'Invalid proof')
        run(ORIGINAL/args.names[0],SWAPPED/args.names[1])
