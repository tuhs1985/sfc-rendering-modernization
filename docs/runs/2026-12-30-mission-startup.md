# Mission startup timing, December 30

[December 31 follow-up](2026-12-31-zoom-baseline.md#mission-timing) verified both startup windows in a single live session. The close-up timeouts remain open.

## What changed

The mission timing policy replaces the prior rolling 33.33–40 ms allowance for UE cohort replacement only. Every request in the first second has a fixed deadline of 50 ms from native frame start. At exactly one second the allowance becomes two 60 Hz periods (33.3334 ms at 10 MHz). These are maximum waits, never a minimum delay. No wake, retry or additional member can extend a frame. No change to Strict, additive, graphics quality, suppression, deadlines for other services or user configuration.

The first qualified primary request has a provisional allowance until native acquire actually counts a request. This matters because a valid source ticket may precede a connected UE peer by seconds. The first actual wait starts the window at that request's offer. Timeout counts. A new mission requires a one-second or longer break between tactical scene calls, an empty tracked ship roster observed during that transition and then a fresh, higher intact ship epoch. The bridge has no explicit mission-start callback. A transition with no observed teardown can therefore remain at the steady budget. Gaps alone, old owners, debris, target generations, camera changes and late arrivals do not renew it.

In UE output admission the checked immutable frame already verifies its checksum. Removed the immediate repeat and returned the validated anchor slot instead of searching for it again. Kept the independent shared-memory read, lifetime, schema, depth, asset, target and manifest checks. Receiver tests reject corruption even in an omitted row and withhold the anchor output on member failure.

## Previous gameplay, offline analysis

[Live baseline](2026-12-30-fragment-qualification.md#live-retest-and-safety-audit) was 2,103/2,105. QPC timings below in ms. The first 35 offers were inside one second. Arrival means the CPU receiver observed the export, not GPU completion.

| Sample | Offer to receipt | Receipt to admission | Admission to submission | Submission to observed ready | Gate start to pool |
| --- | ---: | ---: | ---: | ---: | ---: |
| 44 | 28.128 | 0.774 | 0.157 | 7.023 | 36.839 |
| 47 | 22.595 | 0.442 | 0.135 | 12.572 | 36.457 |
| Other opening frames, median | 8.080 | 0.433 | 0.127 | 11.850 | — |
| Later frames, median | 6.242 | 0.422 | 0.108 | 11.752 | — |

The export watcher first sampled Writing at +15.84 and +16.80 ms from gate start (other startup median +3.87 ms). The long interval started upstream of receiver validation. The wait after receiver submission includes CPU wake and fence observation. These samples cannot distinguish GPU occupancy from producer scheduling or queue delay. The diagnostic report now counts deadline polls from gate start and labels gate-to-pool separately from offer-to-pool.

Native replay of the December 30 060412 and 053313 records puts both startup misses in each inside the 50 ms allowance. No later successful pool arrivals exceeded the new deadline on those two traces. One prior later qualification failure remains outside the timing claim. Replay on the confirmed December 17 double missions used recorded times and supplied the missing empty-roster signal at the documented transitions. Windows started on 64/3843 and 42/4958. Withholding the empty signal from the first trace produced only one window. This models the reset and does not prove live detection.

## Standalone and installed checks

The first simulator run (grace49fleet) exposed a premature timer start while UE was loading. The corrected grace49fixed simulator asserts every actual offer against its first offer and the frame-start deadline, including pre-measurement warmup. The synthetic grid uses repeated FCA geometry, the existing flash profile, original diagnostic damage workload, GPU timing and export sampling. These are stress measurements outside SFC. The two columns cover every request in the first second and thereafter, including warmup. CPU sampled waits are not GPU-only times.

| Owners | First second inserted / offers | Later inserted / offers | Startup median gate to receipt ms | Startup median receipt to observed fence ms | Settled median native insertion GPU ms |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 30/30 | 237/237 | 12.35 | 5.53 | 0.86 |
| 16 | 21/21 | 222/222 | 15.02 | 3.88 | 3.00 |
| 32 | 21/21 | 172/178 | 17.73 | 3.67 | 6.31 |
| 64 | 18/23 | 96/156 | 34.84 | 0.68 | 11.75 |

Three 4-ship startup frames arrived after the steady deadline, up to 45.50 ms. All five 64-ship startup timeouts already exceeded 50 ms by receipt. Of 41 timeouts in the later four-second measurement interval with 64 owners, 38 were late on receipt. Keep the fixed deadline and investigate producer scheduling and submission under synchronized material changes separately. Strict 33.33 ms can reject some frames accepted by the old adaptive policy. No general flicker-free claim.

The moving viewport KCL replay (grace49fixed) inserted 5/5 new pieces immediately at 20.916, 22.765, 29.032, 27.435 and 22.311 ms pool timing. All four installed native gate qualifications passed 60 commits each with zero invalid and partial results. Both x86 and x64 gate tests passed 1,232 checks plus lifecycle cases, including a 36 ms ready control accepted during startup and rejected later. Actual producer and receiver tests passed. The Shipping renderer remained byte identical. Only the manifests and receipt changed in that package. Saved profiles, launcher settings and rollback copies verified. Timed, two-mission and untimed preflights passed.

Evidence under artifacts/ue49/verified, artifacts/bridge-simulator/runs/grace49fixed and artifacts/bridge-simulator/sequential/grace49fixed. Original rollback under artifacts/ue49/prior. The duplicate candidate package was retired after verifying every staged file.

## Gameplay and close zoom

The user reported a switch to the original ship at extreme zoom. Run `20261230-064335-740255-in-game` contains one continuous FCA and KFF encounter, one budget window and 2,973 actual requests. Frame 58 through 93 delivered 36/36 at 50 ms. Frame 63 was ready at 44.602 ms. Frame 94 reverted at +1.011 s. The second mission reset is still unverified. SFC exited normally before controlled component removal. The controller reported exit 8, original files and launcher settings checked unchanged, proxy restored and final report complete.

Of 2,937 steady requests, 2,768 inserted and 169 timed out. All 169 had both owners in the published response, with no receiver rejection and zero native invalid or partial results. The viewport was 1720 × 1020 throughout. The first miss was frame 1630, before damage. The FCA bound its atlas on frame 63, advanced to light damage on 1980 and the next 211 frames including 1980 inserted. All subsequent source scalars stayed at light. The other 168 misses clustered on frames 2191–2815 (+54.58 to +76.91 seconds after the first offer). The longest continuous fallback was 24 frames, 2509–2532, spanning 0.983 s between starts. All 215 later offers inserted with the same damage tier. Camera poses were not recorded continuously. The zoom association comes from the player's observation.

| Interval | Median submission to observed ready | Median frame start to pool |
| --- | ---: | ---: |
| Successful steady frames before damage | 11.79 ms | 19.53 ms |
| First 211 light-damage frames | 13.20 ms | 21.12 ms |
| Successful frames in the cluster | 21.85 ms | 29.11 ms |
| Timeouts in the cluster | 26.57 ms | 35.46 ms |
| After the cluster | 12.36 ms | 19.35 ms |

Matched all requests by frame, sequence and hash. On 141 misses the first observation of GPU completion was already late, on 24 more publication crossed the deadline and four had under 0.05 ms remaining at publication. The observed wait includes queued work and CPU scheduling. No isolated shader cost follows from it. Applying the former adaptive formula to the recorded native ready times places 143 of 169 within the former allowance, including 22 of the longest 24. Another 22 exceeded it and four lacked native ready timestamps. This is a sensitivity check only. A different deadline could change pacing. No change to the approved 50/33.33 ms rule.

## Paired offline FCA check

Isolated diagnostic front end in `artifacts/bridge-simulator/zoom49`. The simulator copy accepts steady 0 and 0.125 scalar controls and uses that value during warmup too. The existing camera grid was centered at each test distance. The Shipping renderer, receiver, AA and flash profile were unchanged. Verified the actual card and atlas texture hashes against the live surface files and all 19,110 UV pairs against the live descriptor. Geometry keys differ between captures. The first exploratory check stopped on that difference, so the paired controls use the independent payload comparison. Four seconds per measured case after warmup. Medians below cover full simulator insertions. Miss counts include every measured timeout.

| Synthetic camera distance | Undamaged median | Light median | Undamaged misses | Light misses |
| ---: | ---: | ---: | ---: | ---: |
| 80 | 14.54 ms | 14.08 ms | 1/235 | 0/237 |
| 14 | 17.10 ms | 16.61 ms | 0/229 | 0/233 |
| 10 | 19.48 ms | 19.53 ms | 2/203 | 1/203 |
| 8 | 20.64 ms | 20.59 ms | 0/194 | 0/194 |

All eight passed the independent pixel check and showed zero steady geometry AA bypasses. More screen coverage raised cost in both states. The light tier did not reproduce sustained fallback. Both states retain the prepared material, so the common shader cost is still open. No SFC presentation, exact live camera, second ship or concurrent weapons in these trials.

The same NVML sampler showed 2,865–2,880 MHz median graphics clocks offline, approximately 1,290 MHz in the live cluster and 1,170 MHz in the successful pre-damage steady interval. No collapse at the failure onset. The last six gameplay logs each showed 780 MHz after combat and 2,610 MHz near process exit. Read-only UE41 profile lookup confirmed Prefer maximum performance still assigned to the exact Shipping path. This does not prove the cause of the frequency difference. Next isolate live presentation and power state alongside coverage, actual camera and GPU queue timing. Preserve settings, quality and deadlines. Keep 3Z.4m and 3Z.5 open.

To audit locally, run the Windows Python runtime from the repo with `-B artifacts/bridge-simulator/zoom49/audit.py artifacts/remix-runtime/runs/20261230-064335-740255-in-game`. Offline pilot folders 14_1_a, 14_1_b and 14_1_c are excluded. The simulator probe and logs stay under ignored artifacts. See the [two-mission procedure](../DIAGNOSTICS.md#mission-startup-timing) for the remaining reset check.
