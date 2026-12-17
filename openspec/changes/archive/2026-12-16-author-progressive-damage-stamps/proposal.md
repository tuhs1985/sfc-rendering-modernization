# Proposal

## Why

The original SFC ruptures have recognizable shapes worth keeping. Their low resolution limits close views in UE5. The requested artwork should also distinguish long phaser burns from compact photon impact pits as damage accumulates.

## What Changes

- Author an optional set of progressive hull marks, starting with a visual comparison against the original ruptures.
- Propose three transparent 1024 × 1024 colour sheets with sixteen aligned 256 × 256 cells each. Preserve the nine approved A stages and their physical frames when adding the nine B–D identities across the first three rows. Leave the fourth row empty for future use.
- Apply 3D authoring, registered baking and 2D finishing to every progressive stamp and tier, including existing artwork. Compare each revision with its control in the standalone inspector. Exclude independent surface scuffs from the rebuild. Keep the existing pack format and runtime unchanged.
- Supply matching illumination and roughness maps for the development preview. Author 16-bit height masters and tangent-space normal sheets for all three tiers. Renderer support is a separate integration task.

## Capabilities

### New Capabilities

- `progressive-damage-art` covers the artwork, its progression and visual acceptance.

### Modified Capabilities

None. Selecting artwork by weapon, changing placement rules and enabling live gameplay are outside this proposal.

## Impact

The pilot targets the development card reader and the standalone model inspector. The 3B.2 proof used original marks. Pilot 02 has since been checked against both tools. Keep proprietary references local, preserve the original fallback and exclude unapproved art from release packages. Rupture A Revision 06 sets the visual direction for progressive heat.
