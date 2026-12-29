# 5P.3 — optional GPU preparation, December 22

**Decision** — pursue a guarded rasterizer pilot. Defer launcher adoption and general GPU fitting. No customer hardware requirement or runtime change. No files from the probe can enter a prepared library. A mismatch or unavailable driver leaves the existing CPU builder untouched.

## Scope

[Offline Python harness](../../tools/ue_wrapper/benchmark_card_gpu.py) and [OpenCL kernels](../../tools/ue_wrapper/damage_kernels.py) on one RTX 4070 Ti, LOD 0, variant 0, Progressive-01 with 256-pixel stamps. The harness reads the same ships, profile and sheets as the launcher. It holds a single exposed surface in memory per hull and uses the improved CPU solver as the reference. No SFC, UE, active library writes or changes to launcher qualification.

The fitting probe moves the repeated bilinear alpha sampling to the GPU. Candidate generation, unfolding, scoring and selection stay on CPU. Rasterization sends packed triangle transforms, normal frames, tags and stamp planes to the GPU. CPU handles rectangle packing, continuation and cut comparisons. Blocking transfers, kernel synchronization, dispatch, CPU work and readback are in the measured phases. Process startup and shared work are separate.

## First attempt only

| Hull | CPU fit | GPU-assisted fit | CPU raster | GPU raster | Match |
| --- | ---: | ---: | ---: | ---: | --- |
| LPFT | 4.885 s | 3.799 s | 2.374 s | 0.401 s | Exact |
| FCA | 18.572 s | 10.607 s | 6.835 s | 2.762 s | Two texels differed |

Both fits selected identical charts. On FCA, the raw GPU raster differed in two texels of a 1024 × 2792 lookup. U, V and the packed lighting values differed, tags and corner addresses matched. Rejected. The hybrid version reruns rectangles where one scar contributes multiple subtriangles to a face on CPU. The rule uses chart inputs alone. It corrected the observed mismatch, though this does not prove the exact numerical cause or general parity. In a separate first-attempt run this covered 1,226 of 9,494 FCA rectangles and 2 of 298 LPFT rectangles across both raster passes.

## Complete custom layout including retries and winner selection

| Hull | CPU | GPU sampling and hybrid raster | CPU rerun | Hybrid raster alone |
| --- | ---: | ---: | ---: | ---: |
| LPFT | 4.006 s | 1.953 s | 4.084 s | 2.839 s |
| FCA | 48.086 s | 40.765 s | 48.163 s | 40.586 s |

Both hybrid runs matched the CPU atlas and corner bytes, winning charts, stamp order and coverage metrics. The first ran GPU first and the second CPU first. These are individual observations under changing system load. The first-attempt measurements above are separate runs. The table excludes shared exterior extraction (13.1–13.2 s FCA and 0.45 s LPFT), startup and sheet upload (0.78 s combined per probe process), SFC backup rasterization, disk verification and publication. Do not extrapolate to full roster times or compare directly to the earlier two-variant cold build.

| Hull and pass | Dispatches | Upload | Kernel and sync | Readback |
| --- | ---: | ---: | ---: | ---: |
| LPFT both | 3,386 | 79 ms | 63 ms | 58 ms |
| LPFT raster only | 2 | 6 ms | 26 ms | 4 ms |
| FCA both | 11,582 | 1,629 ms | 1,488 ms | 541 ms |
| FCA raster only | 6 | 53 ms | 378 ms | 41 ms |

The FCA spent much of its time outside GPU kernels. Raster alone saved 7.58 s with six calls. The additional LPFT benefit from GPU fitting warrants testing batched candidate scoring later. A production trial should reuse one device context across hulls, broaden hull and driver coverage, verify cancellation and simulate device failure with full CPU retry before publication. No integrated device-loss recovery was tested here.

## Reproduction

Run the benchmark with the project Python, passing --game, --profile and --pack paths followed by lpft fca. No options exercises raw rendering and should reject the observed FCA mismatch. Add --hybrid for first-attempt repair, --hybrid --full for retries and --hybrid --raster-only for the CPU-fit comparison. Requires Windows, the existing geometry dependencies and a double-precision OpenCL device. The tool tests the first GPU on the first platform and exits without publishing.

## Worker integration

The subsequent development build uses batched CPU visibility at the original depth tolerance. A 256-cell XY grid narrows comparisons without reducing the 96 views. Dense projections revert to the reference loop. Only the isolated preparation worker can enable GPU use. With at least 6 GiB available memory and commit headroom, it checks Windows OpenCL devices for compiler, FP64, memory and work-group support. It prefers the eligible device with most reported memory. It tests blocked and exposed rays, exact raster parity and warm raster speed. SFC_DAMAGE_CPU_ONLY=1 disables this in the invoking environment.

The GPU handles visibility rays and compatible custom atlas rasterization. CPU retains fitting, ambiguous visibility, repeated stamp subtriangles, SFC backup rasterization and unsupported inputs. Driver errors disable GPU use for the worker. A lost child gets one CPU-only retry. A degenerate candidate remains eligible for normal placement retries. No profile field, runtime import or persistent device preference is required.

- Integrated CPU and GPU geometry matched on FCA, LPFT, LCA, ZCL and ZCV. The earlier 96-view reference comparison matched all five.
- Two variants each on FCA and LPFT using Progressive-01 in a disposable wrapper selected in 97.84 s cold and 3.01 s warm. All four custom atlas digests matched installed reference data. A separate forced CPU-only LPFT worker matched too. Hardware was one RTX 4070 Ti. Earlier timings were under different load.
- 50 focused tests passed, including synthetic failure and child retry tests. No physical device removal or full roster qualification. Player allowlist updated. Installed launcher unchanged.
