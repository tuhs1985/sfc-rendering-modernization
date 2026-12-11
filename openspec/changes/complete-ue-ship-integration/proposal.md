# Complete the UE ship integration

## Why

Intact multi-ship replacement works, but appearance grew through individually
requested additions. The sponsor requests a coherent plan for completing ships
before expanding the renderer further. A configurable intact ship is not yet the
full ship lifecycle: UE still needs game-driven lighting, damage and destruction.

This is a **proposed sequence**, not authorization to change the running test or
an assertion that every proposed UE feature is supported. December 9 baseline:
`codex/ue-native-insertion`, HEAD `c96f892`, substantial uncommitted integration
work. Preserve the Remix alpha and all sponsor appearance settings.

## What Changes

1. Close the current intact-ship calibration using the sponsor's illumination
   checkout; freeze a reproducible profile and capability table.
2. Finish ship appearance systematically: qualify native UE bloom through the
   actual return path, then determine GI/reflection support for our runtime-built
   meshes and SceneCapture. Expose only supported native controls. Treat a missing
   engine representation or return-channel relationship as an explicit decision
   gate, not an invisible substitute or permission for custom GI.
3. Connect qualified native scene/weapon lights to UE with correct units,
   activation, positions, colors and lifetime; keep artistic enhancement separate
   from original game data and manual calibration lights.
4. Apply reversible native damage state using original damage textures and the
   evidenced blend/key behavior, without dropping a usable ship during updates.
5. Replace supported destroyed ships with their original `_brk.mod` pieces,
   preserving source relationships, motion, cached assets and native effects.
6. Qualify the integrated lifecycle under camera changes, shared/late ships,
   fighters, mixed fleets and repeated missions, with explicit supported/native
   fallback coverage for cloak, formations and unknown models.

## Capabilities

### New Capabilities

- `ue-ship-integration`: Ship appearance, game-driven lighting, reversible damage,
  destruction and their integrated native presentation/compatibility gates.

### Modified Capabilities

None. Existing appearance and direct-producer changes remain their own owners.
This change references their contracts rather than replacing their task lists.

## Impact

UE material/light/world adapters, optional neutral ship state, native return only
where a demonstrated bloom-coverage requirement demands it, live settings UI,
focused qualifiers and the ICD. Existing source/camera/depth/owner/ticket/lease
and ExtraFrame contracts remain the baseline. New shared fields must serve an
independent consumer; UE-specific settings stay downstream of source data.

Not included: full background/space##.mod replacement, remaking weapons/shields/UI,
new authored assets, per-race settings, optional LODs, a new GPU transport, a UE
release ZIP, D3D12 interface work, stable SDK publication or automatic runtime
upgrades. Optional work is not allowed to silently become an alpha prerequisite.

## Evidence and authority

- [Capability requirements](../../../docs/requirements/README.md) and the two
  project deliverables remain governing objectives.
- [Multi-ship closeout](../../../docs/runs/2026-12-07-codex-ue-multi-ship-closeout.md)
  establishes retained/shared/late-ship and multi-mission replacement, not UE
  lighting/damage/destruction parity.
- [Current illumination](../../../docs/runs/2026-12-09-codex-ue-illumination.md)
  establishes original-map self-lighting; sponsor gameplay checkout is pending.
- `configure-ue-appearance` task 5 owns current calibration closeout.
- `add-direct-scene-producer` remains separately approved/unimplemented; it must
  not be marked complete by adding more capture-dependent UE features.

## Sponsor scope decision — December 9

Bloom is deferred by explicit sponsor direction after the rejected glow candidate.
Task 2.2 stays unchecked/deferred and is not a ship-completion blocker. Continue
with 2.3 GI/reflection qualification, then remaining supported ship lights,
damage and destruction gates. Do not broaden presentation now or enable bloom.
After ship integration is accepted, the sponsor anticipates merging this branch
to main and starting a separate bloom branch; neither merge nor branch creation
is authorized by this future intent. Carry the retained visibility/signal evidence
into that later change. Current calibration and accepted native insertion remain
unchanged. Obsidian CLI unavailable; existing Parking Lot/Tracker/Restart update
pending, with this repository decision authoritative until synchronization.
