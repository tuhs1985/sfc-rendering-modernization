# Live UE GPU preview, December 15

The model inspector on codex/model-inspector uses the staged UE 5.8.4 project. The SFC wrapper, game files and saved appearance settings were left alone. The [inspector guide](../../tools/model_inspector/README.md#measure-orbit-performance) includes the reproduction commands. Use the same local FCA, Pilot-01, calibration profile and window size throughout.

## Final-build measurements

Each run used a 1430 × 1080 colour target. Each sweep sampled eight seconds after 1.5 seconds of motion. The first pass ran CPU, GPU with file-based camera updates, then GPU with the shared camera. The repeat reversed the two endpoints. Both comparisons used the same time-based orbit. Scheduling changes how many poses get sampled along it.

| Pass and path | Frames/s delivered | Distinct poses/s | Pose age median / p95 ms | p95 gap between poses ms | WPF process CPU seconds | First image s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 CPU readback | 18.38 | 12.38 | 72.4 / 122.6 | 128.2 | 2.66 | 12.98 |
| 1 GPU with file camera | 52.25 | 21.13 | 47.6 / 75.4 | 64.4 | 2.66 | 12.20 |
| 1 GPU with shared camera | 44.13 | 37.88 | 47.0 / 63.2 | 47.2 | 1.42 | 13.05 |
| 2 GPU with shared camera | 52.00 | 34.50 | 48.8 / 68.2 | 51.0 | 1.52 | 13.08 |
| 2 CPU readback | 19.13 | 14.25 | 71.5 / 108.6 | 129.2 | 2.86 | 13.26 |

Distinct pose rate averaged 2.72 times the CPU path. The GPU path with the original camera exchange delivered many repeated views. The shared camera removes the per-pose file and acknowledgement round trip. The first image still requires UE startup. Development measurements varied with load, including an earlier CPU baseline at 17.75 poses/s and an intermediate GPU run at 50.5. The final-build rows govern the comparison.

Age starts when the scripted camera moves and ends at WPF image submission. It excludes monitor scanout. Poses use sequence IDs, with separate image checks at the two endpoints. CPU time covers the inspector process during the full 9.5 seconds of motion, excluding Python and Unreal. No whole-system CPU or GPU utilization claim. The initial WPF images differed from CPU by mean absolute RGB channel values of 0.038 and 0.169 out of 255 on the shared camera path. Both sweeps changed the displayed image. Image checks run outside the timing window.

## Implementation and verification

The staged exporter follows SFCOutputProducer.cpp for D3D12 allocation, RHI transitions, texture copy and completion fence. A matching D3D11 adapter imports colour only. A D3D9Ex surface supplies opaque colour to D3DImage. No CPU colour readback in ordinary GPU operation. Three bounded export slots skip stale completed frames. D3D11 completion guards release and D3D9 queries protect transfer surface reuse. Model, art, profile and extent changes still refresh scene data.

Early trials froze on WPF lock contention. [WPF LockImpl](https://github.com/dotnet/wpf/blob/main/src/Microsoft.DotNet.Wpf/src/PresentationCore/System/Windows/InterOp/D3DImage.cs#L537-L567) increments the nesting count even after a timeout. The viewer now balances that call and the benchmark rejects stalled delivery. The GPU resize and picking check passed. A forced failure after the first shared image switched the same session to CPU. Camera, damage, resize, picking and stop completed there too. Separate GPU checks exercised the rejected profile, restart, rotation and repair. Sixteen Python tests passed. Artist assessment of live responsiveness remains open.

Local results stay in ignored artifacts/inspector/checks. The second pass replaces the endpoint images and summaries. The first pass summaries are retained in orbit-first.json. No captures, compiled binaries or personal profiles belong in Git.

## Lighting orientation and rotation

The identity pose had left MOD +Y up while the UE profile expects SFC +Z up. Use [Run206](2026-10-26-codex-light-axis-correction.md) with translation removed, mapping local (x,y,z) to (-x,z,y). The FCA bridge sits above the saucer along local +Y and its bow faces local +X. The paired camera basis preserves original framing. Profile azimuth 180 and elevation 15 now place the key toward the bow and above at this reference heading. Gameplay changes heading.

The inspector sends a temporary signed angle separately from camera and assets. UE rotates both source positions and directions about the converted SFC vertical. Snapshot rendering applies the equivalent inverse turn to hull and camera together. The FCA check held asset generation and camera sequence fixed while turning 90 degrees and resetting. At 210 × 159 comparison resolution, mean absolute RGB change on a 0–255 scale was 4.51 on turn, 0.026 on reset vs original and 0.097 between live and snapshot at 90 degrees. The initial test expectation used the wrong lateral sign. Increasing azimuth from 180 to 270 points toward world −Y. The corrected axis and framing checks passed. No new live gameplay claim.

## Snapshot export

The snapshot window offers Save PNG and Ctrl+S. The save action writes the original encoded image through a temporary sibling file after the user chooses a destination. The --check-ue test reduced the window to 420 × 300, saved the 1430 × 1080 FCA snapshot and compared every decoded pixel. The comparison and failed-render retention checks passed. The interactive file picker was not automated. The launcher now builds under artifacts/inspector/desktop, leaving an existing phase4 session undisturbed.

## Art automation and camera framing

Sponsor reported a good function test and called out missing pan. The new pan_camera command shares the right-drag operation. The Pilot-02 desktop test moves the hull right by 0.12 viewport widths and up by 0.08 viewport heights at the focus plane, checks a changed fast image with identical orbit, distance and scar anchor, then checks the inverse movement restores focus within 1e-7. The viewer builds alongside the earlier art-agent executable so existing sessions can finish. Restart the MCP connection to discover the eleventh tool.
