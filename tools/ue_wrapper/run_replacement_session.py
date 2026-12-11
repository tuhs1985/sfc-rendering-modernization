"""Default-off one-player UE replacement through capture-first native commits."""
import json
from run_additive_session import AdditiveSession,ROOT,TEST,RECEIVER
from native_output_service import ReplacementSourceService,replacement_environment

class ReplacementSession(AdditiveSession):
    preflight_message='UE player replacement preflight PASS. No game or renderer started.'
    def _prepare(self):
        from qualify_native_gate import require_native_qualification
        qualification=require_native_qualification(replacement=True)
        ready=super()._prepare()
        self.q.pop('ue_additive',None);self.q.update(ue_replacement=True,native_qualification=qualification['evidence'],world_offset=[0,0,0])
        return ready
    def _initialize(self):
        super()._initialize()
        self.metadata.update(probe='UE-REPLACEMENT-001',scene='One selected player; zero-offset UE colour/depth replaces only committed original lists',
            original_suppressed=None,original_suppression_requested=True,world_offset=[0,0,0],native_all_ships=False)
        (self.work/'manifest.json').write_text(json.dumps(self.metadata,indent=2))
    def _prepare_game(self):
        super()._prepare_game();self.env=replacement_environment(self.env)
    def _after_launch(self):
        self.service=ReplacementSourceService(self.receiver,TEST,self.pid,self.work/'ue-source',self.ue_exe,consumer=RECEIVER,environment=self.env)
        self.service.start()
    def _instructions(self):
        print('Enter the usual unique F-CA skirmish. Expect one player ship at its original location, rendered with UE base textures.',flush=True)
    def _report(self):
        g=self.native_result or {};suppressed=g.get('primary_suppressed',0)+g.get('secondary_suppressed',0)
        self.result.update(probe='UE-REPLACEMENT-001',source_inspection=self.inspection_summary,native_gate=self.native_result,
            broad_proxy_restored=self.proxy_restored,native_output=True,original_suppression_requested=True,
            original_suppressed=suppressed>0,original_suppressed_submissions=suppressed,world_offset=[0,0,0],
            result='ONE_PLAYER_REPLACEMENT_CHECKOUT_ENDED_REVIEW_REQUIRED' if self.normal and not self.error else 'PARTIAL',final_report_complete=True)
        from reports import save
        save(self.work,self.result)

if __name__=='__main__':ReplacementSession().run()
