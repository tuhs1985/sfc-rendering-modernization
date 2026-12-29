"""Bounded UE destruction checkout using existing native indexed-piece hooks."""
import json,time
from run_damage_session import DamageSession,DamageCheckoutService,TEST,RECEIVER


class BreakCheckoutService(DamageCheckoutService):
    def _record_break(self,event):
        raw=(json.dumps(event,separators=(',',':'))+'\n').encode()
        if self.break_bytes+len(raw)>2*1024*1024:
            self.break_dropped+=1;return
        with (self.folder/'source-breaks.jsonl').open('ab') as out:out.write(raw)
        self.break_bytes+=len(raw)

    def poll(self):
        super().poll()
        if not hasattr(self,'break_owners'):
            self.break_owners={};self.break_bytes=0;self.break_dropped=0
        # Retirement is independent of a newly sealed camera frame.
        for owner,state in self.break_owners.items():
            if not state['retired'] and owner in self.reader.retired_epochs:
                state['retired']=True
                self._record_break(dict(event='retired',owner_epoch=owner,
                    source_frame=self.reader.retired_epochs[owner],observed_ns=time.perf_counter_ns()))
        if not self.last or self.last['sequence']==getattr(self,'break_sequence',0):return
        self.break_sequence=self.last['sequence']
        for item in self.last['instances']:
            fragment=self.reader.origins.get(item['revision'],{}).get('fragment')
            if fragment is None:continue
            owner=item['owner_epoch'];state=self.break_owners.get(owner)
            if state is None:
                state=dict(fragment=fragment,revision=item['revision'],asset=item['asset'],
                    first_frame=self.last['frame'],first_observed_ns=time.perf_counter_ns(),
                    samples=0,changing_poses=0,retired=False,last_pose=None)
                self.break_owners[owner]=state
                self._record_break(dict(event='first_source',owner_epoch=owner,
                    revision=item['revision'],asset=item['asset'],fragment=fragment,
                    frame=self.last['frame'],sequence=self.last['sequence'],observed_ns=state['first_observed_ns']))
            if state['last_pose'] is not None and state['last_pose']!=item['model']:state['changing_poses']+=1
            state['last_pose']=item['model'];state['samples']+=1

    def summary(self):
        result=super().summary()
        result['break_telemetry']=dict(bytes=getattr(self,'break_bytes',0),dropped=getattr(self,'break_dropped',0),
            limit_bytes=2*1024*1024,owners={str(owner):{k:v for k,v in state.items() if k!='last_pose'}
                for owner,state in getattr(self,'break_owners',{}).items()})
        return result


class BreakSession(DamageSession):
    preflight_message='UE destruction checkout preflight PASS. No game or renderer started.'

    def _prepare(self):
        ready=super()._prepare();self.args.break_models=True;return ready

    def _prepare_game(self):
        super()._prepare_game()
        self.receiver.break_models=True
        self.env['SFC_BREAK_SCENE']='1'

    def _after_launch(self):
        self.service=BreakCheckoutService(self.receiver,TEST,self.pid,self.work/'ue-source',self.ue_exe,
            consumer=RECEIVER,world_offset=(0,0,0),environment=self.env,replacement=True)
        self.service.diagnostic_window=getattr(self,'diagnostic_window',False)
        self.service.pace_offscreen=getattr(self,'pace_offscreen',False)
        self.service.start()

    def _instructions(self):
        print('Destruction checkout. Use two friendly F-CA ships plus an opponent; saved appearance is preserved.',flush=True)

    def _begin_observation(self):
        print('Destroy one F-CA, watch its pieces separate, then destroy the second. Keep another ship alive if convenient.',flush=True)
        print('Check camera movement, explosions, shields and pause text. Bounded telemetry is ON; no screenshots.',flush=True)
        print('Exit normally at the two-beep cue or earlier. Destroying your last ship may end the mission; that is fine.',flush=True)


if __name__=='__main__':BreakSession().run()
