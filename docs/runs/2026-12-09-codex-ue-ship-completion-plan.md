# Proposed UE ship completion sequence

Planning only, requested December9 while sponsor tests original illumination.
Checkout C:/Project/SFC-Modernize Engine, codex/ue-native-insertion HEADc96f892,
existing dirty work preserved. No runtime, settings, build, game, capture, release
or Git mutations. One inline read-only inspection; no new helpers.

Authoritative proposed scope/design/tasks:
[complete-ue-ship-integration](../../openspec/changes/complete-ue-ship-integration/proposal.md).
Its16implementation tasks are all unchecked. Existing configure-ue-appearance
task5owns the current sponsor checkout; direct-producer/SFC-07 work stays separate.

Inspection: source_service.source_environment forces SFC_DAMAGE_TEXTURES=0and
SFC_BREAK_SCENE=0. SourceReader.snapshot publishes instance identity/model pose,
not damage/light state; _install_prepared initializes fragment=None. Manual lights
and original emission are implemented in UE; native game-driven lights/live
damage/break lifecycle are not established by those features or cached replay.
DefaultEngine.ini sets GI/reflection methods0. SFCAppearance disables Bloom.
ue_output_normalizer PS derives coverage from valid physical depth/owner, so bloom
halo insertion needs qualification before a feature checkbox can promise it.

Read the current Obsidian renderer audit and existing plans/contracts. Epic's
Emissive/Bloom/Lumen documentation informs the plan; online Lumen page resolves
to5.9and is not proof of pinned5.8.4support. Pinned runtime StaticMesh fast builds
and SceneCapture must be qualified for GI/reflections, including offscreen state.
No engine upgrade/custom GI/cooked-asset dependency silently authorized.

Verification: OpenSpec proposal/design/spec/tasks structurally complete, strict
validation passes; apply reports0/16implementation tasks complete. git diff
--check passes with existing CRLF notices. Runtime tests were intentionally not
run during sponsor gameplay; no need to repeat image/native qualification for
this documentation-only increment. Next: current illumination result, sponsor
review of proposed sequence, then explicit implementation instruction.
