# Normal untimed break activation — December11

Sponsor authorizes enabling accepted break pieces in normal untimed launcher,
keeping diagnostics OFF and current settings intact. Actual C:/Project/SFC-Modernize
Engine,codex/ue-native-insertion,HEADc96f892,existingdirtywork preserved. No Git action.
OpenSpec complete-ue-ship-integration, resolving final-review activation finding.

## Change

CalibrationSession._prepare now sets args.break_models=True alongside accepted
damage. Normal _prepare_game enables receiver.break_models and SFC_BREAK_SCENE=1
using the same already-qualified native capture/decoder as the break checkout.
No BreakCheckout/DamageCheckout/monitor imports or service substitution. Existing
CohortSourceService, GPU/native return, ExtraFrame and cleanup remain unchanged.
Normal MaxSeconds=0, recordingOFF, no tactical deadline/beeps, native diagnostic
flag0 and existing session_recording.finish policy retained. No image/material/
lighting/profile change or UE/native binary rebuild.

## Verification

New activation regression first fails with break_modelsFalse, then passes after
three activation settings. Added subprocess import exclusion proves normal import
loads neither break/damage checkout nor performance monitor. Existing real CMD
selection and actual controller config tests retain untimed MaxSeconds0, no elapsed
time enforcement, normal service and cleanup behavior.

82focused Python tests PASS across light/damage/debris/stream/transport, calibration,
monitor/cohort launchers and session exit. Exact calibration,break,performance
read-only preflights all PASS. Source-matched package/component receipts unchanged.

Actual normal entry parsed preflight and unmodified _prepare_game create the normal
Receiver and shared-memory source banks. A real saved native sender delivers a
heavy-damaged FCA fragment from latest accepted two-parent run through that receiver;
actual decode and ACK complete, worker exits0. Sourcekindbreak_piece, exact child
owner and fixed-heavy family0/level2 association retained. args.break_modelsTrue,
receiverTrue,sourceflag1,PLAY_SESSION1,NATIVE_GATE_DIAGNOSTICS0,native_captureNone.
All mapping/process handles closed. Evidence:
artifacts/ue-foundation/normal-break-20261211/qualified.json and native.log.
No SFC/GPU run launched. Existing actual GPU/native/live simultaneous destruction
qualifies the unchanged renderer; this boundary check qualifies normal activation,
not a claim of another live session. No redundant rebuild refilling compiler caches.

Savedcalibration SHA256 before/after:
7e71c7676ccbb7462732b399c6eb7e5d6ff22be1bbd2c167bcbed63271163f3a.

## Readiness disposition

The concrete normal-entry activation blocker is resolved. Ready for a scoped code
commit/merge of the verified supported-ship implementation with recorded limits;
no remaining observed failure requires holding that increment. This is not an
OpenSpec archive/full-checklist completion or UE alpha/SDK publication. Existing
formation-count/sourcevisualepoch/matchedreadiness coverage limits stay explicitly
open; bloom and emissive-noise refinement remain sponsor-deferred. Cloak functional
compatibility and repeated live destruction are accepted; do not request repeat
runs for those successes. No extra gameplay is required by this activation check.

Commit must deliberately include new implementation/test/documentation files and
exclude private attachment, unrelated workstation audit, runtime binaries/assets,
captures and user settings. Recheck final staged list when sponsor authorizes it.
No files staged,committed,pushed or merged during this task.
