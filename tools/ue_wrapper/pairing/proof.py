"""Cross-process x86 D3D11 to packaged UE D3D12 proof. Never opens SFC."""
import argparse
import ctypes
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import time
import uuid

import numpy as np
from pairing_timing import LIMIT, ROW, summarize
import paired_delivery as delivery_trace

from pin_baseline import ROOT, OUT, freeze, inventory
from stage_host import PACKAGE, HOST, require_artifact_space
sys.path.insert(0, str(ROOT/'src/transport'))
from live_bridge import Channel

PRODUCER = OUT/'bin/producer-32.exe'
MAGIC = 0x31504653
SIZE = 768
TRANSITION_OFFSET = SIZE + LIMIT*ROW.size
TRANSITION_FIELDS = ('transitionPhase transitionCount transitionResumed transitionPanels '
                     'transitionLast transitionFirst transitionSecond transitionGapMs '
                     'transitionActionMs transitionStartMs transitionBlockedAt transitionResumedAt '
                     'shellState retiredSource retiredTick postStopDraw').split()
FIELDS = 'stop error published shown busy repeats skipped invalid sourceReady hostReady interaction hr width height format outputs latestSource latestShown generation phase command ack producerAlive consumerAlive'.split()
FIELDS += ('nativeWindow hostWindow nativeActive hostActive fullscreen hostHz inputEvents inputReleases '
           'windowGuard inputError nativeClientW nativeClientH controlPid startPermit hostPlaced '
           'nativeEvents nativeOccluded pointer testKeys testChars testUp testMouse testWheel testDrag '
           'testPoint switchRequest controlReady held').split()
EXPECTED = {'rgba':0, 'bgra':0, 'msaa':0, 'adapter':4, 'handle':5, 'device':4, 'session':4, 'stale':4,
            'resize':10, 'recreate':3, 'runtime':0}


def reference(width, height, alternate, msaa=False):
    pixels = np.empty((height, width, 4), dtype=np.uint8)
    if msaa:
        pixels[:] = (0, 0, 255, 255) if alternate else (255, 0, 0, 255)
    else:
        y, x = np.ogrid[:height, :width]
        pixels[:, :, 0] = (x ^ y) + alternate * 37
        pixels[:, :, 1] = 5*y + alternate * 61
        pixels[:, :, 2] = 3*x + y + alternate * 91
        pixels[:, :, 3] = 255
        pixels[:32, :, :3] = x.reshape(width, 1) % 256
        pixels[32:64, :width//3] = (0, 0, 255, 255)
        pixels[32:64, width//3:2*width//3] = (0, 255, 0, 255)
        pixels[32:64, 2*width//3:] = (255, 0, 0, 255)
        pixels[-1, :] = pixels[:, -1] = (13, 11, 7, 255)
        for i in range(18):
            pixels[117+i, 73:74+i//2] = 255
    return pixels.tobytes()


def verify(path, width, height, alternate, msaa=False, marker=False):
    output = path.read_bytes()
    if len(output) != width*height*4:
        raise ValueError('Incorrect output extent')
    pixels = np.frombuffer(output, np.uint32)
    wanted = np.frombuffer(reference(width, height, alternate, msaa), np.uint32)
    if marker:
        # The native ReShade banner is dynamic. Check the independent post-Present
        # image byte for byte, including the banner, and require the late marker.
        native = path.with_name(path.name.replace('frame-', 'native-')).with_suffix('.rgba')
        raw = np.frombuffer(native.read_bytes(),np.uint8).reshape(height,width,4)
        original = wanted
        wanted = raw[:, :, [2,1,0,3]].copy().view(np.uint32).ravel()
        if wanted[205*width+17] != 0xff316579 or wanted[-1] != original[-1]:
            raise ValueError('Post-overlay marker or native framing missing')
        if wanted[210*width+201] != original[210*width+201]:
            raise ValueError('Native image identity mismatch')
    wrong = int(np.count_nonzero(pixels != wanted))
    if wrong:
        p = int(np.argmax(pixels != wanted))
        raise ValueError(f'{wrong} wrong pixels. First at {p%width},{p//width} '
                         f'{pixels[p]:08x} vs {wanted[p]:08x}')
    return dict(wrong_pixels=wrong, sha256=hashlib.sha256(output).hexdigest(), pixels=width*height)


def header(token, producer, consumer, hz, flags=1):
    if not 0 < producer < 2**32 or not 0 < consumer < 2**32 or producer == consumer or not hz:
        raise ValueError('Unbound pairing peers')
    return struct.pack('<4I2Q2IQ', MAGIC, 1, SIZE, flags, int(token[:16], 16),
                       int(token[16:], 16), producer, consumer, hz)


class Bus(Channel):
    name_pattern = re.compile(r'Local\\SFCPair_[a-f0-9]{32}\Z')
    size = SIZE
    version = 1

    def __init__(self, timed=False, delivery=False, fixture=False):
        if (delivery and not timed) or (fixture and not delivery):
            raise ValueError('Delivery timing requires a diagnostic bus')
        self.delivery=delivery
        self.fixture=fixture
        self.delivery_report=None
        self.size = TRANSITION_OFFSET + 64 if timed else SIZE
        if delivery:
            self.size+=delivery_trace.TOTAL
        self.token = uuid.uuid4().hex
        super().__init__('Local\\SFCPair_'+self.token, create=True)

    def set(self, key, value):
        # The x64 coordinator alone publishes these aligned LONGs. Peers
        # only read them. No read-modify-write across processes is needed.
        if key not in {'phase', 'command', 'stop', 'controlPid', 'startPermit'} or ctypes.sizeof(ctypes.c_void_p) != 8:
            raise ValueError('Invalid supervisor store')
        cell = ctypes.c_int32.from_address(self.view+48+FIELDS.index(key)*4)
        cell.value = value

    def bind(self, producer, consumer, flags=1):
        if bool(flags & 2) != (self.size > SIZE):
            raise ValueError('Paired trace capacity mismatch')
        freq = ctypes.c_int64()
        if not ctypes.windll.kernel32.QueryPerformanceFrequency(ctypes.byref(freq)):
            raise OSError('QPC unavailable')
        if self.delivery:
            if flags not in (6,10,22):
                raise ValueError('Unsupported timing mode')
            self.write(TRANSITION_OFFSET+64,delivery_trace.initialize(self.token,freq.value,self.fixture))
            flags|=delivery_trace.FLAG
        elif flags & delivery_trace.FLAG:
            raise ValueError('Missing delivery mapping')
        self.write(0, header(self.token, producer, consumer, freq.value, flags))
        self.set('controlPid', os.getpid())
        self.set('phase', 1)

    def timing(self,folder,status,native=False):
        if self.size == SIZE:
            raise ValueError('Untraced bus')
        count=min(max(0,status['nativeEvents']),LIMIT)
        raw = self.read(SIZE,count*ROW.size)
        hz = struct.unpack('<Q',self.read(40,8))[0]
        if not hz:
            return dict(complete=False,note='No peer binding')
        (folder/'image-timing.bin').write_bytes(raw)
        if self.delivery:
            blob=self.read(TRANSITION_OFFSET+64,delivery_trace.TOTAL)
            (folder/'delivery.bin').write_bytes(blob)
            report=delivery_trace.analyze(raw,blob,dict(status,native_only=native),hz,self.token)
            (folder/'delivery.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
            self.delivery_report=report
        return dict(frequency=hz,**summarize(raw,dict(status,native_only=native),hz))

    def status(self):
        state=dict(zip(FIELDS,struct.unpack(f'<{len(FIELDS)}i',self.read(48,len(FIELDS)*4))))
        if self.size>SIZE:
            n=len(TRANSITION_FIELDS)
            state.update(zip(TRANSITION_FIELDS,struct.unpack(f'<{n}i',self.read(TRANSITION_OFFSET,n*4))))
        return state


def verify_package():
    actual = inventory([p for p in PACKAGE.rglob('*') if p.is_file() and 'Saved' not in p.parts], PACKAGE)
    for path in sorted((OUT/'receipts').glob('*.json'), key=lambda p:p.stat().st_mtime_ns, reverse=True):
        receipt = json.loads(path.read_bytes())
        if actual == receipt['package'] and hashlib.sha256(json.dumps(receipt, sort_keys=True).encode()).hexdigest() == path.stem:
            return path.stem
    raise ValueError('No matching isolated host receipt')


def host_args(folder, width, height):
    return [str(HOST), '-windowed', '-ForceRes', f'-ResX={width}', f'-ResY={height}',
            '-nosound', '-nosplash', '-unattended', '-NoCrashDialog', '-dx12', '-NoScreenMessages',
            f'-UserDir={folder/"user"}']


def child(args, env, folder, *, hidden=False):
    startup=None
    if hidden:
        startup=subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow=subprocess.SW_HIDE
    return subprocess.Popen(args, env=env, cwd=folder, creationflags=subprocess.CREATE_NO_WINDOW,
                            stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT, startupinfo=startup)


def close_owned(processes):
    result = []
    for proc in reversed(processes):
        try:
            result.append(proc.wait(timeout=12))
        except subprocess.TimeoutExpired:
            proc.terminate()
            proc.wait(timeout=5)
            result.append('terminated')
    return result


def runtime_fixture(folder,*,startup=False):
    from stage_present import FIXTURE, STARTUP_FIXTURE, PLUGIN, FULL, receipt
    token, data = receipt()
    plugin_name=PLUGIN.name if startup else 'PairedFinal.addon32'
    probe=STARTUP_FIXTURE if startup else FIXTURE
    for src, name in [(probe,'native-probe.exe'), (PLUGIN,plugin_name), (FULL, 'dxgi.dll')]:
        shutil.copyfile(src, folder/name)
    (folder/'ReShade.ini').write_text('[OVERLAY]\nNoFontScaling=1\n[GENERAL]\nNoDebugInfo=1\n'
                                     'NoReloadOnInit=1\n[ADDON]\nAddonPath=.\\\n',encoding='ascii')
    return folder/'native-probe.exe', token, data['startup_fixture' if startup else 'fixture']


def run(mode, width, height, receipt):
    folder = OUT/'proof'/(datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S-%f')+'-'+mode)
    folder.mkdir(parents=True)
    result = dict(mode=mode, extent=[width, height], receipt=receipt,
                  producer=hashlib.sha256(PRODUCER.read_bytes()).hexdigest(), passed=False)
    bus = Bus()
    processes = []
    try:
        test_runtime = mode == 'runtime'
        producer = PRODUCER
        if test_runtime:
            producer, result['observer'], result['producer'] = runtime_fixture(folder)
        else:
            bus.set('command', -1)
        env = {k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
        env.update(SFC_PAIR_LINK=bus.name, SFC_PAIR_CAPTURE=str(folder))
        processes.append(child([str(producer), mode, str(width), str(height)], env, folder))
        processes.append(child(host_args(folder, width, height), env, folder))
        bus.bind(processes[0].pid, processes[1].pid)
        until = time.monotonic()+50
        released = test_runtime
        while time.monotonic() < until:
            status = bus.status()
            if status['error'] or status['ack'] == 4 or any(p.poll() is not None for p in processes):
                break
            if status['outputs'] >= 3 and status['generation'] and not released:
                if (status['published'], status['busy'], status['shown']) != (2, 1, 0):
                    raise ValueError(f'Incorrect held slots {status}')
                result['held'] = status
                bus.set('command', 1)
                released = True
            time.sleep(.005)
        state = bus.status()
        if not released or state['error'] != EXPECTED[mode]:
            raise RuntimeError(f'Expected {EXPECTED[mode]}, got {state}')
        expected = 4 if not state['error'] else 2 if mode in {'resize','recreate'} else 0
        if state['ack'] != expected or state['shown'] != expected:
            raise ValueError(f'Unexpected output {state}')
        if test_runtime and (not state['nativeWindow'] or state['nativeEvents'] != 4):
            raise ValueError('No final-image events')
        result['captures'] = [verify(folder/f'frame-{i+1}.bgra', width, height, i%2, mode=='msaa', test_runtime)
                              for i in range(expected)]
        result['passed'] = True
    finally:
        result['state'] = bus.status()
        bus.set('stop', 1)
        result['exits'] = close_owned(processes)
        result['final'] = bus.status()
        bus.close()
        if result['exits'] != [0, 0]:
            result['passed'] = False
        freeze(folder/'result.json', result)
        print(folder.name, result['state'], result['exits'], 'PASS' if result['passed'] else 'FAIL', flush=True)
    if not result['passed']:
        raise RuntimeError('Peer recovery failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases', nargs='+', choices=EXPECTED)
    parser.add_argument('--width', type=int, default=640)
    parser.add_argument('--height', type=int, default=360)
    args = parser.parse_args()
    if not 160 <= args.width <= 4096 or not 144 <= args.height <= 4096:
        parser.error('Unsupported test size')
    if 'runtime' in args.cases and (args.width<320 or args.height<256):
        parser.error('Runtime fixture requires at least 320 by 256')
    require_artifact_space(ROOT/'artifacts', len(args.cases)*(args.width*args.height*32+12*1024**2))
    receipt = verify_package()
    for mode in args.cases:
        run(mode, args.width, args.height, receipt)


if __name__ == '__main__':
    main()
