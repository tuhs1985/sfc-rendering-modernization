# Tasks

[December 15 pilot results](../../../../docs/runs/2026-12-15-pilot-02-qualification.md). Pilot 02 approved. The reader and trial dimensions passed technical review. The [rebuilt A identities and production widths](design.md#approved-a-identities-and-scale) are approved. Row four is reserved for later. Production tasks 2.2 and 2.3 cover twelve identities. Simultaneous static scuff persistence remains open.

## 1. Establish the look

- [x] 1.0 Record shared map registration, DirectX normals, linear roughness and height, explicit alpha and independent emissive authoring in the art contract.

- [x] 1.1 Inspect the three original ruptures across all tiers locally. Record silhouette, anchor, physical extent and distinctive details without copying game assets into Git.
- [x] 1.2a Record visual approval of Rupture A Revision 06 and Phaser Burn A Revision 01 (local review files Rupture-A-06.png and Phaser-Burn-A-01.png). Pilot 02 approved and standalone lighting checked.
- [x] 1.2 Draw the nine pilot images and assemble a comparison board with the original tear. Apply the [starship damage references](design.md#starship-damage-references-for-the-pilot) and review both hull tones at 256, 64 and 32 pixels with labels and glow off.
- [x] 1.3a Record Pilot 02 visual approval separately from production acceptance.
- [x] 1.3b Record the decision to leave row four empty and defer its subjects. The A edge detail and glow are approved.

- [x] 1.4 Use Revision 06 as the rupture and heat reference. Prototype height and normal maps for all three rupture stages and review under moving light before extending to other families.

## 2. Build the optional pack

- [x] 2.1a Verify Pilot 02 exported files and trial widths with the development reader.
- [x] 2.1b Confirm production scale for the A identities. Approved frame widths are Rupture 36.32 m, Phaser 43.64 m and Photon 29.60 m, including the thin Light phaser and Light pockmark.
- [x] 2.2 Export three colour sheets and six aligned companion sheets plus the card manifest. Check all twelve active IDs, bounds, anchors, alpha, filtering and companion registration offline.

- [x] 2.3 Export three 16-bit height masters and three normal sheets separately. Check alignment, neutral borders, mip filtering and lighting direction on rotated and mirrored samples in a material preview. Track UE damage reader and shader support separately.

- [x] 2.4 Check shared rectangles and dimensions, DirectX slope direction, linear midpoints, alpha versus opaque black, and independent emissive response on actual files.

## 3. Review in standalone UE5

- [x] 3.1 Compare the original and new art on identical FCA placements at crossing 52. Inspect 152 separately for repeated details. Test lighting, distance, repair and no-pack fallback.
- [x] 3.2 Record visual decisions, preparation time and memory against controls. Separate offline and GPU results, mark live use unverified and update handoff and project tracker after verified work.

## 4. Independent surface scuffs

- [x] 4.1 Prepare sixteen shallow scuffs and registered preview companions. Check transparent gutters and three hull colours offline.
- [x] 4.2 Review contrast at full-ship and hull distances in standalone UE. Verify relief, zero emission and selective shine on exposed metal while retaining matte soot. Keep scuffs independent of row four.
  - [Scuffs A 02 material checks](../../../../docs/runs/2026-12-16-scuff-material-review.md) passed on the KCA. Both camera views were checked for all sixteen [approved placement scales](design.md#approved-scuffs-a-02-placement-scales).

## 5. Evaluate a 3D source for Photon A Heavy

- [x] 5.1 Verify the isolated Blender 5.3.1 bridge, viewport render and synthetic DirectX normal bake. See the [trial evidence and limits](design.md#photon-a-heavy-trial).
- [x] 5.2 Model the attached rim and recessed, displaced structure. Save a local editable source and inspect a section and opposing views.
- [x] 5.3 Bake and export a private Heavy candidate. Verify the height midpoint, DirectX slopes, alpha edges, companion alignment, mip gutters and independent heat. Compare decoded cells with R8.1 across every map to confirm Light, Medium and unrelated stamps are unchanged.
- [x] 5.4 Compare the candidate with R8.1 in standalone UE on the FCA using the fixed-camera grazing lights and fixed-light orbit. Check cooled readability at 256, 64 and 32 pixels, then heated growth and repair. Record offline and UE findings separately and close test sessions.
- [x] 5.5 Review the comparisons and record the [adopted structural workflow](../../../../art/damage/AUTHORING.md). Keep R8.1 as the control. The process decision does not promote a pack.

## 6. Apply the workflow to every progressive tier

- [x] 6.1 Extend validation for directly baked normals using raw projection and transformed slope checks. Preserve the existing height-derived pilot checks.
- [x] 6.2 Review the Medium footprint against Bake 02 Heavy and the original Light pockmark at matched scale before promoting the Photon A sequence.
- [x] 6.3 Author Photon A Medium and Light from registered 3D sources, bake and finish both in 2D. Compare against the original Light pockmark, the existing Medium and Bake 02 Heavy on the same hull placement. Light 01 approved after comparison. The approved sequence pairs Light 01 with Medium 03 and Heavy 07. Medium Finish 05 and Heavy Bake 02 remain earlier controls.
- [x] 6.4 Apply the workflow to all tiers of the remaining photon variants. Record matched comparisons and decisions per identity.
- [x] 6.5 Complete Rupture B–D across all tiers using approved Rupture A as the control. Verify recognizable silhouettes, heat progression and border removal.
- [x] 6.6 Complete Phaser B–D across all tiers using approved Phaser A as the control. Verify directional grooves and gameplay readability.
- [x] 6.7 Verify the four reserved cells remain transparent with neutral companion data on all three tiers and have no manifest entries. The independent sixteen-cell scuff sheet remains in 4.2.
