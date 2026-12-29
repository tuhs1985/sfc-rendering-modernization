import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
from engine_location import engine_root


class EngineDiscovery(unittest.TestCase):
    def test_pin_and_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/'Epic Games'/'Custom path'
            version = root/'Engine/Build/Build.version'
            version.parent.mkdir(parents=True)
            version.write_text(json.dumps(dict(MajorVersion=5, MinorVersion=8,
                                               PatchVersion=4, Changelist=58902052)))
            catalog = Path(tmp)/'LauncherInstalled.dat'
            records = [dict(AppName='UE_5.9',InstallLocation='other'),
                       dict(AppName='FabPlugin_5.8',InstallLocation='plugin')]
            def save():
                catalog.write_text(json.dumps(dict(InstallationList=records)),encoding='utf-8-sig')
            save()
            with self.assertRaises(ValueError):
                engine_root(catalog=catalog)
            records.append(dict(AppName='UE_5.8',InstallLocation=str(root)))
            save()
            self.assertEqual(root,engine_root(catalog=catalog))
            records.append(dict(AppName='UE_5.8',InstallLocation='another'))
            save()
            with self.assertRaises(ValueError):
                engine_root(catalog=catalog)
            self.assertEqual(root,engine_root(root,catalog=catalog))
            version.write_text('{}')
            with self.assertRaises(ValueError):
                engine_root(root)
