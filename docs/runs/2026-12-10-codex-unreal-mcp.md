# Development Unreal MCP — one captured ship and camera

December 10, 2026. Sponsor explicitly approved enabling and connecting Epic's
MCP for development, starting with one captured ship/camera, settings intact.
Checkout C:/Project/SFC-Modernize Engine, branch codex/ue-native-insertion,
parent c96f892; prior dirty ship/appearance work preserved. No Git actions.

## Working outline and ownership

Routine development-tool setup, separate from the ship integration acceptance
criteria. Lead works inline; no helper/build/game/GPU qualification concurrency.

1. Inspect pinned plugin and supported client configuration.
2. Enable only via a development editor launch, keeping the runtime project and
   saved profile unchanged; use original prepared capture and empty map.
3. Initialize/list/inspect actual MCP tools; run the existing reader in PIE.
4. Check actual ship/camera/materials and one existing automation test.
5. Record the repeatable procedure and limitations; preserve pending damage test.

## Changes

Added development_mcp.py and start_development_mcp.cmd under development tools.
Epic ModelContextProtocol + EditorToolset + AutomationTestToolset +
NiagaraToolsets are command-line enabled; AllToolsets is not needed. Pinned
engine5.8.4/CL58902052, port18058, explicitly started server. No permanent plugin
enable, auto-start preference, UE runtime source edit, package rebuild or new
game copy. Local Codex endpoint registered with standard CLI as sfc-unreal-dev.
The HTTP helper is a client to Epic, not a custom server or tool implementation.

Default saved FFF fixture is
artifacts/ue5-proof/second-captured-scene/input/scene.json. Actual PIE uses the
normal SFCInspectionMode, captured geometry/images, source projection and
current saved appearance. Transient PIE BridgeMap world; no saved map/mesh asset.

## Evidence

All local evidence: artifacts/ue-foundation/mcp-development.

- initialize.txt, tools.json, toolsets.json: actual HTTP initialize/initialized,
  tools/list and toolset discovery.25toolsets, three meta-tools. Pinned response
  protocol2025-11-25, empty serverInfo strings. Early connection refused while
  editor shaders/DDC started; subsequent handshake and operations pass. No game
  startup regression inferred from initial editor warmup.
- launch.json: owned editor PID6124, exact args and scene/profile/project SHA256.
  Verified socket bound127.0.0.1:18058, owned by that editor.
- actors.json/scene-components.json: one actual retained ship actor4 with static
  mesh; camera actor0 has SceneCaptureComponent2D plus editor visualization
  components. Actors1–3 are existing Sky/key/fill; no second ship.
- camera-properties.json: captured custom projection enabled, assigned output
  texture, explicit frame capture preserved. ship-properties.json: actual
  retained StaticMesh and SourceLit MID bindings.
- editor-preview.png: captured through Epic CaptureEditorImage, decoded and
  visually inspected. One correctly textured Federation frigate visible in the
  floating preview. Image sampling alone is not a live SFC qualification.
- tests.json: four SFC automation tests discovered. run-profile-test.json:
  SFC.Appearance.ProfileValidation executed with Success, zero errors/warnings,
  duration0.0086656s. StopPIE also succeeds; preview can be restarted.
- client-toolsets.json: reusable helper performs actual initialize/call/close.
  Standard codex mcp get shows enabled Streamable HTTP registration.

Saved calibration SHA256 remains
bf33cf28dc276af0416bbe6561e9847e20a87687681fafa5eada859c5ea5db66.
Project SHA256 remains
3bceaeab907c858aee1ab83e5d868fe040405446c63c072e5a2073d14845ace0.
No tracked Content or uproject change. No SFC process launched.

## Scope and next action

Editor development connection works. Existing packaged/live damage checkout
remains pending, not replaced by this proof. Niagara tool availability is not
qualification of a specific weapon effect. No simulation migration, public SDK
claim or engine upgrade. Native Codex tools did not hot-refresh into this running
chat during initial registration; the same official endpoint was exercised via
the small client. MCP reconnect may be needed for native tool-menu exposure.

[Procedure](../UE_MCP.md). Ship plan4.2 still needs sponsor gameplay result;
then live destruction task5 and integrated qualification task6.
