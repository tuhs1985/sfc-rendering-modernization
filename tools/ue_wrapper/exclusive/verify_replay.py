"""Independently verify the x86 fixture, optionally through the isolated UE host."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

from stage_replay import LAB, ROOT, HOST, INPUT, REPORT, verify, preflight
from bridge_simulator import capture

FRAME_BYTES = 24888
KEY = struct.Struct('<8I5Q')
PREFIX = struct.Struct('<8I5Q2I')
U64 = struct.Struct('<Q')
# Independent dispositions in test order, including the repeated request after
# the asset miss. Never use the sender's own labels as the expected answer.
EXPECTED = ('visible empty empty missing visible'.split() + ['visible']*42 +
            ('partial version version identity identity identity identity identity incomplete '
             'uncertain duplicate owner owner owner camera camera camera camera malformed '
             'malformed malformed late capacity checksum asset stale asset visible stale '
             'camera uncertain duplicate visible capacity empty visible stale visible stale').split())


def expect(ok, message):
    if not ok:
        raise ValueError(message)


def fnv(data):
    result = 14695981039346656037
    for byte in data:
        result = (result ^ byte)*1099511628211 & 0xffffffffffffffff
    return result


def matrix(data, pos):
    values = list(struct.unpack_from('<16f', data, pos))
    flag = data[pos+65]
    expect(flag in (0, 1), 'invalid affine flag')
    if flag:
        values[12:] = [0., 0., 0., 1.]
    return fnv(struct.pack('<16d', *values))


OBSERVED = ['visible','empty','empty','visible']+['uncertain']*4


def decode(data, rows, observed=None, draws=None):
    """Unpack little-endian fields without the C++ layout, hash UE double matrices."""
    answers = []
    cursor = 0
    order=OBSERVED if observed is not None else EXPECTED
    for index, status in enumerate(order, 1):
        key = PREFIX.unpack_from(data, cursor)
        cursor += PREFIX.size
        size = key[-1]
        packet = data[cursor:cursor+size]
        cursor += size
        expect(len(packet) == size and size <= FRAME_BYTES, 'unexpected record length')
        result = f'{index} {status}'
        if status == 'missing':
            expect(size == 0, 'expected explicit missing interval')
        if status not in ('visible', 'empty'):
            answers.append(result)
            continue
        expect(size == FRAME_BYTES and packet[:4] == b'SXS1', 'invalid envelope')
        expect(KEY.unpack_from(packet, 16) == key[:-2], 'coordinator key mismatch')
        expect(fnv(packet[:-8]) == U64.unpack_from(packet, size-8)[0], 'invalid checksum')
        frame, seq, hz, start, first, offered = key[7:13]
        closed, deadline, _ = struct.unpack_from('<3Q', packet, 88)
        allowance = (hz+19)//20 if first and 0 <= offered-first < hz else (hz+29)//30
        expect(start <= offered <= closed <= deadline == start+allowance, 'renewed or missed deadline')
        origin, flags, missing, faults, w, h, count, reserved = struct.unpack_from('<8I',packet,112)
        expect(origin == 3 and flags & 7 == 7 and missing & 7 == 7 and not faults and not reserved,
               'incomplete or mislabelled synthetic frame')
        view = struct.unpack_from('<6f',packet,280)
        expect(0 <= view[0] < view[0]+view[2] <= w and 0 <= view[1] < view[1]+view[3] <= h, 'bad viewport')
        expect((count == 0) == (status == 'empty') and count <= 256, 'empty/visible mismatch')
        if observed is not None:
            source=(index+4)*1296
            expect(frame==index+3 and seq==index+4 and
                   packet[144:304]==observed[source-160:source] and count==(2,0,0,1)[index-1],
                   'callback handoff changed the camera or identity')
        elif index <= 5:
            expect(frame == index and count == {1:2,2:0,3:0,5:1}[index] and
                   struct.unpack_from('<f',packet,156)[0] == index and
                   view[2] == (1720 if index<3 else 1920), 'wrong motion, viewport or visibility')
        if observed is None and 6 <= index <= 47:
            row = rows[index-6]
            expect(count == 1 and packet[144:304] == row[196:356] and
                   packet[328:396] == row[32:100], 'recorded camera or hull changed')
        result += f' {frame} {seq} {count} {matrix(packet,144)} {matrix(packet,212)}'
        result += f' {fnv(struct.pack("<4d", *view[:4]))}'
        ids = set()
        for slot in range(count):
            pos = 304 + 96*slot
            owner, generation, asset, revision = struct.unpack_from('<4I',packet,pos)
            expect(owner == slot+1 and owner not in ids and generation == 7 and asset == 1
                   and revision == key[-2], 'unknown or concealed owner, generation or revision')
            if draws is not None:
                expect(packet[pos+24:pos+92]==draws.get((frame,owner)),
                       'callback handoff changed a submitted pose')
            ids.add(owner)
            result += f' {owner}/{revision}/{matrix(packet,pos+24)}'
        expect(not any(packet[304+96*count:-8]), 'unexpected owner in tail')
        answers.append(result)
    expect(cursor == len(data), 'unexpected trailing record')
    return answers


def run_host(raw, expected, report_name='verified-ue.txt', *, instances=False):
    package = verify()
    env = {k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
    # Refuse stale output or concurrent attempts. The reader uses only these
    # fixed sibling names in its private, receipt-checked binary folder.
    expect(not REPORT.exists(), 'preserve and review existing replay report first')
    with INPUT.open('xb') as f:
        f.write(raw)
    command = [str(HOST),'-game','-NullRHI','-RenderOffscreen','-unattended','-nosound',
               '-NoSplash','-NoCrashDialog','-NoWrite','-nop4','-SFCDiagnostics',
               '-SFCExclusiveReplay',f'-UserDir={LAB/"user"}']
    if instances:
        command.append('-SFCExclusiveInstances')
    try:
        process = subprocess.run(command,env=env,cwd=LAB,timeout=90,creationflags=subprocess.CREATE_NO_WINDOW)
        expect(process.returncode==0, f'isolated reader exited {process.returncode}')
        actual = REPORT.read_text(encoding='utf-8-sig').splitlines()
        expect(len(actual)==len(expected),'missing packaged records')
        for number,(a,b) in enumerate(zip(actual,expected),1):
            expect(a==b,f'UE differs from independent decoder at interval {number}: {a[:140]} vs {b[:140]}')
        expect(package==verify(), 'package changed during replay')
        (LAB/report_name).write_bytes(REPORT.read_bytes())
        REPORT.unlink()
    finally:
        if INPUT.is_file() and INPUT.read_bytes()==raw:
            INPUT.unlink()


def observed_replay(directory,packaged):
    from verify_observation import callback_fixture,verify as verify_observer
    witness=verify_observer()
    # Keep the v61 raw inputs and packaged comparisons reproducible.
    from draw_visibility import journal,PRIMARY
    directory=directory/'draws'/witness['receipt']
    directory.mkdir(parents=True,exist_ok=True)
    received=directory/'fixture-scenes.bin'
    details=directory/'fixture-draws.bin'
    callback_fixture(received,details)
    raw=received.read_bytes()
    draws={(f.frame,d.owner):d.pose for f,_,_,calls,_,_ in journal(raw,details.read_bytes())
           for d in calls if d.kind==PRIMARY}
    replay=directory/'fixture-replay.bin'
    result=subprocess.run([LAB/'bin/exclusive_scene-32.exe',replay,'--callbacks',received,details],
                          check=True,capture_output=True,text=True,timeout=15)
    expect(result.stdout.splitlines()==[f'{i} {s}' for i,s in enumerate(OBSERVED,1)],
           'lost independent visibility decision')
    data=replay.read_bytes()
    expected=decode(data,[],observed=raw,draws=draws)
    if packaged:
        run_host(data,expected,(directory/'verified-callbacks-ue.txt').relative_to(LAB))
    report=dict(cases=len(expected),status=dict(Counter(OBSERVED)),packaged=packaged,
                observer=witness['receipt'],synthetic=True,
                  scenes=hashlib.sha256(raw).hexdigest(),sha256=hashlib.sha256(data).hexdigest(),
                  draws=hashlib.sha256(details.read_bytes()).hexdigest(),submitted=len(draws))
    (directory/('callback-packaged.json' if packaged else 'callback-x86.json')).write_text(json.dumps(report,indent=2))
    print(json.dumps(report))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--packaged',action='store_true')
    p.add_argument('--callbacks',action='store_true')
    args = p.parse_args()
    preflight(650*1024**2)
    directory = LAB/'input'
    directory.mkdir(exist_ok=True,parents=True)
    if args.callbacks:
        return observed_replay(directory,args.packaged)
    rows = [struct.pack('<96I',*row) for _,row in capture()]
    recorded = directory/'fca.bin'
    replay = directory/'replay.bin'
    recorded.write_bytes(b''.join(rows))
    subprocess.run([LAB/'bin/exclusive_scene_legacy-32.exe','--expect-anchor-gap'],check=True,timeout=15)
    result = subprocess.run([LAB/'bin/exclusive_scene-32.exe',replay,recorded],
                            check=True,capture_output=True,text=True,timeout=15)
    expect(result.stdout.splitlines()==[f'{i} {s}' for i,s in enumerate(EXPECTED,1)], 'unexpected sender status')
    data = replay.read_bytes()
    expected = decode(data,rows)
    if args.packaged:
        run_host(data,expected)
    report = dict(cases=len(expected),status=dict(Counter(EXPECTED)),packaged=args.packaged,
                  sha256=hashlib.sha256(data).hexdigest(),recorded_samples=len(rows))
    (LAB/('packaged.json' if args.packaged else 'x86.json')).write_text(json.dumps(report,indent=2))
    print(json.dumps(report))


if __name__=='__main__':
    main()
