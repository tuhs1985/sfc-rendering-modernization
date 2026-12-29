"""Find the pinned editor without launching Epic or writing preferences."""
import json
import os
from pathlib import Path


def engine_root(override=None, *, catalog=None):
    if override:
        root = Path(override)
    else:
        if catalog is None:
            catalog = Path(os.environ.get('ProgramData', 'C:/ProgramData')) / 'Epic/UnrealEngineLauncher/LauncherInstalled.dat'
        records = json.loads(catalog.read_text(encoding='utf-8-sig'))['InstallationList']
        roots = {Path(item['InstallLocation']) for item in records
                 if item.get('AppName') == 'UE_5.8' and item.get('InstallLocation')}
        if len(roots) != 1:
            raise ValueError(f'Expected one UE_5.8 installation in {catalog}')
        root = roots.pop()
    version = json.loads((root/'Engine/Build/Build.version').read_text(encoding='utf-8-sig'))
    if tuple(version.get(k) for k in ('MajorVersion','MinorVersion','PatchVersion','Changelist')) != (5,8,4,58902052):
        raise ValueError(f'Expected UE 5.8.4 CL 58902052 at {root}')
    return root
