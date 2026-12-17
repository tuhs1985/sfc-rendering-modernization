# Progressive 01 in UE 5.8.4, December 16

The damage branch takes only art/damage from master df84192 (PR 8). Git object hashes matched all 48 files. The selection uses 12 authored stamps and three tiers. The undeclared fourth row is empty. Scuffs-A-02 stays separate for cumulative hits. Normals and height are not applied in this increment.

## Delivery

Prepare in Damage projection with the saved Surface stamps profile. Layout and artwork are offline. Nine shared BGRA planes occupy 36 MiB before GPU overhead. An RGBA16 lookup carries UV, cell and chart per hull. The material filters within one chart and clamps inside one cell. Colour, alpha, illumination and roughness follow the same coordinates. Variant zero is the current choice. Base publication does not wait for the selection. The session can show original damage until a validated layout arrives. Disable library to return to ordinary damage without removing prepared files.

The first replay passed its base gate while Windows denied replacement of a sidecar open for reading. A bounded retry on the optional worker fixed that race. The first owner also supplied valid family data later than its first pose. Recheck waiting owners against the original session, revision and packet, then request the layout once. The new replay check requires both selected keys and a complete damage and repair cycle.

## Evidence

- Original and custom selection, stale and corrupt inputs, layout reuse, cancellation, disable and 100,000 area-weighted samples per model passed. FCA had 36 charts and 2.043%, 6.491%, 13.624% sampled alpha coverage. LPFT had 25 and 2.120%, 7.097%, 15.465%. These measure mesh area including potentially hidden surfaces. They do not measure visible screen area.
- Packaged two-owner proof in artifacts/ue-foundation/native-insertion/damage52-release had 120 commits, zero partial and zero invalid. Both owners used layout 4fbf8afd and planes 91365c3f. Owner 3 completed 0, 1, 2, 1, 0, clean with this key. Owner 4 stayed clean. The damage52-repeat check also passed. This proves binding and state transitions. Visual quality still needs gameplay review.
- Four ordinary checks damage52-01 through -04 each had 60 commits and no partial or invalid results. Untimed preflight passed with recording off. Appearance window self-test and 390 focused Python tests passed. No SFC session started.
- Reproduce with tools/ue_wrapper/damage_selection.py prepare --label release52 --scope pair --profile artifacts/ue-foundation/appearance/profiles/surface-packing-proof-20261212.json --pack art/damage/Progressive-01/pack.json then tools/ue_wrapper/check_progressive_gpu.py with a fresh output directory, --label release52 and the same --profile. Use the documented Windows Python. No live selection is required.
- 5.2 remains open for multiple variants, camera and restart checks, fragment inheritance and ambiguity, disabled versus enabled timings and visual confirmation. No full-roster release-art or clean-machine claim.

## Relief and scar age

The first live check confirmed artwork but looked too dense at light and medium. The next offline FCA review used 9, 20 and 36 total sites. New sites start light. At heavy there are 9 heavy, 11 medium and 16 light. The final active FCA binding matched every preview age. The FCA and LPFT bindings matched the isolated proof.

Prepare once with relief.json. Each tagged lookup stores 17 + 48 × frame + 16 × first stage + cell. The frame encodes 512 angles plus handedness in the existing UE mesh basis. This follows the inspector's stamp-space tangent convention without replacing mesh tangents. Original sheets keep codes 1 through 16. In BGRA storage roughness retains red, normal XY use green and blue, and roughness and emission alpha store the high and low height bytes. Colour alpha still controls coverage. Normals use the positive Z hemisphere. As a first trial the shader reduces recessed diffuse by up to 22% below neutral height (32768). Emission and silhouette stay unchanged. The inspector still treats height as a reference.

UE 5.8.4 Shipping was rebuilt. Under artifacts/ue-foundation/native-insertion, relief52-final recorded 120 replacement commits with zero invalid or partial. Both owners bound the prepared layout, one traversed all tiers and repaired. Four standard checks relief52-01 through 04 recorded another 240 commits with zero invalid or partial. 393 focused tests passed, including rotated and mirrored frames and exact packed height and XY channels. Preflight passed after enabling the pair. Profiles and v1 selection hashes stayed unchanged. Previous package and marker are in artifacts/ue-foundation/relief52/prior. These checks verify delivery, not visible lighting quality. Sponsor gameplay review pending.

## Independent damage emission

The original graph processed boosted damage inside the hull levels clamp, gamma,
desaturation, diffuse modulation and tint. The new graph processes hull light alone
and then adds the masked tier sum once, before master enable, gain and ray scaling.
This applies to original SI maps and prepared artwork alike.

Local evidence under artifacts/ue-foundation/heat52 uses probe.py with the
relief52-17d4d94 FCA definition 3-4 and surface sidecar, matching layout 925a5c2a.
Private copies omit hull emission bindings, lights, GI and reflections. At 1024x576
with heavy damage and saved 5x gain, disabling diffuse modulation changed 230 pixels
by more than 5 codes on the previous package (repeat) and zero on the new one (after).
Peak RGB channel rose from 100 to 255. Check for clipping in play. Both modulation
and gamma/tint tests stayed within two codes on the new package. Changing damage
gain from 5 to 1 changed 169 pixels above that threshold, with none on intact hull.
The first previous-build close timed out. The repeat and new runs exited cleanly.

Shipping heat52-check passed 120 commits including repair. Four heat52-01 through
04 gates passed another 240, all with zero partial or invalid. 393 focused tests,
strict OpenSpec validation and recording-off preflight passed. Profile and selector
hashes matched. No live game test by Codex.

Inspector merge action for master 17d4d94: tools/model_inspector/build_preview.py
exists only on the inspector side. Remove both CombinedEmission and EmissiveResult
substitutions and update both TextureIdentity(I,Roughness) strings to
I.TextureIdentity(Roughness). Staging passed in an isolated copy with those edits
(heat52/inspector-check/builder.patch). Rebuild and check the inspector at merge.
The deployed art tool was left alone.

## Custom card continuation

The 13:31 FCA screenshot shows a rectangular edge at the secondary hull windows.
The base layout supplies a limited set of unfolded faces for stock art.
Converting a chart into custom stamp metres previously kept that set even when
opaque artwork reached an unmapped edge. For example, hull face 2391 borders
window face 5830 in the primary FCA mesh. Only the former had lookup coordinates.
Eight of 26 window faces had coordinates across both sides. That count alone
does not prove clipping because transparent portions need no continuation.

During optional preparation, damage_continuation.py walks shared edges reached
by pigment at any tier. It matches exact positions across independently indexed
faces, carries both edge coordinates into the next face and unfolds its tip
using the physical aspect ratio. Each chart visits a face at most once.
It stops at ambiguous or open edges, inconsistent winding, folds beyond 60
degrees and faces already subdivided by the intersection solver. Untouched
gaps remain open. Stock texture handling stays unchanged. If expanded faces
exceed atlas capacity, preparation warns and retries the previous footprint.
Existing bindings remain readable. Prepare again to refresh bindings without
a continuation version. No live geometry work was added.

Diagnostic evidence under artifacts/ue-foundation is local only. The seam
comparison samples 24 matching points along each two-face edge and measures
the fraction with one alpha above 0.5 and the other below 0.05 at any tier.
This measures potential cuts in mesh space, including hidden surfaces. It
cannot predict which cuts are visible. Before scar age assignment, the FCA
window strip went from five flagged edges to zero. With the actual staged
tier schedule it went from three to zero, and total flagged lengths fell
from 155.25 to 113.33 metres on FCA and 4.36 to 1.04 on LPFT. The offline
window-check.png uses the saved geometry and packed card data with illustrative
lighting. Recomputing placement priority can change which marks appear first.

The isolated v2-window52 pair passed window52-check with 120 replacement
commits, zero partial or invalid, both owners bound and one owner traversing
damage and repair. The active pair matches those bindings byte for byte.
Previous links are in window52-prior. All profile and selection hashes matched.
401 focused tests and untimed preflight passed. Gameplay review remains open.

Roster comparison (local seams.txt) tested Progressive 01 alpha on the 78 primary
ship meshes in v2-roster44 before age assignment. 76 improved. LFF and PDD
increased measured cutoff length. Version 2 of the preparation check therefore
compares both rasterized results whenever continuation adds faces and any cut
remains. It retains the previous footprint if its measured length is shorter.
Rechecking LFF and PDD produced byte-identical original lookup arrays, including
age and relief. Rechecking FCA and LPFT reproduced the tested expanded arrays.
Choosing the lower length per hull reduced the summed estimate by 47.6%.
This adds an offline comparison pass. No full-roster gameplay claim or guarantee
about individual edges, later LODs, fragments or other artwork follows.

## Direct custom placement

The earlier custom binding assigned stamp names to finished stock charts.
During explicit preparation card_placement now uses the exterior mesh and the
selected pack directly. Stock charts, their anchors and coverage do not enter
the solver. Selection still requires a verified stock entry for the same model,
LOD and family, so an unsupported stock model does not gain eligibility here.

Candidates use alpha centroids and dimensions in metres, independent rolls,
area-weighted samples, verified hinge traversal, shared-corner fitting and
distortion and overlap checks. Only reachable stages compete for a texel.
Density 2 uses approximate exposed area targets of 0.8%, 3.3% and 9% for
progressive art, based on measured calibration. Actual coverage controls
when to introduce later hits. The 25/55/100 site schedule is a starting
estimate, not a quota. A new hit always starts light. Up to three deterministic
passes compare packed alpha and edge loss. Shading edits reuse the footprint.
Custom binding policy authored-footprint.2 separates this cache from earlier
bindings. Selecting Original SFC still uses the previous stock preparation.

Offline estimates at the preserved 1.25 size and 2 density use 100,000 samples
over the exposed mesh, one winning stamp per sample. These differ from the
earlier full mesh estimate and from single-view previews.

| Hull | Light | Medium | Heavy | Sites |
| --- | ---: | ---: | ---: | ---: |
| FCA previous | 0.850% | 3.476% | 9.002% | 36 |
| FCA direct | 0.676% | 3.067% | 8.727% | 30 |
| LPFT previous | 0.820% | 3.108% | 8.318% | 25 |
| LPFT direct | 0.719% | 3.398% | 9.309% | 24 |
| LCA direct | 0.728% | 3.583% | 9.723% | 40 |
| ZCL direct | 0.712% | 3.500% | 9.680% | 34 |

Exposed hinge discontinuity length fell from 121.51 to 29.10 m for FCA,
with no flagged window edges in this layout. LPFT increased from 1.04 to
3.41 m. Different sites mean this is not an identical scar crossing.
The finer atlas costs storage and preparation time. FCA used 1024 by 2829
and LPFT 1024 by 1430. No solver runs during game startup.

Local evidence under artifacts/ue-foundation includes cards53.log, progressive-review
direct53 and under53 images and native-insertion/cards53-check. Both active
bindings matched a clean recalculation, warm preparation reused both, and a
copy missing the custom bindings resolved both stock atlases through both
readers. All user profile hashes matched. Only the generated selection gained
the placement policy. Prior marker saved as cards53-prior.json. Standalone
UE replay passed 120 commits with both owners, damage and repair and no
partial or invalid submissions. 406 focused tests passed. No gameplay,
full roster or fragment qualification for the new solver yet.

## Regional coverage and breakup

December 16. The earlier direct layout concentrated 86.50% of the heavy
pigment on the FCA saucer group (54.41% of exposed area). Version
authored-footprint.3 credits newly covered samples per stage on connected
shells and spatial cells. It tries underserved areas and six rolls per
candidate, discounts partial fits and limits open-edge loss. Late sites use
only reachable artwork for the footprint. Size and density settings are
unchanged. Existing .2 bindings remain readable. No model-specific labels
enter the solver. Use explicit preparation to rebuild older libraries.

Offline percentages of exposed surface painted (100k samples per hull).

| Model | Light | Medium | Heavy | Sites |
| --- | ---: | ---: | ---: | ---: |
| FCA | 0.743 | 3.326 | 9.067 | 32 |
| LPFT | 0.752 | 3.501 | 9.189 | 29 |
| LCA | 0.783 | 3.169 | 8.960 | 44 |
| ZCL | 0.606 | 3.334 | 8.935 | 25 |
| ZCV | 0.729 | 3.411 | 9.131 | 107 |

Independent 600k FCA samples, grouped by approximate component location for
reporting only. Saucer shares went from 95/90.77/86.50 to 74.23/71.02/69.65
percent. Heavy shares for neck, engineering, struts and nacelles were
2.15/13.04/1.70/13.46. Struts still received no measurable light or medium.
Estimated abrupt hinge transitions increased on FCA from 29.10 to 80.01 m
and decreased on LPFT from 3.41 to 2.58 m. Check seams at windows, struts
and nacelles in gameplay. This is a tradeoff, not exact proportionality.

For a qualified fragment the poller snapshots staged candidate parent maps.
The worker chooses the exact proven revision before first publication and
reuses its alignment and most recent parent face index. Unavailable maps
retain ordinary delivery and late upgrade. Saved revisions 4–11 from
20261108-054758-017705-in-game/gate resolved to parent 1 or 2, with matching
sheet, lookup, corner counts and zero ordinary fits. First four worker calls
took 252 ms total and repeats 22 ms on the final prepared pair. These exclude
base delivery, GPU upload and presentation. The live monochrome flash remains
unconfirmed. No delay was added to base publication.

293 tests passed. Local artifacts under ue-foundation include checks54.log,
native-insertion/regional54-01 through 07, cards54-check (120 commits, zero
invalid or partial, exact staged FCA files), and cards54-prior.json for rollback.
Both readers selected stock without custom bindings. Only generated FCA/LPFT
maps and selection policy activated, no profile changes. Untimed preflight
passed with recording off. Other hulls were offline only. Full roster and
live fragment visuals remain open.

### FCA gameplay follow-up, December 16

Sponsor accepted the regional layout and confirmed the breakup transition
passed without the previously reported fallback or monochrome flash. Keep
the preference for good fits over exact proportional coverage. This visual
pass covers the tested FCA. It adds no measured presentation timing.
