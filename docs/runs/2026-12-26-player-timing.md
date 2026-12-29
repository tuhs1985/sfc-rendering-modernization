# 3Z | FCA startup and whole-ship flashing

The timed checkout `20261226-062156-401904-in-game` logged 17 timeouts in 744 requests, plus four acquired frames without insertion. The latter coincided with the scheduling anchor changing from KFF to FCA. Do not count them as timeouts. The first FCA insertion was 1.977 seconds after the first gate presentation. An anchor timestamp is a proxy for appearance, not a scanout measurement.

## 3Z.1 and 3Z.2 — texture discovery and replay

The development receipt referenced the old ue-compare-aa staging folder. Existing path matching silently selected loose files. The previous qualification matched the receipt and the development package passed source and engine verification. Preserved the receipt in `artifacts/rim28/timing/receipt-before.json` and bound the current receipt to the installed Shipping renderer digest. New development builds record that digest. The capability check validates the selected renderer in the expected package tree, retaining original path checks for legacy receipts and independent release manifest verification. Unsupported builds keep loose loading with a preflight warning.

Replayed the latest asset 2 through the real publisher with its saved appearance, alternating three packed and three loose trials. The 56,018,944-byte pack matched the December 17 061800 FCA pack exactly. Every loose payload matched its packed slice. Median publication 188.3 → 151.6 ms and local Python reads 641.2 → 21.0 ms. File cache was not flushed. These figures exclude engine parsing, GPU work and tactical startup. Do not translate them into a promised swap time. Raw trials in `pack.json`.

## 3Z.3 — observations

The bounded checkout now records receiver QPC samples for up to 8,192 published outputs. Match gate and receiver records within one run by source frame, sequence and cohort checksum. Missing receiver rows and missing fence observations are unknown. CPU observations include scheduling and queue delays. Neither the time to the producer fence nor the following normalisation and acknowledgement interval measures pure GPU execution. No pixel readback is added.

Standalone 1280×720 six-ship camera sweep at 200%, Adaptive, 8× Geometry AA. The historical packet predates damage bounds and its supplemental surface was rejected, so the mapped check uses the latest FCA packet with fixture camera placement. Local evidence under `artifacts/rim28/timing/`. Median milliseconds from the matched samples follow.

| Checkout | Source to receiver | Receiver to render fence | Fence to acknowledgement | Source to pool | Pool to insertion | Full commits | Other frames after first commit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| zoom-before | 7.53 | 4.64 | 0.25 | 12.52 | 0.94 | 60 | 0 |
| zoom-adaptive | 7.32 | 4.66 | 0.24 | 12.34 | 1.28 | 60 | 2 |
| mapped | 10.48 | 5.91 | 0.25 | 16.44 | 1.81 | 60 | 1 |

Mapped registry admitted six with zero rejections, packed reads enabled and 61.7 ms aggregate image time. No matching published receiver samples exist for the three uncommitted sweep frames. Standalone results do not demonstrate a lower flicker rate or establish the cause of every stall.

## 3Z.4 — adaptive deadline

UE cohort replacement alone opts in. For consecutive frames in a generation, update the delivery estimate by 1/8 of the difference to the previous eligible delivery, capped at 40 ms. A gap, missing timing, unrelated outcome or generation change resets the estimate. Freeze the frame budget at 1.6 times that estimate, bounded by ExtraFrame (33.33 ms) and 40 ms. Stop, disconnect, owner checks, current-frame identity and native fallback remain mandatory. No queue or prior-image reuse. Strict, additive and unrelated paths keep their original limits.

Run the native gate test executable with the original NATIVE-GATE-001.bin as its only argument for replay on the 10 MHz capture clock. Twelve of 17 timeouts had recorded readiness within the new window, two outside and three unknown. This cannot establish that acquisition and insertion would have succeeded.

Both native architectures passed 1,226 gate checks each. The four standard player qualifications passed 60 commits each. Viewport transitions and disconnection fallback passed. 91 focused Python tests passed. Both read-only preflights passed and all 53 tracked settings hashes matched.

## 3Z.5 — next live test

Use the local `artifacts/rim28/check-flash.cmd --execute` from an elevated console. Same FCA and Klingon pairing, repeated zoom, hold near, pull back, exit normally. Compare recorded adaptive budgets, owner transitions, first FCA insertion and timeouts against the prior trace. Check `receiver_timing_ms` and explicit missing samples in result.json. Keep 4.3 open until the sponsor reviews actual gameplay.
