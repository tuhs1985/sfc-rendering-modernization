"""Supervised native-only additive draw experiment. Preflight unless requested."""
import sys

import ink_survey
import observe_layers
import review_ink_device3
import stage_ink


class NativeInk(observe_layers.NativeLayers):
    files=stage_ink
    receipt=staticmethod(review_ink_device3.verify)
    observer=ink_survey.Survey
    probe_id='PAIRED-INK-001'
    label='B-ink'
    detail=('Bounded native pose, route and pause observations plus private GPU draw comparison. '
            'Counts only. No image, geometry, texture content or input recording.')

    def __init__(self,argv):
        super().__init__(argv)
        self.preflight_message='B-ink preflight PASS. No game or renderer started.'

    def _prepare(self):
        from evidence_storage import require_ue_space
        from layer_survey import Survey
        extra=Survey.size+ink_survey.pause.Results.size+ink_survey.Results.size
        require_ue_space(self.files.ROOT/'artifacts',544*1024**2+extra)
        return super()._prepare()

    def _instructions(self):
        print('Native SFC only. One 1920 x 1080 skirmish, FCA plus another ship.',flush=True)

    def _begin_observation(self):
        print('Keep the camera still with a ship behind the pause text. Play, pause and resume '
              'for three seconds each. Repeat with HUD hidden and with the fleet panel open '
              'with and without the HUD. Let each view settle. Restore the HUD and quit normally. '
              'End early at two beeps.',flush=True)


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--execute']):
        raise SystemExit('Usage: observe_ink.py [--execute]')
    NativeInk(sys.argv[1:]).run()
