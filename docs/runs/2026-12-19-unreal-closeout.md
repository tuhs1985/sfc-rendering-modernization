# December 19, 2026 — Unreal tooling qualification on the FCA

[Phase 5 checklist](../../openspec/changes/consolidate-unreal-development-tooling/tasks.md) · [Editor procedure](../UE_MCP.md) · [Guide registration](2026-12-19-unreal-guidance.md)

The editor loaded the captured ship, advanced and repaired original damage,
then closed. The local Shipping build ran without the editor. The raw
intact ship images agree within one RGB level. **Use raw frames for colour
judgments.** The preview widget displays a brighter ship.

## Offline inputs and package

The checkout was `codex/damage-layout-variants` at `b14cc35` with local
changes. The recovered [phase 2](2026-12-19-unreal-capabilities.md) scene
matches the December 10 definition byte for byte. Its SHA-256 is
`73a25bee165fa69e4feff2ada07c4c164869fb0e9e0c5c33c7f3703432a76fbc`.
The copied FCA model SHA-256 is
`32812b75890b508c120e91de4275d6bf4d03046f4e3c4a31ec64563a05f0a109`.
Verified 137 distinct sidecars, 87 original image references and nine
original damage pairs. The historical profile fingerprint starts with
`aa4ac82426f7`. The current calibration starts with `a72b0a4fb055`.
Both render inputs used the current calibration. No older profile was restored.

The December 17 UE 5.8.4 Shipping Game receipt matched all 79 source
hashes. Checked 27 loose files, 1,779 manifest rows, 1,498 pak entries,
1,269 primary IoStore chunks and 223 imports across 12 binaries using the
build records, UnrealPak listings and dumpbin. Found no dependency on the
SFC editor plugin, Unreal Editor, toolsets, MCP, Python or Codex in these
checks. Seven package identity hashes matched after testing. This verifies
the existing local player build. No distributable ZIP was built.

## Editor and inspector

After approval, closed only the idle test editor and used
`start_development_mcp.cmd --scene` with the recovered scene. Verified
the fresh UE 5.8.4 instance (CL 58902052) on port 18058. The live registry
listed 12 skills and returned the exact SFC guide. Two play sessions
retained the same camera at yaw 80°, pitch 0°, roll 90°. Frame 39,
sequence 14, owner and revision 2 used a 1720 × 1020 viewport at (200, 30).

The live mesh had 58 material overrides. Checked 58 colour and 58 roughness
bindings, 31 emissive bindings from 29 keys and a sample 512 × 128 image.
Original damage uses `SourceLit` with the model's corner normals.
Separately verified connected colour, emission, roughness and custom normal
inputs on `SourceLitSurface`. The latter is the prepared surface path
(projection mode 4). This graph check does not demonstrate normal-map
relief on original damage.

| Stage | Intact | Light | Medium | Heavy | Medium | Light | Repaired |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Changed pixels | 0 | 1,750 | 3,262 | 6,438 | 3,266 | 1,752 | 0 |

Seven settled editor captures used original levels −1, 0, 1, 2, 1, 0, −1.
Counted pixels with a channel change over 32 on the initially visible
ship (maximum RGB over 30), excluding the top controls. Layer weights
settled correctly, with one geometry build and one library. These counts
measure visible change in this view. They are not hull-area percentages.

Decoded the copied MOD independently through the repository inspector
adapter. Matched 3,493 positions, 19,110 corners, 6,370 triangles and
ordered triples within each material, allowing different group order.
Matched colour, illumination and roughness content. For this isolated
comparison only, replayed the captured camera, projection, model transform
and viewport on the inspector definition. Both lit Shipping runs recorded
101 updates, hardware ray tracing available and ray-traced shadows requested.
Over 97,760 pixels with a maximum RGB above 30 in either raw image, mean
absolute channel difference was 0.00746 on a 0–255 scale, maximum 1.
The matched comparison covers the intact ship. Prepared atlas playback
belongs in the inspector and was not compared against original damage.

## Preview brightness limitation

The editor viewport and the fitted inspector frame shared 97.12% of
their combined visible mask at a threshold of 45. The editor was brighter.
To isolate presentation from different cameras or material inputs, ran
`-SFCInspectionCheck` in Shipping and compared its own raw target with
its own 1228 × 693 widget. Bilinear aspect fitting and exclusion of controls
left 45,145 shared visible pixels. Mean absolute RGB error was 62.69
levels. Applying one additional sRGB encoding to the fitted target in the
analysis reduced it to 0.46.

This is consistent with an extra display conversion. Check the lit target
gamma in `SFCWorldSubsystem.cpp` and Slate sampling in `SFCInspectionView.h`
before changing presentation. Repeat the same-process check after any fix.
Leave the raw target, gameplay output and calibration alone. This test
does not establish a brightness fault in SFC.

## Editor closed

Confirmed editor shutdown and release of the MCP listener before running
the standalone checks.

- **GPU exchange.** `qualify_metric_scale.py` ran the Shipping player and
  D3D11 exchange probe. Colour matched exactly. Depth comparison covered
  71,613 stable pixels and two boundary pixels. Maximum relative error
  was 8.96 × 10⁻⁵ and maximum native error was 8.25 × 10⁻⁶. The owner
  mask covered 98,904 pixels with zero false background. Built length was 305 m.
- **Packaged startup.** The lit capture, inspector and widget runs returned
  outputs with the editor closed. No editor connection was required.
- **Normal startup checks.** The compiled launcher was present.
  `run_calibration_session.py` without `--execute` passed separately for
  `progressive-01-20261216.json` and `calibration.json` with recording off.
  All 46 protected file hashes matched afterwards, including eight profiles.
- **Live gameplay.** SFC was not started. A fresh sponsor gameplay check
  remains unperformed. These results cover tooling and standalone operation.

Local evidence under `artifacts/ue-foundation/mcp-development/phase5-dec19`
includes `inputs.json`, `shipping.json`, `live.json`, `captures.json`,
`matched.json`, `display.json`, `widget-check.json`, the seven PIE images,
GPU receipts and the two preflight reports. Run `metrics.py` and `widget.py`
there from the repository root to repeat the comparisons on saved frames.
The inputs, images, saved settings and binaries stay outside Git.
