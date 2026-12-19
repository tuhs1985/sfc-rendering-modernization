## Why

The SFC development launcher and Epic's Codex plugin target different editor endpoints. Developers can miss existing tools, connect to the wrong editor or maintain duplicate automation. The older editor preview also uses original damage tiers while the standalone inspector supports prepared atlases.

## What Changes

- Qualify one development connection and prefer Epic's native tools for interactive editor operations. Keep repeatable test execution and recovery available.
- Assign each SFC preview operation to an owner. Check equivalent results before retiring any duplicate path.
- Make stable SFC conventions discoverable in Unreal and prove the workflow on a captured FCA before resuming enhancement library work.

The December 10 [qualification](../../../docs/runs/2026-12-10-codex-unreal-mcp.md) established 25 toolsets through the existing client. Native Codex access, restart behavior and extension parity remain unverified. The endpoint choice is open.

## Capabilities

### New Capabilities

- `unreal-development-tooling` — Verified editor targeting, tool discovery, SFC preview responsibilities and development isolation.

### Modified Capabilities

None. This proposal leaves the existing 5.3 plan and rendering contracts unchanged.

## Impact

Scope covers the local development connection, UE launcher and client, SFCEditorTools, inspector integration checks and technical guidance. Excludes engine upgrades, player dependencies, production material changes, asset generation and new gameplay features. No user profile migration is required.
