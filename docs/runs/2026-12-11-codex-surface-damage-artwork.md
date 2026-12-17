# Original damage artwork on hull surfaces — December 11

Local codex/damage-texture-followup, uncommitted. Sponsor rejected invented
black filler and stretched planar detail in the 17:53 screenshot. Sponsor then
approved preparing layout at launch, keeping shading live. Existing profiles
and original assets remain unchanged. No SFC launch during this increment.

## Finding and implementation

The old Volume mode made coverage independent of image alpha and introduced
a dark constant in empty artwork regions. Three unattenuated plane samples
created tangent streaks. Surface stamps replaces that mechanism in a separate
optional material, SourceLitSurface. It unfolds connected local hull patches,
fits shared corner coordinates across curved loops and samples original artwork.
Empty alpha contributes nothing to colour, SI or roughness. No generated black
coverage. Geometry topology, rather than source UV/material splits, joins faces.

Preparation is cached per geometry/settings. Geometry hash includes original
geometry identity to prevent collisions. Parent oriented triangles and qualified
vertex maps transfer exact per-corner layout to fragments. Shared instances use
the same deterministic layout. Variation phases a geometry-specific lattice.
No per-frame solver, renderer architecture or native payload changes.

100m tile means physical image density, not a literal 100m scar. Three source
scar centers and support regions are based on the original 256px standard
damage/SI sheets. Rotation/offset affect layout at launch. The fit permits
bounded local distortion and skips folds, ambiguous joins and overlapping patches.
At default100m, saved FCA accepted8 of23 area-derived target placements. This
is an artistic placement target, not a hull/instance cap. Some tile extremes
accept none and retain legacy damage mapping for that owner. No universal
topology, all-model placement density or organic/starbase-family qualification.

## Evidence

CPU-only tools damage_surface_spike.py and inspect_damage_surface.py established
the local wrap. One original right scar across the saved rim reduced painted
area edge-stretch P99 from1.56 to1.071 using fitted shared coordinates, with some
area enlargement. This is not an isometric mapping promise. Single-patch UE
probe gpu first used an incomplete manifest and did not apply damage; gpu-02
used the nine-pair manifest, confirmed heavy tier and original source hashes.
These isolated-art copies are diagnostic only, not normal runtime assets.

Application modules damage_surface.py and damage_surface_preparation.py have
16 focused tests including the development topology probe. 144 existing UE
Python tests passed. Appearance self-test passed5093checks/118fields.
Shipping C++ build and material cook passed on pinned UE5.8.4 CL58902052.

Saved2intacts/8pieces published optional UV/region data. Four piece GPU checks
passed in Shipping/surface-20261211/qualification-02. Live tint changed10530
pixels, restore within6 pixels above5levels, tile and mode changes rejected.
Resource build counts stable. Earlier live fixture produced images but failed
during window shutdown. A diagnostic-only extra bounded30-second drain after
already-requested close allowed repeat normal exit. No game shutdown policy change.
The fixture camera was restored to prepared-03; it had accidentally received
the synthetic camera adjustment twice during new preparation.

Damage SI boost brightened23 heavy pixels. Damage roughness changed175 heavy
pixels and zero clean pixels. Original calibration and comparison settings
preserved. Tests use the existing source tier and repair mechanism.

Four baseline native GPU fixtures passed60commits each. Six-owner Surface
damage fixture passed120commits, zero invalid/partial, all owners and62damage
events. These are standalone native Acquire/Commit fixtures, not gameplay.
Both calibration and cohort replacement preflights passed with the new profile.

Installed package and UI have verified backups under
Shipping/rollback-surface-20261211. Source-pinned build is in Shipping/surface-20261211.
361 fresh duplicate working texture files,138348544bytes, were removed only
after SHA-256 comparison to retained originals. Manifest is in that staging root.
Useful results, image comparisons, rollback and source captures remain.

## Sponsor checkout and remaining work

Use the appearance launcher and select surface-rim-proof-20261211.json.
It copies the latest Volumetric test tuning, changes mode to Surface stamps and
uses a separate30degreeY layout rotation proven to cross four top/rim edges.
surface-test-20261211.json preserves the zero-rotation layout for comparison.
No automatic default adoption. Layout controls are launch-only; shading/fade live.

Inspect actual artwork across saucer/rim and other material boundaries, turn
the camera, watch damage and repair, and check fragments. Live artistic
acceptance, fleet preparation/GPU/RAM/VRAM cost and other model/family coverage
remain open. Large tiles may leave fewer marks or use legacy mapping.
Obsidian mirror remains pending while the app is closed.

## Upstream reference limits

Epic's current UV-channel and lightmap documentation explains dedicated mesh
coordinates and that automatic lightmap generation repacks existing islands.
It does not provide this runtime scar solver. Current web pages are5.9, while
the actual graph and code above were built/tested with the pinned5.8.4 engine.
https://dev.epicgames.com/documentation/en-us/unreal-engine/using-uv-channels-with-static-meshes-in-unreal-engine
https://dev.epicgames.com/documentation/en-us/unreal-engine/generating-lightmap-uvs-in-unreal-engine

## Sponsor run review — 18:30 Eastern, December 11
Sponsor reports damage only on the saucer and requests particular attention to
the rim. Recording OFF calibration removed working run files after normal exit.
No new screenshot is present; the newest available game screenshot is still
the rejected17:53Volume test. Do not use it to judge Surface stamps. The saved
profile after this run is Surface stamps,100m,Y30,other rotation/variation zero.

Astra6.3medium independently reran the exact saved FCA layout in memory. UVs and
stats match the prepared shipping input. Installed native qualification hash
matches current damage_surface.py. There is no evidence of stale mapper code.
All14 wrp* seed attempts and all5 pyl* attempts failed the fold check. Exactly
zero wrp*/pyl* faces have a prepared stamp among953 assigned faces. Hull attempts
were7overlap,1fold,1accepted. This establishes a preparation/fit omission for the
nacelles and pylons; they were not silently dropped by UE or the native gate.

Heavy source artwork CPU sampling at >5% brightness and32triangle subdivisions
found ink on177bot,94top,28hull,11snsrsid,8rimrht,8rimwin,7rim,3rimaft,1neck faces.
Most mapped area is on the saucer/underside. User-visible upper views can therefore
look saucer-only even though a few body faces contain artwork.

Four top/rim shared edges have identical endpoint UVs and scar IDs. Of501
samples/edge,472/179/51/405 contain heavy artwork. Three rimrht and three rimwin
edge crossings also contain artwork. This supports prepared-map continuity;
it is not a live screenshot or visual acceptance. The source image, alpha,
SI and roughness use those same coordinates in the qualified material.

Next correction should address fitting marks to narrow curved surfaces.
More workers, a new return path or merely more seed attempts cannot solve
all19attempts folding. Test smaller complete artwork footprints with shared
edge coordinates and exposed fit statistics, keeping current profile values.
The reviewer proposed shrinking chart boundaries while preserving density.
That may cut visible artwork at a chart edge, so it is not yet an accepted
solution. Qualify that issue or rescale complete scars into supported patches.
No runtime or profile edits, builds, GPU/game runs, commit or push in this review.
