# Native AA on the UE ship capture, December 25

## Decision

Keep [200% Adaptive with Triangle Coverage](2026-12-25-whole-ship-aa.md) for 4.3. Neither vendor qualifies for the launcher or inspector in this trial. DLAA improves settled detail on two crops and edges out Adaptive in the pan metric. Both vendor methods increase pooled detail error, capture cost and boundary darkening. Retain the existing spatial path for all machines. No game, installed plugin, profile, package, inspector or production source changes.

## Results

UE 5.8.4 offscreen Development on RTX 4070 Ti. One and six FCAs, aft and bow, 16 measured frames per angle. All paths capture at 3840×2160 and return to 1920×1080 with triangle coverage. Native AA means 1:1 in the UE capture. No vendor upscaling or generated frames. Adaptive runs during spatial return only. Same [3H.1 masks](2026-12-25-whole-ship-aa.md), verified saved controls, 16-sample reference at fixed texture LOD and uncut motion pairs. Lower error is better.

| Mode | Detail RMS | Motion RMS | Settled aft / bow detail RMS | UE capture median / p95 ms | Peak UE MiB |
|---|---:|---:|---:|---:|---:|
| Spatial control | 2.593 | 3.002 | 2.751 / 2.305 | 6.219 / 8.527 | 2515 |
| DLAA | 3.306 | 2.933 | 2.481 / 2.188 | 8.105 / 14.809 | 2945 |
| FSR Native AA | 3.512 | 3.073 | 2.654 / 2.529 | 7.851 / 13.635 | 3058 |

Settled crops use the independent 400% reference at tick 64. Timing uses the last 64 of 80 UE GPU samples per angle, one process per angle. Dedicated memory sampled at 100 ms includes editor overhead and the small preview view. Vendor processing also ran on that view. The spatial control uses the clean project with temporal processing off. Adaptive runs downstream and its cost is in 3H.1. These are capture measurements, excluding compositor and presentation. Repeat before making hardware-wide performance claims.

Both methods exactly matched all 25,741,624 source indices, owner IDs and depths against fresh controls and retained the packed visibility plane in x86 replay. The four measured cuts reset history at 69, 74, 76 and 78. Mean signed change at boundary and depth breaks versus raw colour was −3.05 codes for DLAA and −4.11 for AMD. The previous same-coordinate guard retained 61.9% of inputs and worsened motion RMS to 3.388 and 3.584 respectively. Treat darkening as an open colour problem even with exact geometric coverage.

## Local reproduction

Private copies of the 3D.3 project live in artifacts/v3 and artifacts/f3. Use the same 200% aft, bow and cross inputs as [the temporal replay](2026-12-22-temporal-return.md). The retained local source includes the diagnostic modifications. Use fresh destinations for future captures. Preserve vendor licensing boundaries.

- NVIDIA UE 5.8 DLSS 4.5 plugin v8.9.0 plus StreamlineNGXCommon. Its view extension skips scene captures. The isolated module exposes a test function binding the DLAA family upscaler to the identified colour view. The first test asserted when DLSS was inactive. Set r.NGX.DLSS.Enable and r.TemporalAA.Upscaler to 1 in the test process. Check NGX feature creation at 3840×2160 DLAA, 79 colour bindings and ExecuteDLSS markers. The hook assumes a supported device and enabled plugin. Automatic unsupported-device fallback requires separate engineering before promotion.
- AMD UE-FSR-4_1_2 FSR-580, native quality mode 0 with FSR and editor viewport enabled. The offscreen lab skips the frame interpolation custom present callback and returns null for an absent offscreen viewport after startup assertions. Each view recorded 80 successful full-size dispatches. The actual provider logged 3.1.6.
- Used audit_temporal_return.capture, sample_ue_vram.measure, replay_temporal_return.replay and score_temporal_return at 200% only, using the original spatial control without the experimental area override. Replay files and failed startup logs retained. Both lab compiler caches cleaned. Untimed preflight passed. No gameplay evidence.

The separate moving-owner crossing matched all 4,832,729 numeric samples for both methods. There were 302,613 same-position changes of visible owner across uncut frame pairs. This verifies identity and depth only. Residual colour trails remain unqualified.