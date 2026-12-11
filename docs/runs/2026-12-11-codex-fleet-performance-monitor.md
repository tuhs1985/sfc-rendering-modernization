# December11 — integrated fleet performance monitoring

## Scope and baseline

Sponsor reports corrected break test success and authorizes monitoring before the
large battle. C:/Project/SFC-Modernize Engine,codex/ue-native-insertion,HEADc96f892,
198existing dirty/untracked paths preserved. OpenSpec complete-ue-ship-integration
6.1/6.2; bounded small tool implemented inline, no agents or Git actions.
Fuel initial sandbox attach unavailable, actual Windows attach ready; shared
Eastern daily baseline34/latest33/stop19, no override. No new allowance assumed.

## Break success evidence

Run20261211-055250-450353-in-game:4pieces/oneparent1, each1326+changing poses,
all retired. All4owner damage events fixed-heavy tier2/family0. Sponsor accepts
appearance. Normal game/UE0exit, errorNone,graphics restoretrue.2532commits,
120native frames (including cold preparation), longest_requested_fallback0.
Do not label all native frames a regression or claim two-parent live acceptance.
Second same-class live destruction remains open in5.2; historical saved tests
already cover independent parents/sharing. Source inputs/settings unchanged.

## Implementation

Explicit PerformanceSession derives from BreakSession; same renderer, appearance,
light/damage/destruction setup, ExtraFrame,90s tactical/285s workflow. Independent
worker starts before game launch inside existing try/finally, reads1Hz Windows
process/system sensors and installed driver NVML. No per-frame poll/callback,
no renderer/C++/application-source edits or rebuild. Exact process handles retain
PID lifetimes and creationticks. Atomic target file links known coordinator/SFC/UE
PIDs once. Observer self CPU/RAM and query time report measurement overhead.
GPU scopewholedevice with name/UUID; all numeric units explicit. Missing sensor
fields/errors never substituted0. Existing frame/output/fallback telemetry retained.

Sampling8MiB/330s cap, normal stop/parent death, local exceptions and blocked-child
boundedtermination never stop game. Normal calibration no module import. Additional
files below run/performance; no source assets or saved profile writes.

## Verification

TDD initially fails missing module;7unit tests then pass,9after robustness/import
checks. Combined24monitor/calibration/cohort-launcher tests PASS, including forced termination of an unresponsive owned helper and observer cleanup when renderer stop raises. Exact performance
entry read-only preflight PASS. Real isolated Windows/NVML smoke4samples/4seconds,
normal helperexit0,stoprequest. RTX4070Ti UUID and utilization/VRAM/power/temperature
read successfully. Sample median0.16555ms,mean0.82095,max2.8318; observer working set
about43MB. This idle microcheck is not battle overhead or zero-impact proof.
Actual busy child~101.5%of onecore/4.23%of24logicalcores; detects exit on original
opened handle. Separate real parent-death worker exits with parent_exit,2samples.
Missing sensors, byte cap, sensor failure, malformed summary, unwritable targets
and normal-import exclusion covered. Sensor missing/errors and shutdown are local.
Evidence: artifacts/ue-foundation/performance-monitor-20261211.

## Limits and next action

Device totals include background applications, no per-process GPU attribution;
receiver/helper load visible only in system totals. No ETW/PresentMon installation
or new GPU timestamp queries; native presentation/insertion records supply frame
metrics, not display scanout latency. Samplep95isnotframep95. Game-alone incremental
cost needs comparable native-only workload; current run measures integrated load.
Actual large fleet with new monitor remains untested until sponsor launcher run.
Break/calibration/current profile preserved; no test game launched by agent.

Final exact performance/calibration preflights PASS; OpenSpec strict validation
PASS; git diff --check PASS (existing CRLF notices only). Saved calibration still
7e71c7676ccbb7462732b399c6eb7e5d6ff22be1bbd2c167bcbed63271163f3a.
Actual smoke and parent-death helpers exited; no Python test helpers remain.
No source/runtime/renderer/profile changes or qualifications invalidated.
The final combined shell exit1 came from Get-Process finding no Python processes,
not a test/preflight failure; all explicit check outputs above are successful.
