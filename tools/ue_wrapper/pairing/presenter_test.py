"""Actual fullscreen Shipping host and isolated D3D11 peer. No desktop-wide input."""
import argparse
import ctypes as C
from ctypes import wintypes as W
from datetime import datetime, timezone
import os
import re
import shutil
import subprocess
import time

from proof import Bus, OUT, ROOT, freeze, require_artifact_space, runtime_fixture, verify_package, child, close_owned
from paired_session import Presenter, bounds, foreground, user, ready, owned, NativeFocus, PRESENT_GAME, TRACE, UE_FIRST

POINTS = [(331,248),(955,500),(1503,758),(1798,946)]
CORNERS = [(0,0),(1919,0),(1919,1079),(0,1079)]
CASES = ('first-cancel','first','first-early','first-slow','first-popup','first-repeat','first-quiet','first-recover','first-stall','first-one',
         'first-timeout','first-after','first-app','first-app-timeout',
         'first-focus','first-focus-timeout','first-focus-cancel',
         'first-takeover','first-shutdown','first-gap','first-gap-idle','first-gap-timeout','first-gap-cancel','first-gap-close','first-gap-exit',
         'native','cancel','input','switch','producer','presenter','repeat','stalled','pointer','framed')


def window_cases(missing):
    if set(missing)-set(CASES)-{'runtime'}:
        raise ValueError('Unknown window test')
    return [m for m in CASES if m in missing]


def verify_windows():
    from paired_game import records, criteria
    from stage_present import receipt
    host=verify_package()
    observer,_=receipt()
    def missing():
        return criteria(records('session/*/session.json'),records('proof/*-runtime/result.json'),
                        observer,host,pointer=True,ue_first=True,loading_check=True,app_active_check=True,
                        brief_focus_check=True,transition_check=True)
    todo=missing()
    cases=window_cases(todo)
    image_bytes=1920*1080*32+12*1024**2 if 'runtime' in todo else 0
    require_artifact_space(ROOT/'artifacts', len(cases)*12*1024**2+image_bytes)
    if image_bytes:
        from proof import run as image_test
        print('Checking four full-HD images before the window tests.',flush=True)
        image_test('runtime',1920,1080,host)
        if 'runtime' in missing():
            raise ValueError('Missing matching full-HD image proof. Stopping before window tests.')
    for index,mode in enumerate(cases,1):
        print(f'Test {index}/{len(cases)}   {mode}',flush=True)
        run(mode,host)
    if missing():
        raise ValueError('Some tests still need to run.')
    print('PASS   All UE-first and original window tests verified. No game started.',flush=True)


def check_points(p):
    # Local coordinates and direct messages to the two fixture HWNDs only.
    initial=p.bus.status()['testMouse']
    for index,(x,y) in enumerate(POINTS,1):
        packed=(y<<16)+x
        message(p,0x200,0,packed)
        time.sleep(.24)
        count=p.bus.status()['pointer']
        message(p,0x201,1,packed)
        message(p,0x202,0,packed)
        wait(p,lambda s:s['pointer']>count and s['testMouse']==initial+index*2)
    wait(p,lambda s:s['shown']>=65)


def check_framed(p):
    def aligned(s):
        return (s['hostActive'] and s['switchRequest']==1 and p.placement and
                p.placement['verified'] and bounds(s['hostWindow'])['origin']==bounds(s['nativeWindow'])['origin'])
    wait(p,aligned)
    check_points(p)
    check_corners(p,aligned)
    p.restore_window()
    if p.report['placements'][-1]['restore']!='verified':
        raise ValueError('The native fixture did not return to its own original position')


def check_corners(p,aligned):
    p.report['corners']=[]
    for x,y in CORNERS:
        packed=(y<<16)+x
        count=p.bus.status()['testDrag']
        message(p,0x200,1,packed)
        s=wait(p,lambda s:s['testDrag']>count)
        if s['testPoint']!=packed or not aligned(s):
            raise ValueError('Lost the native corner after the window frame changed')
        if p.ue_first:
            # Exercise the button as well as a drag. The saved image patch
            # must contain the pixel pointed at by this exact routed click.
            if (x,y)==(0,0):
                # The native reference begins on the first corner drag.
                earlier=s['shown']
                s=wait(p,lambda state:state['shown']>=earlier+3)
            count,mouse=s['pointer'],s['testMouse']
            message(p,0x201,1,packed)
            s=wait(p,lambda x:x['testMouse']==mouse+1)
            if s['testPoint']!=packed or not s['held'] or not aligned(s):
                raise ValueError('Corner button-down missed the destination')
            message(p,0x202,0,packed)
            s=wait(p,lambda x:x['testMouse']==mouse+2 and x['pointer']>count)
            if s['testPoint']!=packed or s['held'] or not aligned(s):
                raise ValueError('Corner button-up missed the destination')
        p.report['corners'].append([x,y])

user.PostMessageW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM]
user.SendMessageTimeoutW.restype=C.c_ssize_t
user.SendMessageTimeoutW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM,W.UINT,W.UINT,C.POINTER(C.c_size_t)]
user.ClientToScreen.argtypes=[W.HWND,C.POINTER(W.POINT)]


def message(p, msg, w=0, l=0):
    status = p.bus.status()
    h = status['hostWindow']
    if not p.verified(status) or foreground()!=h or not ready(status,p.extent):
        raise ValueError('Lost the test-window pair or focus. No event sent.')
    result=C.c_size_t()
    if not user.SendMessageTimeoutW(h,msg,w,l,0x23,500,C.byref(result)):
        raise C.WinError(C.get_last_error())


def wait(p,condition,timeout=5,allow_error=False,first_pose=False):
    until=time.perf_counter()+timeout
    while time.perf_counter()<until:
        s=p.poll(auto=True,tactical=first_pose and p.bus.status()['shown']>=19)
        if condition(s):
            return s
        if not allow_error and (s['error'] or p.host.poll() is not None):
            break
        time.sleep(.005)
    raise RuntimeError(f'Unexpected presenter state {s}')


def check_input(p):
    # Send only to our two independently verified fixture windows. No SendInput.
    message(p,0x100,ord('J'),0x240001)
    message(p,0x102,ord('j'),0x240001)
    message(p,0x101,ord('J'),0xc0240001)
    message(p,0x201,1,(160<<16)+210)
    message(p,0x200,1,(170<<16)+220)
    message(p,0x202,0,(170<<16)+220)
    pt=W.POINT(600,345)
    if not user.ClientToScreen(p.bus.status()['hostWindow'],C.byref(pt)):
        raise ValueError('Missing host window')
    message(p,0x20a,((-120)&65535)<<16,(pt.y<<16)+(pt.x&65535))
    s=wait(p,lambda x:x['testUp']>=1 and x['testWheel']>=1)
    if [s[k] for k in ('testKeys','testChars','testUp','testMouse','testDrag','testWheel','testPoint','held')] != [
            1,1,1,2,1,1,(170<<16)+220,0]:
        raise ValueError(f'Input mismatch {s}')
    message(p,0x100,ord('J'),0x240001)
    message(p,0x201,1,(160<<16)+210)
    wait(p,lambda x:x['held']==2 and x['testKeys']==2 and x['testMouse']==3)
    message(p,0x8)  # The test window models WM_KILLFOCUS. No desktop focus steal.
    s=wait(p,lambda x:x['testUp']==2 and x['testMouse']==4)
    if s['held'] or s['inputReleases']!=2 or s['inputError']:
        raise ValueError(f'Stuck input {s}')
    p.report['input']=s


def solo(folder,fixture,observer):
    bus=Bus(timed=True,delivery=True)
    proc=None
    result=dict(mode='native',observer=observer,passed=False)
    try:
        env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
        env['SFC_PAIR_LINK']=bus.name
        proc=child([str(fixture),'native','1920','1080'],env,folder)
        bus.bind(proc.pid,os.getpid(),flags=10)
        until=time.perf_counter()+8
        while time.perf_counter()<until and bus.status()['nativeEvents']<90 and proc.poll() is None:
            time.sleep(.005)
    finally:
        bus.set('stop',1)
        result['exit']=close_owned([proc])[0] if proc else None
        state=bus.status()
        result['timing']=bus.timing(folder,state,native=True)
        result['delivery']=bus.delivery_report
        result['final']=state
        bus.close()
        result['passed']=bool(result['exit']==0 and result['timing']['complete'] and state['nativeEvents']>=90
                              and result['delivery']['complete']
                              and not any(state[k] for k in ('published','shown','inputEvents','error','outputs')))
        freeze(folder/'session.json',result)
    print(folder.name, result['timing'],result['exit'],flush=True)
    if not result['passed']:
        raise RuntimeError('Native reference failed')


def supervisor_start(p,pid,folder):
    """Run the UE-first coordinator against the already created fixture pair."""
    from paired_game import GameComparison, startup_inputs, TIMEOUT_CASES
    from performance_monitor import Observer

    class OfflineTrial(GameComparison):
        def _launch_controller(self):
            raise AssertionError('Unexpected tactical observer in the display trial')

    trial=OfflineTrial('C',[],pointer_check=p.pointer_check,ue_first=True,loading_check=p.loading_check,
                       app_active_check=p.app_active_check,brief_focus_check=p.brief_focus_check,
                       transition_check=p.transition_check)
    trial.presenter=p
    trial.pid=pid
    trial.work=folder
    trial.performance=Observer(folder/'performance')  # Record target IDs only.
    trial.controller=trial.service=trial.exit_monitor=None
    trial.last_output_check=time.monotonic()
    trial.deadline=trial.last_output_check+24  # Allow observation of the supervisor's 18 s startup stop.
    p.report['supervisor_inputs']=startup_inputs()
    trial._after_launch()
    trial._configure_controller()
    trial._start_controller()
    p.report['tactical_pose_capture']=trial.tap is not None or trial.controller is not None
    from paired_game import BRIEF_FAILURES
    expect_stall=p.report['mode']=='first-one' or p.report['mode'] in TIMEOUT_CASES|BRIEF_FAILURES
    if (p.closed!=expect_stall or p.activated==expect_stall or p.report['tactical_pose_capture'] or
            (folder/'gate').exists() or p.report['supervisor_inputs']!=startup_inputs()):
        raise RuntimeError('Isolated UE-first startup failed')
    return trial


def check_terminal(trial,boot,logfile):
    """Run the actual supervision and normal-exit path with a synthetic game."""
    from paired_game import Monitor
    from coordinator import NormalGameExit
    monitor=trial.exit_monitor=Monitor(boot,logfile)
    trial.performance=trial.error=None
    trial.normal=False
    try:
        monitor.attach(trial.pid)
        until=time.monotonic()+5
        while time.monotonic()<until:
            try:
                trial.enforce()
            except NormalGameExit:
                trial._normal_exit()
                break
            time.sleep(.005)
        else:
            raise RuntimeError('No independent end-of-game receipt')
        trial._stop_extensions()
        trial.presenter.report['trial_failed']=trial.paired_failed
        trial.presenter.report['exit_verified']=trial.normal and not trial.error
    finally:
        monitor.close()


def during_gap(p,phase,cancel=False,close=False):
    """Only exercise verified fixture HWNDs, including when normal input is locked."""
    s=p.bus.status()
    if (not p.verified(s) or foreground()!=s['hostWindow'] or s['transitionPhase']!=phase
            or s['controlReady'] or s['held'] or s['error'] or s['stop']):
        raise RuntimeError('Unverified pause. No test messages sent.')
    result=C.c_size_t()
    if cancel and close:
        from paired_session import tick_ms,elapsed_ms
        p.report['close_prior_events']=p.focus_watch.poll()
        p.report['close_sent_ms']=elapsed_ms(tick_ms(),p.focus_watch.release_tick)
    for msg in ([0x10 if close else 0x1c] if cancel else [0x201,0x202]):
        if not user.SendMessageTimeoutW(s['hostWindow'],msg,int(msg==0x201),0 if cancel else (500<<16)+955,
                                       0x23,500,C.byref(result)):
            raise C.WinError(C.get_last_error())
    after=p.bus.status()
    return (s['inputEvents']==after['inputEvents']==s['transitionBlockedAt']
            and s['testMouse']==after['testMouse']==2 and not after['controlReady'] and not after['held'])


def check_gap(p,mode,boot):
    if mode=='first-gap-idle':
        wait(p,lambda s:s['error']==8,allow_error=True)
        return
    point=(500<<16)+955
    message(p,0x201,1,point)
    message(p,0x202,0,point)
    wait(p,lambda s:s['testMouse']==2)
    if mode=='first-gap':
        message(p,0x100,ord('J'),0x240001)
        wait(p,lambda s:s['testKeys']==1 and s['held']==1)
    wait(p,lambda s:s['transitionPhase']==2 and s['transitionPanels']>=3 and not s['controlReady'])
    p.report['blocked_input']=during_gap(p,2)
    if mode in ('first-gap-cancel','first-gap-close'):
        during_gap(p,2,cancel=True,close=mode=='first-gap-close')
        wait(p,lambda s:s['stop'],allow_error=True)
    elif mode=='first-gap-exit':
        wait(p,lambda s:boot.poll() is not None,timeout=12,allow_error=True)
        p.report['native_finished']=boot.returncode==0
    else:
        wait(p,lambda s:s['transitionPhase']==3,timeout=12)
        p.report['blocked_first']=during_gap(p,3)
        if mode=='first-gap-timeout':
            wait(p,lambda s:s['error']==8,allow_error=True)
            return
        wait(p,lambda s:s['transitionResumed']==1 and s['controlReady'] and s['testUp']==1)
        message(p,0x201,1,point)
        message(p,0x202,0,point)
        s=wait(p,lambda s:s['testMouse']==4 and s['latestShown']>s['transitionSecond']+15)
        p.report['post_gap_click']=bool(s['testPoint']==point and s['hostActive'] and not s['held'])


def first_case(mode,receipt,folder,observer):
    from paired_game import (handoff_proven, LOADING_CASES, APP_CASES, TIMEOUT_CASES,
                             BRIEF_CASES, BRIEF_FAILURES, TRANSITION_CASES, SHELL_CASES, startup_environment)
    from paired_review import startup_log
    from stage_present import BOOT
    click=mode in ('first','first-early','first-slow','first-popup','first-repeat','first-quiet','first-app','first-focus')
    brief=mode in BRIEF_CASES|TRANSITION_CASES|SHELL_CASES
    p=Presenter(folder,pointer_check=click,ue_first=True,loading_check=brief or mode in LOADING_CASES|APP_CASES,
                app_active_check=brief or mode in APP_CASES,brief_focus_check=brief,transition_check=mode in TRANSITION_CASES,
                timing_check=mode=='first',marked_fixture=mode=='first')
    p.report.update(mode=mode,receipt=receipt,observer=observer,passed=False)
    boot=None
    logfile=folder/'startup.log'
    try:
        p.start_host()
        p.confirm_focus()
        env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
        env['SFC_PAIR_LINK']=p.bus.name
        startup_environment(env,ue_first=True,app_active_check=p.app_active_check,brief_focus_check=p.brief_focus_check)
        exe=folder/BOOT.name
        shutil.copyfile(BOOT,exe)
        with logfile.open('xb') as dst:
            # The producer must use the same gap for both presenter signals.
            producer_mode='first-gap-cancel' if mode=='first-gap-close' else mode
            boot=subprocess.Popen([str(exe),producer_mode],cwd=folder,env=env,creationflags=subprocess.CREATE_NO_WINDOW,
                                  stdin=subprocess.DEVNULL,stdout=dst,stderr=subprocess.STDOUT)
        until=time.perf_counter()+5
        while time.perf_counter()<until:
            match=re.search(r'FIXTURE_CHILD pid=(\d+)',logfile.read_text())
            if match:break
            if boot.poll() is not None:raise RuntimeError('Fixture creation failed')
            time.sleep(.01)
        else:
            raise TimeoutError('Fixture startup notification missing')
        pid=int(match[1])
        if mode=='first-cancel':
            # Run UE to readiness but deny permission. No code in the child may run.
            p.pid=pid
            p.focus_watch=NativeFocus(pid)
            p.bus.bind(pid,p.host.pid,flags=PRESENT_GAME|TRACE|UE_FIRST)
            s=wait(p,lambda s:s['ack']>=2 and s['hostActive'])
            h=s['hostWindow']
            if foreground()!=h or not owned(h,p.host.pid) or not bounds(h)['topmost']:
                raise RuntimeError('Lost the loading window before cancel')
            # Simulate a switch away only on this test HWND. No desktop key,
            # click, task switch or system-wide activation is issued.
            reply=C.c_size_t()
            if not user.SendMessageTimeoutW(h,0x1c,0,0,0x23,500,C.byref(reply)):
                raise C.WinError(C.get_last_error())
            state=bounds(h)
            p.report['loading_deactivated']=bool(p.bus.status()['stop'] and
                 (not owned(h,p.host.pid) or (state and not state['topmost'])))
            p.report['cancel_verified']=boot.wait(4)==5 and 'UE_FIRST_READY' not in logfile.read_text()
        else:
            trial=supervisor_start(p,pid,folder)
            if mode!='first-one' and mode not in TIMEOUT_CASES|BRIEF_FAILURES:
                wait(p,lambda s:p.activated and s['hostActive'] and s['shown']>=5,timeout=9)
            if mode in SHELL_CASES:
                check_terminal(trial,boot,logfile)
            elif mode in TRANSITION_CASES:
                check_gap(p,mode,boot)
            elif click:
                if mode=='first-repeat':
                    wait(p,lambda s:s['shown']>=46 and s['controlReady'] and
                         len(p.report['placements'])==2 and p.placement and p.placement['verified'])
                check_points(p)
                wait(p,lambda s:s['controlReady'] and s['hostActive'] and s['shown']>=90)
                check_corners(p,lambda s:bounds(s['hostWindow'])['origin']==bounds(s['nativeWindow'])['origin'])
                last=p.bus.status()['shown']
                wait(p,lambda s:s['shown']>=last+3)
            elif mode=='first-recover':
                check_input(p)
                message(p,0x10)
                p.host.wait(8)
            elif mode in ('first-stall','first-after'):
                wait(p,lambda s:s['error']==8,allow_error=True)
        p.report['passed']=True
    finally:
        report=p.finish()
        if mode=='first-gap-close' and p.focus_watch:
            report['close_last_window']=p.focus_watch.last_window
        report['native_exit']=close_owned([boot])[0] if boot else None
        log=logfile.read_text(errors='replace') if logfile.exists() else ''
        final=report['final']
        report.update(shell_excluded='SHELL_EXCLUDED' in log,
                      shell_restored='SHELL_RESTORED_WITHOUT_IMAGE' in log,
                      native_activation='TERMINAL_ACTIVATION' in log)
        report.update(startup_log(folder/'ReShade.log'))
        if mode!='first-cancel':
            app=re.findall(r'^APPLICATION_NOTICE count=(\d+) ordered=([01])$',log,re.M)
            report.update(app_notices=int(app[0][0]) if len(app)==1 else None,
                          app_order_verified=len(app)==1 and app[0][1]=='1')
            notices=re.findall(r'^AFTER_FIRST notices=(\d+) focus_events=0 local=0 keyboard=0 foreground=0$',log,re.M)
            report.update(activation_notices=int(notices[0]) if len(notices)==1 else None,
                          background_only=log.count('BACKGROUND_READY active=1 empty=0')==1)
        if mode in TRANSITION_CASES:
            end=re.search(r'^GAP_END source=(\d+) age_ms=(\d+)$',log,re.M)
            if end:
                report.update(gap_source=int(end[1]),end_gap_ms=int(end[2]))
        if brief:
            report.update(covered_focus=log.count('COVERED_FOCUS active=1 keyboard=1 input=0')==1,
                          foreground_restored=log.count('AFTER_FOCUS active=1 empty=0 recovery=7 stop=0 order=1')==1)
        if mode in ('first-early','first-slow','first-app','first-focus'):
            elapsed=re.search(r'^SLOW_START ms=(\d+)',log,re.M)
            report.update(device_checks=log.count('DEVICE_CHECK active='),
                          first_frame_wait_ms=int(elapsed[1]) if elapsed else 0,
                          foreground_before_frame='BEFORE_FRAME active=1' in log)
        if mode=='first-slow':
            gap=re.search(r'^LOADING_GAP ms=(\d+) shown=1 panel=(\d+)$',log,re.M)
            report.update(loading_gap_ms=int(gap[1]) if gap else 0,loading_outputs=int(gap[2]) if gap else 0,
                          foreground_before_second='BEFORE_SECOND active=1 empty=0' in log)
        if mode=='first-after':
            stall=re.search(r'^LATER_STALL ms=(\d+)$',log,re.M)
            report['stall_ms']=int(stall[1]) if stall else 0
        report.update(boot_verified='UE_FIRST_READY' in log,probe_ignored='PROBE_IGNORED' in log,
                      guard_before_create='GUARDED_AT_NCCREATE' in log,guard_released='GUARD_RELEASED' in log,
                      veto_before_graphics='BEFORE_GRAPHICS_VETO' in log,
                      activation_blocked=final['interaction']>0 and 'VIRTUAL_FULLSCREEN' in log,
                      native_behind=('NATIVE_BEHIND' in log and 'EARLY_TRANSITION' in log and
                                     'PLAYABLE active=1' in log),
                      border_reset='BORDER_RESET' in log,
                      recovery_visible='RECOVERY_VISIBLE' in log)
        if click and report['passed']:
            from pointer_review import verify_fixture
            try:
                report['checked_points']=verify_fixture((folder/'user/Saved/pointer.bin').read_bytes(),
                    POINTS+CORNERS,lambda source:(folder/f'corners-{source}.rgba').read_bytes())
            except (OSError,ValueError) as exc:
                report['pointer_error']=str(exc)
                report['passed']=False
        report['passed']=bool(report['passed'] and report['host_exit']==0 and
                              (mode!='first' or (report['delivery']['complete'] and
                               report['delivery']['markers']==final['shown'] and
                               report['delivery']['native_releases']==len(POINTS+CORNERS))) and
                              report['native_exit']==(5 if mode=='first-cancel' else 0) and
                              (mode=='first-cancel' or report['timing']['complete']) and handoff_proven(report))
        freeze(folder/'session.json',report)
        print(folder.name,report['native_exit'],report['host_exit'],log.strip(),
              {k:final[k] for k in ('ack','fullscreen','interaction','shown','error','inputError','held')},
              'focus',report.get('focus_violations'),report.get('pointer_error',''),
              'PASS' if report['passed'] else 'FAIL',flush=True)
    if not report['passed']:
        raise RuntimeError('UE-first fixture did not qualify')


def run(mode,receipt):
    folder=OUT/'session'/(datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')+'-'+mode)
    folder.mkdir(parents=True)
    fixture,observer,_=runtime_fixture(folder,startup=mode.startswith('first'))
    if mode.startswith('first'):
        return first_case(mode,receipt,folder,observer)
    if mode=='native':
        return solo(folder,fixture,observer)
    p=Presenter(folder,pointer_check=mode in ('pointer','framed'),staged=mode in ('switch','framed'))
    p.report.update(mode=mode,receipt=receipt,observer=observer,passed=False)
    native=None
    try:
        p.start_host()
        if mode=='cancel':
            p.report['passed']=True
            return
        env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
        env['SFC_PAIR_LINK']=p.bus.name
        native=child([str(fixture),mode,*map(str,p.extent)],env,folder)
        p.bind(native.pid)
        wait(p,lambda s:p.activated and s['hostActive'] and s['shown']>=5,timeout=8,first_pose=mode=='switch')
        reason='first tactical image' if mode=='switch' else 'native interaction'
        if p.staged and (not p.report['reveal']['previously_hidden'] or
                         p.report['reveal']['source']<=18 or p.report['reveal']['reason']!=reason):
            raise ValueError('The handoff ran before the native interaction or showed an empty host')
        if mode=='framed':
            check_framed(p)
        elif mode=='pointer':
            check_points(p)
        elif mode in ('input','switch'):
            if mode=='switch' and p.bus.status()['switchRequest']!=1:
                raise ValueError('A transfer from a focused native image was not observed')
            check_input(p)
        elif mode=='producer':
            # Close only the private fixture's own HWND.
            s=p.bus.status()
            if not p.verified(s):
                raise RuntimeError('Lost pair')
            if not user.PostMessageW(s['nativeWindow'],0x10,0,0):
                raise C.WinError(C.get_last_error())
            wait(p,lambda x:x['error']==9,allow_error=True)
        elif mode=='presenter':
            message(p,0x10)
            p.host.wait(8)
            if p.bus.status()['error'] or not p.bus.status()['stop']:
                raise RuntimeError('Presenter close was not recorded as a clean stop')
        elif mode=='stalled':
            wait(p,lambda s:s['error']==8,allow_error=True)
        elif mode=='repeat':
            wait(p,lambda s:s['shown']>=90)
        p.report['passed']=True
    finally:
        report=p.finish()
        report['native_exit']=close_owned([native])[0] if native else None
        probe=folder/'user/Saved/pointer.bin'
        if mode in ('pointer','framed') and report['passed']:
            from pointer_review import verify_fixture
            try:
                report['checked_points']=verify_fixture(probe.read_bytes(),POINTS)
            except (OSError,ValueError) as exc:
                report['pointer_error']=str(exc)
                report['passed']=False
        elif probe.exists() or report['final']['pointer']:
            report['passed']=False
        if (report['host_exit']!=0 or report['final']['held'] or
                (mode!='cancel' and (report['native_exit']!=0 or not report['timing']['complete']))):
            report['passed']=False
        freeze(folder/'session.json',report)
        s=report['final']
        print(folder.name, {k:s[k] for k in ('error','hostPlaced','nativeEvents','published','shown',
              'repeats','busy','inputEvents','inputReleases','held','controlReady')},
              'exit', report['native_exit'],report['host_exit'],'PASS' if report['passed'] else 'FAIL',flush=True)
        if mode=='cancel' and not report['passed']:
            raise RuntimeError('Host did not retire before binding')
    if not report['passed']:
        raise RuntimeError('Presenter failed to retire cleanly')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cases',nargs='+',choices=[*CASES,'verify'])
    args=ap.parse_args()
    if 'verify' in args.cases:
        if args.cases!=['verify']:
            ap.error('Use verify on its own')
        verify_windows()
        raise SystemExit(0)
    require_artifact_space(ROOT/'artifacts', len(args.cases)*12*1024**2)
    receipt=verify_package()
    for mode in args.cases:
        run(mode,receipt)
