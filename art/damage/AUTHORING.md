# Damage stamp authoring

**Create structural damage in 3D. Finish it in 2D. Judge the exported stamp on the ship in UE.**

Apply this process to every progressive stamp, including existing favourites, across Light, Medium and Heavy. **Independent scuffs are surface artwork. Keep them 2D, static and non-emissive, outside the rebuild.** Keep soot, fine cracks and surface discolouration as separate 2D finishing layers. The game receives the existing [texture pack](README.md). The editable scene stays with the artist.

## Coverage and comparisons

The proposed three sheets contain 16 progressive identities with three tiers each. Work by identity so adjacent tiers share landmarks. Reuse the approved direction of a strong stamp and improve specific weaknesses. Preserve the control until the new version wins a matched review on the hull.

| Family | Preserve | Evaluate in the 3D pass |
| --- | --- | --- |
| Photon impacts | The compact Light pockmark and Study 05 Heavy structure | Start with Medium. Align its dent and opening with the other tiers and compare visible width through repair. |
| Ruptures | Recognizable tear silhouettes and the heat progression of A Revision 06 | Vary the folded rim and recessed supports. Check the feathered perimeter for a faint border. |
| Phaser burns | The directional sweep of A Revision 01 | Model the groove from a shallow strike to exposed channels. For Heavy, check the excavation, rolled melt, frozen waves, directional spray, buckling, stress fractures and melted frame in untextured clay under opposing lights. Model structural fractures in the plate and reserve hairline detailing for 2D. Check the thin end at gameplay scale. |
| Fourth row | Leave the selection open | Apply the same process once the progressive subjects are chosen. |

For each tier, record the control, editable revision, bake, 2D finish, matched UE views and review decision. Compare both heated and cooled results at equal scale. A successful Heavy study alone does not qualify the other tiers.

## 1. Lock the frame

- Pick a control and record its pack revision, stamp ID, physical width, rectangle, anchor and orientation. Carry those values through every pass and tier. A change in severity must not move the hit.
- Block out Heavy first. Use the same landmarks for Medium and Light. Preserve approved earlier tiers during a single-tier revision. Compare progression and repair at a fixed scale.
- Keep a numbered editable Blender file at each review milestone. Save a new working copy for destructive operations. Keep the master, raw bakes, finishing layers and exported candidate separate so a finish can be revised without remodeling.

## 2. Build depth that survives projection

Model the plate as one attached surface with thickness. Keep the damage silhouette recognizable with the glow off. For Photon A, fold most of the rim inward, thin the torn edge and lift a few irregular sections outward. Avoid a continuous bead, stacked plates and detached splinters.

Place a bent support along the cavity wall below intact plating. Anchor conduits and fittings to the structure. Build a darker lower deck behind them. Leave gaps through which heat can show. Prioritize the rib and cable bundle at small sizes, then add secondary details for close views.

Inspect overhead, low, opposite oblique and section views. Check winding, open edges, intersections and clearance. Weather exposed surfaces with uneven carbon, heat tint, pitting and worn metal. Keep a few readable edges. Uniform speckling turns to mud when reduced.

### Clay review before baking

For every new or revised structural tier, save a numbered scene and render the plate and internals in one untextured matte material. Disable normal and bump maps, emission, colour variation and painted shadows. Compare overhead views under opposing lights, a low oblique view and the intended 256 px cell. Keep framing and exposure fixed between revisions. Inspect the silhouette, displaced metal, clearance and continuity of the underlying structure across tiers.

Record what survives at stamp size and any geometry corrections. A tangent-space normal map changes lighting. It cannot reproduce a raised silhouette, overhangs or view-dependent occlusion on a flat hull. Check steep rims against the overhead projection and reduce peaks that rely on side views. After baking, confirm the result separately in UE. Reuse the clay review for finish-only changes when the source mesh is unchanged. Independent surface scuffs remain exempt.

## 3. Bake a clean source

1. In the bake copy, preserve world scale and transforms. Check the projection from directly above a flat UV receiver that fills the cell. Align its normal to the intact hull. Use opposing oblique renders only for review.
2. Set the cage above the highest fold and the ray reach beyond the deepest intended surface. Check for missed rays, backfaces and hidden detail. Fix source winding first. Investigate any remaining reversed samples before averaging. Record any corrections.
3. Bake unlit base colour, tangent normals and linear roughness. Capture signed surface depth relative to intact plating and masks distinguishing plate, structure and cavity floor. Keep full-resolution data. A single projection cannot reveal surfaces hidden behind a lip.
4. Review the raw passes before finishing. Keep camera perspective, cast shadows, directional highlights, hull paint and hot glow out of the base colour. Use the depth and material masks to guide local contrast and heat occlusion.

## 4. Finish the stamp in 2D

Composite the true opening, torn edge and exterior soot separately. Cover hull markings inside the opening. Let paint and markings show through the soot. Preserve opaque black with explicit alpha. Keep fine radial cracks on a switchable overlay. Compare it on and off before including it.

Author the heat pattern independently. Place hot regions deeper in the opening and attenuate them behind ribs, wiring and panels using the projected masks. Keep the hardware legible in silhouette. Grow the heated area with severity. Check cold colour, emission alone and the combination. If the cavity becomes a black spot, lift selected internal surfaces. If a dark patch surrounds it, reduce exterior opacity first.

Filter all passes into the same 256 × 256 cell on each 1024 × 1024 tier sheet. Never crop or realign channels independently. Filter colour with alpha weighting and export straight RGBA. Average decoded normal vectors and renormalize before encoding. Keep transparent gutters clear through the mip chain.

| Map | Delivery check |
| --- | --- |
| Colour | Explicit alpha. Clear exterior. No fixed patch of hull colour. |
| Emissive | Separate illumination slot. Black outside. Cold edges can stay bright in colour. |
| Normal | DirectX tangent space, Y−, linear. Flat exterior RGB (128, 128, 255). |
| Height | Linear 16-bit grayscale. Intact hull 32768, cavities below, raised folds above. Authoring reference only. |
| Roughness | Linear data. Neutral exterior 128. Soot stays flat in relief. |

## 5. Qualify and retain the evidence

- **Offline.** Decode the sheets and compare with the control. Only intended cells may change. Check registration, transparency, neutral borders, mip sampling, rotation and mirroring. Test the actual reader and reopen the packaged ZIP. Compare both hull tones at 256, 64 and 32 pixels with emission off.
- **Normals.** For a direct bake, compare exported vectors against the normalized raw projection and check slope direction on continuous, non-flat regions after rotation and mirroring. Do not expect exact equality to a height gradient across overhangs or material boundaries. The existing Pilot 02 checker uses an exact gradient comparison for its height-derived normals. Retain that check for those assets.
- **Standalone UE.** Apply control and candidate at the same FCA location, scale and exposure. Pan and zoom for detail. Hold the camera fixed and compare opposing grazing lights, including a reflection toward the camera. Then fix the light and orbit in quarter turns. Repeat at gameplay distance. Compare cold and heated tiers in both directions. Record static tier checks separately from live gameplay.
- **Review.** Save the scene, bake settings, raw passes, layered finish or reproducible script, pack, comparison images and decisions. Reopen the saved source. Close only the Blender and preview sessions launched for the work. Keep proprietary assets, references and local captures out of Git. Promote a candidate only after its own review.

## Worked example — Photon A Heavy

Study 05 supplied the editable master. A separate Blender 5.3.1 Cycles copy projected a 29.6 m cell onto a 1024 × 1024 receiver with 2 m cage extrusion and 8 m ray reach. The final cell was four times smaller along each axis. These settings belong to this model. Measure the next model before choosing its cage and depth range.

Bake 01 showed a dark halo on the FCA. Bake 02 used the previous authored exterior to vary soot coverage, lifted recessed detail and masked heat behind the equipment. The separate crack overlay stayed off. The rib and cable bundle survived reduction better than the small fittings. Use this result as the process reference. Keep R8.1 available for comparison and review Medium's apparent width before adopting the full sequence.
