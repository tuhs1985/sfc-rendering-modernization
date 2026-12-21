import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/model_inspector"))
import inspector_mcp as mcp


class InspectorProtocol(unittest.TestCase):
    def test_studio(self):
        mcp.validate("set_inspection",dict(lighting="studio",spotlight=True,ground_shadow=True,
                     preset="matte",sky_strength=1,sky_contrast=.85,shadow_depth=.75,softness=12,spot_angle=80,spot_elevation=60,
                     spot_strength=2,studio_angle=0))
        for args in ({"lighting":"other"},{"key_strength":1},{"sky_strength":6},{"sky_contrast":1.01},{"shadow_depth":-1},{"preset":"shiny"},{"spot_angle":181},{"softness":21},{"ground_shadow":0}):
            with self.assertRaises(ValueError):
                mcp.validate("set_inspection",args)

    def test_inspection(self):
        for mode in ("textured", "clay", "clay_wireframe", "normals", "material_id", "break_pieces"):
            mcp.validate("set_inspection", dict(mode=mode, roughness=0, shading="faceted",
                         clay_colour="#b8B8b8", light_degrees=-180, show_damage=True))
        for args in ({}, {"mode":"wire"}, {"roughness":1.1}, {"show_damage":0},
                     {"light_degrees":1.2}, {"clay_colour":"#00000g"}, {"shading":"smooth"},
                     {"roughness":float("nan")}, {"contact_shadows":1}, {"ambient_occlusion":"on"}):
            with self.assertRaises(ValueError):
                mcp.validate("set_inspection", args)

    def test_discovery_is_idle(self):
        client = mcp.Inspector()
        listing = mcp.handle(client, {"method": "tools/list"})
        self.assertEqual(len(listing["tools"]), 14)
        client.call("get_state", {})
        self.assertIsNone(client.child)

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
