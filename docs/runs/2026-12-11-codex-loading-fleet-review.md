# Loading-path fleet checkout — December 11

Evidence: artifacts/remix-runtime/runs/20261212-034740-362674-in-game (UTC
folder; December 11 Eastern). Sponsor reports no missing ships, flicker or
incorrect-looking break pieces. This is a successful mixed-fleet checkout with
explicit optional mapping limits below. No code or appearance changes made.

## Admission, timing and fallback
- 50 owner/revision definitions admitted, 25 distinct content assets, zero UE
  registry rejects and zero unavailable source assets. These are lifetime totals,
  not a claim of 50 simultaneous ships. 35 intact owners and 15 break pieces all
  have positive native insertion counters; 18 MOD paths include the two BRK paths.
- First replacement insertion: 720.1202 ms from the first recorded tactical-frame
  start, frame 41. This is first-ship readiness, not full-fleet readiness, first
  display scanout or a matched FCA-only speed comparison.
- 9,986 frame records: 40 initial original-only records, 9,940 insertion frames,
  five later frame-level non-insertion outcomes, and one ownerless tail record.
  Later misses are frames 107,108,141,165,5814; longest consecutive sequence two.
  Separately, per-owner counters record 20 unavailable attempts (19 HFT, one KFT).
  Owner and frame counters describe different scopes and must not be summed.
- 109,347 owner insertions; 195,056 original polygon-wrapper submissions
  suppressed. More submissions than insertions is expected for repeated/list
  submissions and fighter groups, not proof of duplicate rendered ships.
- Zero invalid or partial commits; no dropped timing records, terminal recovery
  reason or source identity rejects. Six stale outputs were discarded. Maximum
  output slot occupancy two, at most one pending gate request. Source age remains
  about 15–20 ms through rolling samples: no accumulating output backlog.

Median Present-to-Present interval 17.07 ms (about 58.6 FPS), p95 21.78 ms,
p99 23.89 ms, maximum 63.37 ms before the final ownerless interval. Excluding the
first five tactical seconds: median 17.05 ms, p95 21.68 ms, p99 23.41 ms, max
52.48 ms; three intervals exceed 33.33 ms, one exceeds 50 ms across 9,732 samples.
Do not report the final 10,016 ms interval as the combat worst frame: it leads
to an ownerless/non-insertion record with no gate entry. It is retained as an
exit/menu tail, not deleted from raw evidence. Actual scanout/input latency is
unmeasured. Native source-to-Present median 14.80 ms/p95 19.17 ms/p99 20.99 ms.
Gate wait median 10.87 ms; native drawing after insertion median 3.26 ms.

## Damage, fragments and texture reuse
All 35 intact revisions have applied wrapped-surface evidence. All 15 pieces
received fixed heavy damage, tier 2, native_fixed_heavy=true, and were rendered.
Nine pieces use gft_BRK.mod (three parents); six use rfr_BRK.mod (one parent).
Their parent/BRK unique-position counts differ, so they do NOT inherit the new
wrapped scar layout. They use the existing native-style damage mapping fallback.
No approximation was silently substituted and no base model was rejected.
This leaves a known optional mapping coverage gap for those break families.

Runtime counters verify 84 retained-image reuses, avoiding 22,020,096 pixel-read
bytes, with 397 actual reads. These are application operations, not physical
disk traffic. Source preparation total 3.287 s (four workers, max job 1.010 s),
definition total 2.686 s (single writer, max .851 s), optional surface total
13.830 s over the run. UE worker total 4.162 s, max .989 s; admission total .236 s,
max .100 s. These overlapping aggregate durations are not startup wall time.

## Performance sampling
261 one-second samples span launch through exit. Combat statistics below use
170 samples from five seconds after the first tactical frame through the last
replacement frame; menus/startup/ownerless tail excluded explicitly.

| Metric | Combat average | Peak |
| --- | ---: | ---: |
| UE CPU, whole-machine normalization | 10.74% | 14.11% |
| SFC CPU | 2.11% | 3.38% |
| Coordinator CPU | .61% | 4.29% |
| Total system CPU | 19.20% | 32.14% |
| Whole-GPU utilization | 74.79% | 80% |
| Whole-device VRAM used | 4.26 GiB | 4.52 GiB of about 12 GiB |
| Combined UE/SFC/coordinator working set | 2.30 GiB | 2.36 GiB |

UE resident memory peaks at 1.64 GiB, SFC .386 GiB, coordinator .345 GiB.
Whole-device GPU/VRAM and system totals include other applications; they are not
exclusive UE attribution. Working set is resident RAM, not private commit. The
sampler itself averages .246 ms per one-second sample and used 347,529 bytes.

## Cleanup and disposition
error=null; normal_game_exit=true; renderer_exit=0; monitor exit=0. Accepted
client files and launcher settings unchanged, broad proxy restored, no helper
left running. Controller exit 8 explicitly says target exited before controlled
component removal. gate_clean_unloaded=false is not an orphan module in an
already exited game. Earlier standalone forced-shutdown outliers did not recur
here; their underlying cause remains unresolved.

Sponsor visual feedback and this run qualify the tested Surface/native fleet
path with the documented GFT/RFR fragment mapping fallback. They do not establish
universal model coverage, every projection option, default profile adoption or
formal release/milestone closure. Requested 50% density increase remains pending;
all tuning is unchanged. No repeat gameplay requested for this review.
