# UE metric scale from the sponsor's FCA

Sponsor approved one adapter-only scene conversion using their FCA as Enterprise-A,
with the proposed 305 metre reference. This is a rendering calibration convention,
not a newly discovered physical unit in SFC or a per-model size correction.

Baseline: codex/ue-native-insertion, HEAD c96f892, existing appearance/source work
dirty and uncommitted. Preserve all of it and saved settings. No commit requested.

Saved reference: artifacts/ue-foundation/texture-extent-20261207-input/scene.json,
assets/models/fca/fca.mod. Full 3493 positions / 19110 corners / 58 groups have
bounds [-8.04734516,-1.51640880,-3.76173234] to
[7.85037756,2.21777844,3.76173234]. Longitudinal X span
15.897722721099854; captured model basis is rigid (axis lengths within 2e-8 of1).
Reference conversion: 30500/15.897722721099854 =1918.5137730147753cm/native unit.

Implementation/verification plan is task13 of configure-ue-appearance. Convert
local geometry and world/camera translation once; leave rotation, normals, UVs,
source packets, identity and original projection untouched upstream. Scale the
adapter projection's distance coefficient. Export raw depth in centimeters using
a new private export version; normalize it against the original source projection
with the pinned conversion in the receiver. Native output/depth contract remains
unchanged. Convert light positions/radii/rect dimensions and comparison placement;
preserve local-light apparent brightness by converting luminous flux by scale².
Directional/Sky intensity and angular controls do not scale. Saved profile values
stay unchanged. Bias remains separately adjustable; do not silently rewrite it.

Qualification: failing then passing native math/projection/depth round-trip tests;
full saved reference measurement; native boundary tests and actual GPU insertion
including scaled depth, cohort/comparison/viewport; staged Shipping build before
activation, preflight, focused regressions, docs/Obsidian. Game checkout remains
sponsor-owned. No new game copy, texture payload or source ABI.

Independent review reservation: read-only gpt-6.1-sol medium, one helper, checkout
C:/Project/SFC-Modernize Engine, dirty baseline above plus task13 metric patch.
Exclusive writes: none. No game/GPU/build/receipt/process resources granted;
no tests, children, commits or source edits. Review only missed unit conversions,
source projection/depth semantics and lifecycle compatibility. Lead exclusively
owns staged build/output qualification, activation and all edits.

Initial verification: numeric regression failed before implementation, then
x86/x64 math pass6849checks each.93UE Python tests pass. Static/procedural packaged
FCA each reports extent [14433.87109375,30500,7164.089599609375]cm:305m length.
Actual GPU comparison:11398interior pixels, physical-depth relative error
0.000105731; normalized native depth max error2.5895855e-6;15685owner pixels.
The existing boundary oracle reports one silhouette false-owner pixel, not an
interior black-marking hole. Original source file hash unchanged.

Actual live-shadow check then caught a necessary distance conversion omitted
from the first patch: pinned r.RayTracing.Culling=3 and radius30000cm excluded
this1.55km-distant ship from RT despite raster visibility. Explicit disabled-
culling controls recover660..669darker pixels with lights fixed. Pinned source
confirms opaque directional rays are unlimited; Directional TraceDistance only
controls backtraces for unsupported subsurface/hair, so do not blindly scale it.
The production correction maps the prior30000source-unit participation radius
into centimeters once per owned renderer, retaining culling mode/angle; movable
CSM coverage likewise converts its prior distance through the native setter.
No culling disable, new queue, per-frame polling or source mutation. DF rendering
remains disabled/unqualified. Bias stays explicit, in centimeters, default0.01
unchanged to preserve this session's tuning.

The explicit probe also exposed UE's float-CVar Set formatting large values with
insufficient significant digits (57555412 requested ->57555400). Diagnostic and
radius setters now use nine-significant-digit float round trips, and diagnostic
output is parsed before probing so early errors get a bounded rejection receipt.
Failed radius attempts culling-01/02/03 are harness precision failures, not a
source geometry or matching relaxation. Final qualification follows below.

Independent reviewer gpt-6.1-sol medium confirmed transform/depth/unit conversion
by inspection, then identified the RT-culling radius and CSM risk in pinned
engine source. No helper runtime/build/process use. No attributable usage claim.

Initial metric native matrix: seven variants each60commits,0invalid/partial;
player additive/replacement, six-owner additive/replacement, saved RT profile,
live comparison and viewport changes. These establish metric depth/provenance,
not final shadow correction. Repeat against final package before handoff.


## Final qualification and handoff

Final source built and canonical Shipping/package activated with matched v4
receiver after checking no game/renderer active. Final metric-scale/final-static
again measures305m, native depth max error2.5895855e-6 and unchanged source file
SHA256 f832b7d39f3fa50f257afb7964e609b1a21960c91e6ebccc14429c768876e333.
Earlier alternate procedural path has the identical extent/depth result.

metric-scale/culling-04 verifies mode3/radius57555412:667pixels recovered,
666darker; output equals disabled-culling reference above2LSB. Normal production
metric-scale/live-shadows-02:1385ray/381softness/515master-off changed pixels,
0raster-restore differences, stable1asset/56images/1material builds, launch bytes
unchanged and normal exit. No shader patch or disabled culling.

native-insertion/metric-final-20261208-* seven variants each60commits,0invalid/
partial: player additive/replacement, six-owner additive/replacement, saved RT
profile, live comparison and viewport changes. Comparison120additive versus240
suppressed submissions. Native paired-process/boundary tests pass x86/x64,
including old raw-unit version rejection.6849world math checks each architecture,
93Python UE tests,619GUI assertions/73fields, Shipping build and both current
untimed/timed preflights pass. Independent final read-only review found no blocker;
pinned CVar availability is verified, not a promise for future engine revisions.

Initial orchestration assumed qualifier.run returns its report (it writes it);
the player test passed, then harness read qualified.json for remaining modes.
Sandbox AppData build-log and child-process IPC failures required desktop
execution. Existing unrelated SFCSceneData uninitialized-H warning remains.
Diagnostic CVar precision failures were resolved with9significant-digit strings;
early probe errors now produce bounded rejection receipts. No admission relaxed.

Removed561.6MiB: this task's superseded initial-matrix service payloads and one
intermediate shadow package; reports retained. Final inputs/results and all
rollback folders remain. Automatic approval review protected a rollback package;
safer cleanup excluded all rollback paths. Timed storage reservation now passes.
Pre-metric package/receipt remain in Shipping/metric-scale-stage/rollback;
restoring it requires rebuilding its matching private-v3 receiver, never mixing
it with currentv4. The initial metric package also remains in final-stage/rollback.
Alpha ZIP/accepted game assets untouched; no extra game copy made.

Next: save/close old settings window (keep unsaved tuning), reopen the same
start_appearance_session.cmd and inspect bridge shadows during orbit/comparison,
shield/text occlusion and UI changes. Bias remains separately tunable in cm;
0.1 is UE's native reference, this session's0.01default is preserved. Task5 visual
calibration remains open. No staging/commit/push/merge requested.
