"""Run the x86 D3D11 regression using a genuine session-scoped geometry map."""
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
for folder in ('src/transport', 'src/rendering/ue'):
    sys.path.insert(0, str(ROOT / folder))
from triangle_geometry import GeometryPool


def main(binary):
    asset = SimpleNamespace(
        positions=[(-4, -4, -4), (1/3, -4, -4), (1/3, 4, -4), (-4, 4, -4)],
        corners=[(i,) for i in (0, 1, 2, 0, 2, 3)], groups=[(1,)], polygons=[(1, 0), (1, 3)])
    with subprocess.Popen([str(binary)], stdin=subprocess.PIPE) as consumer:
        pool = GeometryPool('Local\\SFCBridge_00000001' + '0' * 24, consumer.pid)
        try:
            pool.submit('44' * 32, asset)
            pool.drain()
            if pool.ready != 1:
                raise RuntimeError('Fixture geometry unavailable')
            consumer.communicate(input=b'1\n', timeout=45)
            if consumer.returncode:
                raise SystemExit(consumer.returncode)
        finally:
            if consumer.poll() is None:
                consumer.kill()
            pool.close()


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
