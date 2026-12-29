# Roster preparation handoff • December 22, 2026

## Restart brief

Work in `C:\Project\SFC-Modernize Engine`, branch `codex/damage-layout-variants`, HEAD `1a3c4ec` at transfer. The side conversation finished [OpenSpec 5P.1–5P.4](../../openspec/changes/automate-library-damage-layouts/tasks.md#5p-explicit-roster-preparation-performance) in development source. Changes are uncommitted and include untracked modules, tests and reports in the same checkout as the main chat’s graphics work. Inspect Git status and individual diffs before staging anything. Preserve the main chat’s AA work and pending gameplay review. No launcher was rebuilt or installed here. No roster build is running. The original whole-roster attempt was deliberately canceled.

The sponsor agreed that the normal player experience should use precomputed layouts for the known roster. **Next, plan the precomputed distribution and selective rebuild work in OpenSpec.** This is a proposed next increment. No precomputed pack, automatic installation, or changed-model-only rebuild has been delivered. Keep generation available for user-directed mod preparation. Keep the existing SFC fallback, settings and profiles. Do not generate a roster on startup or during gameplay. Keep all generated files inside the add-on. The prior point authorizations were for individual side-chat tasks. Check the current shared allowance and main-thread authorization independently.

## What changed

- [Worker pilot](2026-12-22-roster-worker-pilot.md) and [CPU measurements](2026-12-22-roster-cpu-placement.md). Two independent hull workers at most. Each keeps reusable geometry for variants when memory permits. At least 6 GiB of both physical and commit headroom enables two workers and acceleration. Unknown or lower headroom uses a single CPU worker without retained geometry. Below 1 GiB stop and preserve checkpoints. The 64 MiB projection budget per worker does not cap total RAM.
- Custom sheets now drive placement. The former serial custom pass repeated work after stock generation. Winning positions and rotations now also produce a separate SFC backup atlas. Its appearance can differ from the earlier independent stock layout. Stock-only generation, stations and unsupported placement keep the original path.
- Batched CPU visibility keeps 96 views and the original depth tolerance. Optional Windows OpenCL accelerates visibility and compatible custom rasterization. CPU handles ambiguous rays, overlapping subtriangles and fitting. The worker verifies device capabilities, visibility, atlas parity and warm raster speed. Missing or failed GPU falls back to CPU. A lost child is retried once on CPU. For a controlled comparison set `SFC_DAMAGE_CPU_ONLY=1` only in the test process environment.
- [GPU evidence and integration](2026-12-22-roster-gpu.md#worker-integration). Development source and player allowlist changed. The installed player remains as it was.

## Evidence and limits

- Copied game read-only source at `C:\Project\SFC-Remix-Return-Test`. Used `artifacts/ue-foundation/appearance/profiles/progressive-01-20261216.json` and `SFCUE/art/damage/Progressive-01/pack.json`. Both saved profile copies retained SHA-256 `C8633F8FFAB71BE2D71F5B575ED54B6DE3A9062E8A2D2A8E3BF846067F4FD9B0`.
- Real development command `tools/ue_wrapper/prepare_enhancements.py prepare` with a fresh temporary wrapper, copied game, saved profile, pack, `--scope pair --variants 2`. FCA and LPFT selected in 97.84 seconds cold and 3.01 seconds warm. All four custom atlas digests matched the installed references. CPU-only LPFT also matched. Earlier 688 s and 372 s measurements were under different system loads.
- CPU and GPU exterior data matched on FCA, LPFT, LCA, ZCL and ZCV. One RTX 4070 Ti only. 50 tests passed across `test_damage_acceleration.py`, `test_roster_workers.py`, `test_ue_player.py` and `test_enhancement*.py`. Simulated failure tests do not qualify real driver loss. No packaged build, gameplay, visual fallback review, AMD/Intel check or full-roster timing in this work.
- Current inventory is 80 ship paths including PFs and 18 stations. Ignore ordinary fighters. Two variants give 178 requested slots before LOD expansion, reuse or unsupported cases. The earlier 30–60 minute estimate is speculative. The under-five-minute goal is aspirational. Neither is a measured roster result.

## Proposed acceptance checks

1. Define a portable manifest using existing source, geometry, LOD, layout, variant, artwork and placement identities. Separate changes that affect placement from shading-only changes. Audit redistribution rights and sizes before packaging. Exclude proprietary source models, personal settings, local paths and captures.
2. Prove a clean add-on can import verified prepared content without starting generation. Test one edited hull, a new hull, missing content, different settings, corruption, cancellation, rollback and an unchanged second run. Keep unaffected models usable. Review storage and free space before a full build.
3. Requalify and stage the combined launcher in a separate destination when the main build is ready. Compare CPU and automatic paths with the same settings. Verify stock fallback and the normal gameplay path before release. Do not replace an active checkout or assume a merge is approved.

## Files to review

Under `tools/ue_wrapper/`, review `prepare_damage_library.py`, `damage_selection.py`, `card_placement.py`, `damage_cards.py`, `library_cards.py`, `library_atlas.py`, `library_layout.py`, `damage_policy.py`, `layout_candidates.py` and `layout_inputs.py`. Include the new `damage_acceleration.py`, `damage_compute.py` and `damage_kernels.py` with `tools/release/ue_modules.json`. The kernels moved from the experimental .cl file into a Python module. Benchmarks are development-only. Review `benchmark_roster_workers.py`, `profile_roster_cpu.py`, `benchmark_card_gpu.py`, the two new worker and acceleration tests, linked run records and the OpenSpec change. Some files contain shared work. This list is a review guide, not a staging command.
