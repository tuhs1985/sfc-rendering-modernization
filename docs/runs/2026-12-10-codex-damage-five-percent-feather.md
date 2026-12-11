# Damage feather widened to 5% — December 10, 2026

Sponsor explicitly requests 2% → 5%. Change only the UE adapter's primary damage
alpha ramp in damage_alpha.h. Pure black stays transparent, maximum RGB channel
at 5% becomes opaque; RGB, original files, SI maps and hull opacity are unchanged.
Existing 150 ms per-owner damage/repair transitions and saved calibration remain.
Branch codex/ue-native-insertion; prior dirty work preserved; no Git actions.

Updated existing threshold tests first: failed check 4 against the 2% code, then
all 769 strict MSVC checks passed at 5%, including intermediate quantized values,
monotonic alpha and equal treatment of colored/gray texels. Standard editor,
BuildBridge and Shipping cook/package workflow used, not the stale plugin-only
build or a skipped material stage. No new appearance setting or wire format.

## Qualification

- player: 60 commits, invalid 0, partial 0, post-first misses 0
- cohort: 60 commits, invalid 0, partial 0, post-first misses 0
- player-additive: 60 commits, invalid 0, partial 0, post-first misses 0
- cohort-additive: 60 commits, invalid 0, partial 0, post-first misses 0
- damage: 120 commits, invalid 0, partial 0, post-first misses 0

Actual GPU/native transfer fixtures, not a new live gameplay run. Preflight PASS.
Nine changed package/receipt files activated with hash checks and delta rollback
in Shipping/indirect-stage/damage-five-percent-activation.json. Current saved
profile aa4ac82426f74853ed1c7352269f74730fee28d0030be2bff25b3f2c7bce13ff
is byte-preserved. Reclaimed82,329,600 bytes of exact duplicate prepared BGRA
images in superseded baselines only; retained originals in the preceding damage
fixture and all reports/definitions. Cleanup audit mcp-damage-preview/feather-five-cleanup.json.
Live appearance acceptance remains pending; same start_damage_session.cmd.
