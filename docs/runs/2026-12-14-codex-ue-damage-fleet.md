# 3A.4 — Damage under repeated FCA load

UE 5.8.4, isolated D3D12 AtlasProof at 1920×1080. The lookup atlas led on typical draw cost. Conforming decals prepared faster and used smaller layout buffers. 3A.5 selects the atlas for further implementation. Neither method has live fleet qualification here.

## 3A.5 decision

Use a dedicated lookup atlas for persistent damage. It maps points on the hull to original damage artwork, so expanded cards can reuse the same placement and live shading controls. Share prepared data across identical hulls and keep damage level and repair independent per ship. Retain ordinary mapping for unsupported regions and absent, incomplete or stale data. Never delay initial drawing to build an atlas.

The [lookup proof](2026-12-13-codex-ue-damage-atlas.md) and [mesh comparison](2026-12-13-codex-ue-damage-mesh.md) support this choice. Repair reversed exactly. Depth-only decals lost up to 41.5% of heavy damage in the two near FCA cases. Restoring coverage required copying visible faces and matching the winning face per pixel. The atlas avoids that copy and had lower median GPU time at every tested load. Its larger layouts and longer offline preparation are real costs. Measure full layouts before committing to storage or claiming fleet capacity.

Do not add a hybrid. Persistent damage has no demonstrated need for a second overlay. Faster offline decal preparation would not remove atlas preparation in a hybrid. Reopen only if independent, short-lived impact marks become a requirement or a measured atlas limitation warrants it. Before adoption, test synthetic impacts across adjacent surfaces and owners, fade them away and verify the underlying scar, illumination, depth and owner return unchanged. No hybrid trial or live impact integration was performed.

Proceed to 3B.1 with original artwork as the control. Retain the thin-edge case below for visual testing. Full-layout memory, fragment inheritance, live material response including Lumen and mixed-fleet insertion still need qualification. The decision changes no shipped code or user settings.

## Workload

Repeat the same exposed 8,743-triangle FCA with one scar per hull, testing placements 52 and 152 separately. The grids fit 1, 18 or 72 instances on screen. Coverage matches within each pair. The two fleet grids cover similar total pixels, about half the solo coverage. This measures repeated assets at changing screen size. Mixed models, full scar sets, lighting, gameplay and end-to-end FPS remain unmeasured.

Three series used forward order, reversed method order and a half-pixel vertical shift. Each included two blank controls and twelve measured jobs. Change severity over 159 frames and omit the first 39 from timing, leaving 720 samples per method and count. The D3D12 timestamps span hull, overlay and diagnostic export, including the decal visibility copy. Both paths use three draws in this harness. Startup, preparation, uploads, subsequent normalization and readback are outside this interval.

| Ships | Method | Median ms | p95 | p99 | Max |
|---:|---|---:|---:|---:|---:|
|1|Atlas|0.073|0.082|1.284|1.419|
|1|Decals|0.105|0.129|1.311|1.416|
|18|Atlas|0.074|0.082|1.274|1.284|
|18|Decals|0.117|0.135|1.305|1.379|
|72|Atlas|0.124|1.284|1.347|1.529|
|72|Decals|0.214|1.406|1.436|1.761|

Both show occasional long samples. The 72-ship median gap was 0.090 ms. Separate D3D11 normalization measured 0.0348 ms median for both over repeated draws of the final output, discarding nine of 69 per job.

## Offline costs

| Method | First build ms | Repeat ms | Layout bytes 52 / 152 | Total upload bytes 52 / 152 |
|---|---:|---:|---:|---:|
|Atlas|657.86|595.64|3,453,600 / 5,445,984|7,438,656 / 9,431,040|
|Decals|98.16|97.91|619,112 / 940,136|4,604,168 / 4,925,192|

First conversion after reading inputs versus median of three rebuilds in process, summarized across jobs. These are per shared layout, excluding OS cold start and file reads. Upload includes 3,985,056 common hull and art bytes. Figures represent logical uncompressed buffers, excluding allocator overhead and upload latency. Decals additionally copy a full 31.64 MiB visibility surface. Common render targets and returned planes are shared costs. No preparation was added to game startup. Active profile and layout hashes stayed unchanged.

## Return checks and visual risk

All 42 final frames including six blanks passed. After GPU completion, an independent D3D11 device on the same adapter opened D3D12 shared textures. The production sfc_ue_output::Normalizer used a known projection and synthetic owner table. BGRA8 carried diagnostic mask strength and masked red emission, zero blue and hull coverage. Positive depth and owner used separate R32F surfaces. Final readback checked source colour within one code, exact returned colour bytes, depth within 2e-6 with invalid sentinel -1234, and exact grid owners and orientation. Both methods matched on hull coverage, depth and owners. This exercises in-process normalization only. Live receiver admission, cross-process scheduling and SFC composition remain outside the proof.

Scar 152 on 18 ships showed 162 pixels differing by more than 0.1 in damage alpha on two thin faces (75 and 1563). One projected triangle was about 1.67 pixels tall. Some pixel centres fell within 0.001 pixel of an edge. Reversing order reproduced the difference. Shifting half a pixel removed those outliers. Absolute differences summed over the image and divided by atlas signal fell from 3.98% to 0.35% for alpha and 10.68% to 0.12% for emission. At 72 ships alpha disagreement fell from 4.40% to 0.80%. This suggests different edge rounding when subdividing thin triangles. It does not establish which image is correct or whether a player would notice.

## Repeat

Use the existing isolated fixtures with the Windows project Python from the repo root.

~~~text
python tools/ue_wrapper/run_atlas_probe.py --engine C:/Project/Dependencies/UE_5.8 --game C:/Project/SFC-Remix-Return-Test --profile artifacts/ue-foundation/appearance/profiles/surface-packing-proof-20261212.json --mesh-only --fleet
~~~

Omit --mesh-only to regenerate lookup inputs. Ran the build, three atlas_fleet.py preparation / DamageAtlas -FleetBench / --check sequences and --summary individually. The combined launcher invocation remains untested. Receipts under artifacts/ue-foundation/atlas-proof/isolated/Saved/Atlas include fleet-warm-forward.json, fleet-warm-reverse.json, fleet-warm-shifted.json, fleet-summary.json and fleet-settings.json. Raw fleet buffers retain the last series. Use those warm series over exploratory results. The previous ScarMesh GPU regression and atlas_mesh.py --check passed after instancing. 169 damage tests passed.
