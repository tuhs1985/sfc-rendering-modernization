"""Build inputs and receipts for the optional final-image ReShade event."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from pin_baseline import OUT, ROOT, inventory, freeze

HERE = Path(__file__).resolve().parent
ORIGINAL = ROOT/'tools/remix_runtime/return_addon.cpp'
LOADER = ROOT/'tools/remix_runtime/return_launcher.cpp'
BIN = OUT/'bin'
STAGED = BIN/'paired_addon.cpp'
STAGED_LAUNCH = BIN/'paired_launcher.cpp'
LAUNCH = BIN/'paired_launcher.exe'
BOOT = BIN/'boot-32.exe'
BINARY = BIN/'SFCRemixReturn.dll'
FIXTURE = BIN/'probe-32.exe'
STARTUP_FIXTURE = BIN/'startup-probe-32.exe'
PLUGIN = BIN/'PairedFinal.dll'
FULL = ROOT/'artifacts/remix-runtime/deps/reshade-full-6.7.1/extracted/ReShade32.dll'
FULL_SHA = 'a1ba732b5e31e0405cde322cc5ec62cf972b3fbaefbb6cbdc8a24da00d58ae24'


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def with_present(code):
    """Add a public post-effects observer only in the isolated build."""
    if 'pairedFinal' in code:
        raise ValueError('Unexpected final-image entry point')
    for marker, addition in (
        ('#include "return_wire.h"', '#include "paired_final.h"'),
        ('reshade::api::effect_runtime* activeRuntime=nullptr;',
         'void pairedFinal(reshade::api::effect_runtime* runtime){\n'
         '    if(runtime==activeRuntime) sfc_pair::finished(runtime);\n}'),
        *[(f'    reshade::{op}_event<reshade::addon_event::reshade_overlay>(overlay);',
           f'    reshade::{op}_event<reshade::addon_event::reshade_present>(pairedFinal);\n'
           f'    reshade::{op}_event<reshade::addon_event::init_device>(sfc_pair::onDevice);\n'
           f'    reshade::{op}_event<reshade::addon_event::init_swapchain>(sfc_pair::onChain);\n'
           f'    reshade::{op}_event<reshade::addon_event::destroy_swapchain>(sfc_pair::endChain);\n'
           f'    reshade::{op}_event<reshade::addon_event::present>(sfc_pair::beforeNativePresent);\n'
           f'    reshade::{op}_event<reshade::addon_event::finish_present>(sfc_pair::afterNativePresent);\n'
           f'    reshade::{op}_event<reshade::addon_event::set_fullscreen_state>(sfc_pair::onFullscreen);'
           + ('\n    sfc_pair::requestCreationGuard();' if op=='register' else ''))
          for op in ('register','unregister')]):
        if code.splitlines().count(marker) != 1:
            raise ValueError('Add-on source changed, review event order')
        code = code.replace(marker+'\n', marker+'\n'+addition+'\n', 1)
    return code


def with_startup(code):
    """Keep all original launch pins and checks. Only this private build waits for UE."""
    if 'releaseAllowed(' in code:
        raise ValueError('Unexpected startup gate')
    for marker,insert in (
        ('#include "launch_paths.h"','#include "paired_start.h"\n'),
        ('    const auto expectedClient=', '    if(fixture||rootSize)throw std::runtime_error("UE-first copied game only");\n'),
        ('    if(!DetourCreateProcessWithDllExW(', '    sfc_pair::backgroundStartup(startup);\n'),
        ('    if(ResumeThread(child.hThread)', '    std::cout.flush(); // Supervisor reads the verified PID before authorizing release.\n'
         '    if(!sfc_pair::releaseAllowed(child))throw std::runtime_error("UE startup not acknowledged");\n')):
        if code.count(marker)!=1:
            raise ValueError('Launcher changed. Review suspended child startup.')
        code=code.replace(marker,insert+marker,1)
    return code


def install(base, candidate, session, expected):
    """Replace only the newly staged copy. Never modify the installed control."""
    if session.resolve() in (base.resolve(), candidate.resolve()) or session.is_symlink() or \
            session.stat().st_nlink != 1 or sha(session) != sha(base) or sha(candidate) != expected:
        raise ValueError('Unverified per-session add-on')
    shutil.copyfile(candidate, session)
    if sha(session) != expected:
        raise ValueError('Session add-on changed')


def content():
    if sha(FULL) != FULL_SHA:
        raise ValueError('Test ReShade dependency mismatch')
    if STAGED.read_text(encoding='utf8') != with_present(ORIGINAL.read_text(encoding='utf8')):
        raise ValueError('Rebuild the isolated paired observer')
    if STAGED_LAUNCH.read_text(encoding='utf8') != with_startup(LOADER.read_text(encoding='utf8')):
        raise ValueError('Rebuild the paired launcher')
    deps = [path for name in ('addon','launcher') for path in
            json.loads((BIN/f'{name}.deps.json').read_text(encoding='utf-8-sig'))['Data']['Includes']]
    paths = [Path(p) for p in deps if Path(p).is_relative_to(ROOT)]
    paths.extend([FULL, ORIGINAL, STAGED, LOADER, STAGED_LAUNCH, HERE/'build_native.ps1', Path(__file__),
                  ROOT/'tests/paired_start.cpp', HERE/'paired_start.h',
                  ROOT/'tests/paired_runtime.cpp', ROOT/'tests/paired_effect.cpp', ROOT/'tests/paired_marker.h',
                  ROOT/'tools/remix_runtime/return_addon.def',
                  ROOT/'artifacts/remix-runtime/return-bin/reshade_registration.lib'])
    if not any(p.name == 'paired_final.h' for p in paths):
        raise ValueError('Missing post-effects source dependency')
    return {'inputs':inventory(paths,ROOT),'addon':sha(BINARY),'fixture':sha(FIXTURE),'plugin':sha(PLUGIN),
            'startup_fixture':sha(STARTUP_FIXTURE),'launcher':sha(LAUNCH),'boot':sha(BOOT)}


def receipt(save=False):
    data = content()
    token = hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
    path = OUT/'observers'/(token+'.json')
    if save and not path.exists():
        freeze(path,data)
    if not path.is_file() or data != json.loads(path.read_bytes()):
        raise ValueError('No receipt for the paired observer and fixture')
    return token, data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('source','receipt','verify'))
    action = parser.parse_args().action
    if action == 'source':
        BIN.mkdir(exist_ok=True, parents=True)
        STAGED.write_text(with_present(ORIGINAL.read_text(encoding='utf8')),encoding='utf8')
        STAGED_LAUNCH.write_text(with_startup(LOADER.read_text(encoding='utf8')),encoding='utf8')
    else:
        print('Observer receipt',receipt(action=='receipt')[0])
