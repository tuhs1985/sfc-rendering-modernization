# Automatic damage retries, December 13

Offline proof for automate-library-damage-layouts 2.2 and 3.2. The sponsor accepted mild distortion on FCA 9, 20, 21 and 29. The previous exposed-surface fit left prominent streaks at 18 and 31. Comparison uses the same camera and isolated heavy scar in each pair, with the experimental fit on the left. No shipped layout writes.

Run tools/ue_wrapper/check_damage_retry.py with --game, --reader and --profile as in the exterior proof. Use the pinned surface-packing-proof-20261212.json, existing policy-fca and census receipts. Local results in artifacts/ue-foundation/damage-benchmark/retry-{fca,fbch,fcv,rln}.json. Local illustrations in visual-review/compare-{18,31}.jpg under that benchmark directory.

At 12 views of width 280, weight surface distortion by depth-visible heavy alpha for the first artwork family. Measure extreme local scales in either direction against a fixed 78.125 m tile. Retry above 5% of ink outside half to double scale or 2% outside quarter to quadruple. These are experimental tolerances. Use seven rotations, up to two actual intersections on the most affected part with two offsets and eight rotations each, and eight local shifts. Reject folds, open paint edges, large jumps, losing the affected crossing, weak overlap and excessive coverage change. Keep original when no improvement qualifies. No per-hull choices in the retry algorithm. The reproduction harness retains reviewed starting methods.

| FCA | Visible ink outside 2x bounds, independent 24 views at width 420 rotated 37 degrees | Heavy coverage as % of sampled hull | New paint overlapping old, scoring views |
|---|---|---|---|
|18|40.64% to 0.15%|1.191 to 0.596|22%|
|31|30.05% to 0.10%|1.120 to 0.716|49%|

Both selected contact refits after 47 attempts each. No sampled seam mismatch on paired fitted edges across the artwork. The affected crossing survives, some secondary crossings drop. The visible footprint moves and loses area as stretched paint is removed. FCA six-case replay took 38 s offline. No retries on the four accepted controls or six placements each on FBCH, FCV and RLN. Four of those 18 had painted contacts. Separate synthetic post-fit 2.2x anisotropic distortions on one placement per additional hull triggered successful retries with no remaining out-of-bounds samples.

89 tests passed. No full-layout collision, coverage recovery, all-family scoring, roster qualification or in-game acceptance implied. Next integrate with layout packing and measure union coverage after retries, checking the same controls and more natural failures. Keep all expensive work in explicit preparation. Profiles and prepared layouts unchanged.
