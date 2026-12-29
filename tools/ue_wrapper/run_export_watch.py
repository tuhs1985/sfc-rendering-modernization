"""Explicit timing checkout only. Keep normal play and packaged binaries untouched."""
from pathlib import Path
import argparse
import subprocess
import sys
from run_performance_session import PerformanceSession


def start_watch(pid, folder):
    with (folder/'export-watch.log').open('x') as log:
        return subprocess.Popen([sys.executable,'-B',str(Path(__file__).with_name('export_watch.py')),
                                 str(pid),str(folder)],stdout=log,stderr=subprocess.STDOUT,
                                creationflags=subprocess.CREATE_NO_WINDOW)


class WatchSession(PerformanceSession):
    pace_offscreen=True

    startup_sampling=True

    def _after_launch(self):
        super()._after_launch()
        try:
            self.watch = start_watch(self.service.process.pid,self.work)
        except OSError as exc:
            print('Export timing unavailable:',exc,flush=True)

    def _stop_extensions(self):
        try:
            super()._stop_extensions()
        finally:
            if getattr(self,'watch',None):
                try:
                    (self.work/'export.stop').touch()
                    self.watch.wait(timeout=4)
                except (OSError,subprocess.TimeoutExpired):
                    if self.watch.poll() is None:
                        self.watch.terminate()
                        self.watch.wait(timeout=4)

    def _begin_observation(self):
        print('90 seconds. Hold the distant view for five seconds, zoom in, hold, pull back and repeat. '
              'Switch targets. Note any flash times. Exit normally at the two-beep cue.',flush=True)

    def _instructions(self):
        print('Timing checkout. Use the FCA and Klingon. Export sampling is read-only.',flush=True)


def main(argv=None):
    parser=argparse.ArgumentParser(add_help=False,allow_abbrev=False)
    parser.add_argument('--ue-window',action='store_true')
    options,remaining=parser.parse_known_args(argv)
    session=WatchSession(remaining)
    session.diagnostic_window=options.ue_window
    print('UE presentation:', 'diagnostic window (may cause missed frames)' if options.ue_window else 'offscreen (paced timing trial)')
    session.run()


if __name__=='__main__':
    main()
