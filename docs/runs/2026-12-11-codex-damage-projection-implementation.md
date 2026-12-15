# A/D damage projection implementation — December11

Sponsor approved overnight A/D groundwork/prototype/controls/GPU comparisons and
launcher preparation, stopping for actual missing source relationships or decisions.
C:/Project/SFC-Modernize Engine,codex/damage-texture-followup,base30e40c0.
Preserve existing README.md user edit, planning/HANDOFF/STATUS edits, attachments
and workstation note. Saved profile7e71c767 unchanged. No Git authorization for
this branch. Shared daily baseline34/latest31/stop19, no override.

## ALIGNMENT helper reservation

Bounded complete outcome: saved rigid geometry correspondence utility and tests.
Modelgpt-6.1-sol medium, one helper; role interface-specialist. Exclusive writable
paths tools/ue_wrapper/damage_projection_alignment.py and tests/test_damage_projection_alignment.py.
No other writes, GPU/build/game/receipts/recovery/Git/delegation. Read actual
checkout/plan/corecontracts. Verify whole source position sets and triangle
multisets, not equal point order or bounds alone. Recover qualified fixed affine
mapping rest BRK→intact only when strict geometric evidence supports it, no mesh
modification. Expose explicit failure/ambiguity and per-model limitations. Lead owns
all source/UI/material edits, GPU/build and qualification. Return limits and test
commands/results. No attribution of aggregate usage to task.

## MATERIAL helper reservation

Alignment helper completed14CPUtests and saved6370triangle correspondence. Same
6.1-sol medium helper now owns only BuildBridgeCommandlet.cpp and optional sibling
DamageProjectionMaterial.h. No overlapping writes, nested agents, GPU/build/Git.
Lead owns application alignment/metadata/geometry/UI and serialized GPU tests.

## Focused integration review reservation
Same bounded6.1-sol medium helper, read-only review of lead-owned metadata/source/geometry/MID integration and tests. No writes, builds/GPU/game/Git or nested delegation. Lead serializes qualification and owns fixes. Review identity, shared assets, no-profile/default behavior and retirement/fallback; do not replan.

## Implemented and verified

Sponsor's December11 proceed authorized optional A/D implementation. The
application-owned rest qualifier/publisher, binding-local metadata, separate
cooked SourceLitHard/SourceLitTriplanar, optional geometry channels, per-owner
MIDs and live controls are installed in the existing UE path. Baseline SourceLit
and native UV1 remain default. Source UV0, original images, game files and source
wire are unchanged. Original calibration SHA remains
7e71c7676ccbb7462732b399c6eb7e5d6ff22be1bbd2c167bcbed63271163f3a.

No new runtime tool imports in normal play: the geometry proof lives under
src/rendering/ue and is imported only for an optional mapping mode. One small
proof per geometry pair is cached; vertex maps are discarded after preparation.
Returned metadata cannot mutate the cached rest offset. No render-hook waits,
new refresh cap, shader-side world coordinates, per-frame texture generation or
new source/model-count limit. Modes are launch-time; affine/variation/sharpness
knobs are live. C# UI and UE both reject a live mode change.

### Geometry and pattern evidence

Latest run062508 supplies owner1/revision1 and owner2/revision3 intact FCAs, plus
revisions5..12. Initial fixture attempts incorrectly assumed parent2 was revision2;
that is owner3. The association check correctly rejected that incomplete fixture.
The corrected input uses source owner identity, not ordinal guesses. There are
5 unique assets and 10 bindings: one intact asset plus 4 shared piece shapes.

All 6,370 oriented-triangle correspondence and3,493 unique-point bijection pass.
BRK→intact scale1.0035545580059775, tiny translation, maximum7.39643e-7source-unit
error (~1.41902e-5metres). Each piece qualifies without waiting for siblings.
The proof defines an artistic local rest field, not an asserted live world bind.
All 12,740 intact and piece triangle normals pass the actual portable C++ helper.

A read-only reviewer caught4 valid tiny faces lost under UE's default normal
epsilon. The implementation now computes the nonzero cross product in double,
rescales by maximum component and normalizes once per face. Source lighting
normals stay untouched. A further saved-data check found 9 hard-plane changes at
float-rounded equal-axis normals. Explicit optional relative 1e-5 ties, X/Y/Z
priority, eliminate all 9 in this fixture; baseline native ties remain untouched.

Recognizable synthetic grid/SI field renders on intact and4rest-assembled pieces
in both modes. Compare 650/1,323/2,784/3,814 unambiguous interior pixels per piece.
MeanRGB error 0.004–0.519 for Hard-axis and0.011–0.065 for Triplanar (0..255). These meet
the stated mean<1fixture bound, not bit-identical coverage: rare maximum outliers
reach 195/145 respectively; their exact raster/sampling cause is unqualified.
Overlapping/occluded surfaces and live birth-pose continuity are not claimed.
Do not silently dismiss those outliers as proven harmless or source noise.

### Actual boundaries exercised

- 117 focused Python regressions PASS. Portable C++ normal regression PASS, including
 tiny and very large/small scales plus all12,740savedfaces. Actual UE
 SFC.Appearance.ProfileValidation automation1passed/0failed. Real Windows appearance
 executable: 5,091 checks / 118 fields PASS; no saved profile rewrite.
- Final Shipping C++ build and SM5/SM6 material cook PASS. Three separate materials use
 built-in UE sampling, with custom coordinate/blend arithmetic, no custom texture
 fetches or derivative normals in ray-hit code.
- Final actual receiver→GPU→native Acquire/Commit: four baseline modes, 60 commits
 each; Hard-axis/Triplanar six-owner damage cohorts, 120 commits each. 480 total,
 zero invalid/partial commits; optional cohorts zero post-ready misses.
- Final liveIPC/pixel checks: tile/rotation/offset/variation and Triplanar sharpness
 change visible pixels, restoration works, live mode changes rejected, retained
 geometry/image/material build counts stay constant.
- All 4 saved pieces render fixed-heavy with inherited root in both modes. Existing
 damage SI and roughness qualifiers pass in both modes; undamaged hull is unchanged
 by damage-only controls. Original damage/repair progression and opaque coverage pass.
- Wrong session/owner/revision/root or invalid scale selects existing SFC-derived
 material rather than rejecting ship/scene. Actual fallback pixels differ from
 baseline by mean<0.002RGB.
- The first unprofiled native fixture exposed my unguarded appearance Choice call.
 Lit guards corrected update/receipt access; the exact case now passes and is
 included in final four-mode regressions. Prior failure evidence is retained.
- All 3 final normal/calibration, break and performance read-only preflights PASS.
 No SFC gameplay launch by Codex this increment. No owned processes remain.

### Cost measured, with limits

Private static-tier diagnostic uses identical current appearance in all modes
except explicitly zero fade duration,512×288, stationary FCA, 64 GPU timestamp
samples per pass, ABCCBA order. Readbacks/timestamps serialize capture: this is
colour-capture GPU time, not game FPS/end-to-end native timing or fleet cost.

| Mode | Two pass medians (ms) | Two p95s (ms) |
|---|---|---|
| SFC-derived | 2.308 / 2.341 | 2.922 / 2.910 |
| Hard-axis | 2.166 / 1.982 | 2.820 / 2.670 |
| Triplanar | 2.050 / 1.887 | 2.613 / 2.534 |

No reliable speedup/penalty is inferred from this small fixture. Constructed
damage sample nodes: baseline 9, Hard-axis 9, Triplanar 27; not compiled instruction
count or a multiplier for total frame cost. Baseline adds no optional UV channels.
Optional data is 32 bytes/corner: 611,520 bytes (~0.583MiB) per unique complete FCA,
shared across owners. Original damage/SI/roughness images remain shared; live
knobs do not allocate replacement images. Actual added fleet VRAM/RAM, compiled
instruction cost, cold/warm fleet p95/p99 and GI quality remain unmeasured.

Sequential saved-data fixture: intact preparation263ms/publication194ms on first
arrival (includes existing image/roughness work), second owner143ms/~0.8ms.
First unique pieces prepare25..62ms and publish78..104ms including strict rest
proof/JSON; same shapes for the second parent publish~0.7..0.8ms. These are
one-process fixture observations, not live startup/admission guarantees.

## Installed state and recovery

Active package remains artifacts/ue-foundation/Shipping/package/Windows; full
source-pinned build receipt at Shipping/build-receipt.json. Staged build/logs at
Shipping/damage-projection-20261211. Only 10 changed active files were switched;
original changed-file rollback retained under Shipping/rollback-damage-projection-20261211.
No full game copy, new ZIP, dependency/engine upgrade or vendor modification.
Original tester alpha and unrelated README/private edits remain untouched.
No staging, commit, push or merge.

336,690,864bytes/843obsolete generated intermediate files from this task removed:
failed prepared/prepared-02 and superseded native working payloads. JSON/log
evidence and allfinal/original qualification inputs retained; manifest
artifacts/ue-foundation/damage-projection-research/intermediate-cleanup.json.
Counted evidence remained under 20 GB with a 544 MiB next-run reservation after cleanup;
recheck before a future diagnostic campaign. Build caches/rollback are not raw
evidence and were not counted as permission for unlimited growth.

## Sponsor checkout / next action

Use the familiar appearance launcher:

```cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_appearance_session.cmd"
```

Select **damage-projection-test-20261211.json**, a separate copy of all current
calibration values with Triplanar selected. Save & Launch explicitly saves this
selected comparison profile, preserving calibration.json. The normal session is
untimed, recording OFF, accepted lights/damage/breaks enabled.

Start with FCA. Under Damage → Damage projection adjust tile/rotation/offset live;
observe movement, camera changes, damage/repair and a destruction. Compare
Hard-axis or SFC-derived by exiting normally and relaunching with that mode in
the comparison profile. Prefer a mode only after visual feedback. No automatic
default adoption, full-fleet cost claim or OpenSpec completion/archive. Remaining
work: sponsor visual acceptance/live breakup continuity; investigate meaningful
pattern outliers if visible; matched fleet/added-memory measurement before adoption.

## Subsequent sponsor result: visual rejection

The December11 screenshot and feedback do not pass visual acceptance. Continuous
whole-hull damage and specular/transparent-looking artifacts require investigation.
See the [model-switch brief](2026-12-11-codex-damage-projection-visual-feedback.md).
Existing scoped automated passes are not a substitute for the intended look.
No cause or fix is established, no default adopted; retain current user tuning.
