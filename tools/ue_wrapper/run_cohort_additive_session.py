"""Default-off multi-ship additive UE checkout; existing copied-game recovery."""
import json
from run_additive_session import AdditiveSession,ROOT,TEST,RECEIVER,OFFSET
from native_output_service import CohortSourceService,cohort_environment

class AdmissionCheckoutService(CohortSourceService):
    """Explicit development checkout only; no normal-service probe defaults."""
    def arguments(self):
        return super().arguments()+['-SFCDiagnostics','-SFCReadinessProbe',f'-SFCOutput={self.folder}']

    def poll(self):
        super().poll()
        unavailable=self.reader.unavailable_assets
        if len(unavailable)==getattr(self,'_unavailable_count',0):return
        reported=getattr(self,'_reported_unavailable',set())
        for revision,item in unavailable.items():
            if revision not in reported:
                print(f"Using SFC model: {item['model']}: {item['reason']}",flush=True)
                reported.add(revision)
        self._reported_unavailable=reported;self._unavailable_count=len(unavailable)

    def stop(self):
        try:
            super().stop()
        finally:
            # The parent still owns the source mapping here. Native counters
            # survive game exit; retain them once, never in the frame poller.
            from cohort_diagnostics import snapshot
            self.native_owner_counters=snapshot(self.receiver,self.reader)

    def summary(self):
        result=super().summary()
        result['native_owner_counters']=getattr(self,'native_owner_counters',{'status':'not_sampled'})
        return result

class CohortAdditiveSession(AdditiveSession):
    preflight_message='UE multi-ship additive preflight PASS. No game or renderer started.'

    def _prepare(self):
        from qualify_native_gate import require_cohort_qualification
        qualification=require_cohort_qualification()
        ready=super()._prepare()
        self.q.update(ue_cohort_additive=True,cohort_qualification=qualification['evidence'])
        return ready

    def _initialize(self):
        super()._initialize()
        self.metadata.update(probe='UE-COHORT-ADDITIVE-001',native_all_ships=True,
            native_admission_diagnostics=True,
            checkout_focus='Independent ships sharing a model; a shuttle or fighter launched after initial insertion',
            scene='Ready supported ships share one UE camera; fixed world-X offset, original drawing enabled')
        (self.work/'manifest.json').write_text(json.dumps(self.metadata,indent=2))

    def _prepare_game(self):
        super()._prepare_game()
        self.env=cohort_environment(self.env,replacement=False)
        self.env['SFC_NATIVE_GATE_DIAGNOSTICS']='1'

    def _after_launch(self):
        self.service=AdmissionCheckoutService(self.receiver,TEST,self.pid,self.work/'ue-source',self.ue_exe,
            consumer=RECEIVER,world_offset=OFFSET,environment=self.env,replacement=False)
        self.service.start()

    def _instructions(self):
        print('Use at least two ships of the same class/model, plus any opponent. Two friendly F-CA ships are suitable.',flush=True)
        print('Originals stay visible. Look for a separate UE copy beside each matching ship in SFC.',flush=True)

    def _begin_observation(self):
        print('Once the initial UE copies are visible, launch a shuttle (or fighter). Check that its copy joins while the existing copies stay visible.',flush=True)
        print('Move/turn and switch between the identical ships. The tactical window is 90 seconds; exit normally at the two-beep cue or when finished.',flush=True)

    def _report(self):
        super()._report()
        self.result.update(probe='UE-COHORT-ADDITIVE-001',cohort_output=True,original_suppressed=False,
            result='COHORT_ADDITIVE_CHECKOUT_ENDED_REVIEW_REQUIRED' if self.normal and not self.error else 'PARTIAL')
        from reports import save
        save(self.work,self.result)

if __name__=='__main__':CohortAdditiveSession().run()
