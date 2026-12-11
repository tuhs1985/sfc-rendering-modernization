# Quick damage and repair transitions — December 10, 2026

Sponsor requests quick, non-instant transitions after accepting the narrow black
feather. Implement a150ms smooth crossfade, keeping current appearance settings,
original source state/images, shared geometry and immediate base readiness.
Branch codex/ue-native-insertion, parentc96f892, prior dirty work preserved.

## Scoped execution plan

1. Test initial fade, duplicate updates, repair, mid-fade retarget and independent
owners with a portable state helper.2. Carry three cached damage-tier weights
through per-owner MIDs and the existing opaque SourceLit color/SI layers.
3. Update only active fades before color capture; settled owners do not touch
material parameters. Preserve live-appearance rebind, retirement and source IDs.
4. Build/cook, qualify actual insertion, then show it in the existing MCP preview.
5. Update contracts/status/Obsidian; leave unstaged/uncommitted.

Three weights preserve the exact visible mixture if a second state arrives
before the first completes. No queued old changes, image reload, geometry build,
new wire format or arbitrary refresh cap. One runtime Custom Primitive Data vector updates the ship component during
the short fade, independent of its material-group count. The shader samples three cached tier pairs;
this has additional material sampling cost, which is not claimed free. Source
state/lifetime remains authoritative; this is presentation interpolation only.

TDD: the native test first failed on the absent helper. After implementation,
2012strict MSVC checks pass, including normalization, no restart on duplicate
source states, interruption continuity, full repair and independent owners.
The narrow0..2%black alpha feather remains unchanged. Current saved calibration
is read-only. Native telemetry still logs only source-level changes, not every
interpolation step; receipts additionally expose weights/active/duration.

Implementation uses Epic runtime SetCustomPrimitiveDataVector4f, private UE
indices0..3, not the default-data setter that marks render state dirty. Pinned
engine updates scene custom data without rebuilding geometry. Material graph
uses the standard Vector Parameter Use Custom Primitive Data path. This does
not claim automatic draw-call reduction while per-owner MIDs remain.
Reference:https://dev.epicgames.com/documentation/unreal-engine/storing-custom-data-in-unreal-engine-materials-per-primitive

## Build qualification correction

MCP receipts exposed stale editor DLLs: the optional plugin build refreshed bridge
import libraries without relinking its dependency DLLs. Consequently the first
cook still used the old material generator even though Shipping runtime contained
the new weights. Native gate passes from that candidate establish transport and
coverage only, not scar pixels. Do not use them as appearance acceptance.

A full SFCUEWrapperEditor -Rebuild relinked all bridge DLLs; the normal build then
regenerated SourceLit and cooked a new SM6 shadermap. Corrected the existing
SFCGameOutput.cpp first-header order exposed by the clean build. No rendering
behavior or source-game settings were changed by that include reorder.

Telemetry applied_tier identifies the selected target, not fade completion.
Diagnostic receipts expose actual weights and transition_active separately.
Production logging remains source-change-only and bounded.

## Final evidence

Corrected package activation:8 changed files plus per-file verified delta rollback
in Shipping/indirect-stage/damage-transition-corrected-activation.json. Saved
profile SHA256 aa4ac82426f74853ed1c7352269f74730fee28d0030be2bff25b3f2c7bce13ff
and project descriptor SHA256 3bceaeab907c858aee1ab83e5d868fe040405446c63c072e5a2073d14845ace0
remain unchanged.

-2012 native transition checks;23 focused source-damage/UE-damage/mapping/launcher
checks pass. Actual editor/runtime DLLs rebuilt; full cook/package succeeded.
-MCP transition-samples.json:18 endpoint/repair receipts with current150ms schema;
healthy/heavy images inspected and visibly different, with hull opacity intact.
RPC calls exceed fade duration, so no claim of MCP midpoint sampling. Deterministic
native helper tests cover the intermediate trajectory; final packaged native
fixture additionally records fractional weights (e.g.0.15029) in damage-summary.
-Final damage-fade-final-{player,cohort,player-additive,cohort-additive} native
qualifiers each60 commits; damage120 commits and all tiers/repair. Zero invalid
or partial outcomes; damage has one isolated output miss. Synthetic timings are
not live game measurements or a controlled performance comparison.
-Normal damage launcher preflight passes; no new live SFC run. In-game fade
appearance acceptance remains pending. The old two-tick still-damage pixel fixture
assumes instant transitions and was not used as fade qualification.

Preflight initially exceeded20GB by55,210,286bytes including its reservation.
Removed498 byte-identical BGRA copies (194,367,488bytes) from this increment's
superseded transition fixtures only, keeping matching final image bytes, original
inputs, definitions and all reports/logs. Audit: mcp-damage-preview/transition-cleanup.json.
No blanket evidence purge or budget relaxation. Repeated preflight passed.

Optional editor build corrected to pinned UBT singular -EnablePlugin=SFCEditorTools;
-Plugin=<path> is not qualification of rebuilt bridge DLLs. Documentation corrected.
Editor normally stopped/closed before native tests. No production settings changed.
