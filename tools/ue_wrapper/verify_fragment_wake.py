"""Exercise native scene worker scheduling with a synthetic stream and real IPC."""
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p) for p in ("src/transport","src/assets","tools/remix_runtime")]
from live_scene import SceneChannel


def run(base, mode):
    out = base / mode
    out.mkdir()
    env = {k:v for k,v in os.environ.items() if not k.startswith("SFC_")}
    channel = SceneChannel(create=True, asset_budget=SimpleNamespace(mesh_bytes=2*1024**2))
    try:
        args = [base/"sender.exe", channel.name, out, mode]
        seen = {}
        with subprocess.Popen(args, stdout=subprocess.PIPE, env=env) as proc:
            limit = time.monotonic()+12
            while proc.poll() is None:
                if time.monotonic()>limit:
                    proc.kill()
                    raise TimeoutError("Synthetic BRK sender timeout")
                if mode in ("event","consumer"):
                    channel.wait_fragment(.005)
                else:
                    time.sleep(.005)
                result = channel.asset_transfer(0)
                if result:
                    gen,rev,owner,data,refs = result
                    seen[rev] = time.perf_counter_ns()
                    if owner!=0x80000000+rev or bytes(data)!=bytes([rev])*8192 or bytes(refs)!=b"{}":
                        raise ValueError("BRK payload mismatch")
                    channel.acknowledge(0,gen)
            raw = proc.stdout.read()
            if proc.returncode:
                raise RuntimeError((proc.returncode,raw))
        summary = json.loads((out/"LIVE-SCENE-001-worker.json").read_bytes())
        if summary["transfers"]!=24 or summary["unsent_assets"] or not summary["stopped"]:
            raise ValueError("Incomplete worker shutdown")
        hz = summary["qpc_frequency"]
        delays = [(seen[int(rev)]/1e6-int(start)*1000/hz)
                  for rev,start in (line.split() for line in raw.splitlines())]
        if len(seen)!=24 or len(delays)!=24 or min(delays)<0:
            raise ValueError("Incomplete timing evidence")
        (out/"delays.json").write_text(json.dumps(delays))
        print(mode,len(delays),channel.fragment_wakes,statistics.median(delays),max(delays))
    finally:
        channel.close()


if __name__=="__main__":
    if len(sys.argv)!=2 or not sys.argv[1].isalnum():
        raise SystemExit("Supply an alphanumeric build label under artifacts/bridge-simulator")
    base = ROOT / "artifacts/bridge-simulator" / sys.argv[1]
    for mode in ("poll","sender","consumer","event"):
        run(base, mode)
