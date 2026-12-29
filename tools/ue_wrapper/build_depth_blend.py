"""Build the two x86 offline replays with and without the production depth blend."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT/'artifacts/rim28/replay'


def build():
    LAB.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=LAB) as directory:
        for exe,flags in [('inside',['/DSFC_DISABLE_DEPTH_BLEND']),('guard',[])]:
            subprocess.run(['cl','/nologo','/std:c++20','/O2','/EHsc','/MT','/W4','/WX',*flags,
                            '/Itests','/Itools/d3d9_proof','/Itools/remix_runtime','tests/ue_smaa_internal.cpp',
                            '/Fo:'+str(Path(directory)/'replay.obj'),'/Fe:'+str(LAB/(exe+'.exe')),
                            '/link','d3d11.lib','d3dcompiler.lib','dxgi.lib','ole32.lib'],cwd=ROOT,check=True)


if __name__ == '__main__':
    build()
