"""The pairing experiment extends only a private copy of the existing add-on."""
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'
sys.path.insert(0, str(HERE))
import stage_present as stage


class PresentBuild(unittest.TestCase):
    def test_only_isolated_build_requests_creation_guard_after_addon_acceptance(self):
        source=stage.ORIGINAL.read_text(encoding='utf8')
        code=stage.with_present(source)
        request='sfc_pair::requestCreationGuard();'
        self.assertNotIn(request,source)
        for text in (code,(stage.ROOT/'tests/paired_effect.cpp').read_text()):
            self.assertEqual(text.count(request),1)
            self.assertLess(text.index('reshade::register_addon(module)'),text.index(request))
            self.assertLess(text.index('::register_event<reshade::addon_event::set_fullscreen_state>'),
                            text.index(request))
            self.assertNotIn('SetWindowsHookEx',text)

    def test_only_the_derived_build_waits_between_validation_and_resume(self):
        src=stage.LOADER.read_text(encoding='utf8')
        copy=stage.with_startup(src)
        self.assertEqual(copy.count('releaseAllowed(child)'),1)
        self.assertLess(copy.index('backgroundStartup(startup)'),copy.index('DetourCreateProcessWithDllExW('))
        self.assertLess(copy.index('VERIFIED_CHILD'),copy.index('releaseAllowed(child)'))
        self.assertIn('std::cout.flush()',copy[copy.index('VERIFIED_CHILD'):copy.index('releaseAllowed(child)')])
        self.assertLess(copy.index('releaseAllowed(child)'),copy.index('ResumeThread('))
        self.assertTrue(all(line in copy.splitlines() for line in src.splitlines()))
        for code in ('',src+src,copy):
            with self.assertRaises(ValueError):
                stage.with_startup(code)

    def test_fullscreen_and_lifetime_events_are_registered_and_released_once(self):
        code=stage.with_present(stage.ORIGINAL.read_text(encoding='utf8'))
        for event in ('init_device','init_swapchain','destroy_swapchain','set_fullscreen_state','finish_present'):
            for op in ('register','unregister'):
                self.assertEqual(code.count('::'+op+'_event<reshade::addon_event::'+event+'>'),1)
                fixture=(stage.ROOT/'tests/paired_effect.cpp').read_text()
                self.assertEqual(fixture.count('::'+op+'_event<reshade::addon_event::'+event+'>'),1)

    def test_observe_after_overlay_once_and_keep_base_entry_points(self):
        source = stage.ORIGINAL.read_text(encoding='utf8')
        result = stage.with_present(source)
        self.assertEqual(result.count('::reshade_present>(pairedFinal)'), 2)
        self.assertIn('::register_event<reshade::addon_event::reshade_present>(pairedFinal);', result)
        self.assertIn('::unregister_event<reshade::addon_event::reshade_present>(pairedFinal);', result)
        self.assertTrue(all(line in result.splitlines() for line in source.splitlines()))
        for malformed in ['', source*2, result]:
            with self.assertRaises(ValueError):
                stage.with_present(malformed)

    def test_candidate_must_have_current_receipt_and_pristine_session_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            d = Path(temp)
            a, b, c = d/'base', d/'candidate', d/'session'
            a.write_bytes(b'base')
            b.write_bytes(b'new')
            c.write_bytes(a.read_bytes())
            with self.assertRaises(ValueError):
                stage.install(a, b, c, 'stale')
            self.assertEqual(c.read_bytes(), a.read_bytes())
            stage.install(a, b, c, stage.sha(b))
            self.assertEqual(c.read_bytes(), b.read_bytes())
            self.assertEqual(a.read_bytes(), b'base')
            with self.assertRaises(ValueError):
                stage.install(a, b, c, stage.sha(b))


if __name__ == '__main__':
    unittest.main()
