# Adaptive complete-scar fitting — December 11

User approved Astra implementation on FCA then other model shapes offline, with
a scoped work allowance through23:11Eastern. One gpt-6.3-astra medium worker
changed only damage_surface.py and its test file. Lead reviewed, independently
audited original-art coverage and ran affected regressions. Local
codex/damage-texture-followup, no staging/commit/push or game launch.

## Change

The source layout now retries complete marks at nine scales from nominal to1/16.
It rescales the full artwork support and its surface coordinates together. It
does not cut visible ink to make a smaller chart fit. Fit checks now include
open mesh edges as well as folds, ambiguity and unresolved frontier edges.
No new model/instance/texture cap or source-format change was introduced.

Saved tile, rotation, offsets, variation and shading values remain untouched.
Tile is the nominal full-image physical size; fit_scales records actual reductions.
The lower search bound1/16 limits repeated solves and avoids reducing arbitrarily
large requested marks indefinitely. Unsupported layouts retain existing mapping;
some parts may remain unassigned. The code does not promise every surface of
every modded model can accept a mark.

Mapping version2 is represented by resulting UV/region/statistics in the existing
derived geometry key. Shared geometry reuses maps. The established parent-corner
transfer remains unchanged. The source, shader, compiled package and return path
are unchanged; this is launch-time preparation. No per-frame new solver or wait.

## Independent offline evidence

Existing audit_surface_coverage.py reads saved neutral geometry and original
standard heavy damage.bmp without loading ship textures, starting UE or writing
settings.96 fixed area-uniform samples/triangle estimate actual pigment rather
than equating chart coverage with damage.101 samples/shared edge compare alpha
on both sides. These are sampled CPU checks, not exhaustive raster guarantees.

Results in Shipping/surface-20261211/adaptive-audit under artifacts/ue-foundation.
Original baseline definition packet SHA-256 matches the FCA capture.

| Model | Accepted marks | Layout seconds | Painted shared edges | Sampled edge disagreements |
|---|---|---|---|---|
| FCA | 23 | .223 | 1088 | 0 |
| HCA | 19 | .037 | 115 | 0 |
| HFT | 1 | .022 | 2 | 0 |
| FBCH | 55 | .195 | 578 | 0 |
| RLN | 19 | .029 | 60 | 0 |
| FCV | 92 | .233 | 1178 | 0 |

Layout timing excludes module import, packet decoding, texture preparation,
publication and renderer startup. It is not full model readiness.
The carrier expands evidence beyond fighters and cruisers. It does not establish
full game coverage or all organic/starbase artwork-family behavior.

FCA baseline8marks becomes23. The same audit changes heavy painted faces:
nacelles0to40, pylons0to17, hull28to76, rim26to37, top93to143, underside170to190.
FCA effective scales were1.0(5marks),.5(3),.375(7),.25(2),.1875(3),.125(3).
The fighter required1/16. Nominal profiles remain100m,Y30 during these comparisons.
Some differences from earlier reviewer face counts reflect bilinear sampling
and sampling density; they are not evidence of different source geometry.

## Verification and limits

18 adaptive mapper tests,3 shared/fragment preparation tests and144 existing UE
Python tests passed. New cases cover narrow curved surfaces, full support at open
edges, continuity and physical scale after resizing. Six earlier development
topology tests remain separate scoped evidence.

Fresh saved publication admitted2intacts/8pieces with parent-derived adaptive
UVs. Existing Shipping GPU qualifiers passed four fixed-heavy pieces and live
shading with layout/mode locked. Roughness isolation changed234damaged pixels,
zero clean pixels. No new UE build was needed because shader and C++ did not change.

Four baseline native fixtures passed60commits each. The adaptive six-owner damage
fixture passed120commits with zero invalid or partial and60damage events. Refreshed
normal native qualification records match current preparation source. Calibration
and cohort read-only preflights passed. Saved profile hashes equal start-of-task
values, including the sponsor's current surface-rim-proof profile.

361 new duplicate working texture files (138348544bytes) removed only after
matching SHA-256 against retained original files. Manifest adaptive-working-texture-
duplicates.json retains the comparison. Useful result JSON/images, original
captures and active qualification inputs remain.

## Next checkout

Use the familiar appearance launcher with surface-rim-proof-20261211.json.
Keep current tuning. Inspect saucer/rim, nacelles, pylons and engineering hull
while damage develops and repairs. Confirm the smaller complete marks are
visually acceptable. Live multi-model/fleet visual coverage and RAM/VRAM/GPU
cost remain unqualified; no default adoption or broad alpha claim.
Obsidian mirror pending while the app is closed.
