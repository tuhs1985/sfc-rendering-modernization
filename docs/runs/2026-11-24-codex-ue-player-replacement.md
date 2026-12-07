# UE one-player replacement preparation — November 24, 2026

Checkout C:/Project/SFC-Modernize Engine, codex/ue-native-insertion, backed-up
parent c9e85ca. New changes are unstaged/uncommitted. No merge is authorized.
OpenSpec tasks 5.1-5.3 are qualified below; live replacement 5.4 remains pending.

## Existing run eligibility review

The successful additive run has four no-request intervals: 214 frames before
first commit (0-3.553s), 140 interior frames (15.146-17.450s), 78 interior frames
(19.467-20.749s), and one terminal frame at 55.065s. All have entered=sequence=0;
none is a timed-out acquisition. Their exact upstream causes were not recorded.
Camera-away behavior is plausible, not established. Do not invent a fix or relax
identity matching from those intervals. Local bounded analysis is retained at
artifacts/ue-foundation/native-insertion/eligibility-review.json. The live
replacement checkout must assess visible continuity separately.

## Implementation

ReplacementSourceService shares original source receipt and unique configured
F-CA selection with the additive service. It always uses zero world offset,
requests only one-player replacement and explicitly disables additive/all-ship
authorization. The additive launcher/service keep their prior policy.

The UE app has a separate SFCNativeReplacement argument. Arguments must agree
with session environment, additive/replacement modes cannot coexist, and a
nonzero replacement offset is rejected before output starts. The receiver permits
replacement only through the live single-player native gate, never replay,
additive or all-owner mode. Source/asset/frame/camera/target checks stay unchanged.
No new source wire, render cap, prediction, material conversion or engine patch.

The existing native hook continues capture, acquires exact completed output,
closes the qualified preceding batch, commits colour/depth, then zeroes only
qualified original primary/secondary counts. The same owner/frame decision applies
to both lists. Unsupported or unmatched drawing stays native. No original source
geometry, UV, image or game asset is modified. The existing native hook/add-on
implementation is reused rather than reimplemented for UE.

The separate default-off launcher is tools/ue_wrapper/start_replacement_session.cmd.
It reuses the copied installation, ExtraFrame, 285-second preparation bound,
90-second source-activity cue, exact package/native qualification and transactional
cleanup. Qualified interrupted recovery recognizes UE-REPLACEMENT-001. Source
summaries distinguish requested suppression from native receipts; actual primary
and secondary suppression totals are reported from the existing diagnostic ring.
Normal/public Remix gameplay and the additive launcher remain separate.

## Verification and scope

- Service policy regression fails before implementation and passes afterward.
  Sixteen UE Python tests and nine native-gate analysis tests pass.
- Current x86/x64 admission tests reject wrong owner/revision/session, stale
  frame/sequence/camera, foreign asset/target/device, missing/retired owners and
  replay. Replacement without the gate, or with additive/all-ship/replay policy,
  is rejected. Source retirement does not authorize cached output.
- Actual native recorder test passes 111 checks: capture precedes coordination,
  timeout leaves both lists, successful commit gates consistent primary/secondary
  suppression, nested/other/revoked calls pass through, source arrays remain
  unchanged and terminal faults retain their existing behavior.
- Both rebuilt packages pass 60 consecutive native GPU gate insertions with
  zero post-start misses/invalid/partial results. Explicit source fixture phases
  cover 20 stationary, 20 moving and 20 changing-camera commits, with six native
  pixel checks across the phases. Native far/near effects and depth-disabled text
  match the leased colour/depth/owner output. Actual native GPU reads drain.
- GPU fixture suppression receipts are SYNTHETIC; real list-count changes are
  tested separately through the actual hook recorder. Neither establishes live
  SFC replacement. Existing shared-resource/generation tests remain applicable;
  this increment does not change resource formats or queue ownership.
- Actual owned receiver termination after 60 commits causes no further insertion
  or synthetic suppression. No partial/unsafe resource result. Wrong tickets are
  rejected by the actual native receiver. This fault targets only its fixture
  child, never SFC, the GPU driver or unrelated applications.
- Packaged replacement passive cancel, parent death, relaunch, pre-attachment and
  pre-PID cancel pass all five cases in Shipping. Four actual packaged invalid
  mode/offset cases produce rejection receipts before asset admission. UE's
  existing rejection policy accepts process exit 0 or 2 only with the receipt;
  exit code alone is not proof of successful admission.
- Additive regression still passes 60 native commits, zero suppression and its
  existing offset. Native worker/component qualification and replacement read-only
  preflight pass. Both packages have current unchanged-source build receipts.

One initial phased/disconnect fixture produced no asset catalogue/output before
its ceiling. Its original harness swallowed any RuntimeError as if it were the
intended receiver-loss event, masking the cause. The harness now distinguishes
an exited UE process from other errors and retains failures. Subsequent normal,
controlled-disconnect and final Shipping/Development runs pass. The first cold
readiness failure's exact cause remains unknown; do not retrospectively call it
resolved or discard that evidence. No insertion or suppression occurred there.

Evidence folders under artifacts/ue-foundation/native-insertion:
replacement-phases-01 (failed), replacement-phases-02/03, replacement-qualified-
shipping/development, replacement-lifetime-shipping, replacement-mode-rejections-
final and additive-replacement-regression. No raw assets or binaries enter Git.

## Next sponsor check

Use the familiar Administrator CMD window:

```cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_replacement_session.cmd"
```

Use the usual unique F-CA skirmish. Expect one player at its original position,
with UE base textures; other ships stay native. Rotate/zoom, move/turn, switch
away/return, expose shields and briefly pause/unpause. Exit normally at the cue.
Review actual suppression receipts, visible continuity, rendering depth, timing,
normal shutdown and protected files afterward. No live replacement claim yet.

## Successful live one-player replacement — November 24

Sponsor reports success. Run 20261124-051041-437719-in-game is UE-REPLACEMENT-001,
ended error=null after 66.25s, and proves actual in-game original suppression.
The native gate records 2,202 successful commits and 2,202 primary suppressions,
zero secondary submissions observed, zero requested timeouts/invalid/partial
results and zero suppression without a committed insertion. Secondary-list
handling remains covered by the actual recorder test, not this live sample.

Of 2,428 native records, 225 no-request frames precede first commit and one is
terminal. There are ZERO interior no-request frames between first/last commit.
First insertion starts 3.753s after the first native record; this is not launch-
to-first-image time and remains above the historical sub-two-second goal. The
run discards two stale outputs and drops no evidence records. Maximum gate
requests in flight is one; no unbounded queue is introduced.

| Measured callback interval | Median | p95 | p99 | Maximum |
| --- | ---: | ---: | ---: | ---: |
| Gate wait | 4.765ms | 5.807ms | 6.428ms | 23.276ms |
| Source to native Present callback | 15.360ms | 16.441ms | 16.874ms | 27.169ms |
| Native frame body, all records | 15.517ms | 16.613ms | 17.141ms | 27.328ms |

These are callback timing records, not input latency or display scanout. Do not
conclude universal camera stability, model coverage or performance from one run.
The source service observes 2,225 snapshots, two retained assets/definitions and
94 original images. Selected player is owner 2/revision 2, world offset exactly
zero. Other ships/effects remain native; no UE feature-parity claim.

SFC exits normally, UE exits 0, controller exits 8 because the target exited
before controlled removal, and no controller remains. Proxy restoration,
accepted critical files and launcher settings are verified unchanged. Preserve
the original result.json; local sponsor-checkout.json records the reported result.

Tasks 5.4 and 5.5 are now complete for ONE-PLAYER UE REPLACEMENT. OpenSpec is
26/30; remaining work is integrated qualification 6.1-6.3, plus the preferred
Texture Share task whose unsupported condition/fallback was previously recorded.
Do not merge or claim full-scene UE coverage. New replacement work remains
unstaged/uncommitted above pushed c9e85ca. The sponsor requested a handoff and
explicitly allowed finishing it below the Fuel Guard 5% threshold.

Restart with integrated qualification: review current normal entry/recovery and
fresh session/world behavior before scheduling the smallest needed checkout.
Pay attention to explicit player/asset activation across mission/owner changes;
never relax identities or silently reuse the old player. Reuse existing tests
and source evidence, retain the failed cold-start fixture, and keep startup-delay
and broader UE feature work distinct from this successful replacement gate.
