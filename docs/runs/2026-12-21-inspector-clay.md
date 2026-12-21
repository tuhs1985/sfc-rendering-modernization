# Inspector clay and diagnostics, December 21

## Scope

Local implementation on `codex/inspector-clay` from `4d61101` (merged PR #11). The separate standalone packaging plan belongs to `codex/standalone-model-inspector` at the same base. Review the implementation and packaging plan in separate PRs. Verification used an isolated build without deployment. The existing art MCP and game files were left alone. No gameplay run.

[Viewer controls and commands](../../tools/model_inspector/README.md#inspection-views) and [inspector interface](../D3D9_INTERFACE_CONTROL.md#standalone-inspector-only) describe the contract. The staged renderer changes are confined to an inspector build. Source triangle order and slot identity survive regrouping. One derived surface per visible slot is cached until changed or replaced. Clean captures exclude the controls and legend.

## Current result — even sky and Lumen GI

The revised Matte clay default has 0.95 roughness, 0.10 specular and zero metallic. Satin has 0.65 roughness and 0.32 specular. Studio sky strength is 1.6 and contrast starts at zero. The sky is uniform in all directions. Increase contrast for a rotatable variation. Both directional lights are disabled. Only the optional spotlight supplies direct light. The floor is optional. UE uses Lumen Hit Lighting GI with reflections disabled. The private renderer uses the supported Lumen SSAO path in place of short-range AO for adjustable local shadows. The fast renderer approximates diffuse light and does not produce GI, floor shadows or local occlusion.

The previous studio below is historical. Current private evidence in C:/Project/SFC-Inspector-Clay-1221 includes even-studio.log, even-live-clay.log and fast-even.log. Desktop --check, 39 inspector tests, seven geometry and seven damage library cases passed. Native wireframe remained identical at all three poses (native-even.log). Strict OpenSpec passed. The verified staged UE target and WPF build are local only.

| Matched FCA view | PNG under artifacts/inspector/captures |
| --- | --- |
| Even matte, shadow depth 0.8 | edb13a34619e4e57a5f9479bdf223437.png |
| No added screen-space shadows | cd170a349ab64adaa94c4e3d9b65ca73.png |
| Satin | 09ec295f95aa46e99585acdaed42762b.png |
| Ground only | c182dbc6fd584d4ab3d8d66a300764c3.png |
| Spotlight only | e826bbee541749e09fefcc4ca07e2412.png |
| Both | 482e3585ecd940d2ba686d33b4e69702.png |
| Both, Heavy | ac2925602cbb4311a42470471b8dc7de.png |
| Both, repaired | da97c9d4bd6642fe96bc5ad22325c068.png |

At 1430 × 1080 enabling local shadows changed 12,046 RGB pixels, peak 54. Of those, 10,211 darkened in rounded luminance and none brightened. A preliminary varied-sky repeat had peak 3 on one channel, 240 pixels changed and overall mean absolute error below 0.0001. The new studio check bounds both peak (≤4) and worst channel mean (<0.005) on independent UE renders. The final even-sky return from profile and the Heavy-to-Pristine repair both measured exactly zero. Live rig rotation under a uniform sky stayed in generation 1. All four stage steps retained generation 12. Changing a varied sky rebuilds its generation. All owned viewers and UE helpers exited. Saved profiles and the deployed art installation were left alone.

## Earlier independent studio follow-up

The user requested an independent studio, a movable shadow-casting spotlight and a soft ground shadow. Clay and Clay + Wireframe now start with an adjustable neutral key, sky fill and rim. The optional spot takes the rim slot, and the optional floor adds geometry only to the UE proof after mapping. A temporary profile comparison keeps the chosen lights. Switching to Textured restores the normal appearance. No saved setting changes.

The first spot probe clipped highlights because the adapter scales flux by squared centimetres and illuminance uses square metres. Corrected the conversion and added a clipping check. The isolated studio-v2.log covers fast rotation, default studio, spot only, both, floor only, profile comparison, return to studio, return to Textured, Heavy and repair with both options. The two repaired and clean UE images were pixel-identical at 1430 × 1080. The studio effects-v2.log probe measured peak RGB changes of 45 for AO and 128 for contact mode, which also switches off traced soft shadows. In live-clay-v2.log the spot and floor activated at generation 2. Changing spot azimuth and elevation produced generation 3. All four stage changes retained generation 12. Fast view has approximate lighting. Real spotlight, floor and screen-space effects are UE-only. Turn off the two-sided floor for underside views. Soft shadows require the ray-traced path. Enabling contact shadows changes the shadow method.

Studio evidence PNGs in the capture folder below:

| View | PNG |
| --- | --- |
| Studio | 7050723c19fb45479e5701a61a11eaf7.png |
| Spot only | 7d1a8f0c314e485e908076069c9b0c43.png |
| Floor only | 9a28d0741de0418ea3579dd690f903bd.png |
| Spot and floor | de81dae95b5a4395be5063b5a9cc7258.png |
| Heavy | b92ceea907dc4409bda27917c297026c.png |
| Repaired | 6bed6b58e7a04b3281e53f0a5f8854e7.png |

## Initial checks before the studio follow-up

- Release WPF and private UE 5.8.4 editor target and material build succeeded. Python unittest discovery passed 38 inspector, seven geometry and seven damage library cases. Strict OpenSpec validation passed. No packaged executable qualification.
- Desktop --check on FCA and Pilot-02 drove the combo box and MCP update path with an isolated slot and a temporary texture override. Clay matched across paths. Restore, reload, invalid input, camera and manual artwork checks passed.
- 14-tool stdio discovery, legacy workflow, partial updates, invalid combinations, A/B metadata, immediate changes, pick and repair passed. Both viewers showed four assembled FCA_BRK piece colours. In the separate fast-only copy, an unsupported contact-shadow update left the entire state unchanged.
- Stock mixed Ert_brk and its independent Max fan reference matched exactly in wireframe at yaw/pitch 0/10, 135/40 and 255/-35, zoom 1. All three 841 × 635 RGB comparisons had zero differing pixels. The 16–4 diagonal follows the existing reader. Triangle UV borders use ordinary surface depth, so hidden geometry cannot draw over nearer faces. Edge thickness is proportional to face size. Very small edges can alias. The tests also cover seam preservation, an invalid direction and a zero-area triangle.
- UE stills used 1430 × 1080, yaw 15, pitch 35 and zoom 1. Returning to Textured with the rotated, mirrored Pilot-02 stamp showed peak RGB difference 1. Early Lumen repeats varied by up to two levels, so the UE comparison checks decoded pixels with maximum error 2. Fast comparisons require exact equality. Final clean clay, repaired manual clay and Pristine atlas matched exactly. The manual stamp changed the peak by 202. This checks the combined image, without isolating individual material channels.
- In the calibration profile, Lumen and traced shadows can bypass screen-space effects. Clay uses a temporary studio copy. AO initially affected zero pixels at the roughly 564 m camera distance. Extending its fade distance and setting a 12 m world-space radius changed 7,419 pixels (peak 31). Independent contact shadows changed 10,163 (peak 107). These effects depend on visible geometry and participating lights.
- Progressive-01 selection `d35417d2288a1b3a02174b6069ead6bdad160a1270c00035315303a8c5ea647c` had 32 sites. Adjacent pristine/light/medium/heavy stills changed 2,637, 13,313 and 36,125 RGB pixels respectively. The live test matched revisions across light, AO, contact, normals, material ID, textured, wireframe and clay changes. Rig rotation stayed in generation 1. All four stage steps stayed in generation 9. Manual placement and the original fast capture returned intact. The two earlier default runs exercised the legacy workflow only. All test viewers and their UE helpers exited.

## Evidence and next step

Private evidence root `C:/Project/SFC-Inspector-Clay-1221`. See fast-clay.log, ue-clay.log, effects.log (supersedes the initial zero-AO probe), atlas-clay.log and live-clay.log. Images are under artifacts/inspector/captures. Desktop results are in artifacts/inspector/checks/FCA.txt. Native evidence is in the worktree under artifacts/inspector/native-1219/ClayViewer/no-effects.log. Keep fixtures, profiles, scratch binaries and images outside Git.

Review the focused clay diff independently of packaging. Recheck the combined standalone distribution after packaging. The staged UE build still uses the development runtime. Live surface changes reload a private scene generation. Stage-only changes retain it. Full and Lite distribution tests, installer-free launch, independent channel qualification, PR review and deployment remain open.
