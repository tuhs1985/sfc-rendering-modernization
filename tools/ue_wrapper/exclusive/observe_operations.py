"""Opt-in native observation only. The original game owns the image and input."""
import re
import sys

from observe_scene import SceneObservation
import operation_trace as op
import stage_operations as stage
from verify_operations import verify


def check_exit(trial,pid):
    op.demand(trial.normal and pid and pid==trial.pid,'No confirmed exit for operation capture')


def complete(capture,route,pid):
    return bool(capture and route and capture['pid']==pid and pid and not route['fixture']
                and all(capture[k] and capture[k]==route[k] for k in ('pid','hz','thread'))
                and capture['version']==op.Work.version and not capture['discarded'] and not capture['other']
                and 0<capture['closed']<=capture['bytes']<=op.SIZE and not capture['closed']%op.EVENT.size
                and not capture['bytes']%op.EVENT.size and 0<capture['compressed']<=op.PACKED
                and 0<capture['peak_pending']<=op.LIMIT==capture['capacity']
                and isinstance(capture['sha256'],str) and re.fullmatch('[0-9a-f]{64}',capture['sha256']))


class Completed(op.Survey):
    def __init__(self,trial):
        self.trial=trial
        super().__init__()

    def collect(self,folder,pid,offers,*,fixture=False):
        check_exit(self.trial,pid)
        return super().collect(folder,pid,offers,fixture=False)


class OperationTrial(SceneObservation):
    probe_id='EXCLUSIVE-WORK-001'
    label='B-passive-work'
    detail=SceneObservation.detail+' Up to 8388608 ordered graphics events and 64 MiB compressed.'
    files=stage
    receipt=staticmethod(verify)

    def __init__(self,argv):
        if argv not in ([],['--execute']):
            raise ValueError('Usage: check_operations.cmd [--execute]')
        super().__init__(argv)
        self.preflight_message='Native graphics observation ready. No game or renderer started.'

    def observer(self):
        return Completed(self)

    def _prepare_game(self):
        super()._prepare_game()
        op.demand(self.proof['scene']==self.scene_proof and not self.proof['suppression'],
                  'Wrong scene observer for work trial')

    def _instructions(self):
        print('Native SFC only. Use one small FCA vs Klingon skirmish. No UE window.',flush=True)

    def _begin_observation(self):
        print('Orbit, pause and resume, hide and restore the HUD, open and close Fleet, '
              'then fire at the other ship. Aim for 20 to 30 seconds in battle. '
              'Quit normally and leave the launcher open until it finishes.',flush=True)

    def _stop_extensions(self):
        super()._stop_extensions()
        if self.survey and not complete(self.survey.capture,self.observation,getattr(self,'pid',0)):
            self.error=(getattr(self,'error',None) or '')+' Incomplete operation trace. No suppression allowed.'

    def _report(self):
        self.result['work_trace']=self.survey.capture if self.survey else None
        super()._report()


if __name__=='__main__':
    OperationTrial(sys.argv[1:]).run()
