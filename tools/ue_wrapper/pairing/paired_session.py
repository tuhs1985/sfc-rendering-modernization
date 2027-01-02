"""The opt-in presenter supervisor. The native game remains an independent window."""
import ctypes as C
from ctypes import wintypes as W
import os
from pathlib import Path
import time

from proof import Bus, child, close_owned, host_args

PRESENT_GAME = 4
TRACE = 2
UE_FIRST = 16
STARTUP_SECONDS = 18
# Accounting only, after routing has stopped. Never wait on a game frame.
EXIT_CHECK_MS = 500
# Private switchRequest phases shared with paired_frame.h.
FOCUS_OFFERED,FOCUS_ACCEPTED,FOCUS_RETURNING,FOCUS_BACK = 4,5,6,7
FOCUS_TIMEOUT,FOCUS_DENIED,FOCUS_INTERRUPTED = -4,-5,-6
STOP_REASONS = ('healthy','bad session','invalid source or input window','device changed',
                'invalid descriptor','stale share','lost fence','unsupported host backbuffer',
                'stalled image','peer exit','resize','bad clock')


def waiting_for_images(s,enabled):
    return bool(enabled and s.get('transitionPhase') in (2,3) and
                s['transitionCount']==s['transitionResumed']+1 and s['command']==1 and
                s['hostActive'] and not any(s[k] for k in ('nativeActive','held','controlReady','error','stop')))


def ready(s, extent):
    return (not s['error'] and not s['stop'] and s['sourceReady'] == s['hostReady'] == s['controlReady'] == 1
            and s['shown'] >= 2 and s['latestShown'] > 0 and s['hostPlaced'] == 2
            and s['hostWindow'] != 0 and s['nativeWindow'] != 0 and s['hostWindow'] != s['nativeWindow']
            and s['nativeClientW'] > 0 and s['nativeClientH'] > 0
            and (s['width'],s['height']) == extent)


def activation(s, extent, foreground):
    return (ready(s,extent) and s['nativeActive'] == 1 and not s['nativeOccluded']
            and foreground == s['nativeWindow'])


def may_start(s, extent, fg, host, visible_owner):
    """Allow the initial launch only while UE has the primary and has drawn twice."""
    return bool(visible_owner and host and host.get('topmost') and not host['iconic'] and tuple(host['client'])==extent
                and host['origin']==[0,0] and not s['stop'] and not s['error'] and s['phase']==1
                and s['hostPlaced']==2 and s['hostWindow'] and fg==s['hostWindow'] and s['hostActive']
                and s['ack']>=2 and s['consumerAlive']>0 and not s['nativeEvents'])


def controls_ready(s,extent,fg,host,native,*,resume_after=None):
    returned=(s['switchRequest']==FOCUS_BACK and resume_after is not None and
              resume_after>=2 and s['latestShown']>resume_after and not native.get('topmost',False)) if native else False
    return bool(ready(s,extent) and s['startPermit']==1 and s.get('windowGuard') in (2,3)
                and s['hostActive'] and fg==s['hostWindow']
                and (returned or s['switchRequest']==0 or (s['switchRequest']==3 and s['interaction']>0))
                and not s['nativeActive'] and not s['nativeOccluded'] and host and native
                and host.get('topmost') is False and not host['iconic'] and not native['iconic']
                and host['dpi']==native['dpi']!=0
                and host['origin']==native['origin'] and host['client']==native['client']
                and tuple(host['client'])==extent==(s['nativeClientW'],s['nativeClientH']))


def recovery(s, foreground, verified):
    return (verified and s['hostWindow'] != 0 and foreground == s['hostWindow']
            and s['nativeWindow'] != 0 and s['nativeWindow'] != s['hostWindow'])


def granted_event(s,events,window,event_tick,seen_tick):
    return bool(events==1 and window and window==s['nativeWindow'] and seen_tick is not None and
                event_tick is not None and C.c_int32(event_tick-seen_tick).value>=0 and
                s['skipped']>=2 and s['interaction']>0 and
                s['switchRequest'] in (FOCUS_ACCEPTED,FOCUS_RETURNING,FOCUS_BACK,FOCUS_TIMEOUT,FOCUS_INTERRUPTED))


def unexpected_focus(s, events):
    # The host can stop on the same sample as the first foreground event.
    # Before any source exists there is no routed window to return control to.
    early=(s.get('startPermit')==1 and s.get('command')==0 and s.get('nativeEvents')==0)
    return bool(not s['error'] and (not s['stop'] or early) and (events or s['nativeActive']))


def elapsed_ms(now,prior):
    """Short intervals in the DWORD time base of Windows foreground events."""
    return C.c_int32(now-prior).value


def confirm_terminal_focus(report,exit_tick):
    """Resolve a stopped session only after independent normal exit verification."""
    event=report.get('focus_stop')
    s=report.get('final',{})
    if (not event or exit_tick is None or not report.get('ue_first') or not report.get('requested')
            or report.get('startup_failure') or report.get('focus_violations')!=1
            or report.get('focus_events')!=report.get('brief_grants',0)+1
            or not event['window'] or event['window']!=s.get('nativeWindow')
            or not (event['source']>=2 and event['source']==s.get('latestShown')==s.get('latestSource')
                    ==s.get('nativeEvents')==s.get('retiredSource'))
            or s.get('retiredTick') is None or s.get('command')!=1 or s.get('stop')!=1
            or s.get('error') not in (0,9)
            or any(s.get(key)!=0 for key in ('inputError','invalid','held','postStopDraw'))):
        return False
    elapsed=elapsed_ms(exit_tick,event['tick'])
    retired=elapsed_ms(s['retiredTick'],event['tick'])
    if not 0<=retired<=elapsed<=EXIT_CHECK_MS:
        return False
    report['shutdown_focus']=dict(source=event['source'],retirement_ms=retired,exit_ms=elapsed)
    report['focus_violations']=0
    return True


def handoff_reason(s,tactical):
    if 0<s['interaction']<s['latestShown']:
        return 'native interaction'
    if tactical:
        return 'first tactical image'
    return None


def alignment(host,native):
    """A fullscreen game gaining a border can move the content without moving its outer corner."""
    if (not host or not native or host['iconic'] or native['iconic'] or
            not host['dpi'] or host['dpi']!=native['dpi'] or host['client']!=native['client'] or
            host['origin']==native['origin'] or native['screen'][:2]!=host['origin']):
        return None
    x,y=native['origin']
    left,top,right,bottom=native['screen']
    w,h=native['client']
    if not (left<=x<=right-w and top<=y<=bottom-h):
        return None
    return left+host['origin'][0]-x,top+host['origin'][1]-y


def moved_rect(rect,xy):
    left,top,right,bottom=rect['screen']
    dx,dy=xy[0]-left,xy[1]-top
    return dict(rect,screen=[left+dx,top+dy,right+dx,bottom+dy],
                origin=[rect['origin'][0]+dx,rect['origin'][1]+dy])


def can_restore(current,target):
    return bool(current and not current['iconic'] and current==target)


def border_reset(placement,window,current,retries):
    """Distinguish the measured desktop-frame reset from an arbitrary user move."""
    if (placement['verified'] and placement['window']==window and
            can_restore(current,placement['prior'])):
        return 'stop' if retries else 'retry'
    return None


user = C.WinDLL('user32',use_last_error=True)
user.GetForegroundWindow.restype = W.HWND
user.GetWindowThreadProcessId.argtypes = [W.HWND,C.POINTER(W.DWORD)]
user.SetForegroundWindow.argtypes = [W.HWND]
user.ShowWindowAsync.argtypes = [W.HWND,C.c_int]
user.IsIconic.argtypes = [W.HWND]
user.GetClientRect.argtypes = [W.HWND,C.POINTER(W.RECT)]
user.GetWindowRect.argtypes = [W.HWND,C.POINTER(W.RECT)]
user.ClientToScreen.argtypes = [W.HWND,C.POINTER(W.POINT)]
user.GetDpiForWindow.argtypes = [W.HWND]
user.GetWindowLongW.argtypes = [W.HWND,C.c_int]
user.IsWindowVisible.argtypes = [W.HWND]
user.SetWindowPos.argtypes = [W.HWND,W.HWND,C.c_int,C.c_int,C.c_int,C.c_int,W.UINT]
_event_proc=C.WINFUNCTYPE(None,W.HANDLE,W.DWORD,W.HWND,W.LONG,W.LONG,W.DWORD,W.DWORD)
user.SetWinEventHook.argtypes=[W.DWORD,W.DWORD,W.HMODULE,_event_proc,W.DWORD,W.DWORD,W.DWORD]
user.SetWinEventHook.restype=W.HANDLE
user.UnhookWinEvent.argtypes=[W.HANDLE]
user.PeekMessageW.argtypes=[C.POINTER(W.MSG),W.HWND,W.UINT,W.UINT,W.UINT]
tick_ms=C.WinDLL('kernel32').GetTickCount
tick_ms.restype=W.DWORD
tick_ms.argtypes=[]


class NativeFocus:
    """Observe only this verified child's foreground events, starting before release."""
    def __init__(self,pid):
        if not pid:
            raise ValueError('No native PID')
        self.count=0
        self.first_event=self.first_window=self.release_tick=None
        self.last_event=self.last_window=None
        self.callback=_event_proc(self.note)
        # EVENT_SYSTEM_FOREGROUND, WINEVENT_OUTOFCONTEXT. No desktop input or hooks in other apps.
        self.handle=user.SetWinEventHook(3,3,None,self.callback,pid,0,0)
        if not self.handle:
            raise C.WinError(C.get_last_error())

    def note(self,hook,event,hwnd,object_id,child,thread,event_time):
        self.count+=1
        self.last_event=event_time
        self.last_window=C.c_int32(hwnd or 0).value
        if self.first_event is None:
            self.first_event=event_time
            self.first_window=self.last_window

    def observe(self,state,report,now):
        # EVENT_SYSTEM_FOREGROUND can be delivered after a stop. Keep the
        # original event time separate from coarse supervisor observations.
        # Signed DWORD differences are valid across a wrap for this short run.
        if self.release_tick is None:
            return
        if self.first_event is not None:
            report['first_native_focus_ms']=C.c_int32(self.first_event-self.release_tick).value
            report['last_native_focus_ms']=elapsed_ms(self.last_event,self.release_tick)
        seen=report.setdefault('startup_observed_ms',{})
        guard=state.get('windowGuard',0)
        for stage,marker in enumerate(('guard_armed','native_created','veto_before_device'),1):
            if stage<=guard:
                seen.setdefault(marker,C.c_int32(now-self.release_tick).value)
        for key in ('interaction','fullscreen','nativeEvents','shown','switchRequest',
                    'controlReady','command','stop','error'):
            if key not in seen and state[key]:
                seen[key]=C.c_int32(now-self.release_tick).value
        for key,arrived in (('second_source',state['nativeEvents']>=2),
                            ('second_output',state['shown']>=2),('loading_panel',state.get('skipped',0)>0)):
            if arrived and key not in seen:
                seen[key]=C.c_int32(now-self.release_tick).value

    def poll(self):
        # Windows dispatches out-of-context notifications to the registering thread.
        msg=W.MSG()
        user.PeekMessageW(C.byref(msg),None,0,0,0)
        return self.count

    def close(self):
        if self.handle:
            self.poll()
            user.UnhookWinEvent(self.handle)
            self.handle=None


def foreground():
    return C.c_int32(user.GetForegroundWindow() or 0).value


def owned(hwnd,pid):
    actual = W.DWORD()
    return bool(hwnd and pid and user.GetWindowThreadProcessId(hwnd,C.byref(actual)) and actual.value==pid)


def bounds(hwnd):
    window,client = W.RECT(),W.RECT()
    origin=W.POINT()
    if (not hwnd or not user.GetWindowRect(hwnd,C.byref(window)) or not user.GetClientRect(hwnd,C.byref(client))
            or not user.ClientToScreen(hwnd,C.byref(origin))):
        return None
    return {'screen':[window.left,window.top,window.right,window.bottom],
            'origin':[origin.x,origin.y],'dpi':user.GetDpiForWindow(hwnd),
            'client':[client.right,client.bottom],'iconic':bool(user.IsIconic(hwnd)),
            'topmost':bool(user.GetWindowLongW(hwnd,-20)&8)}


def place(hwnd,pid,xy):
    # NOSIZE | NOZORDER | NOACTIVATE | NOOWNERZORDER | ASYNCWINDOWPOS
    return bool(owned(hwnd,pid) and user.SetWindowPos(hwnd,None,*xy,0,0,0x4215))


class Presenter:
    def __init__(self,folder,extent=(1920,1080),*,pointer_check=False,staged=False,ue_first=False,
                 loading_check=False,app_active_check=False,brief_focus_check=False,transition_check=False,
                 timing_check=False,marked_fixture=False):
        if ue_first and staged:
            raise ValueError('Choose one launch order')
        if loading_check and not ue_first:
            raise ValueError('The loading check requires UE-first C')
        if app_active_check and not loading_check:
            raise ValueError('The activation check requires the loading check')
        if brief_focus_check and not app_active_check:
            raise ValueError('The brief focus test requires the application activation comparison')
        if transition_check and not brief_focus_check:
            raise ValueError('The transition test requires the brief focus comparison')
        self.transition_check=transition_check
        self.brief_focus_check=brief_focus_check
        self.first_shown_tick=self.focus_started=self.resume_after=None
        self.app_active_check=app_active_check
        self.loading_check=loading_check
        self.ue_first=ue_first
        self.focus_watch=None
        self.extent = extent
        self.pointer_check=pointer_check
        self.folder = Path(folder)
        self.bus = Bus(timed=True,delivery=timing_check,fixture=marked_fixture)
        self.host = self.pid = None
        self.activated = self.closed = False
        self.staged=staged
        self.revealed=False
        self.placement=None
        self.last_geometry=None
        self.unaligned_since=None
        self.samples = []
        self.start = time.perf_counter()
        self.last = self.start-1
        self.report = dict(extent=list(self.extent),samples=self.samples,requested=False,
                           staged=staged,ue_first=ue_first,loading_check=loading_check,
                           app_active_check=app_active_check,brief_focus_check=brief_focus_check,
                           transition_check=transition_check,geometry=[],placements=[])
        self.last_transition=(0,0)

    def start_host(self):
        self.folder.mkdir(exist_ok=True,parents=True)
        env = {k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
        env['SFC_PAIR_LINK'] = self.bus.name
        args = host_args(self.folder,*self.extent)
        args[1] = '-fullscreen'
        args.append('-vsync')
        if self.ue_first:
            args.append('-SFCPresentFirst')
        if self.loading_check:
            args.append('-SFCPairLoadingCheck')
        if self.brief_focus_check:
            args.append('-SFCPairBriefFocus')
        if self.transition_check:
            args.append('-SFCPairTransition')
        if self.pointer_check:
            args.append('-SFCPointerCheck')
        initial_focus=foreground()
        self.host = child(args,env,self.folder,hidden=self.staged)
        self.report.update(host_pid=self.host.pid,host_args=args,pointer_check=self.pointer_check)
        until = time.perf_counter()+18
        while time.perf_counter()<until and self.host.poll() is None:
            s = self.bus.status()
            if s['error']:
                break
            if s['hostPlaced'] and owned(s['hostWindow'],self.host.pid):
                self.report['first_host'] = bounds(s['hostWindow'])
                if s['hostPlaced'] != 2:
                    raise RuntimeError(f"Borderless fullscreen required. UE mode {s['hostPlaced']}")
                if self.staged and user.IsWindowVisible(s['hostWindow']):
                    user.ShowWindowAsync(s['hostWindow'],0)  # Hide the empty UE window only.
                    time.sleep(.03)
                    continue
                if self.ue_first:
                    h=s['hostWindow']
                    if not user.IsWindowVisible(h):
                        time.sleep(.01)
                        continue
                    # UE must come forward on its own. Only the native peer
                    # can offer back a vacant foreground during startup.
                    before=foreground()
                    self.report['host_focus']=dict(already=before==h,initially_empty=not initial_focus)
                return
            time.sleep(.01)
        raise RuntimeError('The paired host could not start its window')

    def confirm_focus(self):
        """Abort before creating a copied client if Windows did not grant activation."""
        limit=time.perf_counter()+4
        while self.host.poll() is None and time.perf_counter()<limit:
            s=self.bus.status()
            h=s['hostWindow']
            if s['error'] or s['stop']:
                break
            if owned(h,self.host.pid) and foreground()==h and user.IsWindowVisible(h) and not user.IsIconic(h):
                return
            time.sleep(.02)
        self.bus.set('stop',1)
        self.report['startup_failure']='UE did not get foreground. No SFC process started.'
        raise RuntimeError(self.report['startup_failure'])

    def observe_focus(self,s,*,drained=False):
        events=self.focus_watch.count if drained else self.focus_watch.poll()
        self.focus_watch.observe(s,self.report,tick_ms())
        self.report['focus_events']=events
        self.report.setdefault('focus_violations',0)
        if self.brief_focus_check:
            if (self.first_shown_tick is None and not events and s['shown']==1 and
                    s['switchRequest'] in (0,3) and s['hostActive'] and not s['nativeActive']):
                self.first_shown_tick=tick_ms()
            # Windows may deliver the foreground event during poll(), just
            # after the shared page was read. Verify the live phase again.
            if events and not drained:
                s=self.bus.status()
            if granted_event(s,events,self.focus_watch.first_window,
                             self.focus_watch.first_event,self.first_shown_tick):
                self.report['brief_grants']=1
                if not s['nativeActive'] or (s['switchRequest']!=FOCUS_BACK or not self.activated):
                    return True
        if unexpected_focus(s,events):
            self.bus.set('stop',1)
            self.report['focus_violations']=max(events-self.report.get('brief_grants',0),1)
            if self.activated:
                self.report.setdefault('focus_stop',dict(window=self.focus_watch.last_window,
                    tick=self.focus_watch.last_event,source=s['latestShown']))
            else:
                self.report['startup_failure']='SFC took foreground during the UE-first trial'
            return False
        return True

    def observe_brief_focus(self,s,t):
        phase=s['switchRequest']
        if phase in (0,3) or self.activated:
            return
        if self.focus_started is None:
            self.focus_started=t
        duration=round((t-self.focus_started)*1000,3)
        self.report.setdefault('focus_stages_ms',{}).setdefault(str(phase),duration)
        if s['command'] or s['inputEvents'] or s['held']:
            reason='Input was armed during the focus check'
        elif phase==FOCUS_BACK:
            if (self.resume_after is None and self.report.get('brief_grants')==1 and
                    foreground()==s['hostWindow'] and s['hostActive'] and not s['stop']):
                self.resume_after=max(s['nativeEvents'],2)
                self.report['resume_after']=self.resume_after
                self.report['focus_interval_ms']=duration
            return
        elif phase==FOCUS_TIMEOUT or duration>=1000:
            reason='Brief native focus timed out'
        elif phase<0 or s['stop'] or s['error']:
            reason='Brief native focus interrupted or denied'
        else:
            return
        self.report['focus_interval_ms']=duration
        self.report['startup_failure']=reason
        self.bus.set('stop',1)

    def bind(self,pid):
        if self.pid or not self.host or self.host.poll() is not None:
            raise RuntimeError('Host unavailable or already paired')
        self.pid = pid
        self.report['native_pid'] = pid
        self.bus.bind(pid,self.host.pid,flags=PRESENT_GAME|TRACE|(UE_FIRST if self.ue_first else 0))
        if self.ue_first:
            self.focus_watch=NativeFocus(pid)
            end=time.perf_counter()+5
            while time.perf_counter()<end and self.host.poll() is None:
                s=self.bus.status()
                h=s['hostWindow']
                host=bounds(h)
                if may_start(s,self.extent,foreground(),host,owned(h,self.host.pid) and user.IsWindowVisible(h)):
                    self.report['start']=dict(seconds=round(time.perf_counter()-self.start,5),
                                              host=host,state=s)
                    self.focus_watch.release_tick=tick_ms()
                    self.bus.set('startPermit',1)
                    return
                if s['error'] or s['stop']:
                    break
                time.sleep(.01)
            self.bus.set('stop',1)
            raise RuntimeError('UE startup cancelled before releasing SFC. Check the primary display and focus.')

    def verified(self,s):
        return (owned(s['nativeWindow'],self.pid) and self.host and self.host.poll() is None
                and owned(s['hostWindow'],self.host.pid))

    def restore_window(self):
        if not self.placement:
            return
        item=self.placement
        self.placement=None
        hwnd=item['window']
        if not owned(hwnd,self.pid):
            item['restore']='native closed'
            return
        if not can_restore(bounds(hwnd),item['applied']):
            item['restore']='placement changed independently'
            return
        original=item['prior']
        if place(hwnd,self.pid,original['screen'][:2]):
            until=time.perf_counter()+.25
            while time.perf_counter()<until and owned(hwnd,self.pid):
                if bounds(hwnd)==original:
                    item['restore']='verified'
                    return
                time.sleep(.005)
        item['restore']='unconfirmed'

    def observe_windows(self,s,t):
        if not self.verified(s):
            return
        h,n=s['hostWindow'],s['nativeWindow']
        fg=foreground()
        if self.ue_first and s.get('shellState')==1 and 'task_switch' not in self.report:
            # Check the effective styles independently of the producer receipt.
            tool,app=0x80,0x40000
            self.report['task_switch']=dict(
                native_excluded=user.GetWindowLongW(n,-20)&(tool|app)==tool,
                ue_available=bool(user.IsWindowVisible(h) and not user.GetWindowLongW(h,-20)&tool))
        host,native=bounds(h),bounds(n)
        state=dict(host=host,native=native,focus='ue' if fg==h else 'sfc' if fg==n else 'other')
        if self.last_geometry!=state and len(self.report['geometry'])<128:
            self.report['geometry'].append(dict(state,seconds=round(t-self.start,5),source=s['latestShown']))
            self.last_geometry=state
        if fg!=h:
            self.unaligned_since=None
            if self.placement:
                self.restore_window()
            return
        if (not self.activated and not self.ue_first) or s['stop'] or s['error']:
            return
        if self.placement:
            if can_restore(native,self.placement['applied']):
                self.placement['verified']=True
                return
            if not self.ue_first:
                return
            action=border_reset(self.placement,n,native,self.report.get('border_retries',0))
            if not action:
                return
            self.placement['restore']='native reset'
            self.placement=None
            if action=='stop':
                self.report['startup_failure']='Repeated SFC window movement. Returning to native control.'
                self.bus.set('stop',1)
                return
            self.report['border_retries']=1
        xy=alignment(host,native)
        if (xy is not None and tuple(native['client'])==self.extent and len(self.report['placements'])<16
                and foreground()==h and owned(h,self.host.pid) and bounds(n)==native):
            entry=dict(window=n,prior=native,applied=moved_rect(native,xy),seconds=round(t-self.start,5),
                       verified=False,restore=None)
            if place(n,self.pid,xy):
                self.placement=entry
            else:
                entry['restore']='request failed'
            self.report['placements'].append(entry)

    def poll(self,auto=False,tactical=False):
        t = time.perf_counter()
        s = self.bus.status()
        if self.transition_check:
            key=(s['transitionCount'],s['transitionPhase'])
            if key!=self.last_transition:
                self.last_transition=key
                events=self.report.setdefault('transition_events',[])
                if len(events)<128:
                    events.append(dict(seconds=round(t-self.start,5),source=s['latestShown'],
                        routed=s['inputEvents'],held=s['held'],ready=s['controlReady'],
                        host_active=s['hostActive'],**{k:v for k,v in s.items() if k.startswith('transition')}))
        if self.focus_watch:
            if not self.observe_focus(s):
                return self.bus.status()
            if self.brief_focus_check:
                self.observe_brief_focus(s,t)
                if self.report.get('startup_failure'):
                    return self.bus.status()
            if (not self.activated and t-self.start>STARTUP_SECONDS and not s['error'] and not s['stop']):
                self.report['startup_timeout_s']=round(t-self.start,5)
                if self.loading_check and s['nativeEvents']==s['shown']==1:
                    self.report['startup_failure']='No second game image within the startup window. Input stayed off.'
                else:
                    self.report['startup_failure']='No aligned playable game image before the startup timeout'
                self.bus.set('stop',1)
                return self.bus.status()
        if t-self.last >= .05:
            if len(self.samples)<6000:
                self.samples.append([round(t-self.start,5), s['latestSource'],s['latestShown'],s['published'],
                                     s['shown'],s['outputs'],s['busy'],s['repeats'],s['nativeActive'],
                                     s['hostActive'],s['nativeOccluded'],s['inputEvents'],s['error']])
            self.last=t
            if s['nativeWindow'] and s['hostWindow']:
                self.observe_windows(s,t)
                if self.ue_first and self.activated and foreground()==s['hostWindow']:
                    if s['controlReady'] or waiting_for_images(s,self.transition_check):
                        self.unaligned_since=None
                    elif self.unaligned_since is None:
                        self.unaligned_since=t
                    elif t-self.unaligned_since>1 and not s['stop'] and not s['error']:
                        self.report['startup_failure']='Native coordinates did not realign. Returning to SFC.'
                        self.bus.set('stop',1)
                    if self.bus.status()['stop']:
                        return self.bus.status()
        if s['error'] or s['stop'] or self.host.poll() is not None:
            return s
        if not self.activated and ready(s,self.extent) and self.verified(s):
            fg = foreground()
            if self.ue_first:
                host,native=bounds(s['hostWindow']),bounds(s['nativeWindow'])
                if controls_ready(s,self.extent,fg,host,native,resume_after=self.resume_after):
                    self.report['pre_switch']=dict(state=s,host=host,native=native)
                    self.report['requested']=self.activated=True
                    self.bus.set('command',1)
                return s
            if self.staged and not self.revealed:
                why=handoff_reason(s,tactical)
                if not why or not auto or not activation(s,self.extent,fg):
                    return s
                self.report['reveal']=dict(reason=why,seconds=round(t-self.start,5),source=s['latestShown'],
                                           previously_hidden=not bool(user.IsWindowVisible(s['hostWindow'])))
                self.revealed=True
                user.ShowWindowAsync(s['hostWindow'],8)  # SW_SHOWNA. Producer grants focus once.
                return s
            if not user.IsWindowVisible(s['hostWindow']):
                return s
            if fg == s['hostWindow'] or (auto and activation(s,self.extent,fg)):
                self.report['pre_switch'] = dict(state=s,host=bounds(s['hostWindow']),native=bounds(s['nativeWindow']))
                self.report['requested']=True
                self.activated=True
                self.bus.set('command',1)
        return s

    def finish(self):
        if self.closed:
            return self.report
        self.closed=True
        try:
            if self.focus_watch:
                self.focus_watch.close()
                self.observe_focus(self.bus.status(),drained=True)
            s = self.bus.status()
            self.report['before_stop']=s
            self.bus.set('stop',1)
            self.restore_window()
            # Never hide or destroy the native window. When the host is active,
            # cooperate in a single return to our own verified producer only.
            if recovery(s,foreground(),self.verified(s)):
                if user.IsIconic(s['nativeWindow']):
                    user.ShowWindowAsync(s['nativeWindow'],9)
                user.SetForegroundWindow(s['nativeWindow'])
            self.report['host_exit']=close_owned([self.host])[0] if self.host else None
            self.report['final']=self.bus.status()
            if self.transition_check and self.pid and self.host:
                from pairing_timing import read_window_stop
                try:
                    observed=read_window_stop(self.folder,self.bus.token,self.pid,self.host.pid,self.report['final'])
                    if observed:
                        self.report['window_stop']=observed
                except (OSError,ValueError) as exc:
                    self.report['window_stop_error']=str(exc)
            self.report['timing']=self.bus.timing(self.folder,self.report['final'])
            if self.bus.delivery_report is not None:
                self.report['delivery']=self.bus.delivery_report
            self.report['sample_fields']='seconds source shown_source published shown outputs busy repeats native_focus host_focus native_hidden input_events error'.split()
            return self.report
        finally:
            self.bus.close()
