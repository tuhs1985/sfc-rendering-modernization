# Separate glow contribution — step2.2

Sponsor authorizes beginning ship plan2.2and requests clearer comparison images.
Preserve accepted settings, source geometry and all existing dirty work. Checkout
C:/Project/SFC-Modernize Engine, codex/ue-native-insertion HEADc96f892. Current
calibration image controls offset0/exposure0/gamma1/gain1/saturation1/contrast1.
No game or UE process found at start; saved profile stays read-only.

Baseline49%weekly versus52%day start, stop37%, existing daemon attached.
Bounded approach: qualify the proposed image-contribution semantics before
changing shared wires or enabling a control. Native colour already contains
postprocessed RGB outside owner coverage; inspect background contamination,
duplicate cohort commits, and opaque native occlusion. No fake halo depth,
coverage expansion, added wait/queue or shader recreation of UE Bloom.

Pinned Epic5.8.4provides Composure LensBloomPass/BloomOnly and replacing-
tonemapper CombinedBloom input2. These are reusable separation facilities, not
proof that current final-colour data is an isolated bloom buffer. Full native
colour with grading can have nonzero background; current depth/owner does not
carry native geometry visibility back to UE.

Helper reservation: glow_visibility_audit, gpt-6.1-sol medium, interface brief,
read-only same dirty checkout. Determine exact native ordering/coverage/lease
rules and whether existing source data can safely qualify a glow layer, including
cohort once-only and native occluders. No edits/tests/build/GPU/game/process/
receipts/Git/children; lead owns serial runtime resources and implementation.

## Qualified result: reject the shortcut, preserve normal play

Evidence: `artifacts/ue-foundation/appearance/glow-candidate-03/qualified.json`.
Development receiver builds with warnings-as-errors. Actual UE/native GPU tests
use original FCA geometry/images, a derived closer camera, four alternating
poses, and native 8xMSAA linear RGBA8/D32 composition. No live game launched.

A development-only exterior-RGB additive draw leaks through a wholly nearer
opaque native foreground in 1,766 / 1,880 / 1,749 / 1,880 pixels. The unchanged
physical surface compositor correctly hides the entire ship first. Running the
additive draw twice changes the same pixel counts, so a future contribution must
also have once-only output-lease semantics. A separate private Offset +0.2 case
colors all 404,338 / 408,867 / 404,338 / 408,867 uncovered tactical pixels: final
postprocessed RGB is not an isolated glow buffer. These are rejected candidate
behaviors, not new production defects or changes to the accepted profile.

Epic's pinned Composure LensBloomPass/BloomOnly and replacing-tonemapper
CombinedBloom input provide native bloom separation facilities. They do not
supply missing native occluder visibility. Source/cohort membership proves which
ships UE rendered, not whether native geometry hides their glow. Current native
colour/depth exists at insertion, but is not an upstream source-visibility input
to bloom. A broader visibility/ordering relationship or a later completed-scene
postprocess seam is required; do not fabricate halo depth or expand owners.

Task 2.2 remains unchecked. Its explicit instruction is to stop for a scope
decision if broader architecture is required. Sponsor question pending: park
bloom and continue ship integration, or expand presentation architecture now.
No wire/version, production compositor, normal launcher, settings or ReShade
change. No GI/light/damage/break work begun in this increment.

## Validation, bounds and cleanup

Focused Python regression suite: 97 passed. Recording-off untimed calibration
preflight passes. Timed diagnostic preflight fails before launch because its
reservation exceeds the existing 20 GB evidence allowance; this is not a
successful timed checkout. No allowance increase or broad deletion performed.
Losslessly replaced 220 raw diagnostic arrays (456,192,000 bytes) with verified
PNG/NPZ equivalents; manifests and reports remain under Shipping/glow-candidate-
stage. Compacted accepted/lifted evidence was rechecked against qualified.json.
Current calibration SHA256 matches the original input. Full-resolution 1:1
comparison: glow-candidate-03/visibility-and-background-full-resolution.png.

Earlier candidate-01 moved only camera Z and pushed the off-centre ship out of
view; candidate-02 collided on a derived input basename. Corrected the diagnostic
camera ray and namespaced inputs before successful candidate-03. These fixture
authoring failures do not establish game regressions. No repeat GPU campaign.

Obsidian CLI could not find the running desktop application at final checkpoint;
Status Tracker and Project Parking Note synchronization is pending. Repository
handoff remains authoritative. Fuel reading 49% weekly versus existing daily
52% baseline / 37% threshold; shared decline 3 points, no new override.

## Sponsor scope decision — December 9

Bloom is deferred by explicit sponsor direction after the rejected glow candidate.
Task 2.2 stays unchecked/deferred and is not a ship-completion blocker. Continue
with 2.3 GI/reflection qualification, then remaining supported ship lights,
damage and destruction gates. Do not broaden presentation now or enable bloom.
After ship integration is accepted, the sponsor anticipates merging this branch
to main and starting a separate bloom branch; neither merge nor branch creation
is authorized by this future intent. Carry the retained visibility/signal evidence
into that later change. Current calibration and accepted native insertion remain
unchanged. Obsidian CLI unavailable; existing Parking Lot/Tracker/Restart update
pending, with this repository decision authoritative until synchronization.
