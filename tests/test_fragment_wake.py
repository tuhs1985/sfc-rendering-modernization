"""Actual Windows scene mapping and per-session auto-reset notifications."""
import ctypes as C
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('src/transport','src/assets','tools/remix_runtime')]
from live_scene import SceneChannel


@unittest.skipUnless(sys.platform=='win32','Windows IPC')
class WakeTests(unittest.TestCase):
    def channel(self):
        channel=SceneChannel(create=True)
        self.addCleanup(channel.close)
        return channel

    def test_cross_process_isolated_auto_reset(self):
        a,b=self.channel(),self.channel()
        self.assertTrue(a.fragment_event)
        self.assertTrue(a.fragment_timer)
        subprocess.run([sys.executable,'-B','-c',"""
import ctypes as c,sys
k=c.WinDLL('kernel32')
k.OpenEventW.restype=c.c_void_p
h=c.c_void_p(k.OpenEventW(2,False,sys.argv[1]+'_BRK'))
assert h.value and k.SetEvent(h) and k.SetEvent(h) and k.CloseHandle(h)
""",a.name],check=True)
        self.assertFalse(b.wait_fragment(.005))
        self.assertTrue(a.wait_fragment(.005))
        self.assertFalse(a.wait_fragment(.005))
        a.close()
        self.assertFalse(a.fragment_event)

    def test_worker_poll_does_not_consume_idle_wake(self):
        a=self.channel()
        self.assertTrue(a.k.SetEvent(C.c_void_p(a.fragment_event)))
        self.assertFalse(a.wait_fragment(.0005))
        self.assertTrue(a.wait_fragment(.005))
