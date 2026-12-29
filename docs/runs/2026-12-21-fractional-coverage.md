# FCA fractional silhouette proof · December 21

Offline only. UE 5.8 rendered the captured FCA at 512 × 288 with AA off. An isolated build shifted the projection to each standard D3D11 8× sample position, then repeated the set with the camera shifted horizontally by 0.375 pixels. Two centre captures supplied the native base. Each position supplied its own rendered colour, owner and depth. This is a reference for what the receiving renderer can do with correct samples. Eight separate renders are too expensive as a gameplay design.

## Outline accuracy

Compare the projected triangle union on a 16 × 16 grid per pixel with scale simulations and measured UE samples. Values are RMS error in percentage points of pixel coverage on the same edge set within each view. They do not measure texture shimmer, motion stability or perceived whole-frame quality.

| Camera offset | Edge pixels | 100% | 125% | 150% | 200% | UE eight samples |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 1,139 | 24.902 | 15.230 | 12.508 | 8.402 | 6.171 |
| +0.375 | 1,134 | 25.328 | 15.459 | 12.765 | 8.563 | 5.986 |

At each individual sample position the projected geometry and UE visibility differed on at most three of 147,456 pixels. The two views contained 789 and 786 partially covered pixels.

## Insertion and cost

A translated, tinted copy of the capture supplied the second owner. The CPU chose the nearest visible owner per sample before submission. Mixed-owner pixels numbered 241 and 240. A lab copy of the insertion compositor exposed its sample mask. The GPU applied straight colour once per covered sample against black, white and blue, with clear depth, depth 0.91 and a foreground occluder on mask 0x65. Both draw orders, two views, dense and reconstructed sparse inputs and D3D feature levels 10.1 and 11.0 produced 144 resolves. No channel differed from its CPU reference by more than one 8-bit step.

Keeping only edges changed 576 and 552 interior depth decisions at 0.91. A sloping surface can intersect a foreground object within an otherwise solid pixel. Preserve all varying depths, even where ownership is uniform.

| View | Full records (100 B) | Additional depth records (36 B) | Extra bytes |
|---|---:|---:|---:|
| 0 | 1,255 | 18,190 | 780,340 |
| +0.375 | 1,257 | 18,194 | 780,684 |

Base owner, colour and depth cost 1,769,472 bytes. Dense eight-sample data cost 14,155,776 bytes. The sparse form retains exact edge colour and sample visibility but uses centre colour in interiors. Counts exclude transport metadata and alignment. All 11 negative cases per view retained the coherent base including stale identity, invalid or missing records and insufficient budget. The 1 MiB test allowance is local to the fixture.

## Replay and limits

Retained local inputs and log in `artifacts/ue-coverage-lab` include the isolated source, paired captures and `final.log`. From an x64 Visual Studio developer prompt with the project Python environment run

```bat
set "LAB=artifacts\ue-coverage-lab"
python tools\ue_wrapper\probe_fractional_coverage.py "%LAB%" --header
cl /nologo /std:c++20 /EHsc /W4 /WX /I"%LAB%" /Itools\remix_runtime tests\ue_fractional_coverage.cpp /Fo:%LAB%\coverage.obj /Fe:%LAB%\coverage.exe /link d3d11.lib d3dcompiler.lib dxgi.lib ole32.lib
python tools\ue_wrapper\probe_fractional_coverage.py "%LAB%" --gpu "%LAB%\coverage.exe"
```

The CPU expanded the sparse data before GPU submission. No live transport, fleet timing, gameplay, temporal AA or vendor plugins were tested. Next prove production within one frame, direct GPU consumption, real generation rejection and fleet cost before enabling TAA. The temporary UE build and intermediate directories were removed after verification (2,975,453,217 bytes).
