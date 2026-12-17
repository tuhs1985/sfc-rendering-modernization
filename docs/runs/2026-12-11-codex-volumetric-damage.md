# Volumetric damage checkout — December 11

Local codex/damage-texture-followup, uncommitted. Supersedes the read-only
[visual investigation handoff](2026-12-11-codex-damage-projection-visual-feedback.md).
The screenshot's active mode and live adjustments were unavailable after
normal untimed cleanup. Saved Triplanar settings and FCA geometry reproduce
the bevel problem independently. In the CPU evaluation of 31 interior samples
per shared edge, the heavy mask jumped by up to 87 percentage points within
top.bmp where normals switch. Across the top/rim material boundary the maximum
was below one point. The prior graph shares the damage mask. Roughness can
reveal faint partial coverage. No proof of hull transparency or a separate
specular mask leak.

## Implementation and boundaries

Volumetric evaluates a warped, multiscale 3D wave field per pixel in the
existing aligned rest frame. Nested thresholds 1.19, .88 and .50 expand
coverage before the normal tier fade. The existing feather handles also
shape the field edge. Colour, SI and roughness sample the three planes using
the original art alpha for interior detail over dark char. Only the volume
gates the resulting detail onto the hull. Clean coverage restores the hull.
No normal weighting, hit localization, 3D texture allocation or transport
change. Unmatched pieces retain source mapping. Thin or nearby surfaces may
intersect the same field. Coverage continuity does not guarantee a single
connected patch or prevent the original detail changing with tier.

## Evidence

Local artifacts/ue-foundation/volume-20261211. Inputs from the earlier
damage-projection-research/prepared-03 and original damage pairs. A separate
volumetric-test-20261211.json differs from damage-projection-test-20261211.json
only by mode. Calibration and prior comparison SHA-256 unchanged at activation.
Shipping/volumetric-20261211 staged, rollback-volume-20261211 contains the
verified backups and activation.json. Initial UI lock rolled back, checked
all ten files and completed activation after sponsor closed the window.

- CPU reference sampled 9,229 saved shared edge midpoints, all nested.
  Approaching from both triangles at 1e-7 toward each centroid gave maximum
  mask difference 0.000024. These are geometry checks, not gameplay pixels.
- 144 UE Python tests, appearance self-test 5,092 checks/118 fields,
  UE 5.8.4 Shipping build and material cook passed.
- live-02 passed actual GPU IPC and retained counts. First live probe returned
  images but timed out during window teardown. Repeat closed normally.
  pieces-02 passed four fixed-heavy FCA pieces. Roughness isolation changed
  1,435 heavy pixels and zero clean pixels above 3 levels. Damage emission
  boost brightened 163 heavy pixels. No conclusion on every partial edge.
- compare paired 512x288 stationary GPU colour medians in ms, 64 samples
  per pass. SFC-derived 2.091/2.302, Hard-axis 3.278/2.231, Triplanar
  3.046/2.065, Volumetric 3.239/1.999. Variable times preclude a ranking.
  Both volume passes changed 3,376 heavy pixels. Fully repaired mean RGB
  difference from clean was under 0.72 levels in both passes.
- Four baseline native fixtures passed 60 commits each. native-volume
  confirmed six owners, 120 commits, 720 suppressions, zero invalid or
  partial, 60 events covering clean and all tiers. First commit 4,609 ms
  versus earlier Triplanar 3,625 ms on separate runs. Gate median 7.14 ms,
  p95 19.01 and p99 168.85 ms. Synthetic standalone, not game frame times.
  361 new duplicate working BGRA files (138,348,544 bytes) removed only
  after matching retained SHA-256. See working-texture-duplicates.json.
- Calibration and cohort replacement read-only preflight passed with the
  new profile. No SFC launch. Actual fleet cost, compiled instruction
  counts, RAM/VRAM delta, moving camera, simultaneous live breakup,
  appearance and repair acceptance remain open.

Open the existing appearance launcher and select the Volumetric test profile.
Inspect the top, bevel and rim while rotating, then watch damage and repair.
Check for stray glossy areas on undamaged metal. No default adoption.
