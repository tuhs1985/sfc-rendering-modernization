"""Read Windows per-process dedicated GPU bytes during offline comparisons."""
import ctypes as C
from ctypes import wintypes as W
import time


class Value(C.Structure):
    _fields_ = [('status', W.DWORD),('bytes', C.c_longlong)]


class Item(C.Structure):
    _fields_ = [('name', C.c_wchar_p),('value', Value)]


class DedicatedMemory:
    def __enter__(self):
        self.pdh = C.WinDLL('pdh')
        self.query, self.counter = W.HANDLE(), W.HANDLE()
        if self.pdh.PdhOpenQueryW(None, 0, C.byref(self.query)):
            raise OSError('No Windows GPU counter query')
        path = r'\GPU Process Memory(*)\Dedicated Usage'
        if self.pdh.PdhAddEnglishCounterW(self.query, path, 0, C.byref(self.counter)):
            self.pdh.PdhCloseQuery(self.query)
            raise OSError('Dedicated GPU usage unavailable')
        return self

    def sample(self):
        if self.pdh.PdhCollectQueryData(self.query):
            return {}
        size, count = W.DWORD(), W.DWORD()
        read = self.pdh.PdhGetFormattedCounterArrayW
        args = (self.counter, 0x400, C.byref(size), C.byref(count))  # PDH_FMT_LARGE
        read(*args, None)
        if not 0 < size.value < 32*1024**2:
            return {}
        block = C.create_string_buffer(size.value)
        if read(*args, block):
            return {}  # Process list changed between calls.
        processes = {}
        for row in C.cast(block, C.POINTER(Item))[:count.value]:
            if row.value.status > 1 or not row.name or not row.name.startswith('pid_'):
                continue
            pid = int(row.name.split('_')[1])
            processes[pid] = processes.get(pid, 0) + row.value.bytes
        return processes

    def __exit__(self,*args):
        self.pdh.PdhCloseQuery(self.query)


def measure(child, timeout, step=.1):
    """Report measured samples only. A missing counter is not zero VRAM."""
    deadline = time.monotonic()+timeout
    samples = []
    with DedicatedMemory() as counter:
        while child.poll() is None:
            if time.monotonic() >= deadline:
                child.kill()
                raise TimeoutError('Private render timeout')
            used = counter.sample().get(child.pid)
            if used:
                samples.append(used)
            time.sleep(step)
    if child.returncode:
        raise RuntimeError(f'Private renderer returned {child.returncode}')
    if not samples:
        raise RuntimeError('No dedicated memory samples')
    return dict(peak_bytes=max(samples), count=len(samples), interval_s=step)
