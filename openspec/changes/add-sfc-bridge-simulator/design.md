# Design

## Context

The December timing records have gate clocks and asset references but lack camera streams. The retained October 23 scene includes timed 96-word updates and the corresponding FCA asset. The native gate fixture already owns an isolated D3D11 device, authentic source mapping, output receiver and replacement checks.

## Goals / Non-Goals

Replay a bounded, visible interval for one recorded owner, preserving model, camera, projection, viewport and update offsets. Run synthetic shared-model grids using the same renderer and presentation boundary. Exclude SFC simulation, game hooks, original raster costs, exact historical scanout, arbitrary missions and shipping UI.

## Decisions

Use the existing scene reader fixture inputs, source timing fixture, diagnostic native gate and Shipping renderer. Reissue live session identity and recompute viewport transforms at the fixture target. Sample the latest recorded pose by elapsed time, measure skips and repeats, and keep warmup separate. Preserve capture integrity and record input fingerprints. Synthetic runs use identical captured geometry, distinct identities, fixed grid and matched quality. Report actual admission, timing distributions and missed requests per count. Compare controlled cases only. GPU readback during verification can skew measurements, so exclude verification frames from the steady window.

## Risks / Trade-offs

### Cost isolation

Keep the Shipping renderer, receiver and player qualification inputs intact. Make measurement opt-in and bound the files and sample window. Correlate existing receiver fence observations with native requests by frame, sequence and cohort checksum on the QPC clock. Preserve the live ticket budget. Report successful returns, timeouts, missing observations and initial admission separately.

Use steady-window process CPU counters and per-process GPU engine counters alongside native insertion GPU timestamps where supported. Record clock units, overlap, sample coverage and invalid observations. Time in a wait, across GPU timestamps or between fences can include queuing and scheduling. Do not add overlapping engines, CPU core time and wall time or infer a specific UE pass from them.

Compare the unchanged fixed-depth grids with a camera distance control that holds total visible area approximately constant. Check actual pixel counts, all owners, quality selection and deadline behavior. Include uninstrumented controls and repeat the onset of misses. Bound conclusions to the measured machine, geometry, session and probe overhead. Treat unavailable counters as gaps.

The inherited damage fixture advances on successful ship draws. It changes the entire fleet together, more often as owner count grows. Retain that stress case. Compare with a constant medium tier, updates synchronized by source request and the same pattern staggered by owner. Isolate the optional per-event damage log from the rendered workload. Read-only export samples bound reservation timing. Use cycle counts as activity evidence only. Keep diagnostic inputs out of gameplay and do not infer a normal fleet limit from stress results.

Synthetic grids change projected area. A one-owner replay cannot reproduce game CPU stalls. Refuse unqualified inputs, retain failures, serialize GPU runs and never write player qualification receipts. Keep data under ignored artifacts and avoid player or driver configuration changes. No new dependency or ABI.

## Comparing damage updates

Keep a candidate under `artifacts/bridge-simulator/builds` with a matching executable and Shipping receipt. Use equal input hashes, quality and settle intervals. Check the last warmup state and each source request against UE's applied events across a full 120-request grid cycle. Distinguish an uninstrumented build from zero material writes. Record admission and sustained work separately. Actual player staging belongs to the ship quality change.

## Migration Plan

Opt-in developer commands. No conversion or migration of player data. A future legacy Direct3D frontend requires separate approval.
