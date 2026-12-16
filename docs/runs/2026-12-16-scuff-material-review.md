# Static scuff material review — December 16

The private candidate lives under C:/Project/SFC-Damage-Art-Review/Set-01/Scuff02. Compare.png shows matched KCA crops, All.png shows both distances, and Scuffs-A-02.zip contains only the six authored pack files. The previous Scuffs-A-01 remains the committed control. No runtime, atlas or production assets changed.

## Offline checks

Material.py derives a broken exposed-metal mask from local height gradients, existing wear and seeded grain. Ten cells receive selective colour, opacity, linear roughness and DirectX normal adjustments. The original alpha footprint, 16 px gutters, 16-bit height, registration and zero-emission map remain intact. Six soot and heat cells match the control across all channels. The inspector checker passed all sixteen static cells and the nine Pilot 02 controls. Review.py verified the six ZIP entries against the unpacked files.

## Standalone UE preview

Shots.py captured 57 offscreen 960 × 720 frames on KCA face 328 at 1× stamp scale. Both camera distances (1.9 and 4.6 inspector units) used the 134° rig for all marks. Seven marks also have original and opposing −46° comparisons. The wide view is a gameplay-scale approximation. Scrapes, skid and parallel scores pick up interrupted highlights. Fine pits, pepper and the stress web remain subtle. The wide stress web differed from clean by more than three channel levels in only 33 pixels. Keep the exposed accents selective.

Counts below use a greater-than-three-level difference in any RGB channel at close range. The emission comparison counts any difference at all.

| Mark | Flat normal vs candidate | Original roughness vs candidate | Emission strength 0 vs 5 |
| --- | ---: | ---: | ---: |
| Scrape | 7 | 249 | 0 |
| Pits | 73 | 139 | 0 |
| Parallel scores | 46 | 500 | 0 |

The isolated inspector session closed. This single-stamp preview cannot verify persistence. Main Codex owns the integration check for accumulated scuffs beneath structural damage. Overlapping damage may hide them. After repair the original marks must reappear at unchanged identity, position, scale and intensity. No live gameplay result is claimed.

## Width metadata

Each Scuffs A 02 index.json cell now carries width_m. The 16 widths match the approved scales at 10 m per original scale unit. Four are 20 m, eight are 30 m and four are 40 m. The ZIP matches the folder. All five PNGs and all other manifest fields match the pre-width archive. The private export and verification scripts preserve this metadata on rebuild. Previous captures used explicit preview multipliers. Inspector consumption of the new field remains unverified and belongs to Main Codex.
