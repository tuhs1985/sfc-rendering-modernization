import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/model_inspector"))
import inspector_mcp as mcp


class InspectorProtocol(unittest.TestCase):
    def test_discovery_is_idle(self):
        client = mcp.Inspector()
        listing = mcp.handle(client, {"method": "tools/list"})
        self.assertCountEqual([item["name"] for item in listing["tools"]], [
            "get_state", "load_model", "load_material_pack", "place_damage",
            "orbit_camera", "pan_camera", "set_lighting", "set_live",
            "load_atlas", "atlas_control", "capture_render", "compare_variants",
            "close_inspector", "set_ship_aa", "set_interior_aa", "set_ship_quality",
        ])
        client.call("get_state", {})
        self.assertIsNone(client.child)

    def test_interior_aa_choices_are_separate_from_outline(self):
        for mode in ("Off", "Adaptive", "Bends only"):
            mcp.validate("set_interior_aa", {"mode": mode})
        for args in ({}, {"mode": "Triangle coverage"}, {"mode": 1}, {"mode": "Adaptive", "save": True}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                mcp.validate("set_interior_aa", args)
        with self.assertRaises(ValueError):
            mcp.validate("set_ship_aa", {"mode": "Adaptive"})

    def test_invalid_arguments(self):
        for args in ({"x": .1}, {"tier": True}, {"scale": float("nan")},
                     {"mirror": 1}, {"tier": 4}, {"turns": -1}, {"file": "x"}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                mcp.validate("place_damage", args)

    def test_discrete_atlas(self):
        for stage in range(4):
            mcp.validate("atlas_control", dict(action="seek",stage=stage))
        for args in (dict(action="seek",stage=.5),dict(action="seek"),dict(action="play"),
                     dict(action="pause"),dict(action="seek",time=1),dict(action="next",stage=1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                mcp.validate("atlas_control", args)

    def test_pan(self):
        mcp.validate("pan_camera", {"dx": -.3, "dy": .05})
        for args in ({"dx": 1}, {"dx": 1.2, "dy": 0}, {"dx": 0, "dy": float("nan")}):
            with self.assertRaises(ValueError):
                mcp.validate("pan_camera", args)

    def test_library_bounds(self):
        for path in ("../fca.mod", str(Path(__file__).resolve()), "fca.mod:stream"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                mcp.validate("load_model", {"path": path})

    def test_session_reset(self):
        client = mcp.Inspector()
        client.captures.update(A=[1], B=[2])
        self.assertEqual(client.call("compare_variants", {}), [1, 2])
        client.call("close_inspector", {})
        with self.assertRaises(ValueError):
            client.call("compare_variants", {})
