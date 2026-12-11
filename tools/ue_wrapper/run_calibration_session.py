"""Untimed live appearance calibration; working data only, no diagnostic capture."""
import json
import sys
import subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"src/launcher"))
from run_cohort_replacement_session import CohortReplacementSession,TEST,RECEIVER
from run_additive_session import Session
from native_output_service import CohortSourceService
from run_source_session import CONTEXT,game_running

class CalibrationSession(CohortReplacementSession):
    calibration=True
    preflight_message='UE untimed calibration preflight PASS. Recording OFF. No game or renderer started.'

    def _prepare(self):
        ready=super()._prepare()
        self.args.damage_textures=True
        self.args.break_models=True
        return ready

    def out(self,name):
        if name not in ("host.log","launcher.log"):return subprocess.DEVNULL
        return super().out(name)

    def _initialize(self):
        super()._initialize()
        from session_recording import mark
        mark(self.work,'off')
        self.deadline=float('inf')
        self.metadata.update(play_session=True,capture_seconds=None,workflow_seconds=None,
            native_admission_diagnostics=False,recording=False,
            detail_policy='No frame traces, screenshots or retained run history; temporary runtime/recovery files only')
        (self.work/'manifest.json').write_text(json.dumps(self.metadata,indent=2))

    def _prepare_game(self):
        super()._prepare_game()
        self.env['SFC_UE_COMPARISON']='1'
        self.env['SFC_DAMAGE_TEXTURES']='1'
        self.receiver.break_models=True
        self.env['SFC_BREAK_SCENE']='1'

    def _after_launch(self):
        self.service=CohortSourceService(self.receiver,TEST,self.pid,self.work/'ue-source',self.ue_exe,
            consumer=RECEIVER,world_offset=(0,0,0),environment=self.env,replacement=True)
        self.service.start()

    def _configure_controller(self):
        Session._configure_controller(self) # Existing PLAY_SESSION=1, MaxSeconds=0 contract.

    def enforce(self):
        if self.exit_monitor:self.exit_monitor.check()
        if self.service:self.service.poll()

    def _instructions(self):
        print('Untimed calibration. Adjust the settings window while playing. Exit SFC normally when finished.',flush=True)

    def _begin_observation(self):
        print('Recording OFF. No exit timer. Save in the settings window to keep your tuning.',flush=True)

    def _report(self):
        self.result['recording']=False
        super()._report()

    def run(self):
        try:super().run()
        finally:
            if hasattr(self,'work'):
                from session_recording import finish
                finish(CONTEXT,game_running) # Keeps interrupted recovery until verified restoration.

if __name__=='__main__':CalibrationSession().run()
