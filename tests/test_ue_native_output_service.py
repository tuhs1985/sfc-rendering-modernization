"""Unique player selection and immutable additive startup environment."""
import sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
ROOT=Path(__file__).resolve().parents[1]
for part in ("src/rendering/ue","src/transport","src/assets","src/runtime","src/session"):
    sys.path.insert(0,str(ROOT/part))
from native_output_service import choose_player,additive_environment,AdditiveSourceService

def reader():
    return NS(revisions={1:("enemy",7,10,20),2:("player",3,11,21),3:("player",4,12,22)},
              assets={"enemy":NS(model="assets/models/kff/kff.mod"),"player":NS(model="assets/models/fca/fca.mod")})
def row(owner,revision):
    r=[0]*96;r[1]=owner;r[7]=revision;return r

class OutputServiceTests(unittest.TestCase):
    def test_native_output_is_offscreen_unless_explicit_diagnostic(self):
        from native_output_service import CohortSourceService,ReplacementSourceService
        for cls in (CohortSourceService,ReplacementSourceService,AdditiveSourceService):
            service=cls.__new__(cls)
            service.reader=NS(session='source',source_pid=42)
            service.publisher=NS(folder=ROOT)
            service.executable=ROOT/'ue.exe'
            service.consumer=ROOT/'receiver.exe'
            service.world_offset=(0.,0.,0.)
            service.replacement=cls is not AdditiveSourceService
            normal=service.arguments()
            self.assertEqual(normal.count('-RenderOffscreen'),1)
            service.diagnostic_window=True
            self.assertEqual(service.arguments(),[a for a in normal if a!='-RenderOffscreen'])
            self.assertIn('-windowed',service.arguments())

    def test_pacing_requires_opted_in_offscreen_cohort_replacement(self):
        from native_output_service import CohortSourceService
        service=CohortSourceService.__new__(CohortSourceService)
        service.reader=NS(session='source',source_pid=42)
        service.publisher=NS(folder=ROOT)
        service.executable=ROOT/'ue.exe'
        service.consumer=ROOT/'receiver.exe'
        service.world_offset=(0.,0.,0.)
        service.replacement=True
        normal=service.arguments()
        self.assertNotIn('-SFCPaceOffscreen',normal)
        service.pace_offscreen=True
        self.assertEqual(service.arguments(),normal+['-SFCPaceOffscreen'])
        service.diagnostic_window=True
        self.assertNotIn('-SFCPaceOffscreen',service.arguments())
        service.diagnostic_window=False
        service.replacement=False
        self.assertNotIn('-SFCPaceOffscreen',service.arguments())

    def test_replacement_is_explicit_single_player_and_zero_offset(self):
        from native_output_service import replacement_environment,ReplacementSourceService
        env=replacement_environment({'SFC_NATIVE_INSERTION_ADDITIVE':'1','SFC_NATIVE_INSERTION_ALL_SHIPS':'1'})
        self.assertEqual(env['SFC_D3D9_PLAYER_REPLACEMENT'],'1')
        self.assertEqual(env['SFC_NATIVE_INSERTION_ADDITIVE'],'0')
        self.assertEqual(env['SFC_NATIVE_INSERTION_ALL_SHIPS'],'0')
        self.assertEqual(env['SFC_NATIVE_INSERTION_POLICY'],'ExtraFrame')
        fake=ReplacementSourceService.__new__(ReplacementSourceService)
        fake.reader=NS(session='source',source_pid=42);fake.publisher=NS(folder=ROOT)
        fake.executable=ROOT/'ue.exe';fake.consumer=ROOT/'receiver.exe';fake.world_offset=(0.0,0.0,0.0)
        args=fake.arguments()
        self.assertIn('-SFCNativeReplacement',args);self.assertNotIn('-SFCNativeAdditive',args)
        self.assertTrue(all('-SFCWorldOffset'+axis+'=0' in args for axis in 'XYZ'))
    def test_replacement_rebinds_only_after_retirement_or_same_owner_revision(self):
        from native_output_service import ReplacementSourceService
        service=ReplacementSourceService.__new__(ReplacementSourceService)
        service.reader=reader();service.reader.retired_epochs={};service.player_model="assets/models/fca/fca.mod";service.player=(3,2)
        self.assertIsNone(service.choose_anchor([row(4,3)]))
        service.reader.retired_epochs[3]=101
        self.assertEqual(service.choose_anchor([row(4,3)])[1],4)
        self.assertEqual(service.player,(4,3))
        service.reader.revisions[4]=("player",4,12,22)
        self.assertEqual(service.choose_anchor([row(4,4)])[7],4)
        self.assertEqual(service.player,(4,4))
    def test_cohort_mode_keeps_generic_anchor_without_player_ambiguity(self):
        from native_output_service import CohortSourceService,cohort_environment
        service=CohortSourceService.__new__(CohortSourceService);service.anchor=(3,2)
        self.assertEqual(service.choose_anchor([row(4,3),row(3,2)])[1],3)
        service.anchor=(99,99)
        self.assertEqual(service.choose_anchor([row(4,3),row(3,2)])[1],4)
        env=cohort_environment({},replacement=False)
        self.assertEqual(env['SFC_NATIVE_INSERTION_ALL_SHIPS'],'1')
        self.assertEqual(env['SFC_D3D9_PLAYER_REPLACEMENT'],'0')
        self.assertEqual(env['SFC_NATIVE_INSERTION_ADDITIVE'],'1')
        service.reader=NS(session='source',source_pid=42);service.publisher=NS(folder=ROOT)
        service.executable=ROOT/'ue.exe';service.consumer=ROOT/'receiver.exe';service.world_offset=(0.,0.,0.);service.replacement=False
        self.assertIn('-SFCNativeCohort',service.arguments())
        self.assertIn('-SFCNativeAdditive',service.arguments())

    def test_enemy_first_never_selects_enemy(self):
        self.assertEqual(choose_player(reader(),[row(7,1),row(3,2)],"assets/models/fca/fca.mod")[1],3)
    def test_missing_player_waits(self):
        self.assertIsNone(choose_player(reader(),[row(7,1)],"assets/models/fca/fca.mod"))
    def test_two_same_model_owners_are_ambiguous(self):
        with self.assertRaises(ValueError):choose_player(reader(),[row(3,2),row(4,3)],"assets/models/fca/fca.mod")
    def test_environment_cannot_suppress_or_guess_timing(self):
        original={"PATH":"kept","SFC_D3D9_PLAYER_REPLACEMENT":"1","SFC_NATIVE_INSERTION_ALL_SHIPS":"1"}
        env=additive_environment(original)
        self.assertEqual(original["SFC_D3D9_PLAYER_REPLACEMENT"],"1")
        for k in ("SFC_NATIVE_INSERTION_GATE","SFC_NATIVE_INSERTION_ADDITIVE","SFC_D3D9_GAME_OUTPUT","SFC_NATIVE_RESOLUTION","SFC_D3D9_SYNC_BUFFER"):
            self.assertEqual(env[k],"1")
        self.assertEqual(env["SFC_D3D9_PLAYER_REPLACEMENT"],"0");self.assertEqual(env["SFC_NATIVE_INSERTION_ALL_SHIPS"],"0")
        self.assertEqual(env["SFC_NATIVE_INSERTION_POLICY"],"ExtraFrame")
    def test_additive_recovery_requires_qualification(self):
        from session_recovery import supported_transaction
        self.assertFalse(supported_transaction({'probe':'UE-REPLACEMENT-001'}))
        self.assertTrue(supported_transaction({'probe':'UE-REPLACEMENT-001','full_support_qualification':{'ue_replacement':True}}))
        self.assertFalse(supported_transaction({'probe':'UE-ADDITIVE-001'}))
        self.assertTrue(supported_transaction({'probe':'UE-ADDITIVE-001','full_support_qualification':{'ue_additive':True}}))
        self.assertFalse(supported_transaction({'probe':'UE-ADDITIVE-UNKNOWN','full_support_qualification':{'ue_additive':True}}))
    def test_retired_player_cannot_rebind_to_new_same_model_owner(self):
        service=AdditiveSourceService.__new__(AdditiveSourceService)
        service.reader=reader();service.player_model="assets/models/fca/fca.mod";service.player=(3,2)
        self.assertIsNone(service.choose_anchor([row(4,3)]))
        self.assertEqual(service.player,(3,2))

if __name__=="__main__":unittest.main()
