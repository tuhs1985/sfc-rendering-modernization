"""Trial B. Original SFC presentation with a passive pose trace and no UE workers."""
import ctypes
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'tools/ue_wrapper'))
from run_source_session import ReadOnlySession, TEST
from performance_monitor import Observer
from source_reader import SourceReader
from zoom_timing import ZoomTrace

DISABLED = ('SFC_D3D9_PLAYER_REPLACEMENT', 'SFC_NATIVE_INSERTION_ALL_SHIPS',
            'SFC_NATIVE_INSERTION_GATE', 'SFC_D3D9_GAME_OUTPUT', 'SFC_DAMAGE_TEXTURES',
            'SFC_BREAK_SCENE')


def check_native(env):
    for key in DISABLED:
        if env.get(key) != '0':
            raise ValueError(f'Trial requires native rendering. Check {key}')


class RosterTrace:
    """Record evidence for a transition. Only the enhanced gate can prove a budget reset."""
    def __init__(self):
        self.rows=[]
        self.full=False
        self.highest=0
        self.open=False
        self.retired_count=0

    def observe(self,slots,retired,scene):
        if len(self.rows)>=128:
            self.full=True
            return
        # The owner store can be temporarily unreadable. Only explicit
        # retirements count, never the absence of a notification or camera.
        if self.retired_count!=len(retired):
            self.retired_count=len(retired)
            if self.open and slots and all(owner in retired for owner,_ in slots.values()):
                # Pieces hold the roster open until they retire, but their
                # high-bit IDs are independent of the intact ship epochs.
                self.highest=max((owner for owner in retired
                                  if self.highest<owner<0x80000000),default=self.highest)
                self.rows.append(dict(kind='empty',last_epoch=self.highest,retired_frame=max(retired.values())))
                self.open=False
                return
        if scene and scene['camera'] is not None and scene['instances']:
            epoch=max((item['owner_epoch'] for item in scene['instances']
                       if 0<item['owner_epoch']<0x80000000),default=0)
            if not self.open and epoch>self.highest and epoch not in retired:
                self.rows.append(dict(kind='first intact',epoch=epoch,frame=scene['frame'],offered=scene['offered']))
                self.open=True
            self.highest=max(self.highest,epoch)


class NativeTrace:
    def __init__(self, reader):
        self.reader = reader
        self.trace = ZoomTrace()
        self.roster = RosterTrace()
        self.anchor = None

    def poll(self):
        self.reader.admit()
        rows = self.reader.observe_owners()
        live = [(r[1], r[7]) for r in rows if r and r[4] == 1
                and r[7] in self.reader.revisions
                and self.reader.revisions[r[7]][1:] == (r[1], r[5], r[6])]
        if live and self.anchor not in live:
            self.anchor = live[0]
            # SourceService's existing aligned owner/revision request for a sealed pose.
            view = self.reader.receiver.channel.view
            owner, revision = self.anchor
            ctypes.c_uint64.from_address(view + 10*1024*1024 + 32).value = owner | (revision << 32)
        scene=self.reader.snapshot(owners_observed=True)
        self.roster.observe(self.reader.owner_slots,self.reader.retired_epochs,scene)
        self.trace.observe(scene)
        self.reader.take_definition_requests()


class NativeControl(ReadOnlySession):
    preflight_message = 'B native-only preflight PASS. No game or UE renderer started.'
    tap = performance = None
    trial = 'B'

    def _prepare_game(self):
        super()._prepare_game()
        check_native(self.env)
        self.metadata.update(probe='PAIRED-NATIVE-001', presenter_trial=self.trial,
                             scene='Native SFC plus passive camera observation',
                             ue_executable=None, native_output=False, original_suppressed=False)
        (self.work/'manifest.json').write_text(json.dumps(self.metadata, indent=2))
        self.performance = Observer(self.work/'performance')
        self.performance.startup = self.performance.zoom = True
        self.performance.start()

    def _after_launch(self):
        # Keep the copied game and controller lifetime. No SourceService.start or UE ship output.
        self.performance.targets(coordinator=os.getpid(), sfc=self.pid)
        self.tap = NativeTrace(SourceReader(self.receiver, TEST, self.pid))
        self.tap.reader.enable_native_checksums()
        self.tap.reader.enable_background()

    def enforce(self):
        super().enforce()
        if self.tap:
            self.tap.poll()

    def _instructions(self):
        print('Native images only. Use the same FCA and Klingon. Start two missions in this process.', flush=True)

    def _begin_observation(self):
        print('Wait five seconds, zoom fully, orbit, show and hide UI, pull back. Exit SFC normally.', flush=True)

    def _observe(self):
        end = min(self.deadline-40, time.monotonic()+150)
        while time.monotonic() < end:
            self.enforce()
            self.receiver.channel.wait_fragment(.005)
        import winsound
        for _ in range(2):
            winsound.Beep(880, 200)
        print('Observation ended. Exit SFC normally now.', flush=True)
        super()._observe()

    def _stop_extensions(self):
        try:
            if self.tap:
                self.tap.reader.close()
                summary = self.tap.trace.save(self.work/'zoom-poses.bin')
                summary.update(roster=self.tap.roster.rows,roster_limit_reached=self.tap.roster.full)
                (self.work/'zoom-poses.json').write_text(json.dumps(summary, indent=2))
        except Exception as exc:
            self.error = f'{self.error or ""} Native trace incomplete: {exc}'
        # An optional diagnostic must never interrupt test-copy restoration.
        try:
            if self.performance:
                self.inspection_summary['performance'] = self.performance.stop()
        except Exception as exc:
            self.error = f'{self.error or ""} Performance trace incomplete: {exc}'
        finally:
            super()._stop_extensions()


if __name__ == '__main__':
    NativeControl().run()
