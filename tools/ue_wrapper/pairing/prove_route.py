"""Load the exact survey binary via the existing hidden, supervised fixture route."""
from contextlib import ExitStack, closing
from datetime import datetime, timezone
import os
import shutil
import subprocess as sp
import time

import paired_game as b
from layer_survey import Survey
import stage_layers as build
import layer_receipt
from stage_present import FULL, FULL_SHA, sha
from pin_baseline import ROOT, freeze
from native_control import check_native
from return_channel import Channel, valid_name
from source_service import source_environment
from ue_play import Receiver, initialize, multi_scene, initialize_native


def launch(folder,stack,program,args,env,name):
    log=stack.enter_context((folder/name).open('xb'))
    child=sp.Popen([str(program),*args],cwd=folder,stdout=log,stderr=sp.STDOUT,
                   stdin=sp.DEVNULL,env=env,creationflags=sp.CREATE_NO_WINDOW)
    def stop():
        if child.poll() is None:
            try:
                child.wait(timeout=2)
            except sp.TimeoutExpired:
                child.kill()
                child.wait(timeout=10)
    stack.callback(stop)
    return child


def wait_for(child,read,path):
    until=time.monotonic()+15
    while time.monotonic()<until:
        if result:=read():
            return result
        if child.poll() is not None:
            break
        time.sleep(.005)
    raise RuntimeError(f'Missing supervisor handshake in {path}. Exit {child.poll()}')


def check(folder,*,files=build,monitor_type=Survey,frames=6,accepted=5):
    program=folder/files.EXE.name
    module=folder/files.ADDON.name
    if sha(FULL)!=FULL_SHA:
        raise ValueError('Wrong full-support fixture runtime')
    for src,out in ((files.EXE,program),(files.ADDON,module),(FULL,folder/'dxgi.dll')):
        shutil.copyfile(src,out)
        if sha(src)!=sha(out):
            raise ValueError('Incorrect fixture copy')
    (folder/'ReShade.ini').write_text('[GENERAL]\nNoDebugInfo=1\nNoReloadOnInit=1\n[ADDON]\nAddonPath=.\\\n',encoding='ascii')
    with ExitStack() as stack:
        clean={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
        host=launch(folder,stack,b.BIN/'return_host.exe',['--observe-only'],clean,'host.log')
        log=folder/'host.log'
        name=wait_for(host,lambda:next((x[8:] for x in log.read_text(errors='replace').splitlines()
                                        if x.startswith('SESSION ') and valid_name(x[8:])),None),log)
        channel=stack.enter_context(closing(Channel(name)))
        stack.callback(channel.set,'stop',1)
        receiver=stack.enter_context(closing(Receiver(retain_assets=False)))
        initialize(receiver.channel,persistent=True)
        multi_scene.initialize(receiver.channel)
        initialize_native(receiver.channel,observe_effects=True)
        env=source_environment(clean,name,receiver.name,program)
        check_native(env)
        monitor=stack.enter_context(closing(monitor_type()))
        control=stack.enter_context(closing(b.Bus(timed=True)))
        env.update(SFC_PAIR_LINK=control.name,SFC_PAIR_LAYER_BUS=monitor.name)
        child=launch(folder,stack,b.BIN/'return_launcher.exe',
                     ['--fixture',str(program),str(module),sha(program).upper(),sha(module).upper()],env,'launcher.log')
        pid=wait_for(child,lambda:channel.state.gamePid,folder/'launcher.log')
        control.bind(pid,os.getpid(),flags=10)
        code=child.wait(timeout=35)
        transcript=(folder/'launcher.log').read_text(errors='replace')
        if (code or f'VERIFIED_CHILD pid={pid} suspended_path_match=1 disk_sha_match=1' not in transcript
                or 'CHILD_EXIT code=0' not in transcript or 'SFC_LAYER_FIXTURE_PASS' not in transcript
                or not channel.state.startupVerified or not channel.state.startupRestored or channel.state.error):
            raise RuntimeError(f'Hidden fixture failed. Exit {code}, log {transcript[-640:]}')
        result=monitor.collect(folder,pid,[],fixture=True)
        status=control.status()
        freeze(folder/'observation.json',dict(route=result,presentation=status))
        if (result['records']!=frames or result['paired_route']!=accepted or result['complete_to_buffer']!=accepted
                or result['discarded'] or result['other_thread_events'] or status['nativeEvents']!=frames+1
                or status['error'] or status['shown'] or status['inputEvents']):
            raise ValueError(f'Incomplete Present probe {result}, {status["nativeEvents"]} native frames')
        channel.set('stop',1)
        if host.wait(timeout=5):
            raise ValueError('Observer host did not shut down normally')
        return result


def main():
    folder=ROOT/'artifacts/remix-runtime/runs'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f-layer-fixture')
    folder.mkdir()
    print(folder,flush=True)
    # Re-verify both independent proof files and the current source pins.
    available=sorted(p.parent.name for p in build.LAB.glob('translated-*/scenes.bin.gz')
                     if (p.parent/'result.json').is_file())
    if not available:
        raise ValueError('Run verify_translated.ps1 first')
    result=check(folder)
    layer_receipt.record(available[-1],folder.name)
    layer_receipt.verify()
    print('Hidden layer probe passed',result['complete_to_buffer'],'of',result['records'],
          'including one rejected path and two distinct scene exceptions')


if __name__=='__main__':
    main()
