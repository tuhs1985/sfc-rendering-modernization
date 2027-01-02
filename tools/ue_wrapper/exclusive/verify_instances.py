"""Replay the numbered *primary subset* without ever starting SFC or a GPU."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile

import observation as outer
import draw_visibility as dv
from review_startup import startup
from verify_replay import LAB, ROOT, expect, fnv, matrix, run_host, preflight, verify

SOURCE=LAB/'bin/exclusive_instances-32.exe'
CATALOG=struct.Struct('<1024I')
SOURCE_HEADER=struct.Struct('<8I5Q2IQ160s')
ROW=struct.Struct('<3I68s')
REQUEST=88
PACKET=44376
LIMIT=256
STATUS=('visible empty missing partial version identity stale checksum incomplete uncertain '
        'capacity duplicate asset camera owner late malformed').split()


def reference(key,camera,draws):
    frame,sequence=key[7:9]
    viewport=struct.unpack_from('<4f',camera,136)
    header=f' {frame} {sequence} {len(draws)} {matrix(camera,0)} {matrix(camera,68)}'
    header+=f' {fnv(struct.pack("<4d",*viewport))}'
    return header+''.join(f' {c.owner}/{c.revision}/{c.ordinal}/{matrix(c.pose,0)}' for c in draws)


def disposition(key,closed,draws,catalog):
    hz,start,first,offered=key[-4:]
    rate=20 if first and offered-first<hz else 30
    if closed>start+(hz+rate-1)//rate:
        return 'late'
    observed=set()
    owners={}
    for c in draws:
        if c.owner in owners and owners[c.owner]!=c.revision:
            return 'uncertain'
        owners[c.owner]=c.revision
        if not 0<c.revision<=len(catalog) or dv.model(c.pose) is None:
            return 'owner'
        if catalog[c.revision-1]!=c.owner:
            return 'asset'
        xyz=(c.owner,*struct.unpack_from('<16f',c.pose)[3:12:4])
        if xyz in observed:
            return 'duplicate'
        observed.add(xyz)
    return 'visible'


def replay_clock(display,first):
    """Yield game frame IDs, skipping only the witnessed gap between battles."""
    count=display['numbered']
    if 'missions' not in display:
        for number in range(1,count+1):
            yield 1,number,first
        return
    missions=display['missions']
    expect(len(missions)==2 and sum(m['numbered'] for m in missions)==count,
           'incomplete mission accounting')
    last=prior=0
    for i,m in enumerate(missions,1):
        start=max(m['first_frame'],1)
        expect(m['mission']==i and m['numbered']>0 and m['first_offer']>prior and
               (start==1 if i==1 else start>last) and m['last_frame']==start+m['numbered']-1,
               'inconsistent mission timing')
        for number in range(start,m['last_frame']+1):
            yield i,number,m['first_offer']
        last,prior=m['last_frame'],m['first_offer']


def check_deadline(record,key):
    hz,start,first,offered=key[-4:]
    rate=20 if first and offered-first<hz else 30
    # Instance header, then the definitions frame's absolute deadline.
    actual=struct.unpack_from('<Q',record,REQUEST+16+96)[0]
    expect(actual==start+(hz+rate-1)//rate,'producer deadline differs from source clock')


def submit(folder,review,source):
    # startup() validated the capture receipt, exact display joins and mesh
    # owner epochs. Do not fill a missing revision from a later registry.
    meta=json.loads((folder/'outer-scenes.json').read_bytes())
    display=json.loads((folder/'presentation.json').read_bytes())['final']
    expect((display['width'],display['height'])==(1920,1080),'fixture expects the measured 1080p target')
    raw=outer.storage.load(folder,'outer-scenes')
    details=outer.storage.load(folder,'owner-draws')
    expect(raw.startswith(outer.storage.PREFIXES),'requires fleet capture')
    session=struct.unpack('<4I',hashlib.sha256(raw).digest()[:16])
    catalog=[0]*1024
    for row in review['assets']:
        r=row['revision']
        expect(0<r<=len(catalog) and not catalog[r-1] and row['owner'],'bad asset identity')
        catalog[r-1]=row['owner']
    count=review['display']['numbered']
    first=next(iter(outer.read_poses(folder/'zoom-poses.bin')))['offered']
    expect(0<count<=65536 and first,'missing numbered scenes or offer')
    source.write(CATALOG.pack(*catalog)+struct.pack('<I',count))
    stats=Counter()
    histogram=Counter()
    repeated=set()
    group_ids={}
    selection=set()
    peak=(0,0,0)
    stride=outer.HEADER.size+outer.owner_limit(raw)*8+960
    offset=len(outer.storage.PREFIX)
    clock=replay_clock(review['display'],first)
    limits=Counter()
    segments=review['display'].get('missions',[])
    last_frame=segments[-1]['last_frame'] if segments else count
    for segment in segments:
        selection.update((max(1,segment['first_frame']),segment['last_frame'],segment['first_steady_frame']))
    for f,_,cams,calls,_,end in dv.journal(raw,details):
        if not f.primary or not f.frame:
            stats['unclocked_primary']+=f.primary
            continue
        mission,number,first=next(clock,(0,0,0))
        expect(f.frame==number and not f.faults and cams['draw'] and f.primary<=LIMIT,
               f'unsupported scene {f.seq}')
        draws=[c for c in calls if c.kind==dv.PRIMARY]
        pos=offset+f.seq*stride-320
        camera=raw[pos:pos+160]
        expect(outer.camera(camera)==cams['draw'] and f.start<=end.tick<=f.finish,
               'unbound camera or offer')
        # Keep actual outer sequence and frame across the menu. A close marker
        # may stand in for an unpublished request but never arms the grace period.
        phase='unarmed' if end.tick<first else 'startup' if end.tick-first<meta['hz'] else 'steady'
        label=f'{mission}/{phase}'
        if limits[label]==0:
            selection.add(f.frame)
        limits[label]+=1
        key=(*session,meta['pid'],mission,f.epoch,f.frame,f.seq,meta['hz'],f.start,
             first if end.tick>=first else 0,end.tick)
        state=disposition(key,f.finish,draws,catalog)
        stats[state]+=1
        if stats[state]==1 or f.frame==last_frame or f.frame%400==0:
            selection.add(f.frame)
        source.write(SOURCE_HEADER.pack(*key,f.primary,f.wrappers,f.finish,camera))
        source.write(b''.join(ROW.pack(c.owner,c.revision,c.ordinal,c.pose) for c in draws))
        groups=Counter(c.owner for c in draws)
        histogram.update(groups.values())
        stats['draws']+=len(draws)
        stats['definitions']+=len(groups)
        stats['without_revision']+=sum(not c.revision for c in draws)
        if state=='visible':
            stats['accepted_positions']+=len(draws)
            if len(draws)>peak[0]:
                peak=(len(draws),len(groups),f.frame)
            for owner,n in groups.items():
                if n>1:
                    repeated.add(owner)
                if owner in repeated:
                    group_ids.setdefault(owner,{}).setdefault(n,f.frame)
        else:
            stats['withheld_positions']+=len(draws)
        source.write(struct.pack('B',STATUS.index(state)))
    expect(next(clock,None) is None and sum(limits.values())==count and peak[0]>0,
           'unaccounted scenes')
    selection.add(peak[2])
    # Select an actual shrinking group from the recording, with both sides
    # of each change. No fixed assumption about squadron strength.
    transitions=max(group_ids.items(),key=lambda item:len(item[1]),default=(0,{}))
    for frame in transitions[1].values():
        selection.add(frame)
        if frame>1 and not any(m['first_frame']==frame for m in segments):
            selection.add(frame-1)
    report=dict(numbered=count,peak=peak,groups=dict(histogram),sample_owner=transitions[0],
                first_by_strength=transitions[1],stats=dict(stats),replay_phases=dict(limits),
                visibility_proven=False,
                suppression_allowed=False)
    return report,selection


def stream(source):
    """Separate independently expected dispositions from the x86 input."""
    source.seek(0)
    head=source.read(CATALOG.size+4)
    yield head,None
    for _ in range(struct.unpack_from('<I',head,CATALOG.size)[0]):
        header=source.read(SOURCE_HEADER.size)
        n=struct.unpack_from('<I',header,72)[0]
        data=source.read(n*ROW.size)
        state=STATUS[source.read(1)[0]]
        yield header+data,state
    expect(not source.read(1),'trailing scene')


def sample(frame,record,status):
    h=SOURCE_HEADER.unpack_from(frame)
    draws=[dv.Event(0,0,dv.PRIMARY,a,b,c,0,0,0,0,0,m,0) for a,b,c,m in ROW.iter_unpack(frame[SOURCE_HEADER.size:])]
    expect(record[:80]==frame[:80] and struct.unpack_from('<Q',record,80)[0]==fnv(frame[SOURCE_HEADER.size:]),
           'request changed')
    return status+(reference(h[:13],h[-1],draws) if status=='visible' else '')


class Sweep:
    """Exercise every scene in bounded, overlapping UE reader sessions."""
    def __init__(self,capacity=352):
        expect(2<=capacity and CATALOG.size+capacity*(REQUEST+PACKET)<=16*1024**2,
               'batch exceeds the private host input budget')
        self.capacity=capacity
        self.catalog=None
        self.records=[]
        self.receipts=[]
        self.positions=self.frames=0
        self.digest=hashlib.sha256()

    def add(self,number,record,line):
        expect(number==self.frames+1 and len(record)==REQUEST+PACKET,'nonconsecutive sweep')
        self.frames+=1
        self.positions+=line.count('/')//3
        self.digest.update(record)
        self.records.append((number,record,line))
        if len(self.records)==self.capacity:
            self.flush()

    def flush(self):
        if not self.records or (self.receipts and len(self.records)==1):
            return
        raw=self.catalog+b''.join(row[1] for row in self.records)
        lines=[f'{i} {row[2]}' for i,row in enumerate(self.records,1)]
        with tempfile.TemporaryDirectory(dir=LAB) as tmp:
            log=Path(tmp)/'accepted.txt'
            run_host(raw,lines,str(log.relative_to(LAB)),instances=True)
            self.receipts.append(dict(first=self.records[0][0],last=self.records[-1][0],
                                      payload=hashlib.sha256(raw).hexdigest(),
                                      output=hashlib.sha256(log.read_bytes()).hexdigest()))
        print('Packaged UE verified through frame',self.records[-1][0],flush=True)
        # Each boundary transition is included in one UE process. The x86
        # producer and reference reader run continuously across all batches.
        self.records=self.records[-1:]

    def finish(self,count,positions):
        self.flush()
        expect(self.frames==count and self.positions==positions and
               self.receipts[0]['first']==1 and self.receipts[-1]['last']==count and
               all(a['last']==b['first'] for a,b in zip(self.receipts,self.receipts[1:])),
               'incomplete packaged sweep')
        return dict(frames=self.frames,positions=self.positions,batches=self.receipts,
                    records_sha256=self.digest.hexdigest())


def execute(source,selected,sweep=None):
    # Keep the full packet stream in a pipe. No 350 MiB replay copy on disk.
    packets=bytearray()
    expected=[]
    negatives=[]
    complete=0
    with tempfile.TemporaryFile(dir=LAB) as wire:
        for frame,_ in stream(source):
            wire.write(frame)
        wire.seek(0)
        with subprocess.Popen([SOURCE,'--replay'],stdin=wire,stdout=subprocess.PIPE) as child:
            try:
                # The catalog is entry zero. Sweep indices count primary scenes,
                # independent of the original game clock retained in each packet.
                for ordinal,(frame,state) in enumerate(stream(source)):
                    if state is None:
                        packets.extend(frame[:-4])
                        if sweep:
                            sweep.catalog=frame[:-4]
                        continue
                    number=struct.unpack_from('<I',frame,28)[0]
                    record=child.stdout.read(REQUEST+PACKET)
                    expect(len(record)==REQUEST+PACKET and record[:80]==frame[:80],
                           f'missing or reordered frame {number}')
                    check_deadline(record,SOURCE_HEADER.unpack_from(frame)[:13])
                    actual=struct.unpack('<I',child.stdout.read(4))[0]
                    expect(actual==STATUS.index(state),f'frame {number}: {actual}, expected {state}')
                    if state=='visible':
                        draws=frame[SOURCE_HEADER.size:]
                        expect(draws==child.stdout.read(len(draws)),f'pose mismatch {number}')
                        expect(record[REQUEST+160:REQUEST+320]==frame[88:248],f'camera mismatch {number}')
                        complete+=len(draws)//ROW.size
                    if number in selected or sweep:
                        line=sample(frame,record,state)
                        if sweep:
                            sweep.add(ordinal,record,line)
                    if number in selected:
                        packets.extend(record)
                        expected.append(line)
                    elif state=='visible' and len(negatives)<8 and struct.unpack_from('<I',frame,72)[0]>=2:
                        negatives.append(record)
                expect(not child.stdout.read(1) and child.wait(timeout=15)==0,'x86 output not sealed')
            except BaseException:
                if child.poll() is None:
                    child.kill()
                raise
    return packets,expected,negatives,complete


def corrupt_samples(catalog,originals):
    # New reader invocation. Mutate different requests in chronological order.
    data=bytearray(catalog)
    expected=['checksum','incomplete','malformed','identity','late','capacity','version','duplicate']
    expect(len(originals)==len(expected),'missing negative controls')
    for which,record in enumerate(originals):
        request=bytearray(record[:REQUEST])
        p=bytearray(record[REQUEST:])
        if which==0:
            p[-1]^=1
        elif which==1:
            request[72]^=1
        elif which==2:
            struct.pack_into('<I',p,24912,LIMIT)
        elif which==3:
            request[80]^=1
        elif which==4:
            deadline=struct.unpack_from('<Q',p,16+96)[0]
            struct.pack_into('<Q',p,16+88,deadline+1)
            struct.pack_into('<Q',p,16+24880,fnv(p[16:16+24880]))
        elif which==5:
            struct.pack_into('<I',p,24904,LIMIT+1)
        elif which==6:
            p[4]^=1
        else:
            p[24992:24996]=p[24916:24920]
        if which:
            struct.pack_into('<Q',p,len(p)-8,fnv(p[:-8]))
        data.extend(request+p)
    data.extend(originals[-1])
    expected.append('stale')
    return data,expected


def replay(folder,packaged=False,full=False):
    expect(not full or packaged,'full sweep requires the private UE reader')
    sweep=Sweep() if full else None
    preflight(160*1024**2)
    subprocess.run([SOURCE,'--test'],check=True,timeout=15)
    build=verify() if packaged else None
    review=startup(folder)
    with tempfile.TemporaryFile(dir=LAB) as source:
        report,selection=submit(folder,review,source)
        packets,expected,negatives,complete=execute(source,selection,sweep)
    expect(complete==report['stats']['accepted_positions'] and len(expected)==len(selection),
           'missing replay outputs')
    report.update(run=folder.name,samples=sorted(selection),packaged=packaged,
                  packed_sha256=hashlib.sha256(packets).hexdigest(),
                  source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest())
    if sweep:
        report['sweep']=sweep.finish(report['numbered'],complete)
    if packaged:
        bad,reasons=corrupt_samples(packets[:CATALOG.size],negatives)
        report['reader']=hashlib.sha256(json.dumps(build,sort_keys=True).encode()).hexdigest()
        prefix='fleet-review/'+folder.name+'/'
        for tag,raw,lines in [('observed',packets,expected),('rejected',bad,reasons)]:
            run_host(bytes(raw),[f'{i} {line}' for i,line in enumerate(lines,1)],
                     prefix+tag+'.txt',instances=True)
        expect(build==verify(),'reader changed during the experiment')
        report.update(controls=reasons,packaged_positions=sum(line.count('/')//3 for line in expected))
    return report


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('run',type=str)
    args.add_argument('--packaged',action='store_true')
    args.add_argument('--full',action='store_true',help='verify every frame in overlapping UE batches')
    options=args.parse_args()
    if not re.fullmatch(r'\d{8}-\d{6}-\d{6}-in-game',options.run):
        raise SystemExit('Expected an in-game folder name')
    target=LAB/'fleet-review'/options.run
    target.mkdir(parents=True,exist_ok=True)
    report=replay(ROOT/'artifacts/remix-runtime/runs'/options.run,options.packaged or options.full,options.full)
    result=json.dumps(report,indent=2)
    suffix='full' if options.full else 'ue' if options.packaged else 'x86'
    (target/f'instances-{suffix}.json').write_text(result)
    print(result)
