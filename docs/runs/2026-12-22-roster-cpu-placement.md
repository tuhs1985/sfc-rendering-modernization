# CPU placement and layout reuse, December 22

Follow-up to the [cold worker pilot](2026-12-22-roster-worker-pilot.md). These are isolated CPU experiments on the i7-13700KF. Only the disposable idle-priority child threads use affinity. The production launcher and Windows scheduling policy are unchanged.

## Why the CPU time doubled

A second worker is not sufficient to explain the slowdown. The *same* LPFT seed and profile needed twice as much CPU time on an efficiency core even with one worker. Two simultaneous jobs on separate performance cores each stayed near the fast single-worker time. The unpinned pair landed on efficiency cores at 272 of 274 observed phase, fit and scoring calls. These are call samples, not a continuous trace. The earlier run did not log cores, so its exact placement cannot be reconstructed.

| LPFT layout 0 | Wall seconds per worker | Main-thread CPU seconds per worker |
|---|---:|---:|
| One performance core | 7.41 | 7.22 |
| Separate performance cores | 7.92, 7.58 | 7.55, 7.28 |
| One efficiency core | 19.74 | 14.48 |
| Separate efficiency cores | 20.37, 18.73 | 15.58, 15.05 |
| Automatic, one worker | 16.34 | 14.91 |
| Automatic, two workers | 17.54, 17.46 | 15.67, 15.52 |

Windows reported efficiency class 1 on logical CPUs 0–15 and class 0 on 16–23. These indices apply only to this host. Idle-priority scheduling, parking, competing work and clock rates can all affect results. The normal launcher does not request the pilot's idle priority. Avoid hard-coded affinity, system-wide settings and assumptions that the player always experiences the same penalty.

## Reproducible checks

From the primary checkout run `tools/ue_wrapper/profile_roster_cpu.py` with the same game and profile arguments as the pilot. The following examples use this machine's topology. All cases use the original CPU builder and temporary folders. Times exclude process launch and atlas generation.

```text
--cases auto,auto 6,10 18,22 auto 6 18
--model fca --paired --cases 6,10
--model lpft --paired --cases 6,10
```

The paired test compares variant 1 from a worker that has built variant 0 against an independent cold variant 1. Both use separate processes because the generator temporarily changes module state. All caches live for one model, LOD, artwork, profile and damage family. Reuse includes the exposed skin, per-face samples and inverses, visibility projections by geometry and view, and normal distances for identical triangles, faces and point arrays. Keep seed-specific candidate selection, fitting, packing, rotation, coverage evaluation and atlas rasterization separate. A warm job also benefits from warmed imports and allocator state.

## Reuse results

| Hull, variant 1 | Cold | Reused | Reduction | Cold / reuse peak working set |
|---|---:|---:|---:|---:|
| FCA | 94.67 s | 52.06 s | 45.0% | 348 / 410 MiB |
| LPFT | 7.92 s | 5.39 s | 31.9% | 308 / 354 MiB |

All four layout hashes matched the independent [pilot](2026-12-22-roster-worker-pilot.md) exactly. Atlas creation was outside this second experiment. Both reused five projection requests and one each of skin, face sampling and thickness. The FCA's first variant took 79.34 seconds while it populated the cache. That gives about 24% savings for both variants together against the first plus a cold second. The tests used the same saved profile without writing it. Each comparison is one run under shared machine load.

FCA variant 1 cold thread times included 12.91 s for skin generation, 3.31 s for sample setup, 15.09 s for thickness (inside regional balancing), 6.75 s for initial candidates, 36.30 s for repacking, 7.84 s for rotation and 9.66 s for validation. Reuse cut validation to 0.97 s and initial placement to 3.88 s. Repacking still took 36.13 s. Use the probe's thread_cpu for the measured variant. The worker's cpu and peak_bytes are cumulative process counters.

## Decision

Test at most two independent hull workers initially. Group variants of the same hull and LOD together. Start with a single worker if memory headroom is uncertain and limit the retained projection data before enabling this for larger models. Measure on more complex hulls and at normal launcher priority. Do not infer a universal memory cap from two hulls. Keep the serial writer, cancellation, verified checkpoint reuse, resume and rollback under test before rollout. Profile the fitting and scoring work within repacking for optional GPU use. These checks change no production defaults.

## 5P.2 — launcher backend verification

The explicit preparation backend now schedules at most two independent hulls, one isolated process per cold model. Variants for one source, LOD, family, artwork and saved profile reuse exposed surfaces, sample data, visibility projections and thickness. A change of identity clears the cache. A warm checkpoint does not launch a worker. The parent serializes progress and verified checkpoint writes, joins results in roster order and remains responsible for publishing the selected generation. Production does not change thread affinity or Windows priority.

Memory admission uses the smaller of available physical memory and commit headroom. At 6 GiB or more allow two active hulls and reuse across variants. Below that or when Windows cannot report available memory, admit one and skip retained geometry. This is an admission rule. Existing work can finish while the queue drains. Below 1 GiB stop with an error and retain checkpoints. Projection storage is limited to 64 MiB of array data per worker. This does not cap model complexity or total process RSS. The thresholds are conservative pilot choices, not proven minima.

- Six worker tests exercise concurrency, peer shutdown, pressure, cancellation, projection budgets and invalidation. Thirty enhancement tests cover installation, reuse, rollback, interrupted switches and corrupted data.
- The private process test caught an interrupted buffered pipe close masking cancellation. Unbuffered input fixed it. The rerun passed low disk, cancellation and resume, interrupted publication, invalid and redirected inputs, corrupted layouts, atlas-only repair and warm reuse.
- The actual development preparation command ran in a disposable wrapper with the test game as read-only source, the Progressive-01 profile and custom artwork, two variants of the FCA and LPFT. Both hulls began together. Cancel after the first completed PF atlas left no selection. Resume reused that PF checkpoint and started the interrupted FCA again.
 Recovery selected the new generation at 443.6 seconds, including 199.3 seconds after the last rasterized event. That interval includes other preparation and publication work and needs separate profiling. The warm run reused all four entries without building and selected at 4.1 seconds. All four layout files and all four atlas payloads matched the serial SHA-256 values on both passes. FCA worker peak reported 414,199,808 bytes. Pressure thresholds were exercised with simulated memory readings. Full roster memory, packaged launcher and GPU work remain untested here.

## Custom sheets first

The old launcher finished stock placement, then placed the custom stamps serially. In a separate FCA 0 trace the second pass spent 38.68 s rebuilding the exterior and 160.83 s in three attempts. This explains the source of the delay without assuming the previous run had the same timings.

Custom placement now runs inside the two hull workers, sharing the exterior across variants when memory permits. Equally sized tiers use one bilinear alpha lookup. The winning charts supply positions and rotation for a separate SFC backup atlas with uniform scaling around stock patch centres. Derived checkpoints remain separate from stock-only generation. Existing verified pairs can be reused. Stations, unsupported custom placements and stock-only jobs retain the original generator.

| FCA and LPFT, two variants each | Before | After |
| --- | ---: | ---: |
| Cold selection | 688.17 s | 371.67 s |
| Last backup raster to selection | 489.08 s | 3.78 s |
| Warm selection | 4.00 s | 6.17 s |

Timed command start to selection with separate disposable source snapshots and wrappers and the same Progressive-01 profile. Runs overlapped under variable load and automatic CPU scheduling. The observed 46% reduction is indicative only. Warm time increased in this sample. FCA variant 1 still needed 132 s to place. Investigate fitting and raster costs before scaling up.

The four custom atlas SHA-256 values matched the installed library. Backup atlas hashes changed as expected. All four had nonempty tags and offline resolution returned original art after simulating missing custom bindings. Eight worker and thirty enhancement tests passed. Both profile hashes were unchanged. No installed launcher changes, GPU or gameplay tests, or visual approval of fallback appearance.
