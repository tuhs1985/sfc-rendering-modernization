"""Run the external six-ship GPU fixture using a staged SFCUE runtime and binaries.

Invoke with the staged python.exe -I -B -X utf8 and check_enhancement_load.py
arguments. The capture reader, fixture driver and measurement code stay outside.
"""
from importlib.util import spec_from_file_location
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[2]
addon = Path(sys.executable).resolve().parents[1]
if addon.name!='SFCUE' or not addon.is_relative_to(ROOT/'artifacts'):
    raise ValueError('Use a disposable SFCUE staging copy')
boot = runpy.run_path(str(addon/'code/src/launcher/ue_player.pyc'))
boot['ensure_local']()
ctx = boot['ctx']
manifest = boot['verify'](ctx)
boot['verify_game_profile'](ctx, manifest)
if Path(sys.argv[2]).resolve()!=addon:
    raise ValueError('Replay the selection in the tested wrapper')
from ue_play import Player
player = Player(manifest)
import scene_definition, curved_layout, prepared_break, prepared_damage, prepared_materials
from source_service import supports_image_pack
if not supports_image_pack(player.ue_exe):
    raise ValueError('Manifest did not authorize image packs')
class InstalledModules:
    # Some fixture helpers insert checkout paths at index 0 during import.
    # Resolve every player import by its manifest entry, even for lazy imports.
    paths = {Path(p).stem:addon/p for p in manifest['files'] if p.startswith('code/') and p.endswith('.pyc')}

    def find_spec(self, fullname, path=None, target=None):
        if fullname in self.paths:
            return spec_from_file_location(fullname, self.paths[fullname])
        return None


sys.meta_path.insert(0,InstalledModules())
production = list(sys.path)
sys.path.extend([str(ROOT/'tools/ue_wrapper'), str(ROOT/'tools/remix_runtime')])
import check_enhancement_load as comparison
# The external fixture imports several development-only helpers. Keep the
# installed resolver first even if a helper prepended its own tool directory.
sys.path[:] = production + [p for p in sys.path if p not in production]
if comparison.gate.CONTEXT!=ctx:
    raise ValueError('Fixture lost the installed runtime context')
comparison.main()
names=set(InstalledModules.paths)
checked = []
for name in sorted(names.intersection(sys.modules)):
    path=Path(sys.modules[name].__file__).resolve()
    if not path.is_relative_to(addon/'code'):
        raise ValueError(f'Development module leaked into installed replay: {name}')
    checked.append(name)
print(json.dumps(dict(installed_modules=len(checked),renderer=player.ue_exe.name,
                      receiver=player.receiver_path.name,game_started=False)))
