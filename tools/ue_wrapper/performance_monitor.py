"""Development-only, read-only Windows/NVML sampler. Never imported by normal play.

Runs in an isolated child, once/second by default. No graphics hooks, screenshots,
counter installation, driver changes, application packages or network access.
"""
import ctypes as C
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time


def cpu_usage(before, after, processors):
    """Pairs are (monotonic seconds, cumulative process CPU seconds)."""
    if before is None or after[0] <= before[0] or after[1] < before[1]:
        return None
    core = 100 * (after[1] - before[1]) / (after[0] - before[0])
    return dict(core_percent=core, machine_percent=core / processors)


def system_cpu(before, after):
    if before is None:
        return None
    idle, kernel, user = (a - b for a, b in zip(after, before))
    total = kernel + user  # Windows kernel time already includes idle.
    return max(0, min(100, 100 * (total - idle) / total)) if total > 0 else None


class Recording:
    def __init__(self, folder, limit=8 * 1024**2):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.output = (self.folder / 'samples.jsonl').open('wb')
        self.limit = limit
        self.bytes = self.samples = 0
        self.metrics = {}
        self.zoom = False

    def write(self, row):
        raw = (json.dumps(row, separators=(',', ':'), allow_nan=False) + '\n').encode()
        if self.bytes + len(raw) > self.limit:
            return False
        self.output.write(raw)
        self.output.flush()
        self.bytes += len(raw)
        self.samples += 1
        self.zoom = self.zoom or 'zoom' in row

        def visit(value, prefix=''):
            if prefix == 'zoom':
                # Identifiers, raw scheduling classes and cumulative GPU counters
                # are for interval joins only, never summary averages.
                return
            if isinstance(value, dict):
                for key, item in value.items():
                    if key not in ('pid', 'creation_ticks', 'monotonic_ns', 'unix_ns', 'pstate', 'clock_reasons'):
                        visit(item, f'{prefix}.{key}' if prefix else key)
            elif isinstance(value, list):
                for index, item in enumerate(value):
                    visit(item, f'{prefix}.{index}')
            elif type(value) in (int, float):
                # Also bounded independently of output size for very small rows.
                items = self.metrics.setdefault(prefix, [])
                if len(items) < 6001:
                    items.append(value)
        visit(row)
        return True

    def finish(self, reason, error=None):
        self.output.close()
        metrics = {}
        for key, values in self.metrics.items():
            ordered = sorted(values)
            metrics[key] = dict(samples=len(values), mean=statistics.mean(values),
                                median=statistics.median(values),
                                p95=ordered[max(0, (95 * len(values) + 99) // 100 - 1)],
                                max=ordered[-1])
        scope = ('Zoom reports cumulative per-process Windows 3D engine ticks in 100 ns units. '
                 'Device clocks and utilization cover all processes. ' if self.zoom else
                 'No per-process GPU attribution. ')
        report = dict(schema='sfc.performance.v1', stop_reason=reason, error=error,
                      samples=self.samples, bytes=self.bytes, limit_bytes=self.limit, metrics=metrics,
                      scope='Process CPU/RAM: exact opened PID lifetime. GPU/VRAM/power and system totals include other apps. '
                            'GPU memory activity is not VRAM occupancy. CPU core_percent:100=one logical core; '
                            'machine_percent:100=all logical cores. ' + scope +
                            'Sample p95 is not frame-time p95; use existing native timing evidence for frames.')
        (self.folder / 'summary.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        return report


class Nvml:
    class Util(C.Structure):
        _fields_ = [('gpu', C.c_uint), ('memory', C.c_uint)]

    class Memory(C.Structure):
        _fields_ = [('total', C.c_ulonglong), ('free', C.c_ulonglong), ('used', C.c_ulonglong)]

    def __init__(self):
        self.dll = None
        self.devices = []
        self.error = None
        self.initialized = False
        candidates = [Path(os.environ.get('SystemRoot', 'C:/Windows')) / 'System32/nvml.dll',
                      Path(os.environ.get('ProgramW6432', 'C:/Program Files')) / 'NVIDIA Corporation/NVSMI/nvml.dll']
        try:
            path = next(p for p in candidates if p.is_file())
            self.dll = C.CDLL(str(path))
            self.call('nvmlInit_v2', [])
            self.initialized = True
            count = C.c_uint()
            self.call('nvmlDeviceGetCount_v2', [C.POINTER(C.c_uint)], C.byref(count))
            for index in range(min(count.value, 16)):
                handle = C.c_void_p()
                self.call('nvmlDeviceGetHandleByIndex_v2', [C.c_uint, C.POINTER(C.c_void_p)], index, C.byref(handle))
                name = C.create_string_buffer(128)
                uuid = C.create_string_buffer(96)
                self.call('nvmlDeviceGetName', [C.c_void_p, C.c_void_p, C.c_uint], handle, name, len(name))
                self.call('nvmlDeviceGetUUID', [C.c_void_p, C.c_void_p, C.c_uint], handle, uuid, len(uuid))
                self.devices.append((handle, name.value.decode(errors='replace'), uuid.value.decode(errors='replace')))
        except (StopIteration, OSError, AttributeError, RuntimeError) as exc:
            self.error = 'NVML unavailable: ' + str(exc)

    def call(self, name, types, *args):
        fn = getattr(self.dll, name)
        fn.argtypes = types
        fn.restype = C.c_int
        result = fn(*args)
        if result:
            raise RuntimeError(f'{name}: NVML status {result}')

    def sample(self):
        rows = []
        for handle, name, uuid in self.devices:
            row = dict(name=name, uuid=uuid, errors=[])
            for fn, structure, fields in (
                ('nvmlDeviceGetUtilizationRates', self.Util, {'gpu': 'gpu_percent', 'memory': 'memory_activity_percent'}),
                ('nvmlDeviceGetMemoryInfo', self.Memory, {'total': 'vram_total_bytes', 'free': 'vram_free_bytes', 'used': 'vram_used_bytes'})):
                value = structure()
                try:
                    self.call(fn, [C.c_void_p, C.POINTER(structure)], handle, C.byref(value))
                    row.update({label: getattr(value, key) for key, label in fields.items()})
                except (RuntimeError, AttributeError, OSError) as exc:
                    row['errors'].append(str(exc))
            for fn, label, args in (('nvmlDeviceGetPowerUsage', 'power_watts', []),
                                    ('nvmlDeviceGetTemperature', 'temperature_c', [0]),
                                    ('nvmlDeviceGetClockInfo', 'graphics_mhz', [0]),
                                    ('nvmlDeviceGetClockInfo', 'memory_mhz', [2])):
                value = C.c_uint()
                try:
                    self.call(fn, [C.c_void_p] + [C.c_uint] * len(args) + [C.POINTER(C.c_uint)],
                              handle, *args, C.byref(value))
                    row[label] = value.value / 1000 if label == 'power_watts' else value.value
                except (RuntimeError, AttributeError, OSError) as exc:
                    row['errors'].append(str(exc))
            rows.append(row)
        return rows

    def close(self):
        if self.initialized:
            self.call('nvmlShutdown', [])
            self.initialized = False


class Windows:
    class Memory(C.Structure):
        _fields_ = [('cb', C.c_uint32), ('faults', C.c_uint32)] + [
            (name, C.c_size_t) for name in ('peak_working', 'working', 'peak_paged', 'paged',
                                          'peak_nonpaged', 'nonpaged', 'pagefile', 'peak_pagefile', 'private')]

    class GlobalMemory(C.Structure):
        _fields_ = [('length', C.c_uint32), ('load', C.c_uint32)] + [
            (name, C.c_uint64) for name in ('total', 'available', 'pagefile_total', 'pagefile_available',
                                          'virtual_total', 'virtual_available', 'extended')]

    def __init__(self, parent):
        self.k = C.WinDLL('kernel32', use_last_error=True)
        self.k.OpenProcess.argtypes = [C.c_uint32, C.c_int, C.c_uint32]
        self.k.OpenProcess.restype = C.c_void_p
        self.k.CloseHandle.argtypes = [C.c_void_p]
        self.k.WaitForSingleObject.argtypes = [C.c_void_p, C.c_uint32]
        self.k.WaitForSingleObject.restype = C.c_uint32
        self.k.GetProcessTimes.argtypes = [C.c_void_p] + [C.POINTER(C.c_uint64)] * 4
        self.k.GetSystemTimes.argtypes = [C.POINTER(C.c_uint64)] * 3
        self.k.GlobalMemoryStatusEx.argtypes = [C.POINTER(self.GlobalMemory)]
        self.k.K32GetProcessMemoryInfo.argtypes = [C.c_void_p, C.POINTER(self.Memory), C.c_uint32]
        self.parent = self.k.OpenProcess(0x100000, False, parent)
        if not self.parent:
            raise OSError('Cannot open monitor parent lifetime')
        self.handles = {}
        self.previous = {}
        self.system_previous = None
        self.gpu = Nvml()

    def alive(self):
        return self.k.WaitForSingleObject(self.parent, 0) == 258

    def process(self, role, pid):
        old = self.handles.get(role)
        if old is None or old[0] != pid:
            if old and old[1]:
                self.k.CloseHandle(old[1])
            handle = self.k.OpenProcess(0x100410, False, pid)
            self.handles[role] = (pid, handle)
            self.previous.pop(role, None)
        else:
            handle = old[1]
        if not handle:
            return dict(pid=pid, error='Process access unavailable')
        # Keep the original opened process object; never reopen a recycled PID.
        if self.k.WaitForSingleObject(handle, 0) != 258:
            return dict(pid=pid, exited=True)
        create, exit_, kernel, user = (C.c_uint64() for _ in range(4))
        if not self.k.GetProcessTimes(handle, C.byref(create), C.byref(exit_), C.byref(kernel), C.byref(user)):
            return dict(pid=pid, error='GetProcessTimes unavailable')
        now = (time.perf_counter(), (kernel.value + user.value) / 1e7)
        cpu = cpu_usage(self.previous.get(role), now, os.cpu_count() or 1)
        self.previous[role] = now
        row = dict(pid=pid, creation_ticks=create.value, cpu=cpu)
        mem = self.Memory();mem.cb = C.sizeof(mem)
        if self.k.K32GetProcessMemoryInfo(handle, C.byref(mem), mem.cb):
            row.update(working_set_bytes=mem.working, private_commit_bytes=mem.private)
        else:
            row['memory_error'] = 'Process memory unavailable'
        return row

    def sample(self, targets):
        started = time.perf_counter_ns()
        idle, kernel, user = (C.c_uint64() for _ in range(3))
        system = {}
        if self.k.GetSystemTimes(C.byref(idle), C.byref(kernel), C.byref(user)):
            current = (idle.value, kernel.value, user.value)
            system['cpu_percent'] = system_cpu(self.system_previous, current)
            self.system_previous = current
        mem = self.GlobalMemory();mem.length = C.sizeof(mem)
        if self.k.GlobalMemoryStatusEx(C.byref(mem)):
            system.update(ram_total_bytes=mem.total, ram_used_bytes=mem.total - mem.available,
                          ram_available_bytes=mem.available, commit_used_bytes=mem.pagefile_total - mem.pagefile_available)
        processes = {name: self.process(name, pid) for name, pid in targets.items()}
        row = dict(monotonic_ns=started, unix_ns=time.time_ns(), system=system,
                   processes=processes, gpus=self.gpu.sample(), nvml_error=self.gpu.error)
        row['sample_cost_ms'] = (time.perf_counter_ns() - started) / 1e6
        return row

    def close(self):
        try:
            self.gpu.close()
        finally:
            for _, handle in self.handles.values():
                if handle:self.k.CloseHandle(handle)
            self.k.CloseHandle(self.parent)


class StartupCadence:
    """One short burst after first asset capture in the timed export checkout."""
    def __init__(self, marker, steady=1):
        self.marker=marker
        self.steady=steady
        self.end=None

    def interval(self, now):
        if self.end is None and self.marker.is_file():
            self.end=now+4
        return .025 if self.end is not None and now<self.end else self.steady


def collect(folder, backend, *, interval=1, seconds=330, startup=False):
    folder = Path(folder)
    cadence=StartupCadence(folder.parent/'gate'/'LIVE-SCENE-001-asset-1.bin',
                           steady=getattr(backend,'steady_interval',1)) if startup else None
    recording = Recording(folder)
    reason, error = 'deadline', None
    deadline = time.monotonic() + seconds
    try:
        while time.monotonic() < deadline:
            if (folder / 'stop').exists():
                reason = 'stop';break
            if not backend.alive():
                reason = 'parent_exit';break
            targets = {'monitor': os.getpid()}
            path = folder / 'targets.json'
            if path.exists() and path.stat().st_size <= 4096:
                data = json.loads(path.read_text(encoding='utf-8'))
                if isinstance(data, dict) and len(data) <= 8:
                    targets.update({key: value for key, value in data.items()
                                    if isinstance(key, str) and type(value) is int and 0 < value < 2**32})
            sample_start = time.monotonic()
            if not recording.write(backend.sample(targets)):
                reason = 'byte_limit';break
            period=cadence.interval(sample_start) if cadence else interval
            time.sleep(max(0, period - (time.monotonic() - sample_start)))
    except Exception as exc:
        reason, error = 'sensor_error', str(exc)
    finally:
        try:backend.close()
        except Exception as exc:error = (error + '; ' if error else '') + str(exc)
    return recording.finish(reason, error)


class Observer:
    """Own one disposable sampler process; failure never interrupts gameplay."""
    startup=False
    zoom=False
    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.process = None
        self.error = None

    def start(self):
        try:
            self.process = subprocess.Popen([sys.executable, '-B', str(Path(__file__).resolve()),
                '--parent', str(os.getpid()), '--output', str(self.folder.resolve())]+
                (['--startup'] if self.startup else [])+(['--zoom'] if self.zoom else []),
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        except OSError as exc:
            self.error = str(exc)

    def targets(self, **pids):
        try:
            path = self.folder / 'targets.pending'
            path.write_text(json.dumps(pids), encoding='utf-8')
            path.replace(self.folder / 'targets.json')
        except OSError as exc:
            self.error = str(exc)

    def stop(self):
        try:
            (self.folder / 'stop').touch()
            if self.process:
                try:self.process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.process.terminate();self.process.wait(timeout=3)
                    self.error = 'Sampler unresponsive; owned helper terminated'
        except Exception as exc:self.error = str(exc)
        path = self.folder / 'summary.json'
        try:report = json.loads(path.read_text())
        except (OSError, ValueError):report = dict(stop_reason='unavailable')
        report.update(helper_exit=self.process.returncode if self.process else None, helper_error=self.error)
        return report


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--parent', type=int, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--seconds', type=float, default=330)
    p.add_argument('--interval', type=float, default=1)
    p.add_argument('--startup', action='store_true')
    p.add_argument('--zoom', action='store_true')
    args = p.parse_args()
    if not .1 <= args.interval <= 10 or not .1 <= args.seconds <= 600:
        p.error('Sampling interval .1..10 seconds; bounded duration .1..600 seconds')
    backend = Windows(args.parent)
    if args.zoom:
        from zoom_timing import ZoomSamples, INTERVAL
        backend = ZoomSamples(backend)
        args.interval = INTERVAL
    collect(args.output, backend, interval=args.interval, seconds=args.seconds, startup=args.startup)
