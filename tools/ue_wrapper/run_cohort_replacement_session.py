"""Default-off multi-ship UE replacement using exact completed cohort membership."""
import json
from run_additive_session import AdditiveSession, TEST, RECEIVER
from run_cohort_additive_session import AdmissionCheckoutService
from native_output_service import cohort_environment


class CohortReplacementSession(AdditiveSession):
    preflight_message = 'UE multi-ship replacement preflight PASS. No game or renderer started.'

    def _prepare(self):
        from qualify_native_gate import require_cohort_qualification
        qualification = require_cohort_qualification(replacement=True)
        ready = super()._prepare()
        self.q.pop('ue_additive', None)
        self.q.update(ue_cohort_replacement=True, cohort_qualification=qualification['evidence'],
                      world_offset=[0, 0, 0])
        return ready

    def _initialize(self):
        super()._initialize()
        self.metadata.update(probe='UE-COHORT-REPLACEMENT-001', native_all_ships=True,
            native_admission_diagnostics=True, original_suppressed=None,
            original_suppression_requested=True, world_offset=[0, 0, 0],
            checkout_focus='Multi-ship replacement, shared models, late arrivals and native foreground effects',
            scene='Zero-offset UE cohort; only completed committed members suppress original mesh lists')
        (self.work / 'manifest.json').write_text(json.dumps(self.metadata, indent=2))

    def _prepare_game(self):
        super()._prepare_game()
        self.env = cohort_environment(self.env, replacement=True)
        self.env['SFC_NATIVE_GATE_DIAGNOSTICS'] = '0' if getattr(self,'calibration',False) else '1'

    def _after_launch(self):
        self.service = AdmissionCheckoutService(self.receiver, TEST, self.pid,
            self.work / 'ue-source', self.ue_exe, consumer=RECEIVER,
            world_offset=(0, 0, 0), environment=self.env, replacement=True)
        self.service.start()

    def _instructions(self):
        print('Enter a familiar two-ship skirmish first; use a larger mixed fleet on the next run.', flush=True)
        print('UE ships replace supported original meshes at the same positions. No extra offset copies.', flush=True)
        print('Unready or unsupported ships keep their original meshes.', flush=True)

    def _begin_observation(self):
        print('Move/turn and switch cameras. Open/close the fleet menu and hide/show UI.', flush=True)
        print('Expose shields, pause briefly, and launch a shuttle or fighter if available.', flush=True)
        print('Check for one aligned ship per instance, with shields and pause text correctly in front.', flush=True)
        print('The tactical window is 90 seconds. Exit normally at the two-beep cue or when finished.', flush=True)

    def _report(self):
        gate = self.native_result or {}
        suppressed = gate.get('primary_suppressed', 0) + gate.get('secondary_suppressed', 0)
        self.result.update(probe='UE-COHORT-REPLACEMENT-001',
            source_inspection=self.inspection_summary, native_gate=self.native_result,
            broad_proxy_restored=self.proxy_restored, native_output=True, cohort_output=True,
            original_suppression_requested=True, original_suppressed=suppressed > 0,
            original_suppressed_submissions=suppressed, world_offset=[0, 0, 0],
            final_report_complete=True,
            result='COHORT_REPLACEMENT_CHECKOUT_ENDED_REVIEW_REQUIRED'
                if self.normal and not self.error else 'PARTIAL')
        from reports import save
        save(self.work, self.result)


if __name__ == '__main__':
    CohortReplacementSession().run()
