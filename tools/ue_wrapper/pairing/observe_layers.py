"""5.1 opt-in native layer observation. No UE process, replacement or draw changes."""
import json
import subprocess as sp
import sys

import paired_game as b
import stage_layers as build
from layer_receipt import verify
from layer_survey import Survey
from native_control import check_native
from zoom_timing import read_poses


def allow_observation(env):
    check_native(env)
    if (env.get('SFC_NATIVE_INSERTION_OBSERVE','0')!='0' or env.get('SFC_PAIR_FIRST') or
            env.get('SFC_PAIR_APP_ACTIVE') or env.get('SFC_PAIR_BRIEF_FOCUS') or
            not env.get('SFC_PAIR_LINK')):
        raise ValueError('Layer observation requires the unmodified native B role')


def check_binary(receipt,addon=None):
    if addon is None:
        addon=build.ADDON
    result=sp.run([str(b.BIN/'return_launcher.exe'),'--check-game',str(b.TEST/'StarFleetOP.exe'),
                   str(addon),b.CLIENT,receipt['addon'].upper()],
                  capture_output=True,text=True,timeout=10,creationflags=sp.CREATE_NO_WINDOW)
    if result.returncode or result.stdout.strip()!='LAUNCH_PREFLIGHT_PASS no_process_created=1 package_bound=0':
        raise ValueError('Unable to verify the isolated observer and copied client')


class NativeLayers(b.GameComparison):
    survey=None
    observation=None
    files=build
    receipt=staticmethod(verify)

    probe_id='PAIRED-LAYERS-001'
    label='B-layers'
    detail='At most 32768 route records. No mapped bytes, input contents or pixels.'

    def observer(self):
        return Survey()

    def __init__(self,argv):
        super().__init__('B',argv)
        self.preflight_message='Layer observation preflight PASS. No game or renderer started.'

    def _prepare(self):
        self.proof=self.receipt()
        check_binary(self.proof,self.files.ADDON)
        return super()._prepare()

    def _prepare_game(self):
        super()._prepare_game()
        allow_observation(self.env)
        if self.control['observer']!=self.proof['parent']:
            raise ValueError('The qualified native observer changed')
        candidate=self.work/'SFCRemixReturn.dll'
        b.stage_present.install(b.stage_present.BINARY,self.files.ADDON,candidate,self.proof['addon'])
        self.survey=self.observer()
        self.env['SFC_PAIR_LAYER_BUS']=self.survey.name
        self.metadata['build_hashes'][candidate.name]=b.digest(candidate)
        self.metadata.update(probe=self.probe_id,presenter_trial=self.label,
            layer_observer=self.proof,scene='Native game plus passive transfer and pose observations',
            detail_policy=self.detail)
        (self.work/'manifest.json').write_text(json.dumps(self.metadata,indent=2))

    def _instructions(self):
        print('Native SFC only. Start one skirmish with an FCA and a second ship.',flush=True)

    def _begin_observation(self):
        print('Pause with a ship behind the text, resume, hide and restore the UI. '
              'Take a shield hit if convenient, then quit normally.',flush=True)

    def _stop_extensions(self):
        # Close the ordinary trace and worker before reading the finished pose file.
        # A failed diagnostic must never interfere with the base recovery transaction.
        try:
            super()._stop_extensions()
        finally:
            if self.survey:
                try:
                    path=self.work/'zoom-poses.bin'
                    offers=[p['offered'] for p in read_poses(path)] if path.is_file() else []
                    self.observation=self.survey.collect(self.work,self.pid,offers)
                    b.freeze(self.work/'layer-route.json',self.observation)
                except Exception as exc:
                    self.error=(self.error or '')+' Layer observation incomplete: '+str(exc)
                finally:
                    self.survey.close()

    def _report(self):
        report=self.phase_report or {}
        status=report.get('final',{})
        evidence=self.observation or {}
        usable=bool(status and not self.error and not self.paired_failed and self.proxy_restored
                    and evidence.get('records') and evidence.get('offers') and not evidence['discarded']
                    and not evidence['other_thread_events'] and not report.get('focus_violations')
                    and not report.get('startup_failure')
                    and b.disposition('B',status,self.normal,report.get('timing',{}).get('complete')))
        self.result.update(probe=self.probe_id,presenter_trial=self.label,paired_control=self.control,
            source_inspection=self.inspection_summary,original_suppressed=False,native_output=False,
            broad_proxy_restored=self.proxy_restored,final_report_complete=True,
            result='LAYER_REVIEW_REQUIRED' if usable else 'PARTIAL',
            layer_route=evidence,can_replace=False,layer_observer=self.proof,
            observed_image_timing=report.get('timing'),presenter_counters=status)
        b.reports.save(self.work,self.result)


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--execute']):
        raise SystemExit('Usage: observe_layers.py [--execute]')
    NativeLayers(sys.argv[1:]).run()
