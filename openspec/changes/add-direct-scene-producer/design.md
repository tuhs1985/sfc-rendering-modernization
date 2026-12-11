# Design

## Context

See proposal.md for scope and sponsor agreement. The December6 Obsidian audit
is a historical inspection; current HEAD is c96f892 plus uncommitted UE appearance
work. SourceReader still requires a source process and interprets captured rows;
source_scene_view requires an owner anchor. Existing AST1 already negotiates asset
transport behavior. None is a public direct-producer entrance yet.

## Goals / Non-Goals

Initial scope is one original-textured ship, shared independent instances, camera,
poses and explicit lifecycle/reset, exercised through capture and synthetic direct
producers. Do not turn this into a new scene engine, IPC replacement, effect SDK,
rebuilt-game implementation or renderer/presentation rewrite.

## Decisions

1. **Adapt decoded data, not hook packets.** Reuse current asset/instance concepts
   behind a small renderer-neutral admission facade. Capture-specific offsets,
   flags, native matrix decoding and provenance stay in the capture adapter.
   Direct callers never fabricate addresses, trace hashes or an SFC process.
   Backend UV/basis/winding/material conversions stay in that backend. Existing
   transport remains an implementation option; no replacement wire is presumed.
2. **Start with coherent snapshots.** Prefer one authoritative snapshot submission
   over mandatory begin/update/commit transactions. Carry session/world generation,
   source sequence, camera/view and instances, including empty/camera-only frames.
   Keep simulation tick/time optional and separate from render/view sequence.
   Asset definitions are immutable and asynchronous; missing resources leave the
   logical instance present but not renderable. Existing insertion remains native
   until a matching complete output is available. No owner scheduling anchor is
   part of the public direct-source meaning.
3. **Make ownership/threading explicit first.** Initial inputs are borrowed only
   during the call: accepted asset bytes become library-owned copies once per
   definition; accepted frame records are copied before return. No retained caller
   pointers, STL/Python/UObject types or graphics handles in the C-compatible
   entrance. One ordered publication thread per producer initially; internal
   preparation may remain parallel. Define struct size/version, fixed-width fields,
   calling convention, statuses and exception containment before exposing a header.
   No synchronous renderer wait. Failed admission transfers no buffer ownership.
4. **Separate identities and lifecycle.** Engine-issued instance ID plus generation
   is distinct from asset identity/revision and transport slot. Reuse shared content
   without merging instances. Retire/reset explicitly; visibility/LOD is not death.
   Mission reset removes instances while qualified session asset caches may persist;
   new sessions invalidate old handles. Authoritative snapshots/resynchronization
   preserve create/retire state under backpressure without a speculative reliable
   event bus. Transform updates may coalesce; failures must be explicit.
5. **Keep presentation optional.** Offline and standalone UE consumers need no
   suppression tickets, native targets, D3D9 or insertion deadline. Preserve native
   output ownership/fences and current ExtraFrame policy for hooked-game return.
   Rebuilt submission does not itself remove cross-process GPU transfer.
6. **Describe capability layers separately.** Static descriptions initially identify
   producer-supplied versus capture-derived/inferred/unknown data and each consumer's
   rendered support. Preserve AST1 transport flags; do not mistake them for general
   scene/renderer negotiation. Full runtime negotiation and semantic effects follow
   actual second-producer requirements. A stable DLL SDK is not published here.

## Risks / Trade-offs

- Extra copying or validation could erase performance gains: copy assets once,
  avoid per-frame rehash/redecode and redundant whole-scene validation. Measure
  admission/copy/queue/preparation separately; diagnostics default off.
- Capture regressions: retain qualified packet/output paths behind adapters and
  compare actual data/visible changing pixels before switching normal entry points.
- Synthetic proof may miss rebuilt-engine needs: explicitly defer real rebuilt SFC
  and its licensing/version compatibility; do not claim that integration succeeded.
- Safety versus capacity: report allocation/backpressure/unsupported data explicitly;
  retain necessary bounds without exporting current catalogue counts as engine limits.

## Migration Plan

Planning only now. Finish current appearance checkout, then obtain an instruction
to start this change. Update ICD boundary/checklist, define minimal records and
ownership, implement the facade/capture adapter, add a no-capture synthetic producer,
compare offline consumers, then exercise UE. Qualify hooked-game behavior only after
admission integration changes it. Keep alpha/runtime/settings intact. The original
capture entry remains available until parity is proven; revert only facade wiring
if needed, never alter source assets. Record exact verification and deferred coverage.
