# Design

## Context

Use the December 14 3B.1 card validation and 3B.2 FCA fitting records in codex/damage-texture-followup as provisional references. That work remains local. Recheck the reader before export. Crossing 152 still needs placement review, so use it only for stress testing.

## Goals / Non-Goals

Preserve the original rupture silhouettes at combat distance and reward close inspection with torn plate edges and recessed structure. Leave the UE renderer, original assets, placement policy and game settings alone.

## Decisions

Use the [damage stamp authoring workflow](../../../../art/damage/AUTHORING.md) for every progressive identity across all three tiers. Include existing favourites and preserve each control for comparison. Keep numbered editable 3D masters, unlit raw passes and a separate 2D finish. Ship the three progressive families with row four empty. Future subject selection is independent of this export. Independent scuffs remain static 2D surface artwork outside the rebuild. Fine cracks, soot and superficial discolouration remain separate 2D layers. Preserve the current runtime pack format.

Start with a three-by-three review board. Rows show one reference-inspired tear, a grazing sweep and a direct impact. Columns show light, medium and heavy at equal scale. Put the original tear alongside for comparison. Draw the heavy outline first, then reveal less of the same structure for earlier stages. Check progression in both directions.

| Sheet row | Four variants | Light → medium → heavy |
| --- | --- | --- |
| 1. Ruptures | Reference A, B, C, new branching tear | Hairline split → peeled lip → open cavity with broken ribs |
| 2. Phasers | Short strike, long sweep, twin track, skipping sweep | Heat stain → fused groove → torn channel |
| 3. Photons | Direct pit, oblique pit, clustered pits, fractured rim | Pockmark → crater with chipped rim → central breach with radial cracks |
| 4. Reserved | Four unused cells, no manifest entries | Transparent at every tier with neutral companion data |

Keep metal highlights subdued so UE lighting can change with the camera. Follow Rupture A Revision 06. Grow the heated area from scattered embers to multiple glowing compartments behind dark beams. Avoid painted flames, smoke and permanent bright outlines. Judge the pilot over light and dark plating, with glow off first.

Author at higher resolution and downsample into fixed cells with transparent margins. Use straight RGBA with authored alpha so black cavities survive. Export one colour, illumination and roughness set per tier, nine preview images plus three normal sheets and three height masters. Use black only for review backgrounds. Assign each stamp a stable ID, shared pixel rectangle and width in metres. Match reference scale using visible bounds and padding. A square cell does not imply a square wound.

## Approved A identities and scale

On December 15, 2026 the user approved the rebuilt A artwork, edge detail, glow and production scale for all three tiers. Use the local `Photon-Heavy-07/Pilot-H07.zip` as the comparison source. Pilot 02 remains a historical control. Approval covers artwork and scale only. Placement, release packaging and live gameplay remain separate.

| Identity | Cell origin in pixels | Frame width | Approved progression |
|---|---|---:|---|
| `rupture-a` | (0, 0) | 36.32 m | Rebuilt reference tear A with recessed structure |
| `phaser-a` | (0, 256) | 43.64 m | Rebuilt short strike A with a narrow directional groove |
| `photon-a` | (0, 512) | 29.60 m | Light 01 pockmark → Medium 03 → Heavy 07 with continuous buckling |

Keep the 256 × 256 cells centered at local (128, 128). The frame includes transparent padding. For example, Photon A spans approximately 7.98, 15.15 and 24.51 m above 5% alpha inside the same 29.60 m frame. Studies 08 and 09 remain excluded. The nine remaining B–D identities have no approved widths yet.

Local archive SHA-256 is `45cf68df5ba678e438af2d18864a5035135ced2939c6ffd3bc0005dcdb9f990b`. Compare decoded cells when repacking the full sheets. The archive hash identifies the review copy only.

## Photon A Heavy trial

Use the local Pilot-Photon-R8.1 pack as the control. Preserve the original Light pockmark from Pilot 03B and the Medium from R8. Keep the other stamps, physical frame, orientation and anchor unchanged. R8.1 is a comparison point, not an approved production replacement.

1. In an isolated Blender scene, model one continuous section of plating around a compact, irregular pit. Deform the attached rim and push internal ribs and conduits sideways below the hull. Leave open space around the displaced structure. Check a section and opposing oblique views before adding fine detail. Reject floating splinters, stacked flaps, a uniform lip or a silhouette that relies on a single viewpoint.
2. Project along the hull normal onto a flat UV target matching the cell. Use an orthographic view for coverage and a common depth range relative to intact plating. Check for missed rays and hidden overhangs. A single depth sample cannot reproduce parallax or reveal occluded surfaces, so simplify the shape if the projection loses the recess. Keep directional highlights and cast shadows out of colour.
3. Bake tangent normals with DirectX Y− explicitly selected. Project signed surface depth separately into the linear 16-bit height master. Keep the exterior neutral and soot flat. Apply the companion conventions below. Increase heated coverage with severity while keeping recessed supports legible when cooled. Downsample all channels in registration and renormalize normals.
4. Compare the actual exported stamp and R8.1 on the same FCA placement at matched scale and exposure. With heat off, hold the camera fixed and move the light between two opposing grazing directions, including one reflecting toward the camera. Then hold lighting fixed and orbit through four quarter turns. Inspect close and gameplay views on both hull tones. Check heated progression and repair separately. Record the comparison locally and close the preview and Blender instance after review.

The Blender 5.3.1 checkout verified mesh creation, viewport rendering and a synthetic 128 × 128 CPU normal bake. The two normal conventions preserved red and blue and inverted green within one 8-bit step. Study 05 and Bake 02 subsequently demonstrated the full process on the FCA. The team adopted the workflow after reviewing the visible structure behind the heat. Keep R8.1 as the control. The later A approval supersedes the trial Medium. Qualify release candidates separately. Blender and MCP remain authoring tools only.

## Risks / Trade-offs

Thin edges may vanish at distance. Adjust the main silhouette before adding detail. Larger source sheets may increase preparation time and memory. Compare against the original pack on identical placements. Use a private preview directory, retain originals as controls and deselect the pack to revert. Keep references and review captures out of Git. No live or release claims.

## Starship damage references for the pilot

Use the original SFC marks to judge shape. Use the following references to decide what should be visible inside those shapes. Keep reference imagery out of the pack.

- [Terry Miesle, Battle Damage, Starship Modeler](https://www.starshipmodeler.com/tech/tm_bdamage.htm) builds a damaged Loknar-class model from exposed bulkheads outward, leaving some plating partly attached and feathering scorch into the surrounding finish. For the first rupture, paint a dark recess with a few interrupted ribs, then overlap it with one lifted plate. Keep the torn edge sharp and the soot soft. Fade through alpha so the hull supplies its own colour.
- [Forgotten Trek, Creating The Wrath of Khan’s Visual Effects](https://www.forgottentrek.com/the-wrath-of-khan/the-wrath-of-khans-visual-effects/) describes the progressive sculpting of the Enterprise neck gash. For the sweep, keep the start and direction fixed. Let the cut deepen unevenly, with a few wider breaks along the path. Preserve a readable line when reduced.
- The photon pit is an original design choice. Try an off-centre dark bowl with a broken crescent of raised rim. Retain a compact footprint even at heavy damage so it remains distinct from a long rupture.

Review the board at 256, 64 and 32 pixels per cell with illumination disabled. At 32 pixels, hide the labels and identify the split, sweep and pit by shape. At full size, check that displaced plating visibly overlaps the cavity. If the three marks collapse into similar dark spots, revise the outlines before painting finer detail.

## Surface relief

Use the local Rupture-A-06.png review strip as the art reference. Author a separate 16-bit grayscale height master for each tier by projecting surface depth from the structural model. Independent scuffs retain their existing surface treatment. Mid-gray represents the intact hull, darker values recess the cavity, and lighter values lift isolated torn edges. Keep soot flat. Beams sit below the hull and above the cavity floor. Avoid a continuous raised bead. Author relief independently of colour and emission so hot gas does not become a bump.

Derive linear tangent-space normal maps per cell at the intended physical scale. Use flat normals outside the damaged region and fade back to the existing hull shading through the mask. Keep all maps registered to the same stamp anchor. See [Epic’s guide to surface normals](https://dev.epicgames.com/documentation/en-us/unreal-engine/bump-mapping-without-tangent-space-in-unreal-engine).

The development card reader currently samples colour, alpha, illumination and roughness. Keep relief files separate from its manifest until the renderer supports them. For integration, transform stamp normals with placement rotation and mirrored UVs, blend with the hull normal and verify under a moving light with emission off. This changes shading only. Actual cutouts and displacement remain outside scope.

## Authoring contract for new packs

Use the same 1024 × 1024 canvas and 256 × 256 cell coordinates for every tier and map. Keep one shared rectangle and anchor per stamp. Never trim companions individually. Export colour with explicit alpha, including fully opaque black where needed. Use DirectX tangent-space normals (Y−), linear roughness and linear 16-bit height, with sRGB disabled for all three data textures. Paint emission separately using the illumination companion slot. Do not extract it from colour luminance. Review strips show intended lighting only. Keep a cold colour pass for export and verify the separate emission pass in isolation. Legacy black-key artwork stays on its original path.

## Hull material pilot

The local Hull-Blend-Review.html compares Rupture A 06, Phaser Burn A 01 and Photon Impact A 02 against three patterned colours. The offline proof estimates cavity coverage from darkness and warm chroma and converts exterior shading to black absorption with partial alpha. The three HullBlend PNG strips retain concept heat. This approximation can drop neutral metal highlights and is unsuitable for extracting emission. Author cavity and scorch coverage separately for final export, preserving neutral exposed metal and masking any underlying markings inside the cavity. Test under UE lighting before acceptance.

## Non-progressive scuff pilot

Scuffs-A-01 is an additional 1024 × 1024 sheet. Each of eight surface effects has two variants. Cells have 16 pixels of transparent padding per side. Soot and heat stains have neutral relief. Shallow scores, pits and fractures use estimated height and roughness. The black emission sheet is intentional. Local review on gray, green and rust panels covers colour and transparency only. The index describes the artwork and does not define a new runtime format.


### Approved Scuffs A 02 placement scales

In Scuffs A 02, each `index.json` cell stores the physical frame width in metres, including transparent padding, in `width_m`. This value already includes the multiplier relative to the original 10 m preview frame. Use it directly at 1×. The frame is independent of structural severity. Keep the original cell coordinates and image data. Main Codex owns runtime placement and persistence.

| Multiplier | Frame width | Static IDs |
| --- | ---: | --- |
| 4× | 40 m | scrape, skid, abrasion, parallel-scores |
| 3× | 30 m | graze, double-graze, stress-web, fracture, pits, pepper, carbon, blast-fan |
| 2× | 20 m | heat-crescent, heat-cloud, thermal-fleck, heat-streak |

## Pilot 01 checkpoint, December 14

Local delivery in C:\Project\SFC-Damage-Art-Review includes Pilot-01.zip and Pilot-01-source.zip. Fifteen sheets, three families, nine occupied tier cells. Read pack.json with the development reader. Keep relief.json separate. All PNG channels round-tripped. Verified black alpha, emission independence, linear data, gutters, mip sampling, rotated and mirrored slope transforms. Rupture tested with eight light directions before extending to the other families. Viewer controls passed in headless Edge.

Standalone UE 5.8.4 D3D12 CardLookupOnly passed all six FCA cases. Worst normalized channel error 0.441%. See Pilot-01/ue-results.json. No changes to active storage or live runs. Pilot 01 used provisional widths. The approved A table above now governs those three identities. Inspect crossing 152 repetition (12–17%) with the user's inspector before expansion. Pilot 02 subsequently verified normal shading in the standalone inspector. Height remains a reference only.
