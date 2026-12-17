# UE damage lookup proof, December 13

OpenSpec automate-library-damage-layouts 3A.2. UE 5.8.4 D3D12 standalone editor commandlet, separate project and outputs. No game, live profile, active layout, package or cache format changes. See [the remap decision](2026-12-13-codex-local-scar-recovery.md).

## Scope

The input is a 320 m square sampled at 512 square pixels with 36 physical stamp cells and 2, 32 or 2048 original triangles. A matching window on the largest real XSS triangle exercises multiple stamps on a single face. Remap entries for FCA #52 and #152 use the approved chart coordinates and the same physical cuts. Neither test represents whole-ship density. The independent analysis surface uses the existing exposed faces, physical coordinates and per-corner barycentric addresses. No changes to game UVs or source topology.

The Canvas control rasterizes projected triangles with bilinear baked masks. Direct batches clip the same cells to triangles, or subdivide the FCA faces near cut fades. These are 2D sampling controls with deterministic drawing order, not UE scene decals. The compute shader receives a CPU-rasterized address buffer, with two guard texels in each FCA chart. It filters only within matching tags, samples original art and applies independent material gains. Each lookup point uses 16 bits each for U, V, cut fade and chart identity. The 512 square address buffer, GPU readbacks and explicit GPU wait exist only for diagnostics.

## Results

Mean heavy panel coverage was 15.44305% on all three mesh densities. The complete lookup buffers matched within 0.00001. Heavy coverage on XSS was 13.82946%. Each GPU test rendered light, medium, heavy, medium, light with exact reverse equality. A sixth pass doubled emission and halved roughness with bit-identical coverage and colour. The material probe tests alpha, red diffuse, red illumination and roughness, not RGB lighting or Lumen. The initial compiler rejected a grouped uniform declaration. Separate declarations fixed it. Four ACL animation compression warnings persisted with zero UE errors.

Relative errors sum absolute differences over three severity levels and divide by the corresponding direct CPU reference sum. Memory is lookup data only, excluding original shared art, geometry, allocator overhead and the diagnostic image buffers.

| FCA | Pitch relative to full | MiB | Mask error | Illumination error |
| --- | --- | ---: | ---: | ---: |
| 52 | 1 | 3.28 | 0.379% | 0.796% |
| 52 | 2 | 1.08 | 1.473% | 3.139% |
| 52 | 4 | 0.53 | 4.273% | 8.553% |
| 152 | 1 | 5.18 | 0.210% | 0.064% |
| 152 | 2 | 2.00 | 0.676% | 0.129% |
| 152 | 4 | 0.86 | 2.237% | 0.316% |

At full density (78.125 m per 256 texels), average absolute error at sampled face boundaries was 0.00087 and 0.00031. The baked mask controls had relative errors of 5.80% and 5.16%. The direct batches had 0.56% and 0.30% using 6,449 and 9,793 triangles. Unfiltered refinement needed 46,368 and 26,597 respectively. Conservative bilinear pigment bounds reduced that cost without changing the reported measurements. Neither triangle count represents a finished decal renderer. Keep the full lookup for reference. Judge sparse storage after profiling more than a single mark.

The 12% relative and 0.025 edge limits are exploratory rejection bounds, not visual acceptance. The proof does not measure mip selection, whole-hull memory, world-space sorting, projected bleed, owner/depth, fragments or game frame cost. Next is 3A.3. Use the same charts for real 3D mesh batches and a gap projection control. No renderer decision yet.

## Repeat

Use the documented Windows Python with NumPy and Pillow. Preserve thresholds/geometry.npz, fits.json, ranking.csv, damage-source.json and continuity/repair-review/fca.json from the previous run. The tool checks the saved profile, game geometry and art against the existing pins. The isolated build may create a 2.4 GiB precompiled header and populate Unreal's shader cache. Cold shader compilation is separate from game startup.

~~~powershell
& $py tools/ue_wrapper/run_atlas_probe.py --engine C:/Project/Dependencies/UE_5.8 --game C:/Project/SFC-Remix-Return-Test --profile artifacts/ue-foundation/appearance/profiles/surface-packing-proof-20261212.json
~~~

Local receipts are in artifacts/ue-foundation/atlas-proof/isolated/Saved/Atlas. Read jobs.json for face counts and mask bytes, metrics.json for Canvas, lookup.json for shader results. Do not ship generated inputs, readbacks or copied game art. The normal launcher never calls these tools.
