# Adaptive layout visual review — December 11

Sponsor reports damage present, density questionable, resizing makes the result
odd. User confirmed no screenshot/video was saved. The recordingOFF calibration
workflow retained no frame logs. Do not use17:53Volume screenshot as evidence
for this checkout. Game was closed; appearance window left untouched.

One authorized gpt-6.3-astra medium reviewer inspected existing GPU images,
original damage art and three high-resolution CPU reconstructions of the exact
published adaptive UV layout. Those views show neutral gray hull and synthetic
orthographic light, not the actual SFC frame or UE lighting. Current saved profile
equals the qualified adaptive launch profile. No runtime/profile edits, builds,
GPU/game runs, commits or push in this review. Only a development inspection tool
gained saved-layout views.

## Findings

The count-based target is not an even damage-density target. Accepted marks
increased8to23, while alpha-weighted heavy painted area increased3098to4301m²,
4.08to5.66percent of the captured FCA surface. Five full-scale marks carry71.47%
of that paint. Eight marks at quarter-size or less contribute3.64percent. The
nominal support areas of all23scales sum to just7.01full-scale equivalents.

Material-specific heavy coverage is12.19percent bot.bmp,5.06percent top.bmp,
6.75percent hull.bmp,1.45percent wrpside.bmp, zero neck.bmp. Grouping all wrp*
gives1.36percent versus6.35percent pyl* and14.38percent rim*. Underside accounts
for44.7percent of total pigment. Area estimates reuse fixed96samples/face and
the current1to7percent feather; they are not exhaustive pixel measurements.

The atlas images have unequal visual mass even at the same nominal size. Heavy
ink PCA extents are approximately50x16,73x30,45x32metres at100m full-sheet scale.
Flat alpha areas are approximately309,738,720m². A slash at eighth scale is about
6x2metres. Fitting complete scars preserves their proportions but creates a wide
and conspicuous range of visible sizes.

Reviewer measured UV-to-physical triangle Jacobian anisotropy weighted by sampled
pigment. Pylon marks ratio1.00; two half-size nacelle marks average1.003/1.057;
three eighth-size marks1.00. These tiny marks are not significantly squashed.
Some genuine fit deformation remains, chiefly a large underside slash, average
axis ratio1.215. Shipwide13.8percent of paint lies on faces above1.20ratio;
0.034percent above1.5. The accepted [.5,2] singular-value bounds are not a maximum
axis-ratio bound. Do not describe them as such.

Top reconstruction reads as a damaged perimeter around a mostly untouched disk,
with isolated bridge and upper-side marks. Bottom is dominated by a curved gouge
and two repeated bursts. Angled views make the pylon scar much more legible than
nacelle marks. Foreshortening compounds scale differences on nacelle sides.

## Recommended next controlled comparison

Keep the sponsor's saved profile and approximately the same total heavy painted
area. Score placements by actual source alpha area and underserved surface
neighborhoods, with spacing penalties. Try another position or scar motif before
downsizing. Prefer a narrower size range on broad surfaces; reserve smaller marks
for narrow parts. Compare the same top, underside, angled and nacelle-side views
before another gameplay request. Do not simply increase the stamp count or lower
the saved tile size to make coverage appear denser.

This is a proposed next implementation, not a silently applied layout change.
Live visual acceptance and density remain open. Obsidian was unavailable via CLI.
