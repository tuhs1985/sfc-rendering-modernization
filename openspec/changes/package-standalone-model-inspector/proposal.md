# Proposal

## Why

An artist should be able to unpack Tus Staryards, open a local MOD and inspect it without installing development tools or recreating the author's workstation. Today's separate inspector folder still needs an external Python runtime, sibling project directories and an Unreal Editor installation for the full preview.

## What Changes

- Deliver a self-contained Windows x64 application with a direct executable, local model and texture loading, reversible artwork inspection and an opt-in MCP entry point.
- Replace hard-coded game, artwork, profile and atlas locations with explicit user choices. Allow opening an individual model without first configuring an installation.
- Package the UE preview as a version-matched runtime with cooked inspector content. Preserve live and still rendering, lighting, manual stamps, prepared atlas stages and full-resolution captures.
- Preserve a working fast viewer if the renderer cannot start. Keep local preferences, inputs and captures safe through replacement, rollback and removal.
- Produce a versioned manifest, checksums, third-party notices, a clean-machine test report and user instructions. Prove a private candidate before any distribution decision.

## First-release inspection modes

Hull artwork can hide shading seams, fan diagonals and fragment boundaries. Include Textured, Clay, Clay + Wireframe, Normals, Material ID and Break Pieces in both editions. Preserve framing and manual edits while comparing imported and faceted normals, rotating studio lights and viewing damage on clay. Full adds UE shading and prepared damage on clay. Offer the same controls and capture state through the desktop and MCP.

## Capabilities

### New Capabilities

- `standalone-model-inspector` covers offline launch, local content selection, optional automation, renderer availability, safe replacement and independent verification of a packaged inspector.

### Modified Capabilities

None. The existing inspector and atlas proposals remain the behavioral references. The game wrapper and artwork specifications retain their current scope.

## Impact

The approved download plan offers two portable Windows ZIPs. Full is the default and includes the fast viewer, MCP and UE. Lite includes the fast viewer and MCP. Confirm supported Windows and GPU combinations before release.

Work touches the viewer, disk and artwork helpers, MCP host, inspector-specific UE staging, package tooling and documentation. Coordinate changes to shared UE build targets or atlas data contracts with the engine owner before implementation.

Exclude game injection, gameplay changes, model export, animated breakup, a new editor, automatic installation into the game, and redistribution of game assets or private settings. Keep the existing installation, art MCP configuration and development launchers working until a separately authorized cutover. This proposal does not authorize publication.
