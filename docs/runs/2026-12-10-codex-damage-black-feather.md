# Narrow damage black-key feather — December 10, 2026

Sponsor asks for pure black fully transparent and98%black/2%brightness fully
opaque. Apply smoothstep over0..2% using the brightest original encoded RGB
channel, rounded to8-bit alpha. Values above this remain255. This modifies only
UE damage-layer coverage; hull stays opaque. Source RGB/images, damage state,
UVs, materials/shadows, intensity and saved calibration are unchanged.

Implementation: portable src/rendering/ue/damage_alpha.h called by the existing
SFCDamagePreparation primary-alpha step; SI images unchanged. Decoded hashes
include alpha, so cached binary-key textures are not reused as feathered maps.
No per-frame generation, new shader, material rebuild, timer or validation added.
No new settings file/automatic profile save. Fixed requested2%feather for now.

Strict native MSVC /W4 /WX checks:769pass, including black/solid endpoints,
monotonicity and equal colored/gray keying. Byte conversion warnings and one
hand-rounded expected sample corrected in the test. Original standard maps have
88/153/1053pixels in1..5byte range(light/medium/heavy); therefore visual change
is intentionally narrow. No source image pixels were edited.

Editor build and source-matched Shipping build pass. Reused indirect-stage,
activated6changed files with verified prior versions in damage-feather-rollback
and audit damage-feather-activation.json; no new game copy/full rollback duplicate.
Native candidate two-owner damage/repair passes. Latest live definition cannot
serve as a packet replay because source_packet is an expired ipc identity; use
an archived packet-backed fixture. First unprofiled player qualification used FFF
but that path explicitly selects FCA, yielding no selection/admission. This was
an invalid fixture choice, not evidence of an alpha/runtime stall. Repeated with
archived FCA; qualification results are recorded in local evidence below.

Evidence: artifacts/ue-foundation/mcp-damage-preview; active FCA qualifications
under appearance/damage-feather-*-fca. Current profile hash aa4ac824... preserved.
MCP preview/orbit are editor-only. Sponsor final appearance acceptance pending.
No Git actions. See UE_MCP.md and the damage-preview run for control procedures.

Activated-runtime result: player replacement60commits, six-owner replacement60,
two-owner damage/repair120, and required additive player/cohort60each; all zero
invalid/partial. Normal damage launcher preflight passes with the current saved
profile. Additive checks were refreshed because the replacement entry point still
requires that baseline; no guard was bypassed or receipt relabeled.
