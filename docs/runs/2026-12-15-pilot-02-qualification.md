# Pilot 02 technical review, December 15, 2026

The user approved the artwork. Retain the pilot dimensions for review. Keep the fourth-row decision and additional artwork on hold. This is an offline and standalone UE 5.8.4 review. The game, installations, saved profiles and active layouts were unchanged. Local evidence lives under C:/Project/SFC-Damage-Art-Review/QA02. The model inspector came from the standalone install at revision 3f67b6d6. The placement tools came from the damage checkout at df8ca63. Keep private artwork, reference images, viewer builds and captures out of Git.

## Original references and pilot scale

The original marks are cropped about fixed local frame centres. The original card reader cycles horizontal slot positions between levels, so the anchors below are pixel centres of the padded local rectangles measured from their top left, using pixel boundaries. The extent table reports widths and heights in chart metres above 5% alpha. See extents.csv for bounds.

| Reference | Shape | Anchor | Frame m | Light m | Medium m | Heavy m |
|---|---|---|---|---|---|---|
| scar0 | Tapered rising slash with split head | 48.5, 56 | 29.60 × 34.18 | 14.95 × 13.43 | 23.80 × 23.80 | 28.38 × 32.35 |
| scar1 | Descending hooked tear with broad hot end | 71.5, 68.5 | 43.64 × 41.81 | 21.06 × 21.67 | 31.74 × 30.52 | 42.42 × 40.59 |
| scar2 | Compact star-shaped pocket with lateral streak | 59.5, 57 | 36.32 × 34.79 | 14.65 × 16.17 | 20.14 × 21.67 | 35.10 × 33.57 |
| Rupture A | Branching opening | 128, 128 | 36.32 square | 12.20 × 11.21 | 19.15 × 14.47 | 30.08 × 22.84 |
| Phaser A | Narrow track | 128, 128 | 43.64 square | 24.38 × 10.57 | 29.49 × 13.13 | 34.78 × 15.34 |
| Photon A | Compact blast | 128, 128 | 29.60 square | 7.98 × 7.98 | 18.50 × 15.26 | 24.74 × 24.28 |

These widths are confirmed manifest inputs, not a measured one-to-one match with the originals. The inspector converts widths at 15.897722721099854 model units per 305 m. Review the 8 m light photon pit and thin phaser track before locking production scale. At 32 px, the light pit is nearly a dot and the thin sweep is faint. Heavy silhouettes are distinct. Scale256, Scale64 and Scale32 show both hull tones without a separate emissive contribution. Original colour has baked highlights.

## Verification

- Ten damage card tests passed. The inspector loaded nine progressive cells and sixteen single-stage scuffs. Checked channel coverage and normal slope direction for eight rotation and mirror combinations per cell. The separate height PNGs are reference data only.
- Timed warm read_pack and complete cropped mip construction in the same process, median of five after warmup. Original 28.9 ms and 5.35 MiB of float mip arrays. Pilot 71.0 ms and 24 MiB. Encoded proof uploads grew from 2.02 to 9.00 MiB. These are CPU preparation and payload measurements, excluding full renderer allocation and frame timing. See cost.json.
- GPU atlas commandlet passed 15 comparisons including reversal, emission and roughness perturbation, and clean coverage outside the mask. Worst normalized channel error was 1.525% including controls, 0.863% across pilot cases. The four engine warnings concern default animation compression settings. The diagnostic outputs represent coverage, red colour, red emission and roughness. The full-colour inspector captures are separate. See Probe/Saved/Atlas/Cards/results.json.
- At crossing 52 the common-anchor pairs use scar0 against phaser, scar2 against photon and scar1 against rupture, preserving chart position and rotation within each pair. Some shared positions are poor fits, especially the phaser with 81.5% repeated ink. Keep the dedicated pilot placements in columns C, F and I instead. They retain at least 90.2% with at most 3.2% repetition. These are comparison fixtures only.
- At 152, the old 45° rupture offset (0, −5.8112 m) missed the light-tier crossing after border cleanup. The new test offset (2.9056, −2.9056 m) at 45° passes all three stages. Pilot peak repeat is 14.3% rupture, 16.8% phaser and 15.3% photon. These exceed the 8% preference. The charts include hidden surfaces, so repeat is not a screen-space duplication score. Inspect the fold at the pylon root before approving placement. None of these offsets were published.
- The offscreen inspector rendered all nine stages at a common FCA anchor. The rotated and mirrored cold rupture versus flat normal control differed by more than three channel levels at 6,266 pixels and 17,239 under the second light. At the MCP anchor, clean → heavy → medium → light → clean retained the same point. The final clean image differed by at most 2/255. No-pack fallback passed. MCP close_inspector completed and no inspector or UE process remained.
- All scuff emission maps were zero. Parallel scores were identical at emission strengths 5 and 0. Flattening normals changed just five pixels above 3/255 in grazing light. At framed distance, scores changed 23 pixels and carbon changed 55 above that threshold, versus 694 for heavy Phaser A. Scuffs use the inspector default 10 m frame. Simultaneous scuff persistence through an independent structural transition remains unverified because the inspector exposes a single stamp.

## Next decision

Review the light photon scale, subtle scuffs and fourth-row mix. No further production or live qualification was performed. The approved Pilot 02 files are unchanged.

## Repeat the offline checks

With the approved packs unpacked locally, use the project Python environment with NumPy and Pillow. Run the [pilot fixture check](../../tools/model_inspector/check_damage_pilot.py) from the repository root. Replace the two example paths with the actual pack directories.

~~~powershell
python -B tools/model_inspector/check_damage_pilot.py C:\Project\SFC-Damage-Art-Review\Pilot-02 C:\Project\SFC-Damage-Art-Review\Scuffs-A-01
~~~

This checks the three occupied pilot slots and the sixteen static cells. It requires the pilot layout and height gain. It does not launch a viewer or test UE lighting.
