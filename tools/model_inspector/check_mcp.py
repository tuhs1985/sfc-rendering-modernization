"""Desktop integration check. Uses the copied FCA and Pilot-02 or a private MOD fixture library."""
import base64
import io
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageChops

def check_native(tool,packed):
    """Run only in a fixture library containing licensed local model copies."""
    import hashlib
    import numpy as np
    from inspector_mcp import MODELS
    from load_model import scene

    if packed:
        subdir,filename="fca","FCA_BRK.MOD"
        digest="1b8ca3e0321b174240657ee3c799cfa13c5e91bc6e401c8ae03c2f848d3e5a90"
        counts=(3497,6370)
    else:
        # The regular copied game may already contain a triangle-only Ert_brk.
        subdir,filename="PlanetTemperate","Ert_brk.mod"
        digest="fa614d6ecaf6aabfb5028c570c437d60d06c83ee372abac32380df03361bf60a"
        counts=(714,1380)
    folder=MODELS/subdir
    original=folder/filename
    if hashlib.sha256(original.read_bytes()).hexdigest()!=digest:
        raise ValueError("Expected the stock "+filename+" in an isolated library")
    native=scene(original,0)
    if packed:
        from collections import Counter
        from sfc_mod_geometry import read
        mesh,=read(original.read_bytes())
        assert Counter(mesh.piece_ids)=={0:2923,1:889,2:889,3:1669}
    reference=scene(folder/"reference_brk.mod",0)
    assert (len(native["points"]),len(native["polygons"]))==counts
    assert all(native[k]==reference[k] for k in ("points","polygons","corners","materials"))
    assert all(m["diffuse"]["status"]=="resolved" for m in native["materials"] if m["faces"])

    def capture(model,backend,yaw,pitch):
        info=tool("load_model",path=subdir+"/"+model)
        assert info["model"]==model
        tool("orbit_camera",reset=True,yaw=yaw,pitch=pitch,zoom=1)
        meta,png=tool("capture_render",backend=backend,save=True)
        result=json.loads(meta["text"])
        print(model,backend,yaw,pitch,result["path"],flush=True)
        state=result["state"]
        assert abs(state["yaw"]-yaw)<.001 and abs(state["pitch"]-pitch)<.001
        with Image.open(io.BytesIO(base64.b64decode(png["data"]))) as im:
            pixels=np.asarray(im.convert("RGB"))
        assert pixels.max()!=pixels.min()
        return pixels,[state[k] for k in ("focus","distance","viewport","lights","profile")]

    poses=[("fast",0,10),("fast",135,40),("fast",255,-35)]
    if "--fast" not in sys.argv:
        poses.append(("ue",135,40))
    for pose in poses:
        expected,camera=capture("reference_brk.mod",*pose)
        models=[filename]
        if not packed and "--exports" in sys.argv and pose[0]=="fast":
            models.extend(("exportFalse_brk.mod","exportTrue_brk.mod"))
        for model in models:
            actual,view=capture(model,*pose)
            assert view==camera and actual.shape==expected.shape
            delta=np.abs(actual.astype(np.int16)-expected)
            changed=np.count_nonzero(delta.any(axis=2))
            print(actual.shape,"RGB pixels changed",changed,"max",delta.max(),"mean",delta.mean(),flush=True)
            if pose[0]=="fast":
                assert changed==0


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
        assert len(rpc("tools/list")["tools"]) == 13
        assert not tool("get_state")["open"]
        tool("load_model", fail=True, path="../outside.mod")
        if "--native-polygons" in sys.argv or "--packed-fca" in sys.argv:
            try:
                check_native(tool,packed="--packed-fca" in sys.argv)
            finally:
                tool("close_inspector")
            return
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
        if "--atlas" in sys.argv:
            manual=tool("get_state")
            bound=tool("load_atlas")["atlas"]["selection"]
            assert bound["name"]=="Progressive-01" and len(bound["ids"])==len(bound["first"])
            print("selection",bound["key"],len(bound["ids"]),flush=True)
            tool("atlas_control",fail=True,action="seek",stage=.5)
            tool("atlas_control",fail=True,action="play")
            shots=[]
            for stage in (1,2,3):
                tool("atlas_control",action="next")
                result=tool("capture_render",backend="ue",save=True)
                meta=json.loads(result[0]["text"])
                state=meta["state"]
                assert state["atlas"]["stage"]==stage
                assert all(state[k]==manual[k] for k in ("focus","yaw","pitch","distance","lights","profile","viewport"))
                path=Path(meta["path"])
                assert path.read_bytes()==base64.b64decode(result[1]["data"])
                shots.append(Image.open(path).convert("RGB"))
                print(stage,path,shots[-1].size,flush=True)
            assert all(ImageChops.difference(a,b).getbbox() for a,b in zip(shots,shots[1:]))
            tool("atlas_control",action="seek",stage=0)
            tool("set_live",enabled=True)
            assert tool("atlas_control",action="wait")["atlas"]["ready"]
            tool("pan_camera",dx=.05,dy=0)
            assert tool("atlas_control",action="wait")["atlas"]["ready"]
            tool("pan_camera",dx=-.05,dy=0)
            assert tool("atlas_control",action="wait")["atlas"]["ready"]
            generation=tool("get_state")["shownGeneration"]
            for stage in (1,2,3,0):
                tool("atlas_control",action="seek",stage=stage)
                frame=tool("atlas_control",action="wait")
                assert frame["shownGeneration"]==generation and frame["atlas"]["stage"]==stage
            tool("set_live",enabled=False)
            restored=tool("atlas_control",action="manual")
            assert all(restored[k]==manual[k] for k in ("anchor","selected","tier","scale","turns","mirror","focus","lights"))
            assert tool("capture_render",backend="fast")[1]["data"]==before[1]["data"]
            tool("close_inspector")
            return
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
