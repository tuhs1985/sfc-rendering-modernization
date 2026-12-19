"""Combined development checkout. No change to untimed calibration."""
import json
import os
from run_break_session import BreakCheckoutService, TEST, RECEIVER
from run_performance_session import PerformanceSession
from layout_trace import LayoutTrace


class LayoutService(BreakCheckoutService):
    def start(self):
        self.trace=LayoutTrace(self)
        super().start()

    def poll(self):
        super().poll()
        self.trace.observe(self)

    def stop(self):
        try:
            super().stop()
        finally:
            self.trace_report=self.trace.save(self.folder)

    def summary(self):
        return dict(super().summary(),layout_trace=self.trace_report)


class LayoutSession(PerformanceSession):
    preflight_message='UE combined layout checkout preflight PASS. No game or renderer started.'
    tactical_seconds=210

    def _prepare(self):
        import deferred_library
        import damage_lookup
        import damage_library
        from appearance_profile import load
        profile=load(os.environ['SFC_UE_APPEARANCE_PROFILE'])
        directory=deferred_library.directory_for_session()
        doc=damage_lookup.selected(directory)
        if doc.get('variants',1)<2 or not doc.get('pack'):
            raise ValueError('Prepare at least two custom layouts per ship model.')
        for index in (0,1):
            slot=damage_library.slot('assets/models/fca/fca.mod',0,0,index)
            if len(list(damage_library.entries(directory,doc['index'],slot)))!=1:
                raise ValueError('Prepare both FCA layouts for this checkout.')
        if profile['values']['damage_projection_mode']!='Surface stamps':
            raise ValueError('Select the Surface stamps appearance profile.')
        return super()._prepare()

    def _initialize(self):
        super()._initialize()
        self.metadata.update(capture_seconds=self.tactical_seconds,layout_events_limit=1024**2)
        (self.work/'manifest.json').write_text(json.dumps(self.metadata,indent=2))

    def _after_launch(self):
        self.service=LayoutService(self.receiver,TEST,self.pid,self.work/'ue-source',self.ue_exe,
            consumer=RECEIVER,world_offset=(0,0,0),environment=self.env,replacement=True)
        self.service.start()
        self.performance.targets(coordinator=os.getpid(),sfc=self.pid,ue=self.service.process.pid)

    def enforce(self):
        if self.tactical_started is not None:
            self.tactical_seconds=min(210,self.deadline-self.tactical_started-40)
        super().enforce()

    def _instructions(self):
        print('Layout checkout. Start a short mission with two FCAs. Return to the menu and start another.',flush=True)

    def _begin_observation(self):
        print('Recording layouts, damage, breakup, frame timing and system load. No screenshots.',flush=True)
        print('Exit SFC normally at two beeps or earlier. Up to 210 seconds in battle, 285 seconds total including menus.',flush=True)


if __name__=='__main__':
    LayoutSession().run()
