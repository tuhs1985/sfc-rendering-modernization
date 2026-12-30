"""Untimed installed UE play. Reuse the normal launch, device and recovery lifetime."""
import ctypes
import json
import os
import subprocess
import time
from types import SimpleNamespace

from asset_budget import load_budget
from coordinator import Session, game_running, TEST, CONTEXT
from light_transport import initialize_native
from live_owner_timing import initialize
import multi_scene
from native_output_service import CohortSourceService, cohort_environment
from portable_reshade import prepare as isolated_reshade
from release_manifest import verified_role
import reports
from scene_receiver import Receiver
from source_service import source_environment


def open_source(session):
    """Build the same shared scene and native light bank used by development."""
    session.receiver=Receiver(retain_assets=False,asset_budget=session.asset_budget)
    initialize(session.receiver.channel,persistent=True)
    multi_scene.initialize(session.receiver.channel)
    initialize_native(session.receiver.channel,observe_effects=True)
    session.env=source_environment(os.environ,session.session,session.receiver.name,TEST/'StarFleetOP.exe')
    session.component_path=CONTEXT.artifact('remix-runtime/native-light-tests/m1_light_component.dll')
    session.metadata['source_session']=session.receiver.name
    (session.work/'manifest.json').write_text(json.dumps(session.metadata,indent=2))


def play_environment(env):
    env=cohort_environment(env,replacement=True)
    env.update(SFC_PLAY_SESSION='1',SFC_NATIVE_GATE_DIAGNOSTICS='0',
               SFC_UE_COMPARISON='1',SFC_DAMAGE_TEXTURES='1',SFC_BREAK_SCENE='1')
    return env


def start_ue(session,receiver_path):
    session.service=CohortSourceService(session.receiver,TEST,session.pid,session.work/'ue-source',
        session.ue_exe,consumer=receiver_path,world_offset=(0,0,0),environment=session.env,replacement=True)
    session.service.start()


class Player(Session):
    """The bootstrap has already checked the installed manifest and graphics profile."""
    def __init__(self,manifest):
        super().__init__()
        self.args=SimpleNamespace(budget_seconds=285,native_resolution=True,damage_textures=True,break_models=True)
        self.asset_budget=load_budget(CONTEXT.setting('asset-preparation.toml'))
        self.ue_exe=verified_role(CONTEXT,manifest,'renderer')
        self.receiver_path=verified_role(CONTEXT,manifest,'output_receiver')
        self.q=dict(ue_cohort_replacement=True,version=manifest['version'])
        self.service=None
        self.checkout_backend={}

    def _prepare(self):
        if not CONTEXT.release or CONTEXT.package_root.name!='SFCUE':
            raise ValueError('Use the installed UE launcher')
        if not ctypes.windll.shell32.IsUserAnAdmin():
            raise RuntimeError('Windows approval is required to launch the copied game.')
        if game_running():
            raise RuntimeError('Exit SFC normally before playing.')
        return True

    def out(self,name):
        if name not in ('host.log','launcher.log'):
            return subprocess.DEVNULL
        return super().out(name)

    def _initialize(self):
        super()._initialize()
        self.metadata.update(probe='UE-COHORT-REPLACEMENT-001',recording=False,native_output=True,
                             native_admission_diagnostics=False,world_offset=[0,0,0])
        (self.work/'manifest.json').write_text(json.dumps(self.metadata,indent=2))

    def _prepare_game(self):
        open_source(self)
        self.env=play_environment(self.env)
        self.env.update(isolated_reshade(CONTEXT,self.work))
        self.receiver.break_models=True

    def _after_launch(self):
        start_ue(self,self.receiver_path)

    def enforce(self):
        if self.exit_monitor:
            self.exit_monitor.check()
        if self.service:
            self.service.poll()

    def _instructions(self):
        print('SFC is running. Close the game normally when finished.',flush=True)

    def _begin_observation(self):
        print('Recording is off. No time limit.',flush=True)

    def _observe(self):
        while True:
            self.enforce()
            time.sleep(self.service.poll_interval() if self.service else .005)

    def _stop_extensions(self):
        if self.service:
            try:
                self.service.stop()
            except Exception as exc:
                self.error=(self.error+'; ' if self.error else '')+'UE shutdown: '+str(exc)

    def _report(self):
        self.result.update(probe='UE-COHORT-REPLACEMENT-001',broad_proxy_restored=self.proxy_restored,
                           recording=False,final_report_complete=True,
                           result='PLAY_COMPLETE' if self.normal and not self.error else 'PARTIAL')
        reports.save(self.work,self.result)
