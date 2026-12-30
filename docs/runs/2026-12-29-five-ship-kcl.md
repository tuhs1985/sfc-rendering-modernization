# Five-ship KCL arrival investigation

## Live evidence

Run 20261229-223740-541544-in-game started with a KCA, KCL, KDD and two KFTs. The five KCL pieces had 5 preload hits and 0 misses. All five first poses used [0,30,1920,1020]. This run does not repeat the earlier resize during destruction. Native frames 1305 and 1306 both fell back. Match frame, sequence and hash across NATIVE-GATE-001.bin, export.csv, receiver-timing.csv and break-membership.json. Use the first recorded pose in each definition as the source frame. The first_source event in source-breaks.jsonl is sampled later by the service.

| Piece | First pose | Observed published after offer (ms) | First confirmed insertion |
|---|---:|---:|---:|
| 2 | 1302 | 13.63 | 1303 |
| 4 | 1303 | 9.06 | 1303 |
| 1 | 1304 | 15.52 | 1307 |
| 0 | 1305 | 6.55 | 1307 |
| 3 | 1306 | 17.40 | 1307 |

The first three offers reached pool readiness at 31.09, 31.46 and 30.83 ms. Frame 1305, output 1275, was observed writing at +8.60 ms, reading at +14.16 ms and complete at +26.78 ms. It was the only offered frame missing from the receiver publication log. The receiver acknowledges even when admission or reservation fails. No evidence identifies which check failed. Frame 1306 reached the receiver at +19.67 ms, the observed ready fence at +44.03 ms and pool at +46.08 ms against 37.57 ms. Fence observation includes scheduling and submission, not pure GPU runtime. Nearby one-second samples of 1140 and 1155 MHz cannot resolve the stall. Frame 1307 inserted all five at +29.78 ms.

## Offline controls

Use the [previous simulator instructions](2026-12-29-sequential-kcl.md) with the installed pair, the newer run directory above, a fresh label and --five-ship. No resize switches. Add --keep-kfts to retain escorts or --arrival-jitter to defer packet availability by 8, 2, 9, 0 and 11 ms from fixture observation. This approximates excess live publication time. The source loop continues while packets are withheld. Frame deadlines and admission policy stay unchanged.

The first poses, packet identities, model geometry, first fragment camera, 200% profile and fleet selection are captured. Intact positions are reconstructed around the breakup. There is no full intact pose history, original draw stream or matched GPU workload. Parent leaves at step 10. The replay models the KFTs leaving the returned set at step 11. That observation does not establish their destruction. Retain both in the alternative. Intact controls use synthetic damage, fragments use their fixed heavy tier. Each measured case allows two seconds of settling. The final front end puts the parent last to preserve surviving slot identities.

| Labels under artifacts/bridge-simulator/sequential | First-frame pieces | Whole-frame fallbacks at steps 11-25 |
|---|---:|---:|
| warmFive1, warmFive2, diagFive1 | 15/15 | 0 |
| warmKft1, warmKft2, diagKft1 | 15/15 | 0 |
| jitterFive1 through jitterFive3 | 6/15 | 0 |

All nine had five hits and zero misses. In every jitter run pieces 2, 1 and 3 missed their initial return and arrived on the next. Late packet availability beyond the 12 ms admission window is sufficient to reproduce the membership problem. It does not reproduce either live whole-frame failure. The preliminary retainKft1 changed owner slots and failed. The unsettled retainKft2 missed both frames with 0/5 warm hits, unlike gameplay, so it is excluded along with preliminary five1 and five2.

## Next timed run

The receiver records up to 8192 decisions in memory only during stage tracing and writes receiver-decisions.csv on normal teardown. Correlate identity, viewport, membership bit set and QPC stages. A missing ready timestamp means the observation was unavailable. Source unavailable covers multiple guarded checks. Qualification failed and activation busy use existing writer counters. Reserve unavailable can include metadata or cohort validation, native target mismatch or a busy pool. A skipped packet does not identify a unique underlying subcheck. Do not weaken the checks. The five instrumented simulator runs matched 1,924 published rows and identified one additional nonpublished startup reservation failure outside the breakup.

Keep 5Q.B8 open. Repeat the same five-ship mission with the timed transfer52 launcher, keeping the KCL visible. Review the new trace before choosing an implementation change. No changes to quality, the deadline, the installed UE renderer or saved settings.

## Verification

The diagnostic receiver was built in artifacts/bridge-simulator/builds/decisions01 and tested with --receiver pointing at that binary. Staged it with the same Shipping renderer. Backup and evidence under artifacts/ue46 cover the paired receiver and four qualification records. Verified 101 other protected hashes unchanged. Single and cohort additive and replacement, viewport and physical resize passed. The initial disconnect fixture could not confirm forced process termination. The unchanged retry passed with disconnect_no_commit=1. Both launcher preflights and 13 focused Python tests passed. This is diagnostic staging, not a fix for live fallbacks.
