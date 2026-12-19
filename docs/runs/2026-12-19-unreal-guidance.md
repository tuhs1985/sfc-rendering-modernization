# SFC guidance in Unreal — December 19, 2026

[OpenSpec tasks](../../openspec/changes/consolidate-unreal-development-tooling/tasks.md) · [Discovery and repeat check](../UE_MCP.md#discover-sfc-guidance) · [Preview responsibilities](2026-12-19-unreal-responsibilities.md)

The primary checkout was on `codex/damage-layout-variants` at `b14cc35` with local
changes. UE 5.8.4 CL 58902052 stayed pinned. No desktop input, editor restart,
Play-In-Editor session, cook or gameplay run was needed.

## 4.1 Existing guidance and gaps

The guarded client verified the running SFC editor, rediscovered the agent
skill toolset and called `ListSkills`. All 11 entries came from Epic. Seven
covered Niagara and four covered Blueprints, outdoor lighting, materials
and skill authoring. `GetSkills` returned the material, lighting and skill
authoring instructions. Material reuse and skill design were already covered.
The outdoor lighting setup does not describe the captured ship rig.

The [new ship guide](../../src/ue_wrapper/Plugins/SFCEditorTools/Content/Python/sfc_editor_tools/skills/ship_rendering.py)
fills the following gaps and points to the owning documents.

| Question | Project convention and reference |
| --- | --- |
| Where do coordinates and image orientation change? | Preserve the packet. Convert basis, winding, scale and image rows once in the [UE adapter](../contracts/UE_SOURCE.md). Preserve the tactical viewport. |
| Which material and lights are authoritative? | Inspect component overrides. The generator owns the parent. Keep hull emission and damage gain separate under the [appearance controls](../UE_APPEARANCE.md). |
| How do I compare damage? | Identify original versus prepared artwork first. Use the [atlas rules](../DAMAGE_ATLAS.md) and [inspector](../../tools/model_inspector/README.md#prepared-gameplay-atlas) for progressive sites. |
| How do I inspect safely? | Verify the target, preserve settings and respect existing sessions under the [editor procedure](../UE_MCP.md). |
| What proves insertion? | Check [identity and output](../contracts/UE_OUTPUT.md) at the [renderer boundary](../D3D9_INTERFACE_CONTROL.md). Editor results alone cannot establish live behavior. |

The optional SFCEditorTools plugin now mounts its Python content for startup
registration. It remains editor-only and disabled by default in its descriptor.
No user setting, project plugin list, binary asset, game logic or remote Python
preference changed. General asset preparation guidance stays with 5.3c.

## 4.2 Discovery without chat history

The [repeatable check](../../tools/ue_wrapper/check_editor_guidance.py) runs
inside a fresh Unreal Python commandlet with no graphics or MCP server.
It checks the project, finds the skill from the descriptions, passes the
returned path to the registry and checks all seven referenced files. It has
no hardcoded skill path and never imports the SFC package directly.

| Fresh process | Observed result |
| --- | --- |
| Before registration | 11 skills. The check failed on a missing SFC guide as expected. |
| After registration and on final repeat | 12 skills. Both runs retrieved one SFC ship guide and exited zero. |
| Independent readback | All 11 earlier names and descriptions matched. The new description and full instructions matched the authored source exactly. |
| Extension explicitly disabled | 11 unchanged entries and no ship guide. |

Omitting the extension from the runtime enable list alone left it active.
The first isolation probe therefore attempted to write a second active
receipt and stopped without overwriting it. The editor target receipt
listed SFCEditorTools as enabled. Repeating with the explicit disable flag
confirmed the original registry. Neither existing game target receipt
listed the plugin. Current player package verification remains in Phase 5.

The returned instruction SHA-256 was
`6a6359892fb0a33f3ba9b3f5e6ca0e328938db8bdfa8f2b7a0660a33d00af0cc`.
The four preexisting warnings about missing ACL bone and curve compression
settings were identical with and without the guide. All 15 offline client
tests passed. The interactive PIE regression stayed off. All 46 protected
file hashes matched, including eight saved profiles.

Local evidence is under `artifacts/ue-foundation/mcp-development/phase4-dec19`.
Use `before.json`, `registry-before.log`, `final.log`, `active.json` and
`inactive.json` for comparison. Use forward slashes for the commandlet's
script path because Windows backslashes in the original path were interpreted
as escapes. The older interactive editor was left open. Its initial registry
was checked through MCP. The new guide was tested through the real engine
registry in fresh processes, without reconnecting a client to a restarted
interactive editor. Confirm interactive discovery at the next editor startup.
