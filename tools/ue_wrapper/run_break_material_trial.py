"""Timed BRK checkout using a pinned offline fleet selection for this process only."""
import json
import os
from pathlib import Path
from types import SimpleNamespace

from run_export_watch import WatchSession
import break_materials
import damage_library as lib
from appearance_profile import load

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT/'artifacts/bridge-simulator/transfer52'


class BreakMaterialTrial(WatchSession):
    preflight_message = 'BRK fleet preflight PASS. No game or renderer started.'

    def _prepare(self):
        directory = LAB/'data/curved-layouts/v2-check'
        marker = LAB/'fleet-warm.json'
        doc = json.loads(lib.safe(marker).read_bytes())
        profile = load(os.environ['SFC_UE_APPEARANCE_PROFILE'])
        if profile['values']['damage_projection_mode']!='Surface stamps':
            raise ValueError('Trial requires the existing surface stamp profile')
        rows = list(lib.entries(directory,doc['index']))
        kcl = [r for r in rows if r['path']=='assets/models/kcl/kcl.mod']
        if {r['variant'] for r in kcl}!={0,1} or not doc.get('pack'):
            raise ValueError('Prepare both custom KCL layouts before the trial')
        prepared = break_materials._legacy(directory,doc['break_materials'])
        for row in prepared.snapshot.entries.values():
            prepared.snapshot.library.payload(row)
        self.trial = SimpleNamespace(damage=doc,library=SimpleNamespace(marker=directory/'selected.json'))
        print(f"BRK trial: {len(rows)} layouts, {doc['name']}, temporary selection only.",flush=True)
        return super()._prepare()

    def _after_launch(self):
        super()._after_launch()
        # No snapshot is polled until this callback returns.
        self.service.surfaces.library.selection = self.trial
        from break_membership import BreakTrace
        self.break_trace = BreakTrace()

    def enforce(self):
        super().enforce()
        if hasattr(self,'break_trace'):
            self.break_trace.observe(self.service)

    def _stop_extensions(self):
        super()._stop_extensions()
        if hasattr(self,'break_trace'):
            try:
                self.break_trace.save(self.work/'break-membership.json')
            except OSError as exc:
                print('Breakup trace unavailable:',exc,flush=True)

    def _instructions(self):
        print('Use a KCL and destroy it in view. Exit normally at the two-beep cue.',flush=True)

    def _begin_observation(self):
        print('90 seconds. Keep the KCL in view during breakup and watch for white flashes.',flush=True)


class MissionTimingTrial(BreakMaterialTrial):
    tactical_seconds=150
    zoom=False
    preflight_message='Two-mission startup timing preflight PASS. No game or renderer started.'

    def _initialize(self):
        super()._initialize()
        self.metadata.update(capture_seconds=self.tactical_seconds,mission_timing=True)
        if self.zoom:
            from zoom_timing import INTERVAL, POSE_LIMIT, ZoomTrace
            from pairing.native_control import RosterTrace
            self.performance.zoom=True
            self.zoom_trace=ZoomTrace()
            self.zoom_roster=RosterTrace()
            self.metadata['performance_monitor'].update(interval_seconds=INTERVAL,zoom=True,
                zoom_pose_limit=POSE_LIMIT,engine_scope='Cumulative Windows 3D time per active trial process')
        (self.work/'manifest.json').write_text(json.dumps(self.metadata,indent=2))

    def enforce(self):
        if self.tactical_started is not None:
            self.tactical_seconds=min(150,self.deadline-self.tactical_started-40)
        super().enforce()
        if self.zoom and self.service:
            # Same passive observations as B/C. Never request another frame or owner read.
            reader=self.service.reader
            scene=self.service.last
            self.zoom_trace.observe(scene)
            self.zoom_roster.observe(reader.owner_slots,reader.retired_epochs,scene)

    def _stop_extensions(self):
        try:
            super()._stop_extensions()
        finally:
            if hasattr(self,'zoom_trace'):
                try:
                    report=self.zoom_trace.save(self.work/'zoom-poses.bin')
                    report.update(roster=self.zoom_roster.rows,roster_limit_reached=self.zoom_roster.full)
                    (self.work/'zoom-poses.json').write_text(json.dumps(report,indent=2))
                except OSError as exc:
                    print('Zoom trace unavailable:',exc,flush=True)

    def _instructions(self):
        print('Start two short missions in the same SFC session. Use the same ships both times.',flush=True)
        if self.zoom:
            print('Zoom trace enabled. Use FCA and Klingon. Hold distant and maximum zoom before and after damage.',flush=True)

    def _begin_observation(self):
        print('Up to 150 seconds including menus. Watch each startup, zoom, then forfeit the first mission. '
              'Exit normally after the second observation or at two beeps.',flush=True)


def trial_options(argv=None):
    import argparse
    parser=argparse.ArgumentParser(add_help=False,allow_abbrev=False)
    parser.add_argument('--two-missions',action='store_true')
    parser.add_argument('--zoom',action='store_true')
    options,remaining=parser.parse_known_args(argv)
    if options.zoom and not options.two_missions:
        raise ValueError('--zoom requires --two-missions')
    return (MissionTimingTrial if options.two_missions else BreakMaterialTrial),options.zoom,remaining


if __name__=='__main__':
    trial,zoom,remaining=trial_options()
    session=trial(remaining)
    if zoom:
        session.zoom=True
        session.preflight_message='Two-mission zoom timing preflight PASS. No game or renderer started.'
    session.run()
