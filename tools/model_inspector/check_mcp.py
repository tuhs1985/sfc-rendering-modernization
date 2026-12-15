"""Desktop integration check. Requires the copied FCA, Pilot-02 and the packaged UE inspector."""
import base64
import io
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageChops

def main():
    server = Path(__file__).with_name("inspector_mcp.py")
    child = subprocess.Popen([sys.executable, "-B", server], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, encoding="utf-8")
    seq = 0
    def rpc(method, **params):
        nonlocal seq
        seq += 1
        req = dict(jsonrpc="2.0", method=method, params=params)
        if not method.startswith("notifications/"):
            req["id"] = seq
        print(json.dumps(req), file=child.stdin, flush=True)
        if "id" in req:
            reply = json.loads(child.stdout.readline())
            assert reply["id"] == seq
            return reply["result"]

    def tool(name, fail=False, **args):
        result = rpc("tools/call", name=name, arguments=args)
        parts = result["content"]
        assert bool(result.get("isError")) == fail, (name, parts[0]["text"][:250])
        if fail:
            return
        print(name, "OK", flush=True)
        if len(parts)==1:
            return json.loads(parts[0]["text"])
        return parts

    try:
        assert rpc("initialize", protocolVersion="2025-06-18")["protocolVersion"]=="2025-06-18"
        rpc("notifications/initialized")
        assert len(rpc("tools/list")["tools"]) == 11
        assert not tool("get_state")["open"]
        tool("load_model", fail=True, path="../outside.mod")
        tool("load_model", path="fca/FCA.MOD")
        art = tool("load_material_pack", path="Pilot-02/pack.json")
        tool("place_damage", fail=True, x=0, y=0)
        stamp = art["stamps"][0]
        placed = tool("place_damage", stamp=stamp["id"], tier=stamp["tiers"],
                      x=.5, y=.5, scale=.8, turns=1, mirror=True)
        assert placed["anchor"] and placed["turns"]==1 and placed["mirror"]
        assert abs(tool("orbit_camera", yaw=15, pitch=35, zoom=1)["pitch"]-35)<.001
        before = tool("capture_render", backend="fast")
        state = json.loads(before[0]["text"])["state"]
        moved = tool("pan_camera", dx=.12, dy=-.08)
        assert moved["focus"] != state["focus"]
        assert all(moved[k]==state[k] for k in ("anchor","yaw","pitch","distance"))
        assert tool("capture_render", backend="fast")[1]["data"] != before[1]["data"]
        restored = tool("pan_camera", dx=-.12, dy=.08)
        assert max(abs(a-b) for a,b in zip(restored["focus"], state["focus"])) < 1e-7
        tool("compare_variants", fail=True)
        if "--fast" not in sys.argv:
            shots = []
            for slot, angle in [("A",0),("B",90)]:
                assert tool("set_lighting", degrees=angle)["lights"]==angle
                shots.extend(tool("capture_render", backend="ue", slot=slot))
            assert tool("compare_variants")==shots
            a,b = [Image.open(io.BytesIO(base64.b64decode(p["data"]))).convert("RGB")
                   for p in shots[1::2]]
            assert a.size==b.size and ImageChops.difference(a,b).getbbox()
            print("UE lighting changed", a.size, flush=True)
            assert tool("set_live", enabled=True)["live"]
            tool("capture_render", fail=True, backend="fast", slot="B")
            tool("compare_variants", fail=True)
            assert not tool("set_live", enabled=False)["live"]
        assert not tool("close_inspector")["open"]
        tool("load_model", path="fca/FCA.MOD")
    finally:
        child.stdin.close()
        assert child.wait(timeout=25)==0
        child.stdout.close()

if __name__=="__main__":
    main()
