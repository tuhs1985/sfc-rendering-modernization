"""Development-only serial subprocess measurements for offline wrap candidates.

No renderer imports. Windows job ownership confines cancellation to this case.
The child supplies its private-byte baseline before geometry work begins.
"""
import argparse
import ctypes
from ctypes import wintypes
import json
import math
from pathlib import Path
import re
import subprocess
import threading
import time


class MemoryCounters(ctypes.Structure):
    _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in ('PeakWorkingSetSize', 'WorkingSetSize',
        'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
        'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage', 'PrivateUsage')]


class BasicLimits(ctypes.Structure):
    _fields_ = [('PerProcessUserTimeLimit', ctypes.c_int64),
                ('PerJobUserTimeLimit', ctypes.c_int64), ('LimitFlags', wintypes.DWORD),
                ('MinimumWorkingSetSize', ctypes.c_size_t), ('MaximumWorkingSetSize', ctypes.c_size_t),
                ('ActiveProcessLimit', wintypes.DWORD), ('Affinity', ctypes.c_size_t),
                ('PriorityClass', wintypes.DWORD), ('SchedulingClass', wintypes.DWORD)]


class IoCounters(ctypes.Structure):
    _fields_ = [(name, ctypes.c_uint64) for name in ('ReadOperationCount', 'WriteOperationCount',
                'OtherOperationCount', 'ReadTransferCount', 'WriteTransferCount', 'OtherTransferCount')]


class ExtendedLimits(ctypes.Structure):
    _fields_ = [('BasicLimitInformation', BasicLimits), ('IoInfo', IoCounters),
                ('ProcessMemoryLimit', ctypes.c_size_t), ('JobMemoryLimit', ctypes.c_size_t),
                ('PeakProcessMemoryUsed', ctypes.c_size_t), ('PeakJobMemoryUsed', ctypes.c_size_t)]


class JobAccounting(ctypes.Structure):
    _fields_ = [(name, ctypes.c_int64) for name in ('user', 'kernel', 'period_user', 'period_kernel')]
    _fields_ += [(name, wintypes.DWORD) for name in ('faults', 'total', 'active', 'terminated')]


def drain_children(kernel, job):
    # KILL_ON_JOB_CLOSE initiates exit but may leave the inherited log handle
    # open after the last job handle closes. Keep the job queryable until empty.
    info = JobAccounting()
    deadline = time.monotonic() + 5
    stopping = False
    while True:
        if not kernel.QueryInformationJobObject(job, 1, ctypes.byref(info), ctypes.sizeof(info), None):
            raise ctypes.WinError(ctypes.get_last_error())
        if not info.active:
            return
        if not stopping:
            if not kernel.TerminateJobObject(job, 98):
                raise ctypes.WinError(ctypes.get_last_error())
            stopping = True
        if time.monotonic() >= deadline:
            raise TimeoutError('Experiment descendants still hold the job')
        time.sleep(.01)


def windows_api():
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.QueryInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p]
    kernel.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel.OpenThread.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenThread.restype = wintypes.HANDLE
    kernel.GetProcessIdOfThread.argtypes = [wintypes.HANDLE]
    kernel.GetProcessIdOfThread.restype = wintypes.DWORD
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
    kernel.ResumeThread.argtypes = [wintypes.HANDLE]
    kernel.ResumeThread.restype = wintypes.DWORD
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(MemoryCounters), wintypes.DWORD]
    return kernel, psapi


def memory(proc, psapi):
    counters = MemoryCounters()
    counters.cb = ctypes.sizeof(counters)
    if not psapi.GetProcessMemoryInfo(int(proc._handle), ctypes.byref(counters), counters.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return counters


class ThreadEntry(ctypes.Structure):
    _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD),
                ('th32ThreadID', wintypes.DWORD), ('th32OwnerProcessID', wintypes.DWORD),
                ('tpBasePri', wintypes.LONG), ('tpDeltaPri', wintypes.LONG), ('dwFlags', wintypes.DWORD)]


def resume_owned(proc, kernel):
    # Popen closes the primary thread handle. Enumerate it while CREATE_SUSPENDED
    # guarantees the process cannot spawn descendants before job assignment.
    kernel.Thread32First.argtypes = [wintypes.HANDLE, ctypes.POINTER(ThreadEntry)]
    kernel.Thread32Next.argtypes = [wintypes.HANDLE, ctypes.POINTER(ThreadEntry)]
    snapshot = kernel.CreateToolhelp32Snapshot(4, 0)
    if snapshot == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        entry = ThreadEntry()
        entry.dwSize = ctypes.sizeof(entry)
        found = kernel.Thread32First(snapshot, ctypes.byref(entry))
        while found:
            if entry.th32OwnerProcessID == proc.pid:
                thread = kernel.OpenThread(0x800 | 2, False, entry.th32ThreadID)
                if not thread:
                    raise ctypes.WinError(ctypes.get_last_error())
                try:
                    if kernel.GetProcessIdOfThread(thread)!=proc.pid:
                        raise RuntimeError('primary thread owner changed')
                    if kernel.ResumeThread(thread)!=1:
                        raise RuntimeError('unexpected primary thread suspend count')
                finally:
                    kernel.CloseHandle(thread)
                return
            found = kernel.Thread32Next(snapshot, ctypes.byref(entry))
        raise RuntimeError('suspended primary thread not found')
    finally:
        kernel.CloseHandle(snapshot)


def file_sizes(directory):
    return {str(p):p.stat().st_size for p in directory.rglob('*') if p.is_file()}


def output_growth(directory, initial):
    # Count positive growth only; log rotation/deletion cannot refund the budget.
    return sum(max(0,size-initial.get(path,0)) for path,size in file_sizes(directory).items())


def run_case(command, log_path, *, timeout=60., extra_private=1024**3,
             startup_private=3*1024**3, output_limit=512*1024**2, stop=None):
    """Run one owned process tree; return measurements even on failure/cancellation.

    Deadline includes process creation/startup. Private and working set refer to
    the root process; job ownership is cleanup, not aggregate memory attribution.
    A missing child baseline is failure, never a zero-cost performance pass.
    """
    if not math.isfinite(timeout) or timeout <= 0 or min(extra_private, startup_private, output_limit) <= 0:
        raise ValueError('positive experiment bounds required')
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    if log_path.exists():
        raise FileExistsError(log_path)
    stop = stop or threading.Event()
    if stop.is_set():
        return dict(status='cancelled-before-start', pid=None, elapsed_seconds=0)
    kernel, psapi = windows_api()
    job = kernel.CreateJobObjectW(None, None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    limits = ExtendedLimits()
    limits.BasicLimitInformation.LimitFlags = 0x2000  # KILL_ON_JOB_CLOSE
    proc = None
    started = time.monotonic()
    initial_bytes = file_sizes(log_path.parent)
    baseline = None
    peak_private = peak_working = 0
    result = dict(status='starting', command=list(command), baseline_private_bytes=None,
                  baseline_working_set_bytes=None, baseline_source='child-marker',
                  memory_scope='root-process', pid=None)
    try:
        if not kernel.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
            raise ctypes.WinError(ctypes.get_last_error())
        with log_path.open('xb') as output:
            proc = subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT,
                                    creationflags=subprocess.CREATE_NO_WINDOW | 4)  # CREATE_SUSPENDED
            result['pid'] = proc.pid
            if not kernel.AssignProcessToJobObject(job, int(proc._handle)):
                proc.kill()
                proc.wait()
                raise ctypes.WinError(ctypes.get_last_error())
            resume_owned(proc, kernel)
            reason = None
            read_position = 0
            marker_text = ''
            while True:
                with log_path.open('rb') as incoming:
                    incoming.seek(read_position)
                    text = incoming.read(65536)
                    read_position += len(text)
                marker_text = (marker_text + text.decode('utf-8', errors='replace'))[-131072:]
                marker = re.search(r'WRAP_BASELINE_READY[ \t]+(\d+)[ \t]+(\d+)[ \t]*\r?\n', marker_text)
                if baseline is None and marker:
                    baseline = int(marker[1])
                    result['baseline_private_bytes'] = baseline
                    result['baseline_working_set_bytes'] = int(marker[2])
                sample = memory(proc, psapi)
                peak_private = max(peak_private, sample.PeakPagefileUsage, sample.PrivateUsage)
                peak_working = max(peak_working, sample.PeakWorkingSetSize)
                current = sample.PrivateUsage
                if stop.is_set():
                    reason = 'cancelled'
                elif time.monotonic() - started >= timeout:
                    reason = 'timeout'
                elif current > (startup_private if baseline is None else baseline + extra_private):
                    reason = 'private-memory-limit'
                elif output_growth(log_path.parent, initial_bytes) > output_limit:
                    reason = 'output-limit'
                if reason:
                    kernel.TerminateJobObject(job, 98)
                    proc.wait(timeout=10)
                    break
                if proc.poll() is not None:
                    break
                stop.wait(.02)  # Offline measurement only; no game/render callback.
            if baseline is None:
                # Fast completion may leave the marker beyond the sampled prefix.
                with log_path.open('rb') as incoming:
                    incoming.seek(max(0,log_path.stat().st_size-1024*1024))
                    tail = incoming.read().decode('utf-8',errors='replace')
                marker = re.search(r'WRAP_BASELINE_READY[ \t]+(\d+)[ \t]+(\d+)[ \t]*\r?\n',tail)
                if marker:
                    baseline=int(marker[1])
                    result['baseline_private_bytes']=baseline
                    result['baseline_working_set_bytes']=int(marker[2])
            # One final sample closes the exit-between-poll-and-measure race.
            final_memory=memory(proc,psapi)
            peak_private=max(peak_private,final_memory.PeakPagefileUsage)
            peak_working=max(peak_working,final_memory.PeakWorkingSetSize)
            final_growth=output_growth(log_path.parent,initial_bytes)
            final_elapsed=time.monotonic()-started
            if reason is None and final_elapsed>=timeout:
                reason='timeout'
            if reason is None and final_growth>output_limit:
                reason='output-limit'
            times=[wintypes.FILETIME() for _ in range(4)]
            if kernel.GetProcessTimes(int(proc._handle),*(ctypes.byref(v) for v in times)):
                result['cpu_seconds']=sum((v.dwHighDateTime<<32)+v.dwLowDateTime for v in times[2:])/1e7
            if reason is None and peak_private > (startup_private if baseline is None else baseline+extra_private):
                reason='private-memory-peak-limit'
            result['status'] = reason or ('complete' if proc.returncode == 0 and baseline is not None
                                         else 'missing-baseline' if proc.returncode == 0 else 'process-failed')
            result['returncode'] = proc.returncode
            result['elapsed_seconds'] = final_elapsed
            result['peak_private_bytes'] = peak_private
            result['peak_working_set_bytes'] = peak_working
            result['peak_private_above_baseline'] = None if baseline is None else max(0, peak_private-baseline)
            result['new_output_bytes'] = final_growth
            drain_children(kernel, job)
            result['peak_note'] = 'Process lifetime peaks include startup; baseline subtraction is not exact stage allocation.'
    finally:
        kernel.CloseHandle(job)  # Stops any descendants even after root normal exit.
        if proc and proc.poll() is None:
            proc.kill()
            proc.wait(timeout=10)
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--log', type=Path, required=True)
    cli.add_argument('--report', type=Path, required=True)
    cli.add_argument('--timeout', type=float, default=60)
    cli.add_argument('command', nargs=argparse.REMAINDER)
    args = cli.parse_args()
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command:
        cli.error('supply executable arguments after --')
    if args.report.exists():
        raise FileExistsError(args.report)
    result = run_case(command, args.log, timeout=args.timeout)
    args.report.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result))
    return int(result['status'] != 'complete')


if __name__ == '__main__':
    raise SystemExit(main())
