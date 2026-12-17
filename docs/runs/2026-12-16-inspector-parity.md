# FCA inspector comparison — December 16

Local working tree on codex/damage-texture-followup and the deployed standalone inspector. One 1280 × 960 view, Progressive-01, original progressive-01-20261216.json lighting, bilinear filtering. Local evidence under artifacts/ue-foundation/inspector-parity-dec16 includes camera.json, four UE stills, wrapper/ship.bmp and the audit, gpu, basegpu and compare scripts. No live SFC session or changes to saved settings.

## Direct checks

- Replayed the captured FCA through SourceReader and the gameplay deferred library. Compared against the installed inspector reading the copied MOD. Triangle coordinates, lookup and all packed material bytes matched with both original and breakup gameplay profiles. Lookup SHA-256 starts a69d7475d393 and planes f86a1832f84e. All 32 sites agree, with 10, 13 and 9 starting at consecutive stages.
- Clean ship only, same inspector scene inputs and camera through packaged UE 5.8.4 and inspector UE. Mean absolute difference 0.528 of 255 per channel over the union of visible hulls (maximum channel above 3). No pixel differed by over 10. This isolates rendering from source extraction.
- The inspector rejected progressive-01-break-flicker-20261216.json. Removing only the four emissive_break_ keys from a disposable copy returned the same validated settings as the original profile.

## Damage comparison

Compared inspector stills against pristine and projected the gameplay lookup using the same camera. Every visible site with more than five pixels above half coverage had a visible change above 10 channel units. Matched material samples below use a CPU reference for gameplay's chart-aware UV interpolation, sRGB sampling and first-hit rules, not a second set of damaged GPU frames.

| Stage | Visible sites detected | Half-alpha mask intersection / union | Inspector / gameplay total weighted emission | Median normal difference |
| --- | ---: | ---: | ---: | ---: |
| Light | 5/5 | 97.70% | 95.91% | 1.98° |
| Medium | 16/16 | 98.07% | 94.78% | 2.30° |
| Heavy | 25/25 | 98.08% | 95.20% | 2.03° |

Integrated alpha differed by under 0.21% and weighted roughness by under 0.25%. Normals estimated in a common tangent frame above half coverage had 95th percentile differences of 10–12°. The inspector filters encoded colour before conversion and resamples a baked texture. Gameplay filters decoded colour after interpolating chart coordinates. In a temporary calculation, decoding before filtering and using the sRGB transfer function brought total emission to 100.59%, 99.73% and 99.95%. Local differences remained. Do not compensate by changing the user's intensity.

Next compare a revised inspector with the same fixture and capture matching damaged gameplay frames before claiming pixel parity. Other views, models, live playback and breakup were outside this comparison.
