"""Reproduce both isolated probes. Never start the game or stage a live layout."""
import argparse
from pathlib import Path
import os
import shutil
import subprocess
import sys

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
STAGE = ROOT/'artifacts/ue-foundation/atlas-proof/isolated'


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True, env=dict(os.environ, OPENBLAS_NUM_THREADS='1'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine', type=Path, required=True, help='UE 5.8 installation directory')
    parser.add_argument('--game', type=Path, required=True)
    parser.add_argument('--profile', type=Path, required=True)
    parser.add_argument('--mesh-only',action='store_true',help='Reuse an existing lookup fixture')
    parser.add_argument('--fleet',action='store_true',help='Include isolated 1080p repeated-hull trials')
    parser.add_argument('--cards',action='store_true',help='Run the isolated FCA damage card trials')
    parser.add_argument('--pack',type=Path,help='Optional custom card for --cards')
    args=parser.parse_args()
    if args.pack and not args.cards:
        parser.error('--pack requires --cards')
    engine=args.engine.resolve()/'Engine'
    import json
    version=json.loads((engine/'Build/Build.version').read_bytes())
    if (version['MajorVersion'],version['MinorVersion'])!=(5,8):
        raise ValueError('This proof targets UE 5.8')
    project=STAGE/'AtlasProof.uproject'
    shutil.copytree(TOOLS/'atlas_proof',STAGE,dirs_exist_ok=True)
    run(engine/'Build/BatchFiles/Build.bat','AtlasProofEditor','Win64','Development',
        '-Project='+str(project),'-WaitMutex','-NoHotReloadFromIDE','-MaxParallelActions=4','-NoUBTMakefiles')
    game,profile=args.game.resolve(),args.profile.resolve()
    editor=(engine/'Binaries/Win64/UnrealEditor-Cmd.exe',project,'-run=DamageAtlas',
            '-AllowCommandletRendering','-unattended','-nop4','-nosound','-NoSplash',
            '-NoAssetRegistryCache','-NoCrashDialog','-d3d12','-stdout')
    if not args.mesh_only:
        run(sys.executable,TOOLS/'atlas_probe.py','--game',game,'--profile',profile)
        run(sys.executable,TOOLS/'atlas_lookup.py',game,profile)
        run(*editor)
        run(sys.executable,TOOLS/'check_atlas_probe.py')
        run(*editor,'-LookupOnly')
        run(sys.executable,TOOLS/'atlas_lookup.py','--check')
    run(sys.executable,TOOLS/'atlas_mesh.py',game)
    run(*editor,'-ScarMesh')
    run(sys.executable,TOOLS/'atlas_mesh.py','--check')
    if args.cards:
        probe=TOOLS/'atlas_cards.py'
        pack_args=['--pack',args.pack.resolve()] if args.pack else []
        run(sys.executable,probe,'--game',game,'--profile',profile,*pack_args)
        run(*editor,'-CardLookupOnly')
        run(sys.executable,probe,'--check')
    if args.fleet:
        probe=TOOLS/'atlas_fleet.py'
        for flags in ([],['--reverse'],['--shift']):
            run(sys.executable,probe,*flags)
            run(*editor,'-FleetBench')
            run(sys.executable,probe,'--check')
        run(sys.executable,probe,'--summary')


if __name__=='__main__':
    main()
