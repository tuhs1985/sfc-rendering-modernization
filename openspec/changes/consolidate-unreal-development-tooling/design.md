## Context

The [development launcher](../../../docs/UE_MCP.md) pins UE 5.8.4 and starts selected editor plugins on loopback port 18058. Epic's installed Codex integration defaults to port 8000. Both use the engine's tool registry. A discovered operation still needs a successful invocation before we claim it works.

## Goals / Non-Goals

Consolidate editor access before 5.3c while retaining reproducible builds, unattended checks and SFC-specific inspection. Keep [capability requirements](../../../docs/requirements/README.md) authoritative. Defer effects authoring, new materials and asset preparation guidance until their owning work is defined.

## Decisions

1. Prefer the existing dedicated endpoint if supported by a durable client configuration. Otherwise evaluate the bundled endpoint with the same project checks. Avoid edits to installed plugin caches. Retain one active connection for SFC. Verify the editor build and project before mutations. Stop on ambiguity.
2. Keep the launcher responsible for engine selection, scene and profile hashes, and temporary plugin activation. Use Epic discovery and dispatch for routine queries. Compare native calls with the finite-timeout client on identical inputs. Keep unattended execution, reports and troubleshooting until replacements pass equivalent tests.
3. Keep the production material generator and build scripts authoritative. Inspect generated graphs with Epic tools. Limit edits to disposable assets. Evaluate Live Coding separately from clean builds. Enable additional toolsets only for demonstrated needs.
4. The inspector owns art placement, atlas playback and matched captures. The editor extension owns captured-camera and production-path checks. Original tiers -1 through 2 correspond to inspector stages 0 through 3 by severity only. Compare identical artwork and layout inputs before claiming visual parity. If atlas preview is needed inside the editor, delegate to the shared implementation. Otherwise label the original-only preview explicitly.
5. Discover existing engine guidance before adding project-specific instructions. Link durable conventions to their owners. Keep requirements in OpenSpec, results in run records and changing status in the handoff.

## Risks / Trade-offs

- Port conflicts or stale clients can target another project. Record the previous registration, test reconnect and restore the known working configuration if verification fails.
- A wider toolset increases editor startup cost and permissions. Measure startup and discovery on the same machine. Keep editor operations off the gameplay path.
- Preview comparisons can mislead when camera, lighting or damage inputs differ. Record input identity and mark unmatched cases inconclusive. Stop disposable previews and close the editor before standalone GPU checks.
- Keep diagnostics opt-in and bounded. Retain only required receipts and selected comparison frames. No editor installation, AI tooling or captured input belongs in player packages.
