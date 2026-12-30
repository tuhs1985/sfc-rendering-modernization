"""Opt-in diagnostics for the two-mission zoom checkout. No render or driver writes."""
import ctypes as C
from itertools import chain
from pathlib import Path
import struct
import time


MAGIC = b'SFCZOOM1'
HEADER = struct.Struct('<IQQQH38f')  # frame, sequence, offer, hash, count, view, projection, viewport
OWNER = struct.Struct('<II16f')      # epoch, revision, affine-expanded model
POSE_LIMIT = 8 * 1024**2
INTERVAL = .15


class ZoomTrace:
    """Copy already validated poses once, without reads from IPC or disk on the live path."""
    def __init__(self, limit=POSE_LIMIT):
        self.data = bytearray(MAGIC)
        self.limit = limit
        self.previous = None
        self.records = self.dropped = self.errors = 0

    def observe(self, snapshot):
        if not snapshot or snapshot.get('camera') is None:
            return
        try:
            key = (snapshot['frame'], snapshot['sequence'], snapshot['cohort_hash'])
            if self.previous == key:
                return
            self.previous = key
            view, projection, viewport = snapshot['camera']
            instances = snapshot['instances']
            size = HEADER.size + OWNER.size*len(instances)
            if len(self.data) + size > self.limit:
                self.dropped += 1
                return
            record = bytearray(size)
            HEADER.pack_into(record, 0, key[0], key[1], snapshot['offered'], key[2], len(instances),
                             *chain.from_iterable(view), *chain.from_iterable(projection), *viewport)
            for index, item in enumerate(instances):
                OWNER.pack_into(record, HEADER.size + index*OWNER.size, item['owner_epoch'],
                                item['revision'], *chain.from_iterable(item['model']))
            self.data.extend(record)
            self.records += 1
        except (KeyError, ValueError, TypeError, struct.error, OverflowError, MemoryError):
            self.errors += 1

    def save(self, path):
        with Path(path).open('xb') as out:
            out.write(self.data)
        return dict(records=self.records, bytes=len(self.data), limit=self.limit,
                    dropped=self.dropped, errors=self.errors)


def read_poses(path):
    def matrix(values):
        return [list(values[i:i+4]) for i in range(0,16,4)]

    with Path(path).open('rb') as src:
        if src.read(len(MAGIC)) != MAGIC:
            raise ValueError('Unknown zoom trace')
        while raw := src.read(HEADER.size):
            if len(raw) != HEADER.size:
                raise ValueError('Incomplete zoom frame')
            frame, sequence, offered, digest, count, *camera = HEADER.unpack(raw)
            instances = []
            for _ in range(count):
                raw = src.read(OWNER.size)
                if len(raw) != OWNER.size:
                    raise ValueError('Incomplete zoom owner')
                owner, revision, *model = OWNER.unpack(raw)
                instances.append(dict(owner_epoch=owner, revision=revision, model=matrix(model)))
            yield dict(frame=frame, sequence=sequence, offered=offered, cohort_hash=digest,
                       camera=(matrix(camera),matrix(camera[16:]),tuple(camera[32:])), instances=instances)


def running_3d(counters):
    """Only one unambiguous 3D engine. Absent counters and zero activity differ."""
    values = [n for name,n in counters.items() if name.endswith('_engtype_3d')]
    return values[0] if len(values)==1 else None


def _read_device(gpu, device, row):
    for name, key, kind in (
        ('nvmlDeviceGetPerformanceState', 'pstate', C.c_uint),
        ('nvmlDeviceGetCurrentClocksThrottleReasons', 'clock_reasons', C.c_uint64),
        ('nvmlDeviceGetEnforcedPowerLimit', 'limit_mw', C.c_uint)):
        value = kind()
        try:
            gpu.call(name, [C.c_void_p,C.POINTER(kind)], device, C.byref(value))
            row[key] = value.value
        except (OSError, AttributeError, RuntimeError):
            row[key] = None


class ZoomSamples:
    """Extra readings in the existing separate performance child only."""
    steady_interval = INTERVAL

    def __init__(self, backend):
        from bridge_sampler import Engines, Processes
        self.backend = backend
        self.alive = backend.alive
        self.processes = Processes(backend.k)
        self.receiver = None
        self.retry = 0
        self.user = C.WinDLL('user32')
        self.user.GetForegroundWindow.restype = C.c_void_p
        self.user.GetWindowThreadProcessId.argtypes = [C.c_void_p, C.POINTER(C.c_uint)]
        self.state = C.WinDLL('shell32').SHQueryUserNotificationState
        self.state.argtypes = [C.POINTER(C.c_int)]
        self.priority = getattr(C.WinDLL('gdi32'), 'D3DKMTGetProcessSchedulingPriorityClass', None)
        if self.priority:
            self.priority.argtypes = [C.c_void_p, C.POINTER(C.c_int)]
        try:
            self.engines = Engines()
        except (OSError, ValueError):
            self.engines = None

    def _gpu_class(self, role, pid):
        if not self.priority:
            return None
        # On this Windows build the D3DKMT getter rejects QUERY_INFORMATION.
        # Use a short-lived handle with its required right, only for this getter.
        k = self.backend.k
        handle = k.OpenProcess(0x0200, False, pid)  # PROCESS_SET_INFORMATION
        if not handle:
            return None
        try:
            # Recheck the original lifetime after opening, in case of PID reuse.
            original_pid, original = self.backend.handles[role]
            if original_pid != pid or k.WaitForSingleObject(original,0) != 258:
                return None
            priority = C.c_int()
            if self.priority(handle,C.byref(priority)) == 0:
                return priority.value
        finally:
            k.CloseHandle(handle)

    def sample(self, targets):
        start = time.perf_counter_ns()
        targets = dict(targets)
        if 'ue' in targets and not self.receiver and time.monotonic() >= self.retry:
            self.retry = time.monotonic()+1
            try:
                self.receiver = self.processes.receiver(targets['ue'])
            except (OSError,ValueError):
                pass
        if self.receiver:
            targets['receiver'] = self.receiver
        result = self.backend.sample(targets)
        for (device, _, _), row in zip(self.backend.gpu.devices, result['gpus']):
            _read_device(self.backend.gpu, device, row)
        active = {k:v['pid'] for k,v in result['processes'].items()
                  if k in ('ue','sfc','receiver') and 'creation_ticks' in v}
        pid = C.c_uint()
        window = self.user.GetForegroundWindow()
        if window:
            self.user.GetWindowThreadProcessId(window,C.byref(pid))
        foreground = next((k for k,v in active.items() if v == pid.value),'other' if pid.value else 'none')
        state = C.c_int()
        # Windows notification heuristic. Use the game's DXGI log for actual requests.
        info = dict(foreground=foreground, processes={},
                    notification_state=state.value if self.state(C.byref(state))==0 else None)
        info['begin_ns'] = time.perf_counter_ns()
        try:
            engines = self.engines.read(active.values()) if self.engines and active else {}
        except (OSError,ValueError):
            engines = {}
        info['end_ns'] = time.perf_counter_ns()
        for role, process in active.items():
            info['processes'][role] = dict(gpu_priority=self._gpu_class(role,process),
                                           running_3d_100ns=running_3d(engines.get(process,{})))
        result['zoom'] = info
        result['sample_cost_ms'] = (time.perf_counter_ns()-start)/1e6
        return result

    def close(self):
        try:
            if self.engines:
                self.engines.close()
        finally:
            self.backend.close()
