# Enhanced two-mission zoom baseline

December 31, 2026. The player reported extensive flicker in `artifacts/remix-runtime/runs/20261231-130448-440498-in-game`. This is control A, with SFC presenting and UE supplying ship replacements. **Both mission budgets reset correctly. Maximum zoom reproduced the regression even on an undamaged FCA.** The measured count is 532 missed requests in 92 contiguous runs. It cannot establish how many distinct flashes reached the monitor.

## Mission timing

The [offline reader](../../tools/ue_wrapper/pairing/audit_missions.py) found 4,058 distinct gate records. It counted 3,554 requests, 3,022 timely insertion decisions and 532 timeouts. Exclude the 504 records without a request from the miss rate. Zero invalid, dropped or partial records. Owner epochs 1–2 retired at frame 1453. After an 18.313 s pose gap, epochs 3–4 arrived in the same game process. Two KFTs joined later as 5–6.

| Measure | Mission 1 | Mission 2 |
|---|---:|---:|
| First observed intact pose | 17 | 1928 |
| First counted request | 32 | 1928 |
| Last 50 ms request, elapsed from first offer | 65 at 0.996 s | 1964 at 0.985 s |
| First 33.333 ms request | 66 at 1.022 s | 1965 at 1.010 s |
| Wrong allowances | 0 | 0 |
| Startup timeouts / requests | 2 / 34 | 0 / 37 |
| First five seconds including startup | 2 / 193 | 0 / 197 |
| Steady timeouts / requests | 367 / 1,388 | 163 / 2,095 |
| Maximum zoom timeouts / requests | 367 / 825 | 162 / 212 |
| Longest contiguous fallback | 21 frames, about 0.82 s | 42 frames, about 1.74 s |
| First successful return with both opening owners | 40 | 1932 |

The length of each allowance is measured from the original frame start. Window selection uses elapsed time from the first counted offer. The second mission rearmed exactly once. A late arrival did not grant another window. Frames 38 and 39 missed during cold startup. Their first receiver observations at 92.88 and 61.24 ms already exceeded 50 ms. The first successful two-owner Present callbacks were 0.591 and 0.182 s after the first intact poses. Keep these initial observations separate from the close-up issue.

All 530 steady misses occurred during zoom. At frame 3815 the FCA was still approaching the limit at depth 10.758. The other 529 were at depth 10 on axis. The longest sequence was 3861–3902, measured from first frame start through last pre-effects Present. The FCA in mission one stayed pristine throughout. In mission two the first applied light damage was at frame 3479. The log shows no active weapon lights. Damage and weapon lights are unnecessary to reproduce the issue. The second mission had more ships and different camera angles, so this comparison cannot isolate their individual costs.

## Coverage at the same zoom

Reused the [prior projection method](2026-12-30-extreme-zoom.md#coverage-at-identical-zoom) from the local `artifacts/bridge-simulator/zoom51/area.py`. The FCA model and geometry hashes match both missions and the earlier baseline. Project its 6,370 triangles at 430 × 255 centres through each observed owner transform and camera. Take the union inside 1720 × 1020. This estimates the projected FCA footprint before other objects occlude it. All 836 earlier percentages matched the saved `area.csv`. These are descriptive bands, with no cutoff applied by the renderer.

| FCA footprint at maximum zoom | December 30, 204600 | Mission 1 | Mission 2 |
|---|---:|---:|---:|
| Below 50% | 3 / 255 | 0 / 227 | No samples |
| 50% to below 60% | 40 / 442 | 4 / 80 | No samples |
| 60% to below 65% | 15 / 24 | 0 / 13 | 2 / 11 |
| 65% or more | 115 / 115 | 363 / 505 | 160 / 201 |
| All maximum zoom | 173 / 836 | 367 / 825 | 162 / 212 |

Across the two new missions, 6/331 (1.8%) timed out below 65% versus 523/706 (74.1%) at or above it. The earlier run spent only 115/836 requests in that upper band. The new raw miss rate reflects considerably more high-coverage views. In the two-ship mission, the correlation between estimated footprint and time from submission to observed completion was 0.969. The four-ship mission had a much narrower coverage range and correlation of 0.241. Do not extrapolate the two-ship result to every fleet.

## Where the time went

Matched every request to both receiver logs using frame, sequence, cohort hash and output identity. All 3,554 were published eventually. Availability below uses the receiver's pool marker. The gate reads a separate slightly earlier ready marker. Medians are independent, in milliseconds. The completion interval includes queued work, GPU execution and CPU observation. It does not measure shader time alone.

| Steady views | Frame start to submission | Submission to observed completion | Frame start to available image |
|---|---:|---:|---:|
| Mission 1, other observed views | 7.16 | 11.94 | 19.91 |
| Mission 1, maximum | 6.58 | 26.41 | 33.09 |
| Mission 2, other observed views | 7.03 | 11.73 | 19.30 |
| Mission 2, maximum | 6.91 | 27.25 | 34.97 |

At maximum zoom, 520 missed images had a gate ready time at or after the deadline. Two more lacked that marker and arrived late in the receiver logs. The other seven had only 5–26 microseconds left at the gate ready marker and timed out during the final wait or validation. The 529 stale records are a separate counter. Diagnose by request identity and timing, never by equality of totals.

Graphics clocks at maximum zoom had medians of 1,335 MHz (204 samples) and 1,320 MHz (58 samples). All 796 performance samples within the observed combat intervals had SFC in front. The earlier live maximum median was also 1,320 MHz. The [standalone comparison](2026-12-30-engine-pairing.md#final-image-order-and-pacing) ran at 2,865 MHz. The gap persists. These data establish neither a sudden clock drop nor its driver cause.

## Control comparison and evidence checks

The [native B session](2026-12-30-engine-pairing.md#matched-native-presentation-runs) and A have the same protected copy, launcher, source compatibility, gate build and opening hulls. Their return DLLs and rendering roles differ intentionally. Compare only mission one with both KFF and FCA observed, maximum zoom, the same 1720 × 1020 view and SFC foreground. Measure consecutive source offer timestamps within each coverage band. In the 50% to below 60% band, B had a median interval of 16.99 ms across 251 pairs versus A's 36.09 ms across 59 pairs. At 65% or more, B gave only 18 pairs at 17.00 ms versus 498 at 39.00 ms in A. Camera paths were different. These are source intervals, with no inference about final scanout, input delay or a speedup from changing presenters. No paired enhanced gameplay occurred.

The first audit stopped at frame 2937. The [native wait](../../tools/native_insertion/gate_wait.h) records the requesting owner. The [source reader](../../src/rendering/ue/source_reader.py) records only prepared instances in the camera snapshot. Native owner 5 requested before its prepared pose appeared. The receiver published the existing two members at 2937 and successfully inserted them. Owner 5 first appeared in the pose at 2938. The published mask expanded from 3 to 15 at 2940. Its native counters showed three unavailable submissions. The audit now reports this case separately, requiring same-mission corroboration. It never inserts an owner into an earlier pose. Three unmatched poses (43, 48, 50) were successful requests and remain outside the camera comparison. The live gate and deadlines are unchanged.

Reproduce with the [diagnostic procedure](../DIAGNOSTICS.md#enhanced-two-mission-control). The 200% profile, 16× anisotropy, Adaptive, 8× Geometry AA, receiver and gate builds were unchanged from 204600. Profile SHA-256 `b958bd6889f1e0be3e39cf6ffa49ae3c0f70b8cc6c83a439e97058eeea7c60e7`. Game exit was normal before controlled removal (controller 8), with proxy restoration, settings and protected files verified. The analysis regression and related suites passed 225 tests on Windows. The two local-channel tests denied in the sandbox passed on rerun. All 593 pinned files verified. Ordinary launch preflight passed. A further timed trial needs at least 65,504,240 bytes of artifact headroom restored and both evidence caps rechecked. Preserve the recordings.

Close the startup-window check only for this tested path. Keep live zoom, cold first use, paired presentation, visual acceptance and release open. Prioritize measuring the high-coverage submission-to-completion interval with fixed input, quality and deadlines. Separate GPU queue and running time before attributing the difference to driver scheduling. No additional live run is needed to establish this baseline.
