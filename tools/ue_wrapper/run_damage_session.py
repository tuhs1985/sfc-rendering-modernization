"""Explicit bounded UE damage/repair checkout; normal calibration is unchanged."""
import json,time
from run_cohort_replacement_session import CohortReplacementSession,TEST,RECEIVER
from run_cohort_additive_session import AdmissionCheckoutService
from effect_light_source import read as read_lights

class DamageCheckoutService(AdmissionCheckoutService):
    def arguments(self):
        return super().arguments()+['-SFCDamageTelemetry']

    def poll(self):
        super().poll()
        if not self.last or self.last['sequence']==getattr(self,'damage_sequence',0):return
        self.damage_sequence=self.last['sequence']
        bank=read_lights(self.receiver.channel,self.reader.source_pid,self.last['frame'])
        lights=bank['lights'] if bank else None
        signature=json.dumps(lights,sort_keys=True)
        if signature!=getattr(self,'light_signature',None):
            self.light_signature=signature
            raw=(json.dumps(dict(frame=self.last['frame'],sequence=self.damage_sequence,lights=lights,
                captured_qpc=bank['captured_qpc'] if bank else None))+'\n').encode()
            self.light_bytes=getattr(self,'light_bytes',0);self.light_dropped=getattr(self,'light_dropped',0)
            if self.light_bytes+len(raw)<=2*1024*1024:
                with (self.folder/'source-weapon-lights.jsonl').open('ab') as out:out.write(raw)
                self.light_bytes+=len(raw)
            else:self.light_dropped+=1
        if not hasattr(self,'damage_seen'):self.damage_seen={};self.damage_bytes=0;self.damage_dropped=0;self.damage_events=0
        for item in self.last['instances']:
            owner=item['owner_epoch'];state=item.get('damage');key=(item['revision'],tuple(state['raw_words']) if state else None)
            if self.damage_seen.get(owner)==key:continue
            self.damage_seen[owner]=key;self.damage_events+=1
            raw=(json.dumps(dict(frame=self.last['frame'],sequence=self.damage_sequence,owner=owner,revision=item['revision'],damage=state,observed_ns=time.perf_counter_ns()))+'\n').encode()
            if self.damage_bytes+len(raw)>2*1024*1024:self.damage_dropped+=1;continue
            with (self.folder/'source-damage.jsonl').open('ab') as out:out.write(raw)
            self.damage_bytes+=len(raw)

    def summary(self):
        out=super().summary();out['damage_telemetry']=dict(events=getattr(self,'damage_events',0),bytes=getattr(self,'damage_bytes',0),dropped=getattr(self,'damage_dropped',0),limit_bytes=2*1024*1024)
        out['weapon_light_telemetry']=dict(bytes=getattr(self,'light_bytes',0),dropped=getattr(self,'light_dropped',0),limit_bytes=2*1024*1024)
        return out

class DamageSession(CohortReplacementSession):
    preflight_message='UE damage/repair checkout preflight PASS. No game or renderer started.'

    def _prepare(self):
        ready=super()._prepare();self.args.damage_textures=True;return ready

    def _prepare_game(self):
        super()._prepare_game();self.env['SFC_DAMAGE_TEXTURES']='1'

    def _after_launch(self):
        self.service=DamageCheckoutService(self.receiver,TEST,self.pid,self.work/'ue-source',self.ue_exe,
            consumer=RECEIVER,world_offset=(0,0,0),environment=self.env,replacement=True)
        self.service.start()

    def _instructions(self):
        print('Damage/repair checkout. Use a familiar skirmish; your saved appearance profile is preserved.',flush=True)

    def _begin_observation(self):
        print('Take damage through several levels, then repair if possible. Change cameras and check shields and pause text.',flush=True)
        print('Bounded telemetry is ON; no screenshots. Exit normally at the two-beep cue or earlier.',flush=True)

if __name__=='__main__':DamageSession().run()
