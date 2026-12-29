"""Exercise a staged UE launcher, including recovery, entirely in a disposable copy."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from stage_ue_player import ROOT, UE_ROLES, digest, packaged, verify, fresh_destination, stage as build_stage
from dataclasses import replace


# This harness is supplied only on stdin by the developer. It never enters the package.
INTERRUPT = """
import runpy,sys
from pathlib import Path
boot=runpy.run_path(sys.argv[1])
ctx=boot['ctx']
assert ctx.package_root.parent==Path(sys.argv[2]).resolve()
assert ctx.game_root.name=='Game Ω é'
assert not boot['game_running']()
boot['ensure_local']()
manifest=boot['verify'](ctx)
boot['working_dirs']()
from ue_play import Player
from coordinator import critical_hashes
from graphics_transaction import digest, FULL_SHA
from session_recording import mark
from curved_layout import root
assert root()==ctx.data_root/'curved-layouts'
player=Player(manifest)
player.work=ctx.data_root/'runs/fixture-in-game'
player.work.mkdir()
player.rollback=player.work/'dxgi-original.rollback'
mark(player.work,'off')
player.metadata=dict(probe='UE-COHORT-REPLACEMENT-001',full_support_qualification=player.q,
    copied_critical_before=critical_hashes(ctx.game_root),reshade_config_isolated=True,
    tester_config_owned=True)
player.streams=[]
player.exit_monitor=player.channel=None
player.host_exe=ctx.artifact('remix-runtime/return-bin/return_host.exe')
player._start_host()
try:
    player._wait_host()
    assert player.host.poll() is None and player.session
    player._prepare_game()
finally:
    if player.channel:
        player.channel.set('stop',1)
        player.channel.close()
    try:
        player.host.wait(timeout=8)
    finally:
        if player.host.poll() is None:
            player.host.terminate()
            player.host.wait(timeout=5)
        for stream in player.streams:
            stream.close()
assert player.host.returncode==0
try:
    # Feed a synthetic graphics-ready row. Check the actual files required
    # after the readiness barrier, without a game or any controller launch.
    from types import SimpleNamespace
    player.pid=12345
    player.exit_monitor=None
    player.channel=SimpleNamespace(snapshot=lambda:dict(gamePid=player.pid,error=0,ready=1,
                                                       startupVerified=1,startupRestored=1))
    player.launcher=SimpleNamespace(poll=lambda:None)
    player._await_device()
    player._configure_controller()
    assert set(player.metadata['gate_build_hashes'])=={player.gate.name,player.controller_exe.name}
    assert player.gate==player.component_path and player.gate.is_file()
    assert 'MaxSeconds=0' in player.config.read_text(encoding='utf-16')
    assert player.receiver.break_models and player.env['SFC_DAMAGE_TEXTURES']=='1'
    assert player.env['SFC_NATIVE_INSERTION_GATE']=='1' and player.env['SFC_PLAY_SESSION']=='1'
    assert Path(player.env['RESHADE_BASE_PATH_OVERRIDE']).is_relative_to(player.work)
    assert all(Path(path).resolve().is_relative_to(ctx.package_root) for path in sys.path if path)
finally:
    player.receiver.close()
player._install_proxy()
assert digest(ctx.game_root/'dxgi.dll')==FULL_SHA and player.rollback.exists()
print('Private graphics transaction left pending without starting SFC')
"""


def check_inputs(stage,game):
    context = packaged(stage)
    manifest = verify(replace(context,game_root=game,accepted_root=game))
    if any((stage/name).exists() for name in ('data','appearance','mods')):
        raise ValueError('Use a clean package before first launch')
    if any(x.startswith('code/') and not x.endswith(('.pyc','.json')) for x in manifest['files']):
        raise ValueError('Project source or unexpected code in stage')
    for name in manifest['files']:
        item=stage/name
        if item.name=='direct_url.json' or item.suffix.lower() in {'.pdb','.cmd','.bat','.ps1','.mod','.brk'}:
            raise ValueError('Unexpected developer or game file '+name)
        if item.suffix.lower() in {'.json','.ini','.pyc','.md','.toml'}:
            content=item.read_bytes().lower()
            for token in (str(ROOT),ROOT.as_posix(),str(Path.home()),'codex-runtimes'):
                if token.encode().lower() in content:
                    raise ValueError('Embedded build location '+name)
    if not stage.is_relative_to(ROOT/'artifacts'):
        raise ValueError('Stage outside project artifacts')


def check(stage,game,build=None,engine=None):
    # Building inside our temporary tree avoids a second complete player copy.
    # Only promote the clean, reverified immutable package on success.
    if build:
        if not engine:
            raise ValueError('Specify the local engine root for notices')
        fresh_destination(stage)
        stage.parent.mkdir(parents=True,exist_ok=True)
    else:
        check_inputs(stage,game)
        from evidence_storage import require_ue_space
        require_ue_space(ROOT/'artifacts')
    with tempfile.TemporaryDirectory(prefix='ue-test-',dir=stage.parent) as tmp:
        copy=Path(tmp)/'Game Ω é'
        copy.mkdir()
        for name in ('StarFleetOP.exe','DDraw.dll','D3DImm.dll','dxgi.dll','sfc.ini','dgVoodoo.conf','ReShade.ini'):
            if name!='ReShade.ini' or (game/name).exists():
                shutil.copyfile(game/name,copy/name)
        def hashes():
            return {f.name:digest(f) for f in copy.iterdir() if f.is_file()}
        before=hashes()
        addon=copy/'SFCUE'
        if build:
            build_stage(addon,build,engine,game)
            check_inputs(addon,game)
        else:
            shutil.copytree(stage,addon)
        original=digest(addon/'package.json')
        app=addon/UE_ROLES['launcher']
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(('SFC_','PYTHON','UE_'))}
        env.update(PATH=os.pathsep.join([str(Path(os.environ['SystemRoot'])/'System32'),os.environ['SystemRoot']]),
                   PYTHONHOME=str(copy/'no-such-runtime'),PYTHONPATH=str(copy/'no-modules'))
        def run(*args,expected=0,code=None):
            p=subprocess.run(args,input=code,text=True,cwd=tmp,env=env,capture_output=True,
                             encoding='utf-8',errors='replace',timeout=50,creationflags=subprocess.CREATE_NO_WINDOW)
            if p.returncode!=expected:
                raise RuntimeError(f'{Path(args[0]).name} returned {p.returncode}, expected {expected}. '
                                   +p.stdout[-400:]+p.stderr[-900:])
            return p.stdout
        run(app,'--check')
        missing=addon/UE_ROLES['mesh_checksum']
        held=Path(tmp)/'held.dll'
        missing.rename(held)
        try:
            run(app,'--check',expected=1)
        finally:
            held.rename(missing)
        pristine=missing.read_bytes()
        try:
            with missing.open('ab') as stream:
                stream.write(b'!')
            run(app,'--check',expected=1)
        finally:
            missing.write_bytes(pristine)
        run(app,'--check')
        if before!=hashes() or any((addon/name).exists() for name in ('data','appearance','mods')):
            raise ValueError('Read-only check wrote files')
        run(addon/UE_ROLES['python'],'-I','-B','-X','utf8','-',addon/UE_ROLES['entry'],copy,code=INTERRUPT)
        if hashes()['dxgi.dll']==before['dxgi.dll']:
            raise ValueError('Interruption missing')
        run(app,'--restore')
        run(app,'--restore')
        run(app,'--check')
        if before!=hashes() or list((addon/'data/runs').iterdir()) or (addon/'data/troubleshooting').exists():
            raise ValueError('Failed restoration or retained recording')
        if build:
            # Only these files may remain in the brand new temporary copy.
            (addon/'data/graphics-setup.lock').unlink()
            for name in ('data/runs','data/tmp','data'):
                (addon/name).rmdir()
            check_inputs(addon,game)
            if digest(addon/'package.json')!=original or addon.resolve()!=Path(tmp)/'Game Ω é'/'SFCUE':
                raise ValueError('Unexpected staged identity')
            addon.rename(fresh_destination(stage))
        print(json.dumps(dict(check=True,missing_rejected=True,tampered_rejected=True,read_only=True,
                              host=True,controller_config=True,recovery=True,retry=True,game_files=len(before),game_started=False,
                              retained_runs=0,developer_path=False)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--game',type=Path,required=True)
    parser.add_argument('--build',type=Path,help='Build from this cache and keep only the verified clean package')
    parser.add_argument('--engine',type=Path)
    args=parser.parse_args()
    check(args.stage.absolute(),args.game.resolve(),args.build,args.engine)
