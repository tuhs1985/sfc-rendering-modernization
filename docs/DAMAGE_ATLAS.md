# How ship damage works

The **sheet** holds artwork. A **stamp** is one named injury with light, medium and heavy versions. A **site** is one use of that stamp on a hull. The **atlas** tells the renderer which part of which stamp to draw at each covered point. The ship's current damage level decides which version is visible.

This describes the UE Progressive-01 path. The original SFC artwork remains available separately.

## Preview with the captured camera

The [UE editor preview](UE_MCP.md#damage-inspection-and-orbit) reads the
inspector's active pack and the selected intact ship layout. It sends the
lookup and nine material planes through the existing UE surface loader.
Select a layout at editor launch and vary severity during play in editor.
Use the inspector for manual stamps. Check the returned source before
judging colour or placement. The original SFC fallback has different art,
including grayscale illumination on the FCA.

## From artwork to hull

1. **Read the pack.** The manifest pairs a stable stamp ID and physical width in metres with a crop shared by all three levels or one crop per level. Keep the art registered and the aspect ratios consistent. Colour and explicit alpha define appearance and coverage. Emission supplies heat separately from the ship's lights. Roughness controls highlights. Optional relief data supplies normals and height for shading without cutting holes in the mesh.
2. **Prepare a layout explicitly.** The selected model, level of detail (LOD) and layout family need a verified stock entry. Custom placement uses the new sheet's actual alpha and physical dimensions. It does not borrow stock stamp locations. The solver samples exposed surface area, tries positions and rotations across different regions, and penalizes overlap, stretching and lost edges. It can follow supported intersections across underlying material seams. Thin parts can still miss out.
3. **Save the mapping.** Each triangle corner gets coordinates into a separate lookup texture. The renderer interpolates these across the triangle to find stamp coordinates and selection data. The binding associates the atlas with the ordered stamp IDs and placement metadata, including when sites appear. The original hull texture coordinates remain intact. A single lookup sample has one winning stamp.
4. **Render and repair.** The renderer uses the prepared mapping and current SFC state. It blends between levels at existing sites. Repair reverses the sequence without scattering new marks. Preparation stays outside initial ship loading. A failed custom binding falls back to validated original artwork when available. A missing stock entry does not qualify a model for custom damage.

## Why a heavily damaged ship still has small scars

| Site first appears at | Pristine hull | Light hull | Medium hull | Heavy hull |
| --- | --- | --- | --- | --- |
| Light | Hidden | Light | Medium | Heavy |
| Medium | Hidden | Hidden | Light | Medium |
| Heavy | Hidden | Hidden | Hidden | Light |

For example, a breach introduced at medium can only reach its medium artwork. The solver only needs room for the versions that site can reach. The three stages describe severity, not elapsed seconds or recorded hit positions.

Coverage measures painted area across the exposed hull. Counting sites or pixels in one screenshot gives a different answer. The [regional FCA check](runs/2026-12-16-codex-progressive-release.md#regional-coverage-and-breakup) measured 32 sites and about 0.74%, 3.33% and 9.07% coverage. Those are results for one prepared layout, not universal quotas.

## Editing and rebuilding

Treat the pack and any future manual placement instructions as editable sources. Treat the generated atlas and binding as disposable outputs. Hand-painting the lookup texture can corrupt coordinates or select another stamp, and the next preparation will overwrite the edit.

- **Change colour, heat, roughness or relief only.** Refresh the material data. Unchanged IDs, dimensions and alpha permit footprint reuse.
- **Add a stamp or change its footprint.** Revalidate the pack and explicitly prepare affected layouts. The current compact GPU sheet path supports up to 16 stamps with 256 × 256 crops per level. Adding a seventeenth needs a separate renderer decision.
- **Change one ship's placement.** Moving a preview stamp in the inspector does not author a persistent gameplay layout. A future editor needs a way to save that choice independently of the generated atlas.

## Future tool — damage stamp editor

Keep the inspector useful for preview and photography. A separate authoring tool should let an artist edit or add a three-stage stamp, then place, move, rotate, resize or remove individual uses on a hull. Distinguish editing shared artwork from editing one ship. Show which models would be affected before saving.

First proof on the FCA: add one stamp in a working copy, pin a site and its first stage, then rebuild twice. Verify the site survives, the automatic packer respects it, and the inspector and gameplay agree through damage and repair. Check stale model and pack IDs before applying overrides. Keep edits in the add-on workspace and preserve original assets, user profiles and the last working selection. The override format and editor are proposed work.

## Implementation references

- [Pack reader](../tools/ue_wrapper/damage_cards.py) and [material identity and GPU sheets](../tools/ue_wrapper/library_cards.py)
- [Surface placement](../tools/ue_wrapper/card_placement.py) and [triangle lookup](../tools/ue_wrapper/library_atlas.py)
- [Binding, selection and fallback](../tools/ue_wrapper/damage_selection.py) and [offline progression viewer](../tools/ue_wrapper/view_progressive_damage.py)

## Prepared breakup

Prepare reads sibling *_brk.mod files once per intact model and LOD, independent of layout variant. The optional .break file under the add-on library is keyed by intact and breakup file hashes, level and format version. It records the oriented parent corner indices and a fingerprint of each piece's positions and ordered corners. A uniform scale and translation are fitted from shared normal/UV anchors. Only uniquely matched 3D triangles transfer. Unmatched triangles use the atlas no-paint address. A piece needs at least half its faces verified.

The background library worker resolves the indices against the chosen parent's atlas. The initial fragment definition can include that layout immediately. Geometry references remain neutral across owners. Missing or changed inputs retain the existing deferred path. No preparation runs at game launch. The inspector uses the same intact atlas. A future debris preview should consume these same piece mappings.

## Optional fragment preload

Offline preparation stores the compiled ordered geometry, projected damage coordinates and BRK material names in a digest-checked .brkmesh alongside the .break mapping. During parent surface preparation the worker resolves names against actual parent images and creates session-local neutral .warm definitions. Reordered BRK slots are expected. Missing or ambiguous associations skip speculative loading. A changed image or mesh changes the content identity.

After accepting a parent layout, UE dispatches one speculative load at a time when regular requests and jobs are empty. File parsing is asynchronous. UE creates mesh and material resources on its game thread and reuses verified textures. A cache hit is never a source binding. Only a real fragment packet supplies a drawable owner, pose and damage assignment. The inspector shares the resulting material and atlas semantics. Queue scheduling is specific to the live registry.
