"""Build an internal SFCUE directory. Never run the game or package a game copy."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for folder in (HERE, ROOT/'src/runtime', ROOT/'tools/remix_runtime'):
    sys.path.insert(0, str(folder))
import prepare_python
from release_manifest import (UE_SCHEMA, UE_VERSION, UE_ROLES, MANIFEST, digest, verify)
from dataclasses import replace
from runtime_context import CLIENT_SHA256, packaged, relative_name
from game_profile import signature

GRAPHICS = {
    'DDraw.dll':'62F1E1B2AC5196F4A74B35B898BA8644322F976026324E2F767A4096BFB58748',
    'D3DImm.dll':'F51507ACBB1C5510AB72881EEFDE5E4DFE6376667546E86DDCF62E6A9EE4923F',
    'dxgi.dll':'E35E4E2E47F4765F0799CB54C88E5ADE49B50CD7895C137B9D557F263344CAB7',
}
ART = Path('art/damage/Progressive-01')
ENGINE_NOTICES = (
    'LastResortFont_License.txt', 'AgilitySDK_v1.618.5.license', 'Freetype2.14.1_License.TXT',
    'libOgg_v1.3.5.LICENSE.txt', 'libvorbis_v1.3.7.LICENSE.txt', 'oneTBB_LICENSE.txt',
    'Aftermath_NVAPI_License.txt',
    'NVIDIA Aftermath SDK_v2025.5.0.251114 (a5c10ac5-23d6-4a87-9630-a522f9e02023).license',
)


def validate(doc):
    if doc.get('schema') != 'sfc.ue.production-modules.v1':
        raise ValueError('Unknown player input list')
    for group in ('modules','renderer','art'):
        entries = doc[group]
        if not entries or len(set(s.casefold() for s in entries)) != len(entries):
            raise ValueError('Missing or duplicate '+group)
        for name in entries:
            p = relative_name(name)
            if any(part.rstrip(' .').casefold() in {'gameplay_mcp','ue-gameplay-mcp'} for part in p.parts):
                raise ValueError('Development-only gameplay MCP input: '+name)
            if group=='modules':
                ok = (p.suffix=='.py' and p.parts[0] in ('src','tools')
                      and not p.stem.startswith(('check_','qualify_','benchmark_','test_','development_'))
                      and 'diagnostics' not in name and 'fixture' not in name)
            elif group=='renderer':
                ok = (name=='NOTICES.txt' or (p.parts[0] in ('Engine','SFCUEWrapper')
                      and p.suffix in ('.exe','.dll','.ini','.bin','.cur','.tps','.ttf','.ucas','.utoc','.pak')))
            else:
                ok = (name in ('pack.json','relief.json') or
                      re.fullmatch(r'(light|medium|heavy)-(color|emissive|height|normal-dx|roughness)\.png',name))
            if not ok:
                raise ValueError('Not a player input: '+name)
    return doc


def allowlist():
    return validate(json.loads((HERE/'ue_modules.json').read_bytes()))


def fresh_destination(path):
    path = Path(path).absolute()
    if path.name!='SFCUE' or path.exists() or path.resolve()!=path:
        raise ValueError('Choose a new empty staging destination ending in SFCUE')
    path.resolve().relative_to(ROOT/'artifacts')
    return path


def compile_modules(exe, dest, modules):
    # Use the target interpreter and neutral filenames. No checkout source paths in tracebacks.
    script = """
import json,py_compile,sys
from pathlib import Path
root,code=map(Path,sys.argv[1:])
for name in json.load(sys.stdin):
    py_compile.compile(str(root/name),cfile=str((code/name).with_suffix('.pyc')),
        dfile=name,doraise=True,invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
"""
    subprocess.run([exe,'-I','-B','-X','utf8','-c',script,ROOT,dest/'code'],
                   input=json.dumps(modules).encode(),check=True)


def qualify():
    sys.path.insert(0, str(ROOT/'tools/ue_wrapper'))
    from run_source_session import package
    from component_qualification import require_qualification
    from qualify_native_gate import require_native_qualification, require_cohort_qualification
    require_qualification()
    for replacement in (True,False):
        require_native_qualification(replacement)
        require_cohort_qualification(replacement)
    shipping = ROOT/'artifacts/ue-foundation/Shipping/package/Windows'
    if package().resolve()!=shipping/UE_ROLES['renderer'].removeprefix('runtime/ue/'):
        raise ValueError('Unexpected Shipping renderer')
    return shipping


def make_python(build):
    source = build/'python'
    dependencies = json.loads((HERE/'ue-python-dependencies.json').read_bytes())
    if not source.exists():
        prepare_python.prepare(source)
    receipt = json.loads((build/'python-receipt.json').read_bytes())
    if (receipt['lock_sha256']!=digest(prepare_python.LOCK) or not receipt['downloaded_from_upstream']
            or receipt['copied_codex_runtime'] or Path(receipt['runtime']['prefix'])!=source):
        raise ValueError('Create a fresh upstream Python build directory')
    for entry in dependencies['wheels']:
        wheel = prepare_python.obtain(entry, ROOT/'artifacts/alpha/dependencies')
        subprocess.run([source/'python.exe','-I','-B','-m','pip','install','--disable-pip-version-check',
                        '--no-deps','--no-index',wheel],check=True)
    subprocess.run([source/'python.exe','-I','-B','-c',
        "import sys,shapely,numpy,PIL;assert (sys.version_info[:3],numpy.__version__,PIL.__version__,"
        "shapely.__version__)==((3,12,14),'2.3.5','12.3.0','2.1.2')"],check=True)
    return source


def copy(source, dest):
    if source.is_symlink() or not source.is_file() or dest.exists():
        raise ValueError(f'Missing, linked or colliding player input {source}')
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source,dest)


def notices(dest, engine):
    folder = dest/'notices'
    for name in ('Detours', 'ReShade', 'xxHash','CPython','NumPy','Pillow'):
        path = ROOT/'artifacts/alpha/notices'/(name+'-LICENSE.txt')
        copy(path,folder/path.name)
    for name in ENGINE_NOTICES:
        copy(engine/'Engine/Source/ThirdParty/Licenses'/name, folder/name)
    for name in ('python-dependencies.json','ue-python-dependencies.json'):
        copy(HERE/name,folder/name)
    (dest/UE_ROLES['third_party_notices']).write_text(
        '# SFCUE private staging build\n\nFor internal verification only. Public redistribution review is open.\n\n'
        'See LICENSE for project code. See notices/ for component licenses and dependency pins. '
        'The Unreal Engine Shipping build retains runtime/ue/NOTICES.txt and is subject to Epic terms. '
        'Python package notices remain under python/Lib/site-packages, including Shapely and GEOS. '
        'The user supplies the licensed game copy and its supported graphics stack.\n',encoding='utf-8')

def stage(dest, build, engine, game):
    dest = fresh_destination(dest)
    build = Path(build).resolve()
    build.relative_to(ROOT/'artifacts')
    if build.is_relative_to(dest):
        raise ValueError('Use a separate build cache')
    from evidence_storage import require_ue_space
    require_ue_space(ROOT/'artifacts')
    doc = allowlist()
    shipping = qualify()
    if (digest(game/'StarFleetOP.exe').upper()!=CLIENT_SHA256 or
            any(digest(game/name).upper()!=expected for name,expected in GRAPHICS.items())):
        raise ValueError('Use a supported reference copy')
    dimensions = signature((game/'sfc.ini').read_bytes(),(game/'dgVoodoo.conf').read_bytes())
    runtime = make_python(build)
    launcher = build/'SFCUE-Configure.exe'
    subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',
                    ROOT/'tools/ue_wrapper/build_appearance_window.ps1','-Player','-OutputPath',launcher],check=True)
    subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',
                    ROOT/'tools/remix_runtime/build_tuning_launcher.ps1','-PlayerOutputDirectory',build],check=True)
    dest.mkdir(parents=True)
    copy(build/'return_launcher.exe',dest/UE_ROLES['return_launcher'])
    copy(launcher,dest/UE_ROLES['launcher'])
    copy(ROOT/'LICENSE',dest/'LICENSE')
    copy(ROOT/'src/rendering/ue/appearance-controls.json',dest/UE_ROLES['controls'])
    copy(ROOT/'tools/remix_runtime/config/asset-preparation.toml',dest/UE_ROLES['default_budget'])
    for key,name in UE_ROLES.items():
        if name.startswith('runtime/') and key not in ('renderer','default_budget','return_launcher'):
            copy(ROOT/'artifacts'/name.removeprefix('runtime/'), dest/name)
    for name in doc['renderer']:
        copy(shipping/name,dest/'runtime/ue'/name)
    for name in doc['art']:
        copy(ROOT/ART/name,dest/ART/name)
    for entry in json.loads((ROOT/'artifacts/alpha/remix-crt-recipe-inputs.json').read_bytes())['files']:
        source = ROOT/relative_name(entry['source'])
        if digest(source)!=entry['sha256'] or source.parent!=ROOT/'artifacts/alpha/remix-crt':
            raise ValueError('Unexpected Microsoft CRT dependency')
        if source.suffix=='.dll':
            copy(source,(dest/UE_ROLES['renderer']).parent/source.name)
        else:
            copy(source,dest/'notices'/source.name)
    notices(dest, engine)
    for name in ('python.exe','python3.dll','python312.dll','LICENSE.txt','vcruntime140_1.dll','vcruntime140.dll'):
        copy(runtime/name,dest/'python'/name)
    for name in ('DLLs','Lib'):
        shutil.copytree(runtime/name, dest/'python'/name,
            ignore=shutil.ignore_patterns('__pycache__','*.pyc','pip','pip-*.dist-info','ensurepip',
                                          'venv','*.bat','*.ps1','*.cmd','test','tests','idlelib','tkinter','*.pdb','*.lib','*.whl',
                                          'direct_url.json','RECORD','INSTALLER','REQUESTED'))
    (dest/'python/python312._pth').write_text('.\nDLLs\nLib\nLib/site-packages\n',encoding='ascii')
    compile_modules(runtime/'python.exe',dest,doc['modules'])
    files = {p.relative_to(dest).as_posix():dict(bytes=p.stat().st_size,sha256=digest(p))
             for p in sorted(dest.rglob('*')) if p.is_file()}
    manifest = dict(schema=UE_SCHEMA,version=UE_VERSION,platform='windows-x64',client_sha256=CLIENT_SHA256,
                    roles=UE_ROLES,image_pack_version=1,files=files,
                    game_profile=dict(files=GRAPHICS,dimension_profile=dimensions))
    (dest/MANIFEST).write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    # Verify the clean tree against the reference client without copying the game into staging.
    verify(replace(packaged(dest),game_root=game,accepted_root=game))
    print(json.dumps(dict(root=str(dest),files=len(files),bytes=sum(row['bytes'] for row in files.values()),
                          sha256=digest(dest/MANIFEST))))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('dest','build','engine','game'):
        parser.add_argument('--'+arg,type=Path,required=True)
    stage(**vars(parser.parse_args()))
