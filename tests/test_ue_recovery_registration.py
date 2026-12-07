"""Cohort checkout uses the same verified copied-game transaction recovery."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for part in ('src/runtime','src/session','src/assets','src/transport','src/rendering'):
    sys.path.insert(0,str(ROOT/part))
from session_recovery import supported_transaction

class RecoveryRegistrationTests(unittest.TestCase):
    def test_known_cohort_requires_full_support_qualification(self):
        manifest={'probe':'UE-COHORT-ADDITIVE-001','full_support_qualification':{'ue_cohort_additive':True}}
        self.assertTrue(supported_transaction(manifest))
        manifest.pop('full_support_qualification')
        self.assertFalse(supported_transaction(manifest))
    def test_unknown_cohort_mode_is_not_implicitly_trusted(self):
        self.assertFalse(supported_transaction({'probe':'UE-COHORT-UNKNOWN','full_support_qualification':{'enabled':True}}))

if __name__=='__main__':unittest.main()
