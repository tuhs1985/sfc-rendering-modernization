"""B/C only. Run without --execute for protected, read-only preflight."""
import argparse
import json
import os
import re
import subprocess as sp
import time
from pathlib import Path
import sys

from native_control import NativeControl, check_native
from coordinator import CLIENT, Monitor, image_path
from run_source_session import BIN, TEST, digest
from pin_baseline import OUT, ROOT, differences, snapshot, freeze, inventory
from proof import HOST, Bus, verify_package
from paired_session import (Presenter, STOP_REASONS, STARTUP_SECONDS, EXIT_CHECK_MS,
                            tick_ms, elapsed_ms, confirm_terminal_focus)
import stage_present
import paired_delivery
import reports

CHECKS = {'native','input','switch','cancel','stalled','producer','presenter','repeat','framed'}
LOADING_CASES = {'first-slow','first-timeout','first-after'}
APP_CASES = {'first-app','first-app-timeout'}
TIMEOUT_CASES = {'first-timeout','first-app-timeout'}
BRIEF_CASES = {'first-focus','first-focus-timeout','first-focus-cancel'}
BRIEF_FAILURES = BRIEF_CASES-{'first-focus'}
TRANSITION_CASES = {'first-gap','first-gap-timeout','first-gap-cancel','first-gap-close','first-gap-idle','first-gap-exit'}
SHELL_CASES = {'first-takeover','first-shutdown'}


def startup_environment(env,*,ue_first,app_active_check,brief_focus_check=False):
    """Never inherit a previous test's activation choice."""
    env.pop('SFC_PAIR_FIRST',None)
    env.pop('SFC_PAIR_APP_ACTIVE',None)
    env.pop('SFC_PAIR_BRIEF_FOCUS',None)
    if ue_first:
        env['SFC_PAIR_FIRST']='1'
        if app_active_check:
            env['SFC_PAIR_APP_ACTIVE']='1'
            if brief_focus_check:
                env['SFC_PAIR_BRIEF_FOCUS']='1'


def check_options(ue_first,loading_check,app_active_check,brief_focus_check=False,transition_check=False):
    if loading_check and not ue_first:
        raise ValueError('The loading check requires UE-first C')
    if app_active_check and not loading_check:
        raise ValueError('Use --app-active-check with C --ue-first --loading-check')
    if brief_focus_check and not app_active_check:
        raise ValueError('Use --brief-focus-check with C --ue-first --loading-check --app-active-check')
    if transition_check and not brief_focus_check:
        raise ValueError('Use --transition-check with the complete UE-first --brief-focus-check trial')


def startup_inputs():
    """The native build receipt alone cannot qualify the Python launch order."""
    here=Path(__file__).resolve().parent
    return inventory([here/name for name in ('paired_game.py','native_control.py',
                      'paired_session.py','presenter_test.py','proof.py','pairing_timing.py',
                      'paired_delivery.py')]+[here.parent/'run_source_session.py',
                      ROOT/'src/session/coordinator.py'],ROOT)


def transition_proven(s):
    """Require measured peer behavior as well as the host's private counters."""
    mode,f=s['mode'],s['final']
    age=s.get('end_gap_ms',-1)
    if not s.get('requested') or f.get('stop')!=1 or f.get('inputError') or f.get('held'):
        return False
    if mode=='first-gap-idle':
        return bool(f.get('error')==8 and s.get('recovery_visible') and 1900<=age<2600
                    and f.get('transitionCount')==f.get('transitionPanels')==f.get('testMouse')==0)
    if (f.get('transitionCount')!=1 or f.get('transitionPanels',0)<=0 or
            f.get('transitionLast')!=s.get('gap_source') or not s.get('blocked_input') or
            not 2000<=f.get('transitionStartMs',0)<2500 or not 1300<=f.get('transitionActionMs',0)<=4000 or
            f.get('transitionBlockedAt',0)<2):
        return False
    if mode=='first-gap':
        return bool(f.get('error')==0 and f.get('transitionPhase')==0 and f.get('transitionResumed')==1 and
                    f['transitionLast']<f.get('transitionFirst',0)<f.get('transitionSecond',0)<=f['latestShown'] and
                    9900<=f.get('transitionGapMs',0)<10500 and s.get('blocked_first') and
                    f.get('transitionResumedAt')==f['transitionBlockedAt'] and s.get('post_gap_click') and
                    f.get('testMouse')==4 and f.get('inputReleases')==1 and f.get('testUp')==1)
    if f.get('transitionResumed')!=0 or f.get('testMouse')!=2 or f.get('inputEvents')!=f['transitionBlockedAt']:
        return False
    if mode=='first-gap-timeout':
        return bool(s.get('recovery_visible') and f.get('error')==8 and 11900<=age<12600 and
                    f.get('transitionFirst',0)>f['transitionLast'] and not f.get('transitionSecond') and
                    10700<=f.get('transitionGapMs',0)<11300 and s.get('blocked_first'))
    if mode in ('first-gap-cancel','first-gap-close'):
        signal='close' if mode=='first-gap-close' else 'application_inactive'
        w=s.get('window_stop') or {}
        return bool(s.get('recovery_visible') and not f.get('error') and 1900<=age<3200 and
                    w.get('signal')==signal and w.get('phase')==f.get('transitionPhase')==2 and
                    w.get('source')==f.get('latestShown')==f['transitionLast'] and w.get('held')==0)
    return bool(mode=='first-gap-exit' and 10200<=age<10800 and retiring_stream(f,True)
                and s.get('native_finished') and not f.get('transitionFirst'))


def fixture_close_focus(s):
    """Only our explicit close fixture may retire before the foreground hook drains."""
    signal=s.get('window_stop') or {}
    sent=s.get('close_sent_ms',-1)
    final=s.get('final',{})
    if (s.get('mode')!='first-gap-close' or s.get('focus_violations')!=0 or
            s.get('close_prior_events')!=1 or not 0<=s.get('first_native_focus_ms',-1)<sent or
            final.get('stop')!=1 or signal.get('signal')!='close' or signal.get('foreground')!='ue'):
        return False
    if s.get('focus_events')==1:
        return s.get('last_native_focus_ms')==s['first_native_focus_ms']
    return bool(s.get('focus_events')==2 and sent<=s.get('last_native_focus_ms',-1) and
                final.get('nativeWindow') and s.get('close_last_window')==final['nativeWindow'])


def handoff_proven(s):
    if s['mode'].startswith('first'):
        initial=s.get('start',{}).get('state',{})
        final=s.get('final',{})
        shell=s['mode'] in SHELL_CASES
        takeover=s['mode']=='first-takeover'
        if not s.get('ue_first') or s.get('focus_violations')!=int(takeover):
            return False
        transition=s['mode'] in TRANSITION_CASES
        if s.get('transition_check',False) is not transition:
            return False
        brief=transition or shell or s['mode'] in BRIEF_CASES
        if s.get('brief_focus_check',False) is not brief:
            return False
        app=brief or s['mode'] in APP_CASES
        loading=app or s['mode'] in LOADING_CASES
        if (s.get('app_active_check',False) is not app or s.get('app_notices',0)!=int(app)
                or s.get('app_notice_delivered',False) is not app):
            return False
        if s.get('loading_check',False)!=loading or (not loading and final.get('skipped',0)):
            return False
        if loading:
            second=s.get('second_present') or {}
            resumed=s['mode'] in TIMEOUT_CASES|BRIEF_FAILURES
            if (second.get('stopped') is not resumed or second.get('native_foreground') is not (resumed or brief)
                    or (s['mode']=='first-slow' and second.get('gap_ms',0)<6000)):
                return False
            if app:
                entered=s.get('second_attempt') or {}
                if (not s.get('app_order_verified') or entered.get('stopped') is not resumed or
                        entered.get('native_foreground') is not (resumed or brief) or
                        not 0<=entered.get('gap_ms',-1)<=second.get('gap_ms',-1)):
                    return False
        if s['mode']!='first-cancel' and (not s.get('background_only') or
                s.get('activation_notices')!=(0 if s['mode']=='first-quiet' else 1)):
            return False
        if brief:
            focus_ok=(fixture_close_focus(s) if s['mode']=='first-gap-close' else
                      s.get('focus_events')==1+int(shell))
            if (not focus_ok or s.get('brief_grants')!=1 or
                not s.get('covered_focus') or not s.get('guard_before_create') or
                not s.get('activation_blocked') or not s.get('boot_verified') or not s.get('probe_ignored') or
                final.get('skipped',0)<2 or s.get('supervisor_inputs')!=startup_inputs() or
                s.get('tactical_pose_capture') is not False or entered.get('gap_ms',0)<1900):
                return False
            if s['mode'] in BRIEF_FAILURES:
                expired=s['mode']=='first-focus-timeout'
                delay=s.get('focus_interval_ms',-1)
                return bool(s.get('recovery_visible') and not s.get('requested') and
                            s.get('brief_return') is None and final.get('stop')==1 and final.get('error')==0 and
                            final.get('nativeEvents')==final.get('published')==final.get('shown')==1 and
                            final.get('command')==final.get('inputEvents')==final.get('held')==0 and
                            (900<=delay<=1100 if expired else 0<=delay<900) and
                            s.get('startup_failure')==('Brief native focus timed out' if expired else
                                                       'Brief native focus interrupted or denied'))
            returned=s.get('brief_return') or {}
            pre=s.get('pre_switch',{}).get('state',{})
            if (not returned.get('offered') or not 0<=returned.get('after_ms',-1)<1000 or
                not 0<=s.get('focus_interval_ms',-1)<1000 or not s.get('foreground_restored') or
                pre.get('switchRequest')!=7 or final.get('switchRequest')!=7 or
                not pre.get('hostActive') or pre.get('nativeActive')!=0 or pre.get('inputEvents')!=0 or
                not pre.get('controlReady') or not 2<=s.get('resume_after',0)<pre.get('latestShown',0)):
                return False
        if s['mode']=='first-one' or s['mode'] in TIMEOUT_CASES:
            if loading and (not STARTUP_SECONDS<=s.get('startup_timeout_s',0)<STARTUP_SECONDS+1
                            or final.get('skipped',0)<=0):
                return False
            return bool(s.get('boot_verified') and s.get('guard_before_create') and s.get('probe_ignored')
                        and s.get('activation_blocked') and s.get('recovery_visible')
                        and s.get('supervisor_inputs')==startup_inputs()
                        and s.get('tactical_pose_capture') is False and s.get('requested') is False
                        and (s.get('startup_failure') or '').startswith('No second game image')
                        and final.get('error')==(0 if loading else 8) and final.get('stop')==1
                        and final.get('nativeEvents')==final.get('published')==final.get('shown')==1
                        and final.get('command')==final.get('inputEvents')==final.get('held')==0)
        if s.get('startup_failure'):
            return False
        if s['mode']=='first-cancel':
            return bool(s.get('cancel_verified') and s.get('loading_deactivated') and final.get('ack',0)>=2
                        and final.get('stop')==1 and final.get('error')==0
                        and final.get('nativeEvents')==0 and final.get('startPermit')==0)
        if (final.get('windowGuard') not in (2,3) or not s.get('guard_before_create')
                or not s.get('guard_released')):
            return False
        if s['mode'] in ('first-early','first-popup','first-slow','first-app') and (
                final['windowGuard']!=3 or not s.get('veto_before_graphics') or s.get('focus_events')!=0):
            return False
        if s['mode']=='first-slow' and (s.get('loading_gap_ms',0)<6000 or
                not s.get('foreground_before_second') or
                not 0<s.get('loading_outputs',0)<=final.get('skipped',0)):
            return False
        if s['mode'] in ('first-early','first-slow','first-app') and (s.get('device_checks')!=5 or
                s.get('first_frame_wait_ms',0)<2200 or not s.get('foreground_before_frame') or
                s.get('tactical_pose_capture') is not False or s.get('supervisor_inputs')!=startup_inputs() or
                s.get('pre_switch',{}).get('state',{}).get('shown',0)<2 or
                s.get('pre_switch',{}).get('state',{}).get('controlReady')!=1):
            return False
        if s['mode']=='first-quiet':
            if final.get('interaction')!=0 or final.get('switchRequest')!=0:
                return False
        elif not s.get('activation_blocked'):
            return False
        if (not s.get('boot_verified') or not s.get('probe_ignored') or
                not s.get('native_behind') or
                not s.get('start',{}).get('host',{}).get('topmost') or
                initial.get('ack',0)<2 or initial.get('nativeEvents')!=0 or not initial.get('hostActive') or
                final.get('startPermit')!=1 or final.get('fullscreen',0)<1 or final.get('held') or
                final.get('switchRequest') not in ((7,) if brief else (0,3)) or final.get('inputError')):
            return False
        if final['switchRequest']==3:
            proof=s.get('pre_switch',{})
            state=proof.get('state',{})
            if (state.get('switchRequest')!=3 or state.get('interaction',0)<=0 or
                    not state.get('hostActive') or not state.get('controlReady') or
                    state.get('nativeActive')!=0 or state.get('latestShown',0)<=0 or
                    proof.get('host',{}).get('topmost') is not False):
                return False
        if transition:
            return transition_proven(s)
        if shell:
            return bool(s.get('requested') and s.get('exit_verified') and s.get('native_activation')
                        and s.get('shell_excluded') and s.get('task_switch',{}).get('native_excluded')
                        and s.get('task_switch',{}).get('ue_available') and s.get('focus_stop')
                        and s.get('trial_failed') is takeover and bool(s.get('shutdown_focus'))!=takeover
                        and (not takeover or s.get('shell_restored')) and final['error'] in (0,9)
                        and final['latestShown']==final['nativeEvents']>=30 and final['stop']==1)
        if s['mode']=='first-after':
            return bool(s.get('recovery_visible') and s.get('requested') and
                        s.get('supervisor_inputs')==startup_inputs() and
                        final.get('error')==8 and final.get('shown')==12 and not final.get('skipped') and
                        1900<=s.get('stall_ms',0)<=2500)
        if s['mode'] in ('first-recover','first-stall'):
            if s['mode']=='first-recover' and s.get('input',{}).get('inputReleases')!=2:
                return False
            return s.get('recovery_visible') and final.get('error')==(8 if s['mode']=='first-stall' else 0)
        if s['mode']=='first-repeat':
            placements=s.get('placements',[])
            # Offline reproduction of 231634 only. Live placement is measured.
            if (not s.get('border_reset') or len(placements)!=2 or
                    not all(v.get('verified') and v.get('prior',{}).get('origin')==[10,33] and
                            v['prior'].get('screen')==[0,0,1940,1123] and
                            v.get('applied',{}).get('origin')==[0,0] for v in placements) or
                    placements[1].get('restore')!='verified' or
                    placements[0].get('restore')!='native reset' or s.get('border_retries')!=1):
                return False
        pair=s.get('pre_switch',{})
        host,native=pair.get('host'),pair.get('native')
        return bool(not final.get('error') and final.get('shown',0)>=90 and host and native and
                    host.get('topmost') is False and
                    host['origin']==native['origin'] and host['client']==native['client']==[1920,1080] and
                    s.get('checked_points')==8 and
                    s.get('corners')==[[0,0],[1919,0],[1919,1079],[0,1079]])
    if s['mode'] not in ('framed','pointer'):
        return True
    if s.get('checked_points')!=4:
        return False
    if s['mode']=='pointer':
        return True
    return (s.get('reveal',{}).get('previously_hidden') and
            s.get('corners')==[[0,0],[1919,0],[1919,1079],[0,1079]] and
            len(s.get('placements',[]))==1 and s['placements'][0].get('verified') and
            s['placements'][0].get('restore')=='verified')


def criteria(sessions,images,observer,package,*,pointer=False,ue_first=False,loading_check=False,app_active_check=False,
             brief_focus_check=False,transition_check=False):
    check_options(ue_first,loading_check,app_active_check,brief_focus_check,transition_check)
    present = {s['mode'] for s in sessions if s.get('passed') and s.get('observer')==observer
               and (s['mode']=='native' or s.get('receipt')==package)
               and handoff_proven(s)}
    missing = CHECKS-present
    if ue_first:
        missing.update(SHELL_CASES-present)
        missing.update({'first','first-early','first-popup','first-repeat','first-quiet',
                        'first-cancel','first-recover','first-stall','first-one'}-present)
    if pointer and 'pointer' not in present:
        missing.add('pointer')
    if loading_check:
        missing.update(LOADING_CASES-present)
    if app_active_check:
        missing.update(APP_CASES-present)
    if brief_focus_check:
        missing.update(BRIEF_CASES-present)
    if transition_check:
        missing.update(TRANSITION_CASES-present)
    if not any(r.get('mode')=='runtime' and r.get('passed') and r.get('receipt')==package
               and r.get('observer')==observer and r.get('extent')==[1920,1080]
               and len(r['captures'])==4 and all(c['wrong_pixels']==0 and c['pixels']==1920*1080
                                                 for c in r['captures']) for r in images):
        missing.add('runtime')
    return sorted(missing)


def select_extent(devices):
    primary = [(v['width'],v['height'],v['hz']) for v in devices.values() if v['primary']]
    if primary != [(1920,1080,60)]:
        raise ValueError('Paired gameplay needs the qualified 1080p 60 Hz primary')
    return primary[0][:2]


def retiring_stream(s,enabled):
    return bool(enabled and s.get('error')==9 and s.get('sourceReady')==0 and
                s.get('command')==1 and s.get('transitionPhase') in (2,3) and
                s.get('transitionCount')==s.get('transitionResumed',0)+1 and
                not any(s.get(k) for k in ('inputError','invalid','held')))


def disposition(role,state,ordinary_exit,timed):
    """Collectible technical run. Sponsor acceptance and visual quality remain separate."""
    if not ordinary_exit or not timed or not state['nativeEvents'] or state['held']:
        return False
    if role=='B':
        return not state['error'] and not state['shown'] and not state['inputEvents']
    return role=='C' and state['error'] in (0,9) and state['shown']>0


def records(pattern):
    for path in OUT.glob(pattern):
        yield json.loads(path.read_bytes())


def check_startup_client():
    args=[str(stage_present.LAUNCH),'--check-game',str(TEST/'StarFleetOP.exe'),
          str(stage_present.BINARY),CLIENT,digest(stage_present.BINARY)]
    checked=sp.run(args,capture_output=True,text=True,timeout=10,creationflags=sp.CREATE_NO_WINDOW)
    if checked.returncode or checked.stdout.strip()!='LAUNCH_PREFLIGHT_PASS no_process_created=1 package_bound=0':
        raise ValueError('The isolated launcher could not verify the copied client and observer.')


def timing_options(trial,timing_check,pointer,transition):
    if timing_check and (pointer or (trial=='C' and not transition)):
        raise ValueError('Time B or the complete C transition trial without pointer readback')


def timing_receipt(observer,package):
    # Bind the opt-in comparison to re-readable evidence at the real process
    # boundary. A previous timestamp-only session cannot qualify this mode.
    mode='first' if package else 'native'
    for path in sorted(OUT.glob('session/*-'+mode+'/session.json'),reverse=True):
        trial=json.loads(path.read_bytes())
        if (trial.get('mode')!=mode or not trial.get('passed') or trial.get('observer')!=observer or
                trial.get('receipt')!=package or not trial.get('delivery') or not handoff_proven(trial)):
            continue
        state=dict(trial['final'],native_only=not package)
        d=paired_delivery.verify(path.parent,state,trial['timing']['frequency'],trial['delivery'])
        if (d['complete'] and d['fixture']==bool(package) and
                (not package or (d['unique']==d['markers']>=8 and d['host_releases']==d['native_releases']==8
                                 and not d['unmatched'] and not d['unresolved']))):
            return path.parent.name
    raise ValueError('Missing verified presentation timing for '+mode)


def validate(candidate,pointer_check=False,ue_first=False,loading_check=False,app_active_check=False,
             brief_focus_check=False,transition_check=False,timing_check=False):
    timing_options('C' if candidate else 'B',timing_check,pointer_check,transition_check)
    before=json.loads((OUT/'native-control.json').read_bytes())
    changes=differences(before,snapshot())
    if changes:
        raise RuntimeError('Native control changed: '+', '.join(changes))
    extent=select_extent(before['display'])
    observer,data=stage_present.receipt()
    package=verify_package() if candidate else None
    missing=criteria(records('session/*/session.json'),records('proof/*-runtime/result.json'),observer,package,
                     pointer=pointer_check,ue_first=ue_first,loading_check=loading_check,
                     app_active_check=app_active_check,brief_focus_check=brief_focus_check,transition_check=transition_check)
    needed=missing if candidate else [k for k in missing if k=='native']
    if needed:
        raise RuntimeError('Missing matching standalone evidence: '+', '.join(needed))
    if ue_first:
        check_startup_client()
    return dict(observer=observer,component=data['addon'],host=package,extent=extent,pointer_check=pointer_check,
                ue_first=ue_first,loading_check=loading_check,launcher=data['launcher'] if ue_first else None,
                tactical_pose_capture=not ue_first or timing_check,app_active_check=app_active_check,brief_focus_check=brief_focus_check,
                timing_check=timing_check,timing_receipt=timing_receipt(observer,package) if timing_check else None,
                transition_check=transition_check)


class GameComparison(NativeControl):
    observer_bus=presenter=None
    phase_report=None
    paired_failed=False

    def __init__(self,trial,argv,pointer_check=False,ue_first=False,loading_check=False,app_active_check=False,
                 brief_focus_check=False,transition_check=False,timing_check=False):
        super().__init__(argv)
        timing_options(trial,timing_check,pointer_check,transition_check)
        self.timing_check=timing_check
        check_options(ue_first,loading_check,app_active_check,brief_focus_check,transition_check)
        self.transition_check=transition_check
        self.brief_focus_check=brief_focus_check
        self.loading_check=loading_check
        self.app_active_check=app_active_check
        if pointer_check and trial!='C':
            raise ValueError('Pointer check only applies to C')
        self.pointer_check=pointer_check
        if ue_first and trial!='C':
            raise ValueError('UE-first only applies to C')
        self.ue_first=ue_first
        if trial not in ('B','C'):
            raise ValueError('Only B/C controls have an image boundary')
        self.trial=trial
        label='C UE-first loading check' if loading_check else trial
        if app_active_check:
            label='C UE-first application activation check'
        if brief_focus_check:
            label='C UE-first brief native focus diagnostic'
        if transition_check:
            label='C UE-first mission transition diagnostic'
        self.preflight_message=f'{label} read-only preflight PASS. No game or renderer started.'

    def _prepare(self):
        self.control=validate(self.trial=='C',self.pointer_check,self.ue_first,self.loading_check,
                              self.app_active_check,self.brief_focus_check,self.transition_check,self.timing_check)
        if self.transition_check:
            print('Mission transition check ON. During the waiting screen controls are off. Alt+F4 returns to SFC.',flush=True)
        if self.brief_focus_check:
            print('Keep hands off the controls until the menu is ready. SFC may have keyboard focus for one second behind UE.',flush=True)
        return super()._prepare()

    def _prepare_game(self):
        super()._prepare_game()
        check_native(self.env)
        startup_environment(self.env,ue_first=self.ue_first,app_active_check=self.app_active_check,
                            brief_focus_check=self.brief_focus_check)
        # Leave the normal component and the installed proxy baseline intact.
        # The game launcher verifies the derived run copy by its own digest.
        copy=self.work/'SFCRemixReturn.dll'
        stage_present.install(BIN/copy.name,stage_present.BINARY,copy,self.control['component'])
        self.metadata['control_addon']=self.metadata['build_hashes'][copy.name]
        self.metadata['build_hashes'][copy.name]=digest(copy)
        self.metadata['paired_control']=self.control
        if self.ue_first:
            self.metadata['paired_startup_launcher']=str(self._client_launcher())
            self.metadata['supervisor_inputs']=startup_inputs()
        if self.trial=='C':
            self.presenter=Presenter(self.work/'presentation',self.control['extent'],
                                     pointer_check=self.pointer_check,staged=not self.ue_first,ue_first=self.ue_first,
                                     loading_check=self.loading_check,app_active_check=self.app_active_check,
                                     brief_focus_check=self.brief_focus_check,transition_check=self.transition_check,
                                     timing_check=self.timing_check)
            self.presenter.start_host()
            if self.ue_first:
                self.presenter.confirm_focus()
            self.metadata.update(ue_executable=str(HOST),scene='UE displays the completed native image. SFC owns the game.')
            self.env['SFC_PAIR_LINK']=self.presenter.bus.name
        else:
            self.observer_bus=Bus(timed=True,delivery=self.timing_check)
            self.env['SFC_PAIR_LINK']=self.observer_bus.name
        (self.work/'manifest.json').write_text(json.dumps(self.metadata,indent=2))

    def _client_launcher(self):
        if stage_present.sha(stage_present.LAUNCH)!=self.control['launcher']:
            raise ValueError('Paired launcher no longer matches standalone qualification')
        return stage_present.LAUNCH

    # Keep the control's source pins intact. The startup regression test
    # requires this branch to match Session except for its launcher path.
    def _launch_game(self):
        if not self.ue_first:
            return super()._launch_game()
        if self.compat:
            self.flags = [s for s in self.compat.split() if s != '~']
            if any((s.upper() == 'RUNASINVOKER' for s in self.flags)):
                raise RuntimeError('Existing invoker override requires explicit review; not propagated')
            self.env['__COMPAT_LAYER'] = ' '.join(self.flags)
        self.launcher = sp.Popen([str(self._client_launcher()), '--game', str(TEST / 'StarFleetOP.exe'), str(self.work / 'SFCRemixReturn.dll'), CLIENT, digest(self.work / 'SFCRemixReturn.dll')], cwd=TEST, env=self.env, stdout=self.out('launcher.log'), stderr=sp.STDOUT, creationflags=sp.CREATE_NO_WINDOW)
        self.exit_monitor = Monitor(self.launcher, self.work / 'launcher.log')
        self.until = time.monotonic() + 20
        while time.monotonic() < self.until:
            self.enforce()
            self.text = (self.work / 'launcher.log').read_text(errors='replace')
            self.match = re.search('VERIFIED_CHILD pid=(\\d+) suspended_path_match=1 disk_sha_match=1', self.text)
            if self.match:
                self.pid = int(self.match[1])
                break
            if self.launcher.poll() is not None:
                raise RuntimeError('Verified copied client did not launch')
            time.sleep(0.1)
        try:
            if not self.pid or Path(image_path(self.pid)) != TEST / 'StarFleetOP.exe':
                raise RuntimeError('Actual process path does not match isolated test copy; no gate activated')
            self.exit_monitor.attach(self.pid)
        except OSError:
            self.exit_monitor.check()
            raise

    def _after_launch(self):
        # The matched UE-first trial defers its passive reader until handoff.
        if not self.ue_first:
            super()._after_launch()
        if self.presenter:
            self.presenter.bind(self.pid)
            self.performance.targets(coordinator=os.getpid(),sfc=self.pid,ue=self.presenter.host.pid)
        else:
            self.observer_bus.bind(self.pid,os.getpid(),flags=10)

    def _configure_controller(self):
        if not self.ue_first:
            return super()._configure_controller()

    def _start_controller(self):
        if not self.ue_first:
            return super()._start_controller()
        # No M1 camera process during boot. The verified presenter and game
        # exit monitor remain mandatory. Presenter.poll owns the startup limit,
        # two-image, focus and alignment checks, including a safe native return.
        p=self.presenter
        if not p or not p.ue_first or not self.pid or p.pid!=self.pid:
            raise RuntimeError('UE-first presenter is not bound to the copied game')
        while not p.activated and not p.closed:
            self.enforce()
            if not p.activated and not p.closed:
                time.sleep(.005)
        if self.timing_check and p.activated and not p.closed and not self.paired_failed:
            super()._after_launch()
            self.performance.targets(coordinator=os.getpid(),sfc=self.pid,ue=p.host.pid)
            super()._configure_controller()
            super()._start_controller()

    def _begin_observation(self):
        if not self.ue_first:
            return super()._begin_observation()
        if self.presenter.activated and not self.presenter.closed and not self.paired_failed:
            print('UE input ready. Check the menu and cursor. Exit SFC normally when done.',flush=True)

    def _normal_exit(self):
        if self.ue_first and not self.paired_failed and not hasattr(self,'verified_exit_tick'):
            self.verified_exit_tick=tick_ms()
        super()._normal_exit()

    def enforce(self):
        super().enforce()
        p=self.presenter
        if p and p.pid and not p.closed:
            s=p.poll(auto=True,tactical=bool(self.tap and self.tap.trace.records))
            if s['error'] or s['stop'] or p.host.poll() is not None:
                if (self.ue_first and not p.activated and s['error']==8 and
                        s.get('nativeEvents')==s.get('shown')==1):
                    p.report.setdefault('startup_failure',
                                        'No second game image reached the bridge. Input stayed off.')
                reason=p.report.get('startup_failure') or (STOP_REASONS[s['error']] if 0<s['error']<len(STOP_REASONS) else 'presenter stopped')
                event=p.report.get('focus_stop')
                if self.ue_first and p.activated and event and s['stop'] and not s['error'] and self.exit_monitor:
                    reason='SFC regained foreground during paired play'
                    # Forwarding has already stopped. Observe only the original
                    # retained game handle, never the PID of an arbitrary window.
                    monitor=self.exit_monitor
                    age=elapsed_ms(tick_ms(),event['tick']) if event['tick'] is not None else -1
                    if monitor.handle and 0<=age<=EXIT_CHECK_MS:
                        result=monitor.kernel.WaitForSingleObject(monitor.handle,EXIT_CHECK_MS-age)
                        if result==0:
                            self.verified_exit_tick=tick_ms()
                            monitor.check()  # Requires a matching successful launcher receipt.
                        elif result!=258:
                            raise RuntimeError('Verified native shutdown check failed')
                if retiring_stream(s,self.transition_check) and self.exit_monitor:
                    # Stop immediately. A source retirement alone never turns
                    # a later manual exit into a pass. Recheck the same owned
                    # process handle and launch receipt after releasing UE.
                    self.phase_report=p.finish()
                    self.exit_monitor.check()
                self.paired_failed=True
                print('UE trial stopped. Continue in SFC or exit SFC normally. Reason: '+reason,flush=True)
                if not p.closed:
                    p.bus.set('stop',1)
                    self.phase_report=p.finish()

    def _instructions(self):
        if self.paired_failed:
            return
        print(f'Trial {self.trial}. Native ships only. Keep SFC open for the test.',flush=True)
        if self.timing_check:
            print('Release and frame timing ON for this run. Use the same ships and camera sequence.',flush=True)
        if self.presenter:
            if self.ue_first:
                policy='after handoff' if self.timing_check else 'OFF'
                print(f'UE-first display test. Tactical pose recording {policy}. Wait for the SFC menu before using controls.',flush=True)
                if self.loading_check:
                    print('Loading check for this launch only. Wait for the menu. The loading panel may reappear.',flush=True)
                if self.app_active_check:
                    print('Application activation check ON for this launch only. Leave UE in front.',flush=True)
            else:
                print('Start in SFC. Handoff follows menu interaction or the first tactical image.',flush=True)
            if self.ue_first:
                print('Alt+Tab back to UE. To return to SFC, close the UE window with Alt+F4.',flush=True)
            else:
                print('If the presentation or controls stop, Alt+Tab to SFC. Closing the UE window also ends pairing.',flush=True)
        if self.pointer_check:
            print('Pointer check ON. Up to 24 game-only 192x192 samples. Pause the cursor before clicking.',flush=True)

    def _stop_extensions(self):
        # Never allow optional timing or presenter shutdown to skip the original
        # graphics transaction, independent game-exit check and rollback.
        try:
            if self.presenter:
                self.phase_report=self.presenter.finish()
                if self.phase_report.get('window_stop'):
                    observed=self.phase_report['window_stop']
                    print('UE window stop signal',observed['signal'],'at source',observed['source'],flush=True)
                if self.ue_first and self.phase_report.get('focus_violations'):
                    if (self.paired_failed or not self.normal or not confirm_terminal_focus(
                            self.phase_report,getattr(self,'verified_exit_tick',None))):
                        self.paired_failed=True
            elif self.observer_bus:
                b=self.observer_bus
                b.set('stop',1)
                try:
                    s=b.status()
                    self.phase_report=dict(final=s,timing=b.timing(self.work,s,native=True))
                    if self.timing_check:
                        self.phase_report['delivery']=b.delivery_report
                finally:
                    b.close()
            if self.phase_report:
                freeze(self.work/'presentation.json',self.phase_report)
        except Exception as exc:
            self.error=(self.error or '')+' Presentation cleanup: '+str(exc)
        finally:
            super()._stop_extensions()

    def _report(self):
        report=self.phase_report or {}
        status=report.get('final',{})
        usable=bool(status and not self.error and not self.paired_failed and not report.get('focus_violations')
                    and (not self.timing_check or report.get('delivery',{}).get('complete'))
                    and not report.get('startup_failure') and self.proxy_restored and
                    disposition(self.trial,status,self.normal,report.get('timing',{}).get('complete')) and
                    (self.trial=='B' or (report.get('host_exit')==0 and report.get('requested'))))
        self.result.update(probe='PAIRED-NATIVE-001',presenter_trial=self.trial,paired_control=self.control,
            source_inspection=self.inspection_summary,original_suppressed=False,native_output=False,
            broad_proxy_restored=self.proxy_restored,final_report_complete=True,
            result='TRIAL_REVIEW_REQUIRED' if usable else 'PARTIAL',
            observed_image_timing=report.get('timing'),presenter_counters=status)
        reports.save(self.work,self.result)


def launch_options(argv):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('trial',choices=['B','C'])
    p.add_argument('--execute',action='store_true')
    p.add_argument('--timing-check',action='store_true',
                   help='B or complete UE-first C. Record bounded frame and left-release timings without pixels.')
    p.add_argument('--ue-first',action='store_true',help='C only. Let UE own the display before SFC starts.')
    p.add_argument('--loading-check',action='store_true',
                   help='UE-first C diagnostic. Allow the first image gap within the existing startup budget.')
    p.add_argument('--app-active-check',action='store_true',
                   help='With --loading-check, test one application activation notice without taking focus.')
    p.add_argument('--brief-focus-check',action='store_true',
                   help='With --app-active-check, allow SFC one second of Windows focus behind the loading panel.')
    p.add_argument('--transition-check',action='store_true',
                   help='With --brief-focus-check, test an input-free waiting screen during mission changes.')
    p.add_argument('--pointer-check',action='store_true',
                   help='C diagnostic only. Sample up to 24 small game-image patches near hover and clicks.')
    args=p.parse_args(argv)
    timing_options(args.trial,args.timing_check,args.pointer_check,args.transition_check)
    check_options(args.ue_first,args.loading_check,args.app_active_check,args.brief_focus_check,args.transition_check)
    if args.ue_first and args.trial!='C':
        raise ValueError('UE-first only applies to C')
    if args.pointer_check and args.trial!='C':
        raise ValueError('Pointer check only applies to C')
    return args


def main():
    args=launch_options(sys.argv[1:])
    GameComparison(args.trial,['--execute'] if args.execute else [],args.pointer_check,args.ue_first,
                   args.loading_check,args.app_active_check,args.brief_focus_check,args.transition_check,args.timing_check).run()


if __name__=='__main__':
    main()
