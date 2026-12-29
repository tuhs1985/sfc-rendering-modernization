"""Installed SFCUE entry. No checkouts, asset building or installation during play."""
import argparse
import json
import os
from pathlib import Path
import runpy
import sys

CODE=Path(__file__).resolve().parents[2]
ROOT=CODE.parent
for folder in ('src/launcher','src/runtime','src/assets','src/transport','src/rendering',
               'src/rendering/ue','src/session','tools/ue_wrapper','tools/remix_runtime',
               'tools/d3d9_proof','tools/m1_component'):
    sys.path.insert(0,str(CODE/folder))
for name in list(os.environ):
    if name.startswith('SFC_'):
        del os.environ[name]
os.environ.update(SFC_RELEASE_ROOT=str(ROOT),SFC_RELEASE_RECORDING='off',SFC_UE_PLAYER='1')
from runtime_context import CONTEXT as ctx
from release_manifest import contained,verify,verify_game_profile
from release_manifest import launch_lock,check_native_launcher
from windows_processes import game_running


def ensure_local():
    if (ROOT.name!='SFCUE' or ctx.code_root!=CODE or Path(sys.executable).resolve()!=ctx.python
            or not sys.flags.isolated or not sys.dont_write_bytecode):
        raise ValueError('Start SFCUE-Configure.exe from the extracted SFCUE folder.')
    for name in ('data','mods','appearance','appearance/profiles','appearance/launch-snapshots',
                 'data/runs','data/tmp','data/curved-layouts','data/enhancements'):
        contained(ROOT,name)


def working_dirs():
    for name in ('data/runs','data/tmp'):
        contained(ROOT,name).mkdir(parents=True,exist_ok=True)
    os.environ.update(TEMP=str(ROOT/'data/tmp'),TMP=str(ROOT/'data/tmp'))


def prepare(action,options):
    # Only these options are valid in a packaged build. Never accept another
    # game or output root from settings, the command line or a mod.
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--scope',choices=['pair','roster'])
    parser.add_argument('--profile',type=Path)
    parser.add_argument('--mod',action='append',default=[])
    parser.add_argument('--pack',type=Path)
    parser.add_argument('--variants',type=int,choices=(1,2,3,4))
    args=parser.parse_args(options)
    if args.profile and args.profile.resolve().parent!=ROOT/'appearance/profiles':
        raise ValueError('Choose a profile saved in this add-on.')
    if action!='estimate' and action!='status':
        working_dirs()
    sys.argv=['prepare_enhancements',action,*options,'--game',str(ctx.game_root),'--wrapper',str(ROOT)]
    runpy.run_module('prepare_enhancements',run_name='__main__')


def main():
    ensure_local()
    manifest=verify(ctx)
    action=sys.argv[1] if len(sys.argv)>1 else 'check'
    if action in ('estimate','prepare','rollback','disable','status'):
        return prepare(action,sys.argv[2:])
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('action',nargs='?',default='check',choices=('check','play','restore'))
    p.add_argument('--profile',type=Path)
    p.add_argument('--live')
    args=p.parse_args()
    from session_recovery import recover_pending
    from session_recording import finish
    if args.action=='check':
        verify_game_profile(ctx,manifest)
        check_native_launcher(ctx,manifest)
        from ue_play import Player
        from mesh_checksum import _load
        from source_service import supports_image_pack
        from appearance_profile import load
        from prepared_materials import open_selected
        from scene_definition import DefinitionPublisher
        import library_layout,card_placement
        player=Player(manifest)
        _load()
        if not supports_image_pack(player.ue_exe):
            raise ValueError('UE image pack support is missing.')
        if args.profile:
            load(args.profile)
        selection=open_selected(ROOT)
        print(json.dumps(dict(state='ready',generation=selection.snapshot.key if selection else None,
            version=manifest['version'],recording=False,game_started=False)))
        return
    if game_running():
        raise ValueError('Exit SFC normally first.')
    with launch_lock(ctx):
        if game_running():
            raise ValueError('Exit SFC normally first.')
        recovered=recover_pending(game_running)
        finish(ctx,game_running)
        if args.action=='restore':
            print(json.dumps(dict(state='restored',session=recovered)))
            return
        verify_game_profile(ctx,manifest)
        check_native_launcher(ctx,manifest)
        if not args.profile or args.profile.resolve().parent!=ROOT/'appearance/launch-snapshots':
            raise ValueError('Run the game from the launcher.')
        from appearance_profile import load,live_channel
        load(args.profile)
        os.environ['SFC_UE_APPEARANCE_PROFILE']=str(args.profile.resolve())
        if args.live:
            os.environ['SFC_UE_APPEARANCE_LIVE']=args.live
            live_channel(os.environ)
        working_dirs()
        from ue_play import Player
        try:
            Player(manifest).run()
        finally:
            finish(ctx,game_running)


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        print(json.dumps(dict(state='failed',reason=str(exc)[:500])),flush=True)
        sys.exit(1)
