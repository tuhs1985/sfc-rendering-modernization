# Unreal development tools, Phase 3 — December 19, 2026

[OpenSpec tasks](../../openspec/changes/consolidate-unreal-development-tooling/tasks.md) · [Connection and usage](../UE_MCP.md) · [Recovered FCA](2026-12-19-unreal-capabilities.md)

The primary checkout was on `codex/damage-layout-variants` at `b14cc35` with
local changes. These checks used UE 5.8.4 CL 58902052, the existing
`sfc-unreal-dev` registration, the recovered Phase 2 FCA and the saved
calibration profile. The editor ran with temporary plugin overrides and
`-NoWrite`. No player build, standalone GPU comparison or SFC run took place.

## 3.1 Client comparison

A separate Codex app-server client used an isolated copy of the SFC registration
for native calls. The guarded Python client verified the target first. The two
clients made the same requests against the same editor. Read-only comparisons
used the same live objects. Stateful comparisons used separate disposable
Play-In-Editor (PIE) sessions with matching inputs.

All **55 distinct checks matched**. The 28 editor checks and 38 preview checks
share 11 discovery checks. All 38 preview checks passed again after consolidating
the dispatcher. These counts include expected errors. Two clients reporting
the same failure establish consistency only.

| Check | Result |
| --- | --- |
| Discovery | 26 toolsets, nine matching schemas and the same skill list |
| Editor queries | Eight Bridge assets, six editor actors, the lit surface graph and four inputs including normals and emission |
| Automation | Eight SFC tests listed. Both ran `SFC.Appearance.ProfileValidation` successfully with no warnings or errors. Both rejected a nonexistent filter. |
| Preview inspection | Actor components, camera transform, 58 ship material overrides and 12 texture parameters on one dynamic material matched. |
| Negative checks | Both reported idle preview errors, duplicate play, invalid tier, missing optional Live Coding and the known level query failure. |

We compared structured results, sorted toolset names, equivalent error messages
and test names, outcomes, warnings and errors. We excluded elapsed library
load time from the damage comparison. An MCP error and an SFC response with
`success=false` each require checking.

Use native Epic tools for interactive work after verifying the target.
The [Python client](../../tools/ue_wrapper/development_mcp.py) retains launch,
target checks, timeout handling, diagnostics, saved replies and fallback access.
The duplicate start and stop dispatch paths are gone. Existing preview flags
now supply arguments to the same generic call path and reject conflicting
requests before connection. Keep the material generator, reproducible builds,
unattended reports and recovery procedures.

## 3.2 Original damage and orbit

With original light damage already loaded, supplying the real two-layout
selection used to return success and apply original heavy damage. The renderer
reused the first library without rereading the requested source. A successful
reply could therefore misidentify the artwork.

The editor extension now checks the manifest on each call, binds the original
manifest text to the preview and checks the resulting instance tier. It
returns `damage_source=sfc.damage-originals.v1` on success. Both clients
rejected an atlas before and after loading originals. A changed manifest
requires restarting PIE. Rejected requests preserved settled light damage.
Individual image edits also require restarting PIE to reload.

Both sessions settled at intact → light → medium → heavy → medium → light →
intact. Each used one geometry build and one library generation. We checked
the three damage weights at each step, ownership of materials and absence of
a prepared surface binding. Both sessions stopped normally.

Both clients toggled orbit. In a separate input check, wheel zoom and a
focused left drag moved the view from the stern to overhead. Recorded yaw
changed from 80° to −21.52°. After disabling orbit, another drag left the
camera transform unchanged. Restoring the intact hull worked at that pose.
Right drag and subjective direction were not separately tested. Ask before
using desktop input. The user interrupted a later window activation, so
the test editor was left open after PIE stopped.

## Atlas ownership and limits

The [Model Inspector](../../tools/model_inspector/README.md#prepared-gameplay-atlas)
owns manual placement, prepared layout playback and matched captures. Reading
the selected FCA through the repository adapter resolved two variants with
32 and 34 scars. Their first appearances by stage were 10/13/9 and 10/12/12.
The installed standalone adapter exposed only the default layout. Its first
layout identity, source and sheet hashes matched the repository adapter.
We did not replace the installed inspector.

Editor tiers −1 through 2 and inspector stages 0 through 3 express the same
severity. Original UVs and the prepared atlas use different artwork and
placement. This check establishes no pixel equivalence, free-orbit parity
or in-game behavior. Phase 5 must match inputs before comparing frames.

## Verification and restart

- The optional editor build succeeded in 89.59 seconds. The existing
  `SFCSceneData.cpp:264` C4701 warning about `H` remains outside this change.
- All 15 offline client tests and the opt-in live regression passed. The
  [regression](../../tests/test_development_mcp.py) runs only on request.
  The offline inspector suite passed all 32 tests.
- All 46 protected file hashes matched, including eight saved profiles.
  A separate overlapping set of 22 inputs also matched. We rechecked the
  recovered scene's image companions and removed only the temporary client home.
- Local receipts under `artifacts/ue-foundation/mcp-development/phase3-dec19`
  include `pairs.json`, `preview-pairs.json`, `preview-after.json`,
  `warm-atlas-before.json`, `warm-atlas-after.json`, camera transforms,
  inspector identities and the build log. Keep them outside Git.

Recheck the current editor with `--verify` before using it. If the session
has ended, use the recovered scene identified in the Phase 2 record. The next
task is 4.1, inventorying existing guidance before supplying project conventions.
