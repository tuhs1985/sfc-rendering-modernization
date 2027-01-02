from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import stage_observation as s


class Staging(unittest.TestCase):
    def test_derivation_uses_only_pinned_observer(self):
        src=s.PARENT.read_text(encoding='utf8')
        staged=s.derive(src)
        self.assertEqual(staged.count('g_outer.start('),1)
        self.assertEqual(staged.count('g_outer.finish('),1)
        self.assertEqual(staged.count('g_outer.set_view('),1)
        self.assertEqual(staged.count('g_outer.polygon('),1)
        self.assertEqual(staged.count('g_outer.visual('),1)
        self.assertEqual(staged.count('g_outer.model_evidence('),1)
        self.assertIn('identity_reason==12',staged)
        self.assertEqual(staged.count('M1_HOOK_BODY('),src.count('M1_HOOK_BODY(')+2)
        self.assertIn('!g_outer.open()',staged)
        for call in ('g_outer.dispatch(', 'g_outer.seal(', 'g_outer.model('):
            self.assertEqual(staged.count(call),1)
        # Original BRK activation remains off. The four existing callbacks
        # may only touch the private read-only provenance registry.
        body=staged[staged.index('__declspec(noinline) DWORD __cdecl BreakFactoryBody'):
                    staged.index('__declspec(naked) DWORD __cdecl HookBreakFactory')]
        self.assertNotIn('g_live_scene',body)
        self.assertIn('g_outer.origins.children.born',body)
        self.assertIn('g_outer.origins.retire',body)
        self.assertEqual(4,body.count('g_running&&g_outer.observing()'))
        self.assertEqual(2,staged.count('!g_outer.observing()&&std::strncmp(hook.name,"break_"'))
        self.assertIn('g_break_requested || g_native_gate_requested',staged)
        intact=staged[staged.index('    } else if (kind == kWrapper) {'):]
        self.assertLess(intact.index('g_outer.dispatch('),intact.index('g_live_scene.updatePersistent('))
        self.assertLess(intact.index('g_live_scene.updatePersistent('),intact.index('g_outer.batch_finished('))
        self.assertLess(staged.index('g_outer.seal('),staged.index('g_outer.finish('))
        self.assertIn('g_native_gate_requested ||',staged)
        for name in ('safe_write32(','replacement::suppress(','apply_surface_graph(',
                     'g_live_scene.updatePersistent(','InterlockedIncrement(&g_frame)'):
            self.assertEqual(staged.count(name),src.count(name))
        for broken in (src.replace('kEventKindCount = 10','kEventKindCount = 11'),
                       src.replace('    } else if (kind == kScene) {',''),
                       src+'\n#undef M1_HOOK_BODY'):
            with self.assertRaises(ValueError):
                s.derive(broken)

    def test_wrong_copied_client_fails_closed(self):
        with self.assertRaises(ValueError):
            s.client_proof(s.PARENT)


if __name__=='__main__':
    unittest.main()
