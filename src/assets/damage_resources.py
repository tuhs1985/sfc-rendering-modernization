"""Original shared image families identified in the pinned SFC damage renderer."""
import json,os
from pathlib import Path
PAIRS=(('light damage.bmp','light damage si.bmp'),('medium damage.bmp','medium damage si.bmp'),('heavy damage.bmp','heavy damage si.bmp'),
       ('starbase damage light.bmp','starbase damage lightSI.bmp'),('starbase damage medium.bmp','starbase damage mediumSI.bmp'),('starbase damage heavy.bmp','starbase damage heavySI.bmp'),
       ('organic damage light.bmp','organic damage lightSI.bmp'),('organic damage medium.bmp','organic damage mediumSI.bmp'),('organic damage heavy.bmp','organic damage heavySI.bmp'))

def manifest(game,folder,*,prepared=None):
    """Descriptors only. UE resolves optional derivatives on a CPU worker."""
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    path=folder/'damage-source.json';pending=path.with_suffix('.pending')
    value=dict(schema='sfc.damage-originals.v1',root=str((Path(game)/'assets/textures').resolve()),
        pairs=[dict(family=i//3,severity=i%3,primary=a,companion=b) for i,(a,b) in enumerate(PAIRS)])
    if prepared:
        value['prepared']=prepared
    pending.write_text(json.dumps(value),encoding='utf-8');os.replace(pending,path)
    return path.resolve()
