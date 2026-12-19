# December 19, 2026 — Prepared damage in the UE editor

[Editor procedure](../UE_MCP.md#damage-inspection-and-orbit) · [Atlas and sheet conventions](../DAMAGE_ATLAS.md) · [Earlier original-only check](2026-12-19-unreal-closeout.md)

## Implementation

Local work at `b14cc35` on `codex/damage-layout-variants` with uncommitted
changes. This extends the shared implementation option in tooling task 3.2.
Only the UE 5.8.4 editor plugin was rebuilt. Gameplay and the standalone
inspector keep their existing rendering code.

The development launcher reads the same active selection as the inspector.
It uses the inspector resolver to check the test-copy MOD, selection, pack,
layout, coordinates, stamp schedule and sheet content. The captured positions,
corner indices, normals and triangle addressing must match. The adapter
calls the production rest-frame and surface builders with the verified
lookup and corner addresses. No placement is generated. The 16-bit lookup
and nine material planes are supplied in the existing UE binary format.

All new staging writes stay in `artifacts/ue-foundation/mcp-development`.
The preview uses a disposable copy of the requested lit profile with
`damage_projection_mode` set to `Surface stamps`. The source camera, profile
values other than projection and original UVs are preserved. The editor
checks the actual owner surface, expected layout key, lookup and all nine
uploaded planes before it reports prepared damage. The originals manifest
remains the base library. Selection files cannot be substituted for it.

## Results

The FCA capture and current calibration match the [prior qualification](2026-12-19-unreal-closeout.md).
All 46 protected files, including eight saved profiles, had identical
before and after hashes. The active Progressive-01 selection still had two
variants. Both used pack `d9d0c19d2840` and sheet digest `f86a1832f84e`
(prefixes). The ordinary development launcher picked layout 1.

Each session verified the target on port 18058 and retrieved the new guide
from the live registry. The seven settled frames used the same camera,
one geometry build and one library admission per cycle. All 58 material
overrides on both prepared hulls used `SourceLitSurface`, with all nine
damage bindings. Sampled colour, emission and roughness sheets measured
1024 × 1024. The material's custom normal input was connected. These checks
do not isolate each shading channel's contribution.

| Request | Applied layout key (prefix) | Lookup | Light | Medium | Heavy | Repaired |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Default | `ba52e8709645` | 1024 × 2455 | 317 | 1,507 | 4,298 | 0 |
| Layout 2 | `dee06c1e3a24` | 1024 × 2630 | 354 | 1,568 | 4,043 | 0 |
| Missing layout 4 | Original 256 × 256 textures | None | 1,751 | 3,268 | 6,429 | 0 |

Counts are preview pixels differing from intact by more than 32 in at
least one RGB channel, excluding the upper controls. They measure visible
change in one view, not physical coverage. The two heavy frames differed
by 7,172 pixels. Their intact and repaired views had zero differences at
this threshold. The missing layout reported fallback and matched the prior
original heavy frame at this threshold.

The prepared heavy frames contained 612 and 649 changed pixels with red
above 200, red minus blue above 50 and red minus green above 12. The
original fallback had zero. These values document the shift toward orange
heat. They are not a lighting calibration. The separate preview brightness
limitation remains open.

## Repeat checks

Run the seven offline unittest modules for editor damage preview,
development MCP, inspector atlas, damage lookup, damage selection, damage
surface preparation and UE damage projection. They passed 56 tests.
The opt-in PIE test passed separately on layout 2 and on automatic
fallback, including cold and warm rejection of a selection file in place
of an originals manifest. Verified shutdown after each test and release
of port 18058. Untimed preflight passed for both `calibration.json` and
`progressive-01-20261216.json` with recording off. No live SFC run or
player rebuild was needed for this editor-only change.

Local evidence is in `artifacts/ue-foundation/mcp-development/atlas-check`.
Folders `1`, `2` and `0` contain the two layouts and original fallback
respectively. Each contains `live.json` and seven `pie-*.png` captures.
Run `compare.py` and `heat.py` from the repository root against those
local files. No captured models, textures, screenshots or profiles belong
in Git.
