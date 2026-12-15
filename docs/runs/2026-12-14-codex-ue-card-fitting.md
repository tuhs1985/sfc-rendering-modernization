# 3B.2 — Physical card fit and UE atlas replay

December 14, 2026. Offline and standalone UE 5.8.4 only. No launcher, active layout, settings, game asset or production fit policy changed. All six appearance profile hashes matched before and after the trials.

## What was tested

The proof repacks the standard ship's three original marks into temporary cards. Each level has its own positions on a 768 × 256 sheet. Colour, keyed alpha, illumination and profile-derived roughness are cropped together. Padded widths in chart metres are 29.60, 43.64 and 36.32. The heavy painted areas are 188.6, 450.7 and 439.2 m² respectively. Transparent space contributes zero. These are source areas, not visible hull coverage.

For each recovered FCA chart, test eight rotations and up to 25 translation choices at unchanged size. Require a continuous crossing on both triangles at all tiers. Use the per-tier sum of alpha projected onto the mesh after feathering, counting each source pixel once and measuring extra copies separately. Prefer at most 8% repeated ink. Only the isolated review allows up to 45% with at least 90% retained. This relaxes repetition for inspection without granting production acceptance. The earlier remap preservation and stretch checks still matter.

| Crossing | Stamp | Minimum retained | Peak repeat | Rotation | Worst relative error |
|---|---|---:|---:|---:|---:|
|52|A|93.1%|5.9%|270°|0.77%|
|52|B|93.0%|3.0%|0°|0.32%|
|52|C|90.8%|8.5%|45°|0.27%|
|152|A|98.0%|29.8%|90°|0.21%|
|152|B|90.3%|19.0%|45°|0.86%|
|152|C|94.4%|20.6%|45°|0.47%|

The complete hull resolves the nearest face before lookup. The GPU reads a separate rectangular image for each tier. Compared with independent direct sampling at visible barycentric coordinates, worst per-tier channel absolute error summed over pixels divided by reference signal was 0.862%. Light → medium → heavy → medium → light reversed exactly. Doubled red illumination and halved roughness matched exactly without changing the mask or red colour. No channel leaked outside alpha. This checks sampled channels, not the final lighting model. The original ten lookup cases passed again. A missing named pack stopped the offline tool before submission. Tests also reject missing declared maps and preserve no-pack behavior. 179 damage tests passed.

## Visual decision

Peak repeat measures artwork mapped more than once across all chart surfaces, including hidden surfaces. It cannot determine visible stretch. The 8% preference would exclude all three crossing 152 candidates. Sponsor reviewed and accepted all six examples including 152 A, B and C. Prefer lower repetition when other measures agree. Repetition above 8% alone does not justify rejecting a continuous wrap. Preserve the checks for retained detail, physical size, gaps and distortion. The highest observed 29.8% repeat is one example, not a new universal cutoff. These six handpicked proof placements are not library inputs.

## Repeat

With Windows project Python and existing 3A fixtures, run from the repository root.

~~~text
python tools/ue_wrapper/run_atlas_probe.py --engine C:/Project/Dependencies/UE_5.8 --game C:/Project/SFC-Remix-Return-Test --profile artifacts/ue-foundation/appearance/profiles/surface-packing-proof-20261212.json --mesh-only --cards
python tools/ue_wrapper/view_atlas_cards.py
~~~

The build, original lookup, atlas_cards.py preparation, isolated -CardLookupOnly, --check and view steps were exercised separately. Combined runner invocation remains untested. The six-case proof uses previously recovered charts, not automatic fleet preparation or authored third-party packs. The exploratory tool searches many candidates and is not suitable for startup. Local evidence in artifacts/ue-foundation/atlas-proof/isolated/Saved/Atlas/Cards includes results.json and fca52-comparison.png and fca152-comparison.png. These figures visualize GPU mask, red colour and red emission on neutral CPU-shaded geometry. The orange tint is diagnostic.
