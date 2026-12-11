# Mapped emission and receiving-hull contribution

Sponsor sees mapped glow and extra corner/intersection shading with Lumen, but
no obvious illumination falling on the ship. Earlier invalid GI/reflection-only
mode was explained; this observation does not establish a live-control failure.
Current saved rig: GI/reflections Lumen, full Hit Lighting, mapped emission on,
Strength1, diffuse modulation true, Sky0.15, key3/fill0.8, roughness0.4/metallic0.5.
The earlier capability proof used emission20 with all rig lights off. That proved
strong isolated emission lights a receiver, not visibility under normal tuning.

## Matched-profile measurement

New development-only qualify_emissive_spill.py exercises the existing bounded
stationary native capture observer, original retained FCA geometry/images and a
labeled closer camera. No SFC launch, model/material generation or application
code change. Frozen current user-profile snapshot is retained; the original file
and scene are byte-unchanged. Sky/key/fill, tone, maps and material properties stay
at the saved values. Explicit test overrides vary only GI/map activation,
reflection mode and an isolated stronger emission control.

Twelve cases: GI off/on × maps off/on, at current Strength1 and private Strength20
with reflections None, plus current-strength/current-reflection comparison.
Each has64warmup frames and16consecutive RGB samples using actual depth/owner
passes. All masks match. Output observations.json is under appearance/emissive-
spill-01; PNGs are verified pixel-equivalent replacements for temporary BMPs.

To separate visible self-emission, exclude pixels directly changed by maps with
GI off plus a one-pixel boundary ring. Compare mapped emission on/off with GI on,
then subtract the GI-off direct-map difference. This is display-RGB observation,
not linear-HDR radiometry. The conservative noise guard uses measured per-frame
variation, not a claim of formal statistical significance. Do not count corner
occlusion or self-lit pixels as proof of emitted-light spill.

| Case | Non-self-lit hull pixels | GI residual pixels >2 levels | Above noise guard | Mean positive GI residual (RGB levels) | Maximum channel residual |
| --- | ---: | ---: | ---: | ---: | ---: |
| Saved Strength1, reflections None | 9418 | 1226 | 350 | 0.48198 | 16.875 |
| Private Strength20, reflections None | 9313 | 5645 | 4365 | 6.24149 | 104.5625 |
| Saved Strength1, saved reflections Lumen | 9418 | 1224 | 350 | 0.48162 | 16.875 |

Measurable current-setting mapped-light contribution exists, but it is weak on
most receiving hull under the calibrated rig. This is retained-FCA evidence, not
a measurement of the sponsor's exact live camera or every model. Stronger
emission makes it more visible in the same rig; it also changes visible source
brightness. No default/user value was changed to20. Do not silently substitute
extra helper lights or promise a GI-only boost control. Any separate artistic
visible-emission versus indirect-contribution control requires its own qualified
native/material design and sponsor direction.

Task2.4 stays open for appearance acceptance/live feedback. Bloom remains parked.
No new control or production fix is justified by this observation alone. Reuse
current source/Remix evidence for later lighting integration. No commit/push/merge.
