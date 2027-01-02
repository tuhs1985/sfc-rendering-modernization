"""Opt-in coordinator side of the C counters trial. No game input, pixel or reader hooks."""
from contextlib import ExitStack
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import sys

from .catalog import ROOT
from .exchange import Grant
from .observer import PoseMirror

SELECTION = dict(ue_first=True,loading_check=True,app_active_check=True,brief_focus_check=True,
                 transition_check=True,timing_check=True)


def eligible(arm, cfg):
    size = cfg.get('extent')
    return bool(arm=='C' and isinstance(size,(tuple,list)) and tuple(size)==(1920,1080)
                and all(type(n) is int for n in size)
                and all(cfg.get(k) is True for k in (*SELECTION,'tactical_pose_capture'))
                and cfg.get('pointer_check') is False and all(cfg.get(k) for k in
                    ('observer','launcher','host','timing_receipt')))


class Lifetime:
    """Hold a query/synchronization handle for the verified child, never reopen a PID on reconnect."""
    def __init__(self, pid, expected):
        kernel = self.kernel = C.WinDLL('kernel32',use_last_error=True)
        kernel.OpenProcess.argtypes = (W.DWORD,W.BOOL,W.DWORD)
        kernel.OpenProcess.restype = W.HANDLE
        kernel.CloseHandle.argtypes = (W.HANDLE,)
        kernel.WaitForSingleObject.argtypes = (W.HANDLE,W.DWORD)
        kernel.GetProcessTimes.argtypes = (W.HANDLE,)+(C.POINTER(C.c_uint64),)*4
        kernel.QueryFullProcessImageNameW.argtypes = (W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD))
        self.handle = kernel.OpenProcess(0x101000,False,pid)
        if not self.handle:
            raise C.WinError(C.get_last_error())
        try:
            buf = C.create_unicode_buffer(32768)
            length = W.DWORD(len(buf))
            times = [C.c_uint64() for _ in range(4)]
            if (not kernel.GetProcessTimes(self.handle,*(C.byref(t) for t in times))
                    or not kernel.QueryFullProcessImageNameW(self.handle,0,buf,C.byref(length))):
                raise C.WinError(C.get_last_error())
            if Path(buf.value)!=expected or not self.alive() or not times[0].value:
                raise ValueError('Different child lifetime')
            self.identity = (pid,times[0].value)
        except BaseException:
            self.close()
            raise

    def alive(self):
        return bool(self.handle and self.kernel.WaitForSingleObject(self.handle,0)==258)

    def close(self):
        if self.handle:
            self.kernel.CloseHandle(self.handle)
            self.handle = None

    def __enter__(self):
        return self

    def __exit__(self,*args):
        self.close()


def frequency():
    hz = C.c_int64()
    if not C.windll.kernel32.QueryPerformanceFrequency(C.byref(hz)) or hz.value<=0:
        raise ValueError('No valid source clock')
    return hz.value


def comparison_type():
    pairing = str(ROOT/'tools/ue_wrapper/pairing')
    if pairing not in sys.path:
        sys.path.insert(0,pairing)
    from paired_game import GameComparison, HOST, TEST

    class ObservedComparison(GameComparison):
        """The ordinary C coordinator retains startup, focus, timeout, and all cleanup decisions."""
        def __init__(self, channel=None, session=None):
            super().__init__('C',['--execute'] if channel is not None else [],**SELECTION)
            self.channel, self.mcp_session = channel,session
            self.resources = ExitStack()
            self.grant = self.mirror = None

        def _prepare(self):
            ok = super()._prepare()
            if not eligible(self.trial,self.control):
                raise ValueError('This route is not qualified for observation')
            if not ok:
                return False
            if self.channel.disconnected.value or not self.mcp_session:
                return False
            self.grant = Grant(self.trial,ok,True)
            self.key = self.grant.claim()
            return True

        def _after_launch(self):
            super()._after_launch()
            if self.channel.disconnected.value:
                return
            try:
                p = self.presenter
                if (not p or not p.host or p.pid!=self.pid or not self.exit_monitor.handle
                        or p.host.poll() is not None):
                    raise ValueError('Unverified launch')
                self.game_life = self.resources.enter_context(Lifetime(self.pid,TEST/'StarFleetOP.exe'))
                self.host_life = self.resources.enter_context(Lifetime(p.host.pid,HOST))
                self.grant.bind(self.key,self.game_life.identity,self.host_life.identity)
                self.mirror = PoseMirror(self.channel,self.mcp_session,'paired-c',frequency())
            except Exception:
                self._detach()

        def enforce(self):
            super().enforce()
            if not self.mirror:
                return
            # No read of live_bridge, queue consumption, GPU copy, file I/O or blocking client work.
            try:
                p = self.presenter
                if (self.channel.disconnected.value or self.paired_failed or not p or p.closed or
                        not self.game_life.alive() or not self.host_life.alive() or
                        self.pid!=self.game_life.identity[0] or p.host.pid!=self.host_life.identity[0] or
                        not self.grant.matches(self.key,self.game_life.identity,self.host_life.identity)):
                    self._detach()
                    return
                if not p.activated or not self.tap:
                    return
                state = p.bus.status()
                if not p.verified(state) or state['stop'] or state['error']:
                    self._detach()
                    return
                self.mirror.sample(self.tap.trace,self.tap.roster.rows,state,self.tap.roster.full)
                if self.mirror.invalid:
                    self._detach()
            except Exception:
                self._detach()

        def _detach(self):
            self.mirror = None
            if self.channel is not None:
                self.channel.detach()
            if self.grant:
                self.grant.retire()
            self.resources.close()

        def _stop_extensions(self):
            try:
                self._detach()
            finally:
                super()._stop_extensions()

    return ObservedComparison


def check():
    comparison_type()().run()
