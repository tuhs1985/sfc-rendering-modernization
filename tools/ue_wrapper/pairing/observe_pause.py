"""Isolated native-only pause trial. Default is protected, read-only preflight."""
import sys

import observe_layers
import pause_survey
import stage_pause
import review_counter


class NativePause(observe_layers.NativeLayers):
    files=stage_pause
    receipt=staticmethod(review_counter.verify)
    observer=pause_survey.Survey
    probe_id='PAIRED-PAUSE-001'
    label='B-pause'
    detail=('Bounded native route and pose records. Every seventh interval, capped scene draw '
            'metadata and ten aggregate GPU counts at two pause positions. No images or inputs saved.')

    def __init__(self,argv):
        super().__init__(argv)
        self.preflight_message='Pause observation preflight PASS. No game or renderer started.'

    def _prepare(self):
        from evidence_storage import require_ue_space
        extra=pause_survey.Results.size+pause_survey.layers.Survey.size
        require_ue_space(stage_pause.ROOT/'artifacts',544*1024**2+extra)
        return super()._prepare()

    def _instructions(self):
        print('Native SFC only. Use one skirmish, standard 1920 x 1080, an FCA and a second ship.',flush=True)

    def _begin_observation(self):
        print('Hold the camera still with a ship behind the pause label. Play 3 seconds, pause 3, '
              'resume 3. Hide the UI, wait for it to settle and repeat. '
              'Restore the UI and quit normally. Stop early at two beeps.',flush=True)


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--execute']):
        raise SystemExit('Usage: observe_pause.py [--execute]')
    NativePause(sys.argv[1:]).run()
