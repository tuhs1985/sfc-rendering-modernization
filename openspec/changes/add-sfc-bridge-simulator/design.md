# Design

## Context

The December timing records have gate clocks and asset references but lack camera streams. The retained October 23 scene includes timed 96-word updates and the corresponding FCA asset. The native gate fixture already owns an isolated D3D11 device, authentic source mapping, output receiver and replacement checks.

## Goals / Non-Goals

Replay a bounded, visible interval for one recorded owner, preserving model, camera, projection, viewport and update offsets. Run synthetic shared-model grids using the same renderer and presentation boundary. Exclude SFC simulation, game hooks, original raster costs, exact historical scanout, arbitrary missions and shipping UI.

## Decisions

Use the existing scene reader fixture inputs, source timing fixture, diagnostic native gate and Shipping renderer. Reissue live session identity and recompute viewport transforms at the fixture target. Sample the latest recorded pose by elapsed time, measure skips and repeats, and keep warmup separate. Preserve capture integrity and record input fingerprints. Synthetic runs use identical captured geometry, distinct identities, fixed grid and matched quality. Report actual admission, timing distributions and missed requests per count. Compare controlled cases only. GPU readback during verification can skew measurements, so exclude verification frames from the steady window.

## Risks / Trade-offs

Synthetic grids change projected area. A one-owner replay cannot reproduce game CPU stalls. Refuse unqualified inputs, retain failures, serialize GPU runs and never write player qualification receipts. Keep data under ignored artifacts and avoid player or driver configuration changes. No new dependency or ABI.

## Migration Plan

Opt-in developer commands. No conversion or migration of player data. A future legacy Direct3D frontend requires separate approval.
