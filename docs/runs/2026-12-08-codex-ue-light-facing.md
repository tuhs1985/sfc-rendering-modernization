# UE light elevation — triangle-facing investigation

December8,2026. Sponsor reports negative elevation lights above the tactical plane.
Systematic investigation within configure-ue-appearance; branch remains unmerged.
No source capture or user profile changes authorized/needed.

## Root cause

The axis formula itself is correct: SFC world+Z maps to UE-X; an above-plane
source sends rays UE+X. The captured FCA model maps local+Y to world+Z. The pinned
UE LightComponent.GetDirection returns component+X; DirectionalLightComponent
uses its negative as surface-to-light direction. This was not an angle passthrough.
Run206 Remix axis correction remains valid historical evidence, not the cause here.

Actual saved FCA6370nondegenerate triangles all have source cross-product opposite
stored outward normals. The adapter basis (-Z,X,Y) has determinant-1, reversing
handedness, but the adapter retained source triangle order. UE then regarded the
outside as back faces. Its two-sided material flipped their shading normals.
Epic documents that behavior in [Material Properties](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-material-properties).
Pinned MaterialTemplate.ush likewise multiplies WorldNormal by TwoSidedSign.
The old unlit/two-sided proof hid the defect; vector-only angle tests could not
establish actual surface lighting. Prior pixel tests proved controls changed pixels,
not that light came from the correct side. Those claims are limited accordingly.

## Controlled reproduction

artifacts/ue-foundation/appearance/elevation-investigation/comparison.json:
identical captured camera/ship/textures; one directional light at+90/-90 degrees,
fill/specular/shadows disabled. Original package upper view: above totalRGB1340648,
below6816253. Reversing only fixture triangle order: above6816415,below1337651.
Visible lit pixels similarly swap2971/12110 to12110/2973. This distinguishes actual
facing from angle/scale speculation. Initial relocated fixture lacked images and
was rejected; original decoded images were copied unchanged for the successful
comparison. No rejected run is counted as rendering evidence.

## Correction

TriangleIndexOffset reverses each submitted triangle0,2,1 at the UE adapter boundary,
shared by retained static meshes and procedural diagnostic meshes. Diagnostics now
compare built vertices to that explicit corner mapping. Stored geometry/normals/UVs,
textures, source identity, transforms, light formula and saved settings remain intact.
No sign reversal, model-dependent normal negation or material workaround is added.
Saved negative tuning values are not silently migrated; change them to positive if
the intended source is above the plane after this correction.

## Validation

Actual above/below render is a failing acceptance before correction. Persistent
qualify_appearance now includes this facing check. x86/x64 production math tests
pass2844checks each including triangle order and double-application reversal.
160focused Python tests pass. Build and corrected GPU/native results follow below.

The first sandbox build could not delete its own existing AutomationTool user-profile
logs, and was stopped before retrying in desktop context. No engine or permissions
were modified. This is distinct from a compiler/runtime regression.

## Final results

Rebuilt Shipping package passes18actual control variants in appearance/pixels-facing.
Above totalRGB6816415,below1337651 (5.096ratio), now the correct direction. All
6370FCA and13986NCL nondegenerate source triangles have the same winding/normal
relationship; no model-specific normal inversion was used. Original-colour static
and procedural fixtures both pass (static99.7089percent within3levels). Source
arrays are checked through the explicit adapter corner mapping.

Current native receipts facing-desktop-20261208-* cover player additive/replacement,
cohort additive, mixed FCA/NCL cohort replacement and Lit cohort replacement:
60commits each,0invalid/partial; suppression0/60/0/375/360 respectively. Native
fixture channel needs desktop-session access; failed sandbox fixture is retained.
One orchestration tried to read a return value from the existing report-writing
function (which returnsNone); it was corrected to read qualified.json. It did not
invalidate or rerun the already-passing first mode.

To retain the existing evidence allowance and leave calibration space, removed
452superseded native definition copies (189.11MiB) only after hash matching against
current facing qualification copies. Preserved47intermediate comparison BMPs as
pixel-verified lossless PNGs, saving226.16MiB. Current BMP qualification outputs,
source assets, captures, reports and user profiles are untouched. Inventories:
native-insertion/facing-redundant-definition-cleanup.json and
appearance/intermediate-bitmap-lossless-cleanup.json. No limit was relaxed.

Final normal player/cohort additive/replacement preflights and the sponsor's saved calibration profile preflight PASS. OpenSpec strict validation and git diff --check pass. Corrected live visual checkout is still pending; use the same appearance CMD. No commit/push/merge.
