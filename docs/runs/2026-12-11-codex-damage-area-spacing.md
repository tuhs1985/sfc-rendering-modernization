# Painted-area and spacing correction — December 11

User approved Astra work on painted area, spacing and alternative placements
before shrinking, with settings intact and offline tests before another game run.
One gpt-6.3-astra medium worker changed damage_surface.py and its tests. The
version 2 files are retained in Shipping/surface-20261211/density-backup.
Lead independently audited six models, measured deformation and viewed matched
CPU and UE images. Local codex/damage-texture-followup, no commit or game launch.

## Change

Version 3 uses an original-art heavy paint-area proxy, weighted neighborhood
pressure along manifold triangle-centroid shortest paths, alternative seeds and
motifs before smaller tiers, and comparable initial visual masses across motifs.
Nominal full-sheet scales begin at 1 for the lighter slash and .625 for the two
heavier marks. The original pixels, alpha, SI and roughness remain associated.
All current saved settings are preserved. Shading and frame coordination are
unchanged. No renderer, source packet or compiled package changes were needed.

The calibrated proxy is 309, 738 and 720 square metres per original motif at a
100-metre full sheet with the reviewed 1–7% feather. Actual feather controls,
curvature and mask sampling can change measured area, so these are estimates,
not per-pixel runtime measurements. The comparison target is 5.7% of hull area,
chosen to approximately hold the previous FCA total fixed. This is an artistic
trial parameter, not SFC simulation data or a claimed universal damage level.

A linear neighborhood kernel uses approximate surface distance on the triangle
adjacency graph, avoiding direct spatial comparisons between disconnected layers.
It scores existing nearby paint, not source material labels. The optimizer keeps
a finite candidate pool and retry range. It still has a count-based work budget.
The fighter therefore remains below its area target with one accepted mark.
Conservative circular artwork support can also force avoidable shrinking for
long thin marks. Compact burst repetition remains visible.

## Offline comparison

Saved-input provenance and complete audit data are under
artifacts/ue-foundation/Shipping/surface-20261211/density-audit.
The lead's detailed audit uses the same 96 area samples per triangle and 101
samples per painted shared edge as the prior layout. It additionally recovers
continuous UV charts and measures physical-to-UV Jacobian anisotropy, weighted
by sampled paint. This independently reproduced the reviewer's figures.

| FCA measure | Previous | Revised |
|---|---|---|
| Total heavy painted area | 4,301 m² | 4,297 m² |
| Five largest marks' share | 71.47% | 37.24% |
| Top coverage | 5.06% | 6.31% |
| Underside coverage | 12.19% | 7.87% |
| Nacelle coverage | 1.36% | 2.63% |
| Pylon coverage | 6.35% | 8.24% |
| Hull coverage | 6.75% | 6.68% |
| Paint on faces above 1.2 axis ratio | 13.83% | 1.75% |
| Sampled painted edge disagreements | 0 | 0 |
| Layout preparation | .223 s | .518 s |

Both layouts have 23 accepted marks. The improvement is distribution and visual
mass, not a higher count. Revised FCA has 15 compact-burst marks, so variety is
limited by the three original motifs and fit preferences.

| Shape | Revised marks | Heavy coverage | Layout time | Sampled edge disagreements |
|---|---|---|---|---|
| FCA | 23 | 5.66% | .518 s | 0 |
| HCA | 13 | 6.08% | .019 s | 0 |
| HFT | 1 | .50% | .128 s | 0 |
| FBCH | 51 | 5.51% | .447 s | 0 |
| RLN | 19 | 5.35% | .074 s | 0 |
| FCV | 92 | 5.46% | .537 s | 0 |

These CPU times exclude imports, decoding, texture processing, publication and
renderer startup. Sampling is not an exhaustive pixel or all-model guarantee.
Whole fleet RAM/VRAM cost remains unmeasured.

## Views and integration

Matched top, angled and underside CPU views are in density-visual-review;
the prior views remain in adaptive-visual-review. They reconstruct exact saved
UVs on neutral gray geometry. Astra judged the underside clearly improved and
the top less perimeter-heavy. The far nacelle remains lightly marked and some
bridge-area marks align in a row. These are not gameplay screenshots.

Matched 1280×720 UE stills are in density-highres-static. The first high-resolution
attempt used the user's fade and advanced tiers too quickly. Telemetry at tick 71
showed tier 2 with zero heavy weight, so those density-highres images cannot be
used as a full-heavy comparison. The repeat used private zero-fade copies,
verified weights [0,0,1], and preserved the saved profile. Other image/lighting
settings were identical. The ordinary live tests retain the user's fade.

21 surface tests, three shared/fragment preparation tests and 144 existing UE
Python tests passed. Four saved fixed-heavy pieces, live shading, rejected layout
changes and stable retained counts passed with the new maps. Damage roughness
changed 236 heavy pixels and zero clean pixels in its isolated GPU check.
Both parent ships and all eight saved pieces publish the new layout version.

Four baseline native fixtures passed 60 commits each. The six-owner revised
damage fixture passed 120 commits, zero invalid/partial and 62 damage events.
Both calibration and cohort preflight returned exit 0. All five saved profile
hashes are unchanged from the task start. The compiled UE package is unchanged;
fresh source qualification records cover the Python algorithm change.

361 duplicate working texture files, 138,348,544 bytes, were removed only after
matching retained SHA-256 originals. The manifest is
density-working-texture-duplicates.json. Useful comparisons and receipts remain.

## Scope and next action

The candidate is ready for sponsor visual comparison using the same appearance
launcher and surface-rim-proof-20261211.json. There was no SFC run during this work.
Visual acceptance, other artwork families, universal model coverage and fleet
performance are still open. No default adoption, commit, push or merge.

Epic's current FMeshSurfacePointSampling documentation and pinned 5.8.4 header
were reviewed. It supplies spaced oriented sample points, not the full artwork,
fitting and coverage objective. Current preparation runs in Python upstream of
UE, so no new C++/IPC boundary was added just to call it.
https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/GeometryCore/FMeshSurfacePointSampling/ComputePoissonSampling

Official Obsidian CLI works outside the sandbox. Prior claims that the app was
closed were incorrect. Existing project tracker and restart note were updated and read back against this repository checkpoint. The restart brief has exactly two substantive paragraphs.
