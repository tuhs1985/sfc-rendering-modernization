# Proposal

## Why

Our reusable DLL deliverable needs a producer entrance that a rebuilt SFC or a
C/C++ caller can use without impersonating the hooked executable. UE already
consumes original data upstream of D3D9, but admission is still capture-shaped.

## What Changes

- Define a small producer-neutral admission facade for assets/images, instances,
  transforms, camera and explicit retirement/session or mission reset.
- Adapt the existing capture decoder behind that facade; retain working transport
  and optional native insertion rather than replace either.
- Prove a synthetic direct producer without fake native pointers, capture packets,
  trace hashes, SFC process handles or a game-root dependency.
- Establish memory ownership, thread/ordering and shutdown rules before exposing
  an experimental C-compatible surface; qualify both producers against an offline
  consumer and UE with visibly changing frames.
- Permit empty/camera-only snapshots, delayed resources and explicit lifecycle
  recovery without a new refresh cap or mandatory full-scene validation scan.
- Document producer and consumer capabilities separately, acknowledging existing
  AST1 transport negotiation. Start with a static capability description.

## Capabilities

### New Capabilities

- `scene-producer-admission`: Original scene submission independent of capture
  provenance, renderer choice and native pixel insertion, with explicit ownership
  and lifetime behavior.

### Modified Capabilities

None. Existing offline-consumer behavior remains the regression baseline.

## Impact

Existing source receipt/decoded scene types and capture adaptation, future public
DLL header/example, ICD and UE input adapter. Renderer-specific UV/axis/material
conversions stay in each backend; output tickets/leases/deadlines remain separate.

December8 sponsor approved the audit direction and four refinements: smallest
initial boundary, early ownership/thread rules, prefer one coherent snapshot over
unnecessary begin/commit machinery, and distinguish AST1 transport capabilities
from general producer/consumer support. This request records the plan only.
Finish the current appearance checkout before implementation and obtain a new
instruction to begin. No current alpha or integration behavior changes now.

Non-goals: rebuilding SFC, replacing IPC, stable public SDK publication, all effects,
full renderer-owned presentation, licensing conclusions about another project,
new renderer, appearance tuning or changes to current timing/fallback policies.
