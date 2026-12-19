# Unreal development connection — December 19, 2026

[Procedure](../UE_MCP.md) · [OpenSpec tasks](../../openspec/changes/consolidate-unreal-development-tooling/tasks.md)

Phase 1 only. Local checkout `C:\Project\SFC-Modernize Engine` on
`codex/damage-layout-variants` at b14cc35 with existing uncommitted renderer,
inspector, launcher and layout changes. Work stayed in this checkout. No merge,
package change or game launch.

## 1.1 Inventory and rollback

- The existing enabled URL-only registration `sfc-unreal-dev` targets
  `http://127.0.0.1:18058/mcp`. No listener there at entry. Epic's installed
  0.1.7 integration supplies a separate default at 8000. Windows reported
  com.docker.backend on that port. No requests were sent there by the checks.
  Retained the working SFC registration. No global settings or plugin files edited.
- The verified project is `src/ue_wrapper/SFCUEWrapper.uproject`, opened on
  BridgeMap with `C:\Project\Dependencies\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe`,
  5.8.4 CL 58902052. The project enables SFCBridge and ProceduralMeshComponent.
  Launch-only additions are ModelContextProtocol, EditorToolset,
  AutomationTestToolset, NiagaraToolsets and SFCEditorTools. This inventory
  describes requested plugins, not the phase 2 functionality checks.
- Tested rollback in a disposable Codex home containing only the SFC registration.
  Removed it there, confirmed absence, restored byte-identical configuration and
  read back the same enabled URL. Verified discovery again after editor restart.
  Closing the process rolls back command-line overrides. See the
  [recovery procedure](../UE_MCP.md#failure-and-rollback).

## 1.2 Connection evidence

1. Ran `python -B tests/test_development_mcp.py`. Ten offline cases passed,
   covering path, process, build, launch identity, file changes, missing editor,
   duplicate listener use, redirects, discovery and input failures. An initial
   test exposed process spawn before project validation. The launcher now
   reads its inputs first and publishes the record by replacement.
2. The pre-change record failed closed. The first development launch produced
   PID 32360. A check during startup reported the unavailable listener. After
   startup the verified client discovered EditorAppToolset. A second launch
   refused the occupied port without changing the receipt.
3. Tested the real socket against a temporary expected checkout containing the
   same project filename and bytes, with the same expected PID. The client
   rejected the path mismatch before sending MCP traffic. No wrong project
   was opened. Normal editor exit led to a missing-editor diagnostic.
4. Relaunched through `start_development_mcp.cmd` from another working
   directory. PID 16832 passed verification. A client presenting the first
   launch identity was rejected. Both launches passed a fresh native Codex
   app-server check using an isolated copy of the registration. The status
   listing exposed list_toolsets, describe_toolset and call_tool, and a
   read-only list_toolsets call returned EditorToolset.EditorAppToolset.
   No model turn was started. The current desktop chat did not refresh its
   own native tool list. Direct native calls do not inherit the Python socket
   guard and require the documented target check.
5. Both editors closed normally. No listener remained on 18058. SHA-256
   comparisons after each exit matched all 18 files, including eight saved
   profiles, the input scene, project and editor configuration, project
   descriptor, Codex configuration and both plugin connection files.
   Compact receipts are local under `artifacts/ue-foundation/mcp-development/phase1-dec19`.
   Temporary protocol schemas and isolated client home were removed.

No standalone GPU replay, packaged execution or gameplay qualification was
claimed. Phase 2 starts with toolset comparison against the [December 10
inventory](2026-12-10-codex-unreal-mcp.md) and direct verification of the
SFC editor extension.
