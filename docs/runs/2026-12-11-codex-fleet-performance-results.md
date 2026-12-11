# Large-fleet performance results — December11

## Evidence and scope

Run20261211-060502-538932-in-game, original result/native128byte records and
215one-second sensor samples retained. Whole run215.938seconds; sensor range214.223s.
Native capture5850records. Replacement-active section first committed source-frame
start to last committed presentation spans98.3098s,5771native rows/98sensor samples.
All percentages below use that explicit active window unless stated. Analysis
JSON with raw-input SHA256 and absolute QPC bounds is
artifacts/remix-runtime/runs/20261211-060502-538932-in-game/performance/battle-analysis.json.
Original inputs unmodified; no runtime/code/profile changes or Git actions.

## CPU and GPU

CPU percentage uses all24logical processors, not one-core percentage.

| Component | Active mean | Active sample maximum |
| --- | ---: | ---: |
| Whole system |21.69%|34.54%|
| UE renderer |11.21%|15.09%|
| SFC |2.26%|3.12%|
| Python coordinator/preparation |2.39%|5.40%|
| Whole NVIDIA GPU |69.22%|75%|

UE's mean is about2.69logical cores; SFC0.54core; blocked waiting is not CPU work.
Whole-run maxima (includes pre-match startup): system63.93%, UE51.11%. Those are
not sustained battle load or proof a particular preparation task caused them.
GPU readings include all apps, not just UE. No GPU frame-duration/clock/power-limit
sampling or per-process attribution; utilization alone does not prove a bottleneck
or exact spare throughput. Driver reports GPU power36.57Wmean/40.82Wmax and
27–29Ctemperature during this window, retained as reported, no throttling inference.

## RAM and VRAM

Binary GiB (2^30bytes), physical RAM shown as working set for individual processes.

| Resource | Active mean GiB | Active maximum GiB |
| --- | ---: | ---: |
| Whole system physical RAM |21.714|21.874|
| UE working set |1.607|1.674|
| SFC working set |0.377|0.387|
| Coordinator working set |0.325|0.329|
| Whole GPU VRAM |4.533|4.815|

Available RAM minimum9.968GiB of31.842usable; driver VRAM free minimum7.180GiB of
11.994usable. No memory-capacity exhaustion evidenced. Working sets include shared
pages and must not be summed as unique physical ownership. UE private commit
mean3.280/max3.605GiB; coordinator1.060/1.064; SFC.347/.355. Commit is allocated
backing, not resident RAM; whole-system commit peak36.094GiB is not36GiBphysical
RAM usage or proof of active paging. No page-fault/I/O trace in this observer.

Memory grows modestly as assets arrive: first30s vslast30s UE private commit mean
3.201→3.341GiB; device VRAM4.455→4.596GiB. Run admitted34bindings/16shared assets,
235original images, no unavailable assets. This100srun cannot prove absence/presence
of a long-session leak. All34owner records have at least one insertion; some owners
have bounded temporary unavailable counters, not a permanently failed model.

## Frame and pipeline timing

Native Present-callback intervals, not screen scanout/input latency. Active
5770intervals: mean17.0325ms (58.711average FPS), median16.58595ms,p9520.8003,
p9926.7588,max54.1808.23intervals >33.333ms,3>50ms,none>100ms. Do not report
1000/median as the run's average FPS. Original raw maximum10029.062ms is the
single terminal interval after last committed presentation before final5851row;
it remains in raw evidence and is excluded by the stated active-window boundary.
Exact terminal activity is not established by frame records; do not label it a
combat stall, a pause, or fixed shutdown bug without more evidence.

Pipeline distributions from original full native summary:

| Stage | Median ms | p95 ms | p99 ms | Max ms |
| --- | ---: | ---: | ---: | ---: |
| Completed output ready in game pool from source-frame start |9.952|13.364|14.966|43.596|
| Gate wait (entry to exit) |10.631|14.156|16.086|42.935|
| Remaining native drawing after insertion to Present |3.173|3.888|5.105|20.457|
| Source offer to game Present |14.310|18.059|20.285|51.855|
| Native frame start to Present |14.515|18.256|20.681|52.072|

These are different populations; medians must not be added as a timed decomposition.
Ready/wait include scheduling, CPU/GPU render/transfer, not isolated GPU drawing.

## Replacement, stability and cleanup

5771requested frames,5766committed,5misses (0.08664%); longest requested fallback2.
Four misses in first~2.3safterinitialcommit, another atframe4377.79other original
frames precede initial commitment;84raw native frames is not84steady-state misses.
7staleoutputs discarded,0invalid/partial/dropped, no terminal recovery reason.
57318owner insertions and93368suppressed submissions differ from frame counts.
Maximum one pending gate request,2outputslot occupancy. Rolling source age medians
mostly13.5–16.3ms; no accumulating replacement queue evidenced. Reference60Hz
schedule drift includes slower-than60frames and terminalgap, not latency backlog.

Game childexit0,UEexit0,normal_game_exittrue,errorNone, graphics restored,
accepted critical files/launcher settings unchanged. Controllerexit8/clean unloadfalse
means target exited before controlled component removal (explicit controller log),
not a surviving game or failed file restoration. No break pieces in this fleet
run; targeted previous run supplies break appearance acceptance. No visual report
for this big run yet; logged success does not claim every visible effect correct.

## Monitor cost and interpretation

Observer query cost active median.2561ms,p95.4758,max.6411 per1secondsample.
Whole-run self CPU mean.001824%ofmachine,working set~41.5MiB;285507bytes of
sensor samples (279KiB),215samples,noNVMLerrors,normalhelperstop/exit0.
This is small measured sampling cost, not proof zero impact from child startup
or all pre-existing diagnostics. Whole-device/system values include background
apps and lack a matched native-only baseline: cannot state exact added UE cost.

Conclusion: this run stayed near60FPS with occasionalframe spikes and5replacement
misses; neither RAM nor VRAM exhausted. Whole CPU/GPU utilization not saturated,
but does not exclude a serial-thread/scheduling limit. No change proposed by this
read-only review. Large coverage/long-session/repeated destruction gates remain
separate OpenSpec acceptance items. Next decision follows sponsor visual feedback
and whether3>50msintervals/remaining misses warrant targeted investigation.
