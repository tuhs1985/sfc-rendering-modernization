# UE multi-ship insertion

## Why

The UE path now replaces one F-CA across three live missions and reuses retained
assets, but other recovered ships remain native. Extend the existing cohort
insertion seam so the same reusable source interface can serve several UE
instances without a separate transfer or render schedule for each ship.

## What Changes

- Add a default-off multi-ship UE mode, preserving the qualified player-only
  launcher and current Remix alpha as separate baselines.
- Capture all draw-ready supported ship instances from one coherent source
  frame/camera into the existing paired colour/depth output.
- Carry the exact rendered subset through a versioned UE-private export
  extension; derive the existing native cohort membership proof from that
  subset and independently recovered source/catalogue identities.
- Start with additive offset diagnostics, then enable zero-offset suppression
  only for members of a successfully committed completed image.
- Reuse geometry/images across different owners, retain offscreen living
  objects, and admit newly ready ships without pausing ready ones.
- Preserve native drawing for unsupported/unready owners, native effects/UI,
  ExtraFrame timing, target/GPU lease ownership and current source budgets.

Approved by the sponsor on November24; implementation remains uncommitted. Verified
inputs are the three-mission player result, retained multi-owner UE viewer and
existing Remix native cohort receiver. Multi-ship UE output is not yet proven.

Non-goals: full scene replacement, weapon lights/material tuning, damage/break
parity, fighter-formation reconstruction, cloak support, sky/UI/effect capture,
cold-start optimization, new source hooks, public ABI or alpha publication.

## Capabilities

### New Capabilities

- ue-multi-ship-output: coherent multi-owner UE capture, exact output membership
  and commit-qualified native replacement with retained shared assets.

### Modified Capabilities

None. The existing offline proof and one-player UE behavior remain unchanged.
The previous ue-native-insertion change remains its evidence-bearing dependency;
its preferred Texture Share route remains unsupported with a qualified fallback.

## Impact

Changes would be contained to src/ue_wrapper, src/rendering/ue and explicit
development qualification/checkout tools. Reuse tools/native_insertion/
cohort_contract.h version2 and the existing native receiver/coordinator.
A paired UE export version extension is expected because version1 currently
identifies only the anchor and cannot describe an omitted/unready subset.
The neutral source mapping and D3D9/Remix payloads are not to change.

No new engine/dependency, per-ship image pool, game copy, rate limit, GPU queue
depth or appearance profile is proposed. Any demonstrated missing native
relationship must be reported before changing that interface.
