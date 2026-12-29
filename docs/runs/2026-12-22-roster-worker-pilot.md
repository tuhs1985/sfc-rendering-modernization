# Roster worker pilot, 22 December 2026

[5P.1](../../openspec/changes/automate-library-damage-layouts/tasks.md#5p-explicit-roster-preparation-performance) covers the CPU layout and atlas stages. This is a local development benchmark. The launcher still runs serially.

## Reproduction

Run `tools/ue_wrapper/benchmark_roster_workers.py` with the project Python, the test game directory and a saved profile path as positional arguments. Repeat with `--copies 2` to include variant 1. The pilot read Progressive-01 (16 December) and the copied FCA and LPFT at LOD 0. Each job starts separate idle-priority processes for the existing layout and atlas workers. Each job uses empty temporary storage. No checkpoint hit, roster lock, selection, custom card binding, break processing, UE, game launch or GPU pass is involved.

For each batch the serial run came first. Wall time includes child startup, verification and temporary cleanup. CPU time covers the worker function. File digests are recomputed before cleanup, then checked for equality across worker counts. Memory is the sum of the largest per-process working-set peaks that could overlap, excluding the coordinator. It is a conservative estimate for this fixture, not a measured fleet maximum.

## Results

| Batch | Serial | Two workers | Elapsed reduction |
|---|---:|---:|---:|
| One variant per model | 93.53 s | 83.08 s | 11.2% |
| Two variants per model | 201.71 s | 196.38 s | 2.6% |

| Two-variant run | Serial layout + atlas (s) | Concurrent layout + atlas (s) | CPU for layout, serial / concurrent (s) | SHA-256 prefixes, layout / atlas |
|---|---:|---:|---:|---|
| FCA 0 | 80.15 + 2.16 | 148.09 + 5.13 | 77.83 / 141.58 | `53a66ca228` / `34050cd156` |
| FCA 1 | 97.35 + 2.35 | 185.13 + 5.48 | 95.69 / 175.88 | `ebd9ffb709` / `489a3c0849` |
| LPFT 0 | 8.10 + 1.78 | 17.31 + 3.99 | 7.75 / 15.88 | `8ce5032fd1` / `4d9e663fba` |
| LPFT 1 | 8.04 + 1.73 | 17.34 + 4.49 | 7.77 / 15.70 | `b590a9bf9e` / `062083106e` |

All layout and atlas digests matched. The larger batch needed about 338 MiB for a single worker and up to 676 MiB for two by the estimate above. Serial layout time was 193.65 s out of 201.71 s. The concurrent FCA layout jobs consumed 317.45 CPU seconds combined versus 173.52 serial. Both were busy. That excludes simple waiting as the sole explanation. It does not identify the resource contention or scheduling cause.

Each configuration was measured once during other work. Keep the current launcher policy. Repeat in alternating order under controlled load and record core placement and per-phase timings. Check reuse of exterior geometry and samples before scaling worker count. Defer GPU execution until a hotspot is isolated and the shared GPU is available.
