"""Read one local model and emit an inspection-only stream to the viewer."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src/assets'))
from sfc_mod_materials import inspect


def display_uv(uv):
    return uv[0],1.-uv[1]


def scene(path,lod):
    data=inspect(path,lod)
    data['corners']=[(index,n,display_uv(uv)) for index,n,uv in data['corners']]
    return data


if __name__=='__main__':
    try:
        json.dump(scene(sys.argv[1],int(sys.argv[2])),sys.stdout,separators=(',',':'),allow_nan=False)
    except (ValueError,OSError,IndexError) as exc:
        sys.exit(str(exc))
