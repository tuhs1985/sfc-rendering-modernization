"""Explicit large-fleet checkout with isolated bounded performance sampling."""
import json
import os
from run_break_session import BreakSession
from performance_monitor import Observer


class PerformanceSession(BreakSession):
    preflight_message = 'UE fleet performance checkout preflight PASS. No game or renderer started.'

    def _initialize(self):
        super()._initialize()
        self.performance = Observer(self.work / 'performance')
        self.performance_result = None
        self.metadata['performance_monitor'] = dict(enabled=True, interval_seconds=1,
            max_sample_bytes=8*1024**2, independent_helper=True, gpu_scope='whole_device',
            frame_timing='Existing bounded native gate timing, not sampled GPU utilization')
        (self.work / 'manifest.json').write_text(json.dumps(self.metadata, indent=2))

    def _prepare_game(self):
        super()._prepare_game()
        # Start within the existing try/finally cleanup, before game launch.
        self.performance.start()
        self.performance.targets(coordinator=os.getpid())

    def _after_launch(self):
        super()._after_launch()
        self.performance.targets(coordinator=os.getpid(), sfc=self.pid, ue=self.service.process.pid)

    def _stop_extensions(self):
        try:
            super()._stop_extensions()
        finally:
            if getattr(self, 'performance', None):
                self.performance_result = self.performance.stop()

    def _report(self):
        self.result['performance_monitor'] = getattr(self, 'performance_result', None)
        super()._report()

    def _instructions(self):
        print('Fleet performance test. Use your large carrier battle; current appearance, lights, damage and break models are enabled.', flush=True)
        print('CPU, RAM and whole-GPU load/VRAM sampled once per second. No screenshots. Sampling failure does not stop play.', flush=True)

    def _begin_observation(self):
        print('Launch fighters, change cameras and fight normally. Existing bounded tactical checkout: 90 seconds.', flush=True)
        print('Exit normally at the two-beep cue or earlier. Performance data and existing frame/fallback timing stay with this run.', flush=True)


if __name__ == '__main__':
    PerformanceSession().run()
