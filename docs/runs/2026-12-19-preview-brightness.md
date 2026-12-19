# UE preview brightness, December 19

The FCA image in the editor and the packaged inspection window now matches
the captured ship target within one RGB level on average. The fix applies to
the preview brush only. The gameplay renderer, native compositor, materials,
light levels, atlas and standalone model inspector have no new colour adjustment.

## Cause

The [first comparison](2026-12-19-unreal-closeout.md) showed that the raw
lit outputs agreed while both previews appeared washed out. The capture
target carries display-ready RGB in a BGRA8 UNORM texture. The lit path
uses final LDR colour and the unlit path preserves reference RGB. The
[shared preview](../../src/ue_wrapper/Plugins/SFCBridge/Source/SFCBridgeRuntime/Private/SFCInspectionView.h)
ignored inverse-opacity alpha but let Slate encode the colours again.

Applying the sRGB output curve to the fitted reference reproduces the old
lit widget within 0.26 levels on average. The ship brush now combines
`NoGamma` with `IgnoreTextureAlpha`. UE 5.8.4 routes that flag through
`SlateRHIRenderingPolicy.cpp` and `SlateElementPixelShader.usf`. The
backing and Exit control retain their normal Slate effects. No exposure
compensation, profile edit or change to shared textures is involved.

## Direct comparison

Measurements are mean absolute differences per colour channel on a
0–255 scale over pixels selected from the raw ship. Each editor comparison
uses the same raw reference for both versions. The raw reference is an
independent 1720 × 1020 Shipping render of the matching captured FCA,
camera, appearance and settled tier. Editor frames are screenshots from
Epic's API. The packaged check pairs the actual widget and its own target
readback from one diagnostic run.

| View | Before | After |
| --- | ---: | ---: |
| Editor, 21 comparisons over three complete sequences | 62.28–63.01 | 0.44–0.67 |
| Editor, layout 1 heavy | 63.01 | 0.58 |
| Packaged, intact lit FCA | 62.62 | 0.25 |
| Packaged, layout 1 heavy | 62.88 | 0.25 |
| Packaged, unlit reference | 29.73 | 0.18 |

- **Editor** — The [two prepared layouts](2026-12-19-editor-atlas.md) and
  originals ran intact, light, medium, heavy and back through repair. The
  original-art baseline had forced fallback from an unavailable layout.
  This check explicitly selected originals and verified the same scene,
  camera and artwork. All 58 materials stayed bound, including 31 hull
  emission overrides. Every run retained one geometry build. The worst
  frame's 95th percentile RGB error was 1.74. The largest individual
  differences were at detailed pixels, so the editor captures are unsuitable
  for byte comparisons.
- **Sampling** — Slate snaps both corners independently before bilinear
  sampling. Epic's `CaptureEditorImage` also reduces its combined window
  image to a maximum side of 1280. Here the 1335 × 823 composite contained
  a 1280 × 722 client starting at (52, 98). The comparison follows the
  toolset's truncated source indices and excludes chrome. Assuming the
  reduced client itself was the rendering surface overstated the error.
- **Packaged** — All eight retained pre-fix pairs failed the new RGB check.
  All 15 new pairs passed, including an odd 1139 × 529 window. Maximum
  mean absolute error was 0.250. Maximum 95th percentile was 0.513.
  The lowest silhouette overlap was 99.84%. The intact raw render agreed
  with the previously verified inspector raw frame within 0.014 on average.

## Repeating the checks

Run [qualify_inspection.py](../../tools/ue_wrapper/qualify_inspection.py)
as described in the [editor workflow](../UE_MCP.md#compare-a-captured-ship-with-the-inspector).
It masks the top 64 rows, checks aspect-fit overlap and selects colour
samples where the target's maximum channel exceeds 5. Output above 2
mean or 4 at the 95th percentile fails. A missing ship cannot pass on
black background alone. The check is diagnostic only.

The pixel, editor damage and development MCP tests passed 29 offline
cases. One opt-in test requiring an idle editor was skipped by that
suite. Three live editor sessions were verified separately through the
project's guarded connection. Each stopped PIE and exited normally.
The listener on port 18058 closed.

## Package and settings

Rebuilt the UE 5.8.4 editor and local Shipping package without regenerating
content. Verified all 79 source hashes. The package log retained the previous
ACL compression warnings. Standalone GPU colour readback matched the UE target
byte for byte. The depth check compared 71,613 pixels and found zero false
background owners. Single and six-owner additive and replacement checks
each completed 60 commits. Replacement suppressed 60 and 360 matching draws
respectively. Additive suppressed none.

Untimed preflight passed for the calibration and active Progressive-01
profiles with recording off. All 46 protected files, including eight profiles,
and the library selection matched the pre-test hashes. The cook wrote
three plugin compile timestamps to the editor's per-project settings.
Restoring only those fields reproduced the original file exactly.
No SFC gameplay run or release publication was performed.

Local evidence is under `artifacts/ue-foundation/mcp-development/brightness`.
Open `compare.html` alongside the retained sibling `atlas-check` folder for
the original and corrected views. `editor-vs-raw.json` and `fixed-final.json`
record the comparisons. From the repository root run the local
`verify-all.py` in that evidence folder to check the captures, package
and qualifications. The old package and receipts are retained in
`artifacts/ue-foundation/Shipping/rollback-preview-dec19`. Keep all captures
and user inputs outside Git.
