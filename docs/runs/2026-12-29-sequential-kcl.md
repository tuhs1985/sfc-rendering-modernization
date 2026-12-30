# Sequential KCL breakup and viewport resize

## Gameplay

Capture 20261229-210602-934772-in-game retired owner 2 and introduced pieces 2, 1, 4, 3 and 0 on consecutive frames. Three appeared in the first matching UE output and only two were inserted on their first frame. Pieces 4 and 0 missed initial UE membership. Frame 2195, the fourth arrival, changed the viewport from 1880 x 940 to 1880 x 980. Its first recorded export signal at 38.63 ms was already beyond the 34.86 ms budget. The receiver first observed it at 54.72 ms and reached pool readiness at 68.86 ms. Frame 2196 reached 34.82 ms with too little time left for insertion. These are elapsed times since offer, not GPU durations. Clock samples of 1185 and 900 MHz bracketed the event by about 608 and 393 ms. They cannot establish causation.

## Controlled Shipping replay

The simulator retires the parent at step 10 and releases one captured piece per observed arrival on steps 11 through 15. It uses the recorded first poses and assets, repositioning the intact controls beside the breakup because their available poses are from startup. It uses the captured 200% Adaptive profile, offscreen Shipping, 1920 x 1080 receiver and unchanged deadline. It does not reproduce SFC draw timing or a full moving camera.

| Trial labels | Change | Offer to pool at event | Missed insertions |
|---|---|---|---|
| live1-4, traced14b | Recorded resize on fourth arrival | 51.2-60.1 ms | 5/5 at step 14 |
| fixed1-4 | Hold size and camera | 20.5-27.8 ms at step 14 | None |
| lens1-2 | Camera and projection only | 21.5-22.7 ms at step 14 | None |
| shift1-4 | Move resize ten frames later | 42.0-44.6 ms at step 24 | 4/4 at step 24 only |
| warm1-2 | Start large then shrink before breakup | 44.0-57.0 ms | 2/2 at step 14 |
| retain1-2, grow1 | Request scene target retention with and without prewarm | 50.8-59.0 ms | 3/3 at step 14 |

All 20 complete traces contained all five arriving pieces in their respective first UE outputs. All 14 resizes missed exactly the resize frame. All six constant-size runs delivered every arrival. The final traced14b had five preload hits, zero misses, 58.81 ms on resize and 24.76 ms next frame. Excluded verify14 had a missing membership trace despite a 57.67 ms resize. The reporter now requires arrival observations. Excluded traced14 failed opening the sandboxed fixture channel before measurement.

## Interpretation and limits

At 200% the color and diagnostic depth targets change from 3760 x 1880 to 3760 x 1960. SFCWorldSubsystem.cpp EnsureSourceExtent requests both resizes and SFCRegistryMode.cpp defers capture until ready. UE 5.8 TextureRenderTarget2D.cpp queues the resize and resource update on the render thread. The controlled timing identifies a resize stall but cannot assign every millisecond to allocation, scheduling, rendering or transfer. Prewarming alone failed. The retention trial requested process-only CVars and did not verify effective values.

Neither the two live membership delays nor the full two-frame miss reproduced. Keep 5Q.B8 open. Separately, native coverage logging in fixed4 and shift4 showed Geometry AA bypass on steps 11-15 and recovery on 16 even with full insertion. Confirm mesh availability and coverage readiness separately before claiming gameplay parity. No player settings or deadline were changed.

Next instrument resize request, render-thread readiness, first capture and GPU completion. Compare bounded reuse of exact-size color and depth pairs under the same controls and check viewport, AA, depth, memory and deadline before staging gameplay.

## Repeat offline

Use the documented Windows Python environment and an unused alphanumeric label per run.

```powershell
& ./tools/ue_wrapper/build_bridge_simulator.ps1 -BreakSequence
& $py -B tools/ue_wrapper/replay_break_sequence.py artifacts/remix-runtime/runs/20261229-210602-934772-in-game fresh14 --resize-at 14
```

Use 0 for fixed, 24 for delayed, or 14 with --projection-only for the camera control. Evidence lives in artifacts/bridge-simulator/sequential/<label>/trial. Compare sequence.json against break-membership.json, native/frames.csv, native.log, receiver-timing.csv and break-preload.txt. Match frame, sequence and hash before comparing membership and insertion. The inputs.json manifest indexes shared generated inputs by SHA-256 under sequential/inputs-by-hash.
