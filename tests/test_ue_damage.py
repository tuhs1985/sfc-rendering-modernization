import json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
for part in ('src/assets','src/rendering/ue','tools/ue_wrapper'):sys.path.insert(0,str(ROOT/part))
from damage_resources import manifest,PAIRS
import test_ue_scene_definition as definitions
from scene_definition import DefinitionPublisher
from run_damage_session import DamageSession,DamageCheckoutService

class DamageTests(unittest.TestCase):
    def test_resource_manifest_has_all_original_families_without_asset_io(self):
        from damage_materials import PAIRS as remix
        self.assertEqual(PAIRS,remix)
        with tempfile.TemporaryDirectory() as folder:
            p=manifest(Path(folder)/'missing game',Path(folder)/'working');d=json.loads(p.read_text())
            self.assertEqual(d['schema'],'sfc.damage-originals.v1')
            self.assertEqual([(x['family'],x['severity']) for x in d['pairs']],[(i//3,i%3) for i in range(9)])
            self.assertEqual(len(list(p.parent.iterdir())),1)

    def test_definition_preserves_original_uv_and_separate_damage_projection(self):
        r,f,i=definitions.DefinitionTests().fixture();asset=r.assets[i['asset']]
        original=asset.corners;asset.damage_uv=((.25,.75),(.5,.25),(.75,.5))
        with tempfile.TemporaryDirectory() as folder:
            p=DefinitionPublisher(folder);out=json.loads(p.publish(r,f,i).read_text())
            self.assertEqual(out['damage_uv'],[list(x) for x in asset.damage_uv])
            self.assertEqual(out['corners'],json.loads(json.dumps(original)))
            self.assertEqual(out['damage_mapping_policy'],'sfc.polygon-normal-projection.v1')

    def test_diagnostic_session_enables_source_damage_not_normal_calibration(self):
        session=DamageSession.__new__(DamageSession);session.env={'SFC_DAMAGE_TEXTURES':'0'}
        with patch('run_damage_session.CohortReplacementSession._prepare_game'):session._prepare_game()
        self.assertEqual(session.env['SFC_DAMAGE_TEXTURES'],'1')

    def test_source_telemetry_is_bounded_and_keeps_repair(self):
        with tempfile.TemporaryDirectory() as folder:
            service=DamageCheckoutService.__new__(DamageCheckoutService);service.folder=Path(folder)
            service.receiver=NS(channel=None);service.reader=NS(source_pid=42)
            service.damage_bytes=2*1024*1024;service.damage_seen={};service.damage_dropped=0;service.damage_events=0
            service.last=dict(sequence=1,frame=5,instances=[dict(owner_epoch=7,revision=4,damage=dict(raw_words=(7,4,0,0,1)))])
            with patch('run_damage_session.AdmissionCheckoutService.poll'),patch('run_damage_session.read_lights',return_value=None):service.poll()
            self.assertEqual(service.damage_dropped,1);self.assertFalse((service.folder/'source-damage.jsonl').exists())

    def test_diagnostic_records_damage_reversal_without_duplicate_frames(self):
        with tempfile.TemporaryDirectory() as folder:
            service=DamageCheckoutService.__new__(DamageCheckoutService);service.folder=Path(folder)
            service.receiver=NS(channel=None);service.reader=NS(source_pid=42)
            with patch('run_damage_session.AdmissionCheckoutService.poll'),patch('run_damage_session.read_lights',return_value=None):
                for sequence,tier in enumerate((0,1,2,1,0,-1),1):
                    service.last=dict(sequence=sequence,frame=sequence+10,instances=[dict(owner_epoch=7,revision=4,damage=dict(raw_words=(7,4,tier,0,1),severity=tier))])
                    service.poll();service.poll()
            records=[json.loads(line) for line in (service.folder/'source-damage.jsonl').read_text().splitlines()]
            self.assertEqual([r['damage']['severity'] for r in records],[0,1,2,1,0,-1])
            self.assertEqual(service.damage_events,6)

if __name__=='__main__':unittest.main()
