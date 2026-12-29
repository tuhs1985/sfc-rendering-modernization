# FCA quality audit, December 22

## 3H.0a — Fractional area replay

Keep 200% Adaptive as the quality benchmark. The 150% candidate improves lettering but makes little progress on motion. Retain it in the lab for the 3D.3 comparison. No adoption, profile edit, gameplay launch or installed package change.

The test-only D3D11 shader uses the existing resolve for incomplete samples, different slots, depth breaks, nonmatching source owners and odd crops without an exact 3:2 extent. On continuous interiors the four source texels contribute 4/9, 2/9, 2/9 and 1/9 according to pixel parity. Colour alone changes. The test shader reads the player MSAA slot plane and cannot ship directly in the inspector, which uses single-owner linear depth.

Two angles, 16 frames each, one and six ships, two D3D feature levels (10.1 and 11.0). Both levels agreed. All 538,893 partially covered or depth-split pixel observations retained the original colours across all tested filters. Coverage and depth classification matched. Foreground and native layer checks passed. The two 400% crops contained 269,152 matched pixels. All 68,803 unfiltered pixels changed there agreed with the independent weighted calculation within one RGB code per channel. That test excludes unchanged fallback pixels.

Pooled RMS against the [16-sample motion reference](2026-12-22-internal-smaa.md#methods), lower is better. This reference holds texture LOD at 200%. Registration letters and digits are separate masks. Motion excludes scene cuts.

| Mode | Detail | Motion | Letters | Digits | Rings | Nacelle | Crossing |
|---|---:|---:|---:|---:|---:|---:|---:|
| Current 150 Adaptive | 5.276 | 4.862 | 3.567 | 4.709 | 2.923 | 3.495 | 4.684 |
| Area 150 without filter | 5.353 | 5.599 | 2.776 | 3.761 | 2.424 | 3.552 | 4.754 |
| Area 150 Adaptive | 4.967 | 4.825 | 2.868 | 3.897 | 2.432 | 3.076 | 4.314 |
| Area 150 Bends only | 5.002 | 4.829 | 2.776 | 3.761 | 2.425 | 3.050 | 4.406 |
| Current 200 Adaptive | 2.593 | 3.002 | 1.146 | 1.195 | 1.077 | 1.499 | 2.618 |

Against the separate cropped 400% stills, aft and forward respectively, current 150 Adaptive scored 3.159 and 2.259, area Adaptive 3.076 and 2.075, current 200 Adaptive 2.007 and 1.327. The ranking holds with different reference sampling.

### Cost and adoption

Return GPU median / p95 milliseconds, 288 draws per cell across both views. Peak sampled local GPU memory for the fleet replay. Costs exclude UE shading, SFC and presentation. The 200% path shades 78% more source pixels than 150% at equal viewport, so the 0.047 ms gap in median fleet return does not describe the full frame. Check full frame time and player/inspector parity before any promotion.

| Mode | Solo | Fleet | MiB |
|---|---:|---:|---:|
| Current 150 Adaptive | 0.599 / 0.753 | 1.684 / 1.894 | 324.9 |
| Area 150 | 0.497 / 0.598 | 1.598 / 1.848 | 278.9 |
| Area 150 Adaptive | 0.644 / 0.827 | 1.755 / 1.969 | 324.9 |
| Area 150 Bends only | 0.642 / 0.778 | 1.752 / 2.000 | 324.9 |
| Current 200 Adaptive | 0.719 / 0.884 | 1.802 / 2.024 | 399.5 |

### Reproduce the area replay

The local result root is artifacts/ue-area-replay/run2. Keep viewer/compare.html together with its bow and stern folders. Use the original 3G lab, its inside.exe, captured inputs and the 3H.0 regions folder. From an x86 MSVC prompt build tools/ue_wrapper/build_area_replay.py with a new output directory. Run check_internal_smaa.py with --area-only for both scene inputs and area.exe, writing aft and forward under a fresh result root. Repeat with --timing for each angle using area.exe and inside.exe, suffixing the angle directory with -area and -stock respectively. Run score_area_replay.py on the result root with --score aft, then --score forward, then without options for pooling and with --gallery to export the viewer.

## Decision

Keep settings unchanged. The sponsor's 11:29:41 and 11:30:15 comparison shows similar silhouettes and a preference for dgVoodoo interior detail. Lighting, screen position and perspective differ. No claim of a measured win against dgVoodoo. Use 200% with triangles and Adaptive as a control, not a new default.

Run a bounded 150% experiment next. For complete continuous single-owner footprints, compare exact fractional area weights to the existing eight sample resolve. Test independently of filtering, then compare weaker smoothing on flat markings against Adaptive. Reuse current coverage and depth on mixed footprints. Require motion, thin surfaces, overlap, lettering, cost, inspector and game checks. Keep 3D.3 and vendor gating before the final decision. No staging or release.

## New measurements

The isolated UE 5.8 lab ran the FCA at 3840 by 2160 with doubled projection scale, no viewport resampling. Each output pixel in a 960 by 540 crop corresponds to 4 by 4 UE pixels at the original camera distance. The aft view is centered and bow is right of center. This gives actual 400% pixel density and derivative scale locally, not full 8K rendering or a timing estimate. Screen-space effects may vary with cropping. Earlier attempts with incomplete bow resources, excessive later fleet captures or invalid probe settings were discarded. Only successful full receipts under artifacts/ue-quality-audit/regions count.

Use tick 64 only, prior to scripted motion. Verify the archived GPU replay digests, retain complete single-owner samples at every scale and exclude steep depth changes. Check mean depth alignment within 0.1 projected units at 200%, 1 at 150% to allow the fractional tap centroid offset. The independent box integrates exact pixel overlap in stored RGB values, with no colour-space change. The fixed-LOD reference uses four jittered 200% captures. It differs from the new reference in texture footprint and potentially shading. Error is RMS per RGB channel in 8-bit values. Pool squared error by valid pixel count. Lower is better.

| Path | Aft 79,564 | Bow 189,588 | Pooled | Bow letters | Bow digits |
|---|---:|---:|---:|---:|---:|
| Fixed-LOD 16 samples | 1.694 | 1.052 | 1.276 | 0.474 | 0.576 |
| 150 raw area | 3.150 | 2.129 | 2.475 | 1.622 | 2.208 |
| 150 triangles | 3.260 | 2.312 | 2.628 | 2.029 | 2.638 |
| 150 triangles + Adaptive | 3.159 | 2.259 | 2.558 | 2.080 | 2.701 |
| 200 raw area | 2.097 | 1.382 | 1.626 | 0.801 | 0.703 |
| 200 alone | 2.142 | 1.427 | 1.671 | 0.867 | 0.763 |
| 200 triangles | 2.143 | 1.428 | 1.672 | 0.867 | 0.763 |
| 200 triangles + Adaptive | 2.007 | 1.327 | 1.559 | 0.840 | 0.734 |

At 150%, raw area integration improves bow letters by 22% against Adaptive but only 3.2% pooled. Aft nacelle error falls from 3.242 to 3.134 with Adaptive and to 1.778 at 200% Adaptive. The bridge benefits too. Much of the remaining error is already present in the source sampling and reconstruction. RMS differences are not additive attribution. The lower fixed-LOD error makes extra spatial samples worth testing even without sharper mips.

## Pipeline and constraints

- UE captures LDR BGRA8. SFCOutputProducer checks extent and format and copies the texture. The receiver uses B8G8R8A8_UNORM and game_output_writer copies the planes. No intermediate colour resize identified. Existing [native checks](2026-12-22-internal-smaa.md#side-by-side) verified sampled final colour, owner, depth, native effects and text. These are separate fixtures, not a synchronized raw-to-monitor readback. Postprocessing after insertion remains unmeasured.
- The filter runs before native composition. Triangle coverage resolves visibility, with essentially no change in the selected interiors at 200%. More visibility samples alone cannot restore missing texture samples. Full internal multisampling would also need independently shaded samples or a new capture path.
- [Prior detail tests](2026-12-22-ship-detail.md) found little lettering gain from negative mip bias and worse motion at minus one. Sharpening did not improve motion. Keep sampling at 16x in experiments. Preserve calibrated tone mapping.
- [Earlier replay](2026-12-22-internal-smaa.md#gpu-cost) measured 150 versus 200 Adaptive six-ship return medians of 1.677 versus 1.797 ms and peak replay allocations of 324.9 versus 399.5 MiB. UE shading and game presentation are excluded. 200% has 78% more source pixels than 150%. Measure total frame cost before recommending a preset.
- [Temporal feasibility](2026-12-21-temporal-feasibility.md) showed TAA history with colour outside current ownership. Check velocity, exposure, cuts, disocclusion, isolated colour and resets on the UE view before TAA, TSR or vendor work. The downstream triplet lacks those inputs. TSR, DLAA and FSR Native AA were not exercised here. No vendor components added.

## Reproduce

Use the [existing lab inputs](2026-12-22-internal-smaa.md#repeat-offline) and a new ignored output folder. Run tools/ue_wrapper/audit_ship_quality.py OUTPUT --capture ENGINE with the documented Python and UE 5.8 Engine directory, then repeat with OUTPUT only for scores. Per-angle audit.json includes region counts. No live game, launcher profile edits or installer required.
