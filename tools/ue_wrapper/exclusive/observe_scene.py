"""Developer-only native scene observation. Default invocation is read-only."""
import json
import sys

from observation import Observation
from draw_visibility import ReadinessTrace
from stage_observation import IN_GAME, DLL, sha
from verify_observation import verify
from observe_layers import NativeLayers,allow_observation,b
from native_control import DISABLED


def check(env):
    allow_observation(env)
    if (env.get('SFC_PERSISTENT_SCENE')!='1' or not env.get('SFC_PAIR_LAYER_BUS')
            or not Observation.name_pattern.fullmatch(env.get('SFC_SCENE_OBS',''))):
        raise ValueError('Expected private native observation channels')


def outcome(result):
    if (result and result['records'] and result['primary_frames'] and result['pose_matched']
            and not result.get('faults',{}).get('capacity')
            and not any(result[k] for k in ('dropped','abandoned','orphans','sequence_gaps'))):
        return 'SCENE_REVIEW_REQUIRED'
    return 'PARTIAL'


def bound_component(path,proof):
    if (path!=IN_GAME or sha(path)!=proof['parent'] or DLL.resolve()!=DLL or
            sha(DLL)!=proof['observer']):
        raise ValueError('Native observer or its qualified parent changed')
    return DLL


class SceneObservation(NativeLayers):
    scenes=summary=scene_proof=None
    probe_id='EXCLUSIVE-SCENE-005'
    label='B-passive-origins'
    detail='Up to 32768 scenes, 256 owners per scene, 2097152 events and 262144 extra draws. No pixels or game pointers.'

    def __init__(self,argv):
        self.missions=2 if argv[:1]==['--two-missions'] else 1
        if self.missions==2:
            argv=argv[1:]
        if argv not in ([],['--execute']):
            raise ValueError('Usage: check.cmd [--two-missions] [--execute]')
        super().__init__(argv)
        self.preflight_message='Passive scene preflight PASS. SFC and UE were not started.'

    def _prepare(self):
        self.scene_proof=verify()
        bound_component(IN_GAME,self.scene_proof)
        return super()._prepare()

    def _prepare_game(self):
        super()._prepare_game()
        if self.light_qualification['component_sha256'].lower()!=self.scene_proof['parent']:
            raise ValueError('Wrong parent light component')
        self.component_path=bound_component(self.component_path,self.scene_proof)
        self.scenes=Observation()
        self.env['SFC_SCENE_OBS']=self.scenes.name
        check(self.env)
        self.metadata.update(passive_scene=self.scene_proof,scene_missions=self.missions,
                             original_suppressed=False,native_output=False,
                             scene='Native SFC with independent camera and owner traversal diagnostics')
        (self.work/'manifest.json').write_text(json.dumps(self.metadata,indent=2))

    def _configure_controller(self):
        super()._configure_controller()
        check(self.env)
        i=self.controller_args.index('--dll')+1
        if self.controller_args[i]!=str(self.gate) or self.controller_args.count('--dll')!=1:
            raise ValueError('Unexpected diagnostic command')
        self.gate=bound_component(self.gate,self.scene_proof)
        if self.gate!=self.component_path:
            raise ValueError('Wrong scene recorder')
        self.controller_args[i]=str(self.gate)

    def _after_launch(self):
        super()._after_launch()
        self.tap.trace=ReadinessTrace(self.tap.reader)

    def _instructions(self):
        if self.missions==2:
            print('Native SFC only. Start two small skirmishes without closing the game. '
                  'Use the same two ships both times.',flush=True)
            return
        print('Native SFC only. Use overhead view and keep a ship in view as it breaks apart '
              'if possible.',flush=True)

    def _begin_observation(self):
        if self.missions==2:
            print('Pause and resume, then forfeit to the menus. Start the second battle, '
                  'move the camera and exit normally. Aim for 20 seconds in each battle.',flush=True)
            return
        print('Fighters are useful. No need to count individual ships. '
              'Exit SFC normally after the encounter. Aim for about two minutes.',flush=True)

    def _stop_extensions(self):
        try:
            super()._stop_extensions()
        finally:
            if self.scenes:
                try:
                    if not self.normal:
                        raise ValueError('No confirmed normal exit. Skipped live mapping read.')
                    self.summary=self.scenes.collect(self.work,self.pid)
                    b.freeze(self.work/'outer-scenes.json',self.summary)
                except Exception as exc:
                    self.error=(self.error or '')+' Scene observation incomplete: '+str(exc)
                finally:
                    self.scenes.close()

    def _report(self):
        # Preserve the independent layer result for its original integrity audit.
        self.result.update(outer_scenes=self.summary,scene_observer=self.scene_proof,
                           scene_missions=self.missions,
                           outer_status=outcome(self.summary),
                           visibility_proven=False,suppression_allowed=False)
        super()._report()


if __name__=='__main__':
    SceneObservation(sys.argv[1:]).run()
