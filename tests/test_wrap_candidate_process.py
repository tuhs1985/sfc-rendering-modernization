"""Actual Windows subprocess/job boundaries for development-only wrap measurement."""
import ctypes
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / 'tools/ue_wrapper/benchmark_wrap_candidates.py'
spec = importlib.util.spec_from_file_location('wrap_bench', MODULE)
bench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bench)


@unittest.skipUnless(sys.platform == 'win32', 'Windows job/process memory boundary')
class CandidateProcessTests(unittest.TestCase):
    def invoke(self, body='', marker=True, **options):
        prelude = f"import sys,time;sys.path.insert(0,{str(MODULE.parent)!r});import benchmark_wrap_candidates as b;from types import SimpleNamespace;_,api=b.windows_api();m=b.memory(SimpleNamespace(_handle=-1),api);"
        if marker:
            prelude += "print('WRAP_BASELINE_READY',m.PrivateUsage,m.WorkingSetSize,flush=True);"
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory)/'case.log'
            result = bench.run_case([sys.executable, '-B', '-c', prelude+body], log, **options)
            return result, log.read_text(encoding='utf-8', errors='replace') if log.exists() else ''

    def test_success_measures_real_process(self):
        result, _ = self.invoke("x=bytearray(4*1024*1024);time.sleep(.1)")
        self.assertEqual(result['status'], 'complete')
        self.assertGreater(result['peak_private_bytes'], 0)
        self.assertGreater(result['baseline_private_bytes'], 0)
        self.assertGreater(result['elapsed_seconds'], 0)

    def test_missing_baseline_is_not_performance_success(self):
        result, _ = self.invoke('time.sleep(.05)', marker=False)
        self.assertEqual(result['status'], 'missing-baseline')
        self.assertIsNone(result['baseline_private_bytes'])

    def test_nonzero_exit(self):
        result, _ = self.invoke('sys.exit(7)')
        self.assertEqual(result['status'], 'process-failed')
        self.assertEqual(result['returncode'], 7)

    def test_absolute_deadline(self):
        result, _ = self.invoke('time.sleep(30)', timeout=.3)
        self.assertEqual(result['status'], 'timeout')
        self.assertLess(result['elapsed_seconds'], 3)

    def test_cancel_during_work(self):
        stop = threading.Event()
        timer = threading.Timer(.3, stop.set)
        timer.start()
        try:
            result, _ = self.invoke('time.sleep(30)', stop=stop)
        finally:
            timer.join()
        self.assertEqual(result['status'], 'cancelled')

    def test_cancel_before_start_does_not_create_process(self):
        stop = threading.Event()
        stop.set()
        result, _ = self.invoke(stop=stop)
        self.assertEqual(result['status'], 'cancelled-before-start')
        self.assertIsNone(result['pid'])

    def test_private_memory_limit(self):
        result, _ = self.invoke('x=bytearray(96*1024*1024);time.sleep(30)', extra_private=32*1024**2)
        self.assertEqual(result['status'], 'private-memory-limit')

    def test_output_growth_limit(self):
        result, _ = self.invoke("print('x'*32768,flush=True);time.sleep(30)", output_limit=8192)
        self.assertEqual(result['status'], 'output-limit')

    def test_child_stopped_even_after_root_normal_exit(self):
        result, log = self.invoke("import subprocess;p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)']);print('CHILD',p.pid,flush=True);time.sleep(.1)")
        self.assertEqual(result['status'], 'complete')
        child = int(log.split('CHILD ')[1].split()[0])
        kernel, _ = bench.windows_api()
        kernel.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
        kernel.OpenProcess.restype = ctypes.c_void_p
        kernel.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        handle = kernel.OpenProcess(0x1000, False, child)
        if handle:
            try:
                code = ctypes.c_ulong()
                self.assertTrue(kernel.GetExitCodeProcess(handle, ctypes.byref(code)))
                self.assertNotEqual(code.value, 259)  # STILL_ACTIVE
            finally:
                kernel.CloseHandle(handle)

    def test_transient_allocation_peak_is_not_lost(self):
        result, _ = self.invoke('x=bytearray(96*1024*1024);del x', extra_private=32*1024**2)
        self.assertIn(result['status'], ('private-memory-limit','private-memory-peak-limit'))

    def test_nonfinite_deadline_rejected_before_start(self):
        with self.assertRaises(ValueError):
            self.invoke(timeout=float('nan'))

    def test_rotated_files_do_not_refund_output(self):
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory)
            kept=folder/'old'
            kept.write_bytes(b'a'*16384)
            initial=bench.file_sizes(folder)
            kept.unlink()
            (folder/'new').write_bytes(b'b'*2048)
            self.assertEqual(bench.output_growth(folder,initial),2048)

    def test_existing_evidence_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory)/'kept.log'
            log.write_text('keep', encoding='utf-8')
            with self.assertRaises(FileExistsError):
                bench.run_case([sys.executable, '-c', 'pass'], log)
            self.assertEqual(log.read_text(), 'keep')


if __name__ == '__main__':
    unittest.main()
