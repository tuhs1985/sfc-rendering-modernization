# Native layers for UE presentation, December 31

**5.1 remains open.** [Reusing the ship interception point](#reusing-the-ship-interception-point) preserved the complete original in every offline range replay. Both images matched in 24/24 two-ship mixed-packet cases. With textured adjacent lists the private image matched all 24 times, but independent renders of the original varied. [Moving the draw boundaries](#changing-draw-boundaries-without-changing-visible-triangles) changed how often this happened. The [pause test](#live-replay-in-four-views) does not contain the missing list returns. Keep E and 5.2 on hold.

This is part of [evaluate-ue-engine-pairing](../../openspec/changes/evaluate-ue-engine-pairing/tasks.md). The [layer contract](../D3D9_INTERFACE_CONTROL.md#native-layers-for-a-future-ue-compositor) still applies. The earlier [close zoom baseline](2026-12-31-zoom-baseline.md) measured a separate delivery problem. No correction to that problem is claimed here.

## Why a separate foreground is necessary

An SFC window can look perfectly correct while concealing an error in the image behind it. Suppose a ship covers a light. Removing the ship must reveal the light. A second ship in front must still block it. A semi-transparent shield has to blend against the newly visible scene. Finally a letter printed over the ship must stay in place even if its ink happened to match the old hull colour.

The recovery image must keep the whole original sequence, including all ships. Only an independent reconstruction may omit the selected owner's draws. Any missing operation or unmatched identity disqualifies that reconstruction.

## Existing recordings

[Run 172](2026-12-30-engine-pairing.md#observed-game-draw-order) is the archived original graphics trace from `20261025-141645-535316-in-game`. [layer_tail.py](../../tools/ue_wrapper/pairing/layer_tail.py) streams the compressed trace and verifies the header, record sequence, SHA-256 and [shield index](../reconnaissance/evidence/20261027-shield-native-boundary.json). It follows actual resources through views, copies and resolves. The trace digest was `881982ce5e5333b25a6f9cc6548481e91d27926d915f4a3b56b8fd91df6cb1f4`.

| Sequence through Present | Frames | Shield contexts |
|---|---:|---:|
| Same scene target and depth before the final sequence | 5,361 | 205 |
| Same ending, other earlier scene targets or operations | 13 | 1 |
| Other endings | 28 | 0 |
| Total | 5,402 | 206 |

The 5,374 matching endings at 1920 × 1080 followed this order.

1. Resolve the 8× RGBA scene to a single-sample surface. The scene has a separate 8× depth surface.
2. Draw without depth to two single-sample 16-bit surfaces.
3. Copy the first one to a staging surface and back.
4. Draw without depth to the original 8× scene. The first two pixel inputs refer to the packed pair. Four pixel slots were bound. This alone does not establish shader usage.
5. Resolve the scene to the presented buffer.

This trace did not capture CPU map or unmap events. It also has later opaque work on the same views in 71 of the 206 sampled shield contexts. The first shield cannot be used as a universal foreground boundary.

[Run 224](2026-10-31-codex-native-insertion-timing-review.md) is a separate recording. The retained 65,536 events include 4,703 model starts, 4,703 ends and 9,406 sampled selected draw contexts. Sampling stops after two per phase. This cannot certify every translated draw or make a cross-run frame join. The previous insertion observation qualification has changed inputs. Leave it disabled. The passive check below uses its own qualified component.

## Independent GPU references

The [translated fixture](../../tests/paired_translated.cpp) used a hidden 32-bit DirectDraw and Direct3D Device3 RGB565 surface, the pinned test translator and configuration, and the existing full-support 6.7.1 runtime. A 64 × 48 target with eight samples per pixel kept full per-sample inspection practical. The scene includes a selected opaque surface, a nearer occluder, a normally hidden additive effect, a translucent foreground and a CPU edit through a surface lock. The three placements include a clipped view.

Each placement and UI edit has two separate reference renders, one with the selected surface and one without. The normal translator can merge the first two six-index submissions into a single twelve-index draw and issue it on a later state change. The experimental application can force separate submissions with a controlled depth-write state change and restoration. We never apply that change to SFC. A callback arriving during an owner scope cannot establish ownership on its own.

The [fixture observer](../../tests/paired_translated_observer.cpp) copies the prefix to a private colour and depth target at the known boundary. It repeats eligible work there immediately in order, restores bindings and lets the original proceed. The [UI replay](../../tests/paired_hud_replay.h) runs the translated packing operation on the private scene, applies the known edit to the private first plane, retains the second plane and uses both for the final draw. [Readback](../../tests/paired_sample_readback.h) belongs only to this offline fixture.

| Check across three views and five UI edits | Result |
|---|---:|
| Reproduce the complete 3D scene before UI | 15/15 exact |
| Omit the selected draw before UI | 15/15 exact |
| Mirror the scene after UI | 15/15 exact |
| Match the independent removal render after UI | 15/15 exact |
| Retain the original image through all experimental branches | 75/75 exact |
| Recover the current native image after missing effects or an unknown edit | 30/30 exact |
| Reuse the original packed pair on the clean branch | 12/15 wrong |

[Verification](../../tools/ue_wrapper/pairing/translated_review.py) checked all 105 renders, including 368,640 RGBA and depth sample pairs in each 15-case comparison. The original and private depth buffers were unchanged by the UI. The 105 observed sequences all reached unpacking. This is an offscreen surface, so none claims to have reached a swapchain.

### Why comparing pixel changes fails

| Edit to the packed surface | Incorrect colour samples from reusing the original pair, by view |
|---|---:|
| Solid bar across rows 19–23 | 144 / 144 / 144, all on row 18 |
| Ink matching the old scene | 504 / 432 / 432 |
| Destination-dependent XOR | 864 / 864 / 864 |
| No edit | 0 / 0 / 0 |
| Nine same-value writes over the selected surface | 128 / 128 / 128 |

In the last two cases, the original RGB565 buffers before and after the edit were byte-identical. The complete original colour and depth also matched. Yet the independent references without the selected surface differed. Comparing bytes cannot recover an opaque same-value write or reproduce an operation that reads the destination. The adjacent-row result also rules out assuming that the packed conversion has a strict one-pixel footprint.

A safe next experiment needs an independent source for the actual UI operations, placement, clipping and blend rules, or a proven independent rendering of that work on the alternate scene. A cached UI patch or a final image difference cannot resolve these cases. The older 2.5.5.2 source reference has lock-based sprites and glyph writes. Treat it only as a lead for where those operations might originate. The test copy is 2.5.6.4.

## Passive game check

[check_layers.cmd](../../tools/ue_wrapper/pairing/check_layers.cmd) is separate from ordinary play, enhanced A, unmodified B and paired C. It uses the copied game, the native B lifecycle and a verified per-session observer. It starts no UE process, forwards no input and never suppresses a ship. There is no change to installed settings, post-processing, graphics quality or timing. The enhanced control stays at 200%, Adaptive, 8× Geometry AA and 16× filtering, with 50 ms for the first second of a mission and 33.333 ms thereafter.

The [survey](../../tools/ue_wrapper/pairing/layer_survey.h) observes public draw, target binding, resolve, copy, map, unmap and Present events. It reads bindings on the first draw after a target change and checks the two conversion draws. It never reads game pixels or mapped payloads, records no pointers in the report, makes no GPU copies and never waits for a consumer. The existing B pose and performance records remain separate.

The [hidden presentation fixture](../../tests/paired_layer_present.cpp) ran through the actual supervised launcher with the same observer DLL intended for the game. It used a hidden 640 × 480 D3D11 window, a warm-up Present and six measured images. The fixture confirmed the final CPU edit at the backbuffer. Five sequences matched through Present. The third deliberately read the wrong packed plane with identical contents and was rejected. The second drew on another colour target and the fifth had no depth. Their final conversions were valid. Exactly three frames had both an uncomplicated observed scene and a matching final route. No records were lost, no alternate thread intervened and there was no UE output or input.

### Run and interpret

Run from the repository root in the usual elevated Command Prompt, with SFC closed. Omit `--execute` for preflight alone. Do not add any other trial flags.

```bat
tools\ue_wrapper\pairing\check_layers.cmd --execute
```

Start one short skirmish with an FCA and a second ship. Pause with the text over a hull, resume, hide and restore the UI and take a shield hit if convenient. Exit SFC normally when done or at the two beeps. One mission is enough. Expect the original fullscreen SFC window. This is a layer observation, so enhanced visuals and flicker are outside the test.

Look for `PAIRED-LAYERS-001` and `B-layers` under `artifacts/remix-runtime/runs/<UTC>-in-game`. Keep the manifest, final report, `presentation.json`, `zoom-poses.bin`, `layer-route.bin` and `layer-route.json`. Verify a normal exit, complete native presentation, no input or UE display, protected settings and successful proxy restoration. Treat any truncation, unexpected thread, missing poses or failed restoration as incomplete. A completed capture still requires review.

- The first Present binds the observer. The private mapping has a 64-byte header and space for 32,768 rows of 120 bytes. Each row ends at a Present. The [reader](../../tools/ue_wrapper/pairing/layer_survey.py) verifies the producer, frequency, length and order, then records a digest. It associates a pose only when its timestamp falls within the observed draw interval.
- `paired_route` measures the conversion through unpacking. `complete_to_buffer` additionally requires the final resolve to the presented buffer. `scene_to_buffer` also requires observed earlier bindings without exceptions. Compare the associated intervals with poses separately from menus. Earlier target exceptions and final sequence failures are independent.
- Scene flags indicate a missing or additional colour attachment (1), no depth (2), changed colour (4), changed depth (8), a different resolve source (16), an untrusted context (32) or an earlier copy or resolve (64). Unchecked scenes are counted separately. These are observations of resource identities during a frame. They cannot certify draw ownership, all shader dependencies or the absence of aliasing.
- Map timing includes intervening CPU work. No active ink, shield, hit or UI operation is inferred solely from timing. `write_intent_known` and `can_replace` are always false. Neither this observation nor a perfect final sequence enables enhanced replacement.

## Reproduction and retention

Use the documented Windows Python and x86 development tools. These commands operate on archived data and hidden fixtures only.

```powershell
$py = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
& $py -B tools/ue_wrapper/pairing/layer_tail.py
& $py -B -m unittest discover -s tests -p 'test_engine_pairing_split*.py'
& tools/ue_wrapper/pairing/verify_translated.ps1
& tools/ue_wrapper/pairing/verify_layer_route.ps1
& tools/ue_wrapper/pairing/check_layers.cmd
```

Local evidence, excluded from Git, includes the following.

- `artifacts/engine-pairing/layers/translated-20261231-151107-856088` holds the references, result and callback stream. Uncompressed sample stream SHA-256 `402e8352a453a16b7b98232fca643a7606fff84676d6baa8a11c402a33c45537`. This matches the earlier 150254 render before adding scene binding observations.
- `artifacts/remix-runtime/runs/20261231-151131-890823-layer-fixture` holds the hidden launcher result. The isolated component SHA-256 is `078815a2dad0390be26c2ba02a5a7159f47e1638152f0ea61d2b579576311675`. [Qualification](../../tools/ue_wrapper/pairing/layer_receipt.py) replays the compressed comparisons, checks both event streams and binds inputs, the native parent, build and dated receipt before launch.
- Before gameplay, the 241 related regressions passed, including 16 focused layer tests. All 593 protected files matched. Read-only checks passed for the new trial, untimed calibration, two-mission enhanced zoom, native B, staged C and the UE-first pointer and loading checks.
- 25 duplicate generated model files from three closed December 29 runs were archived under `D:\Project\SFC Modernization\SFC-Modernize Engine\Archive\PairedLayers-20261231`. Each archived file and a separate retained C: copy matched the source by SHA-256 before removal of the redundant copy. The local manifest is `artifacts/engine-pairing/layers/archive-20261231.json`. This recovered 305,725,440 bytes on C:. Three interim fixture streams were also losslessly compressed and read back by hash, saving 84,191,836 bytes relative to the raw streams. No drive dependency was introduced.

## Live observation and temporary textures

**The observation passed.** At 15:21:25 UTC, `20261231-152125-241026-in-game` ran native B with the qualified observer. The player confirmed the requested skirmish and also hid and restored the space grid and tried to activate each HUD panel. Those actions provide coverage of the normal workflow. The observer did not record individual controls, draw ownership, UI contents or screen pixels, so it cannot certify the appearance or activation of each panel.

The [recording review](../../tools/ue_wrapper/pairing/review_layers.py) recomputed the route and source timing summaries from the original records. The 5,033 native image events include the first binding event. The end of each of the 5,032 recorded intervals fell between its corresponding pair of post-effects timestamps. Each tactical interval contained exactly one pose. All 4,423 tactical offers preceded the first observed conversion resolve. No missing, truncated, cross-thread or discarded observations were found. The 609 intervals without a pose were excluded from combat statistics.

| Native combat measurement | Result |
|---|---:|
| Source frames 7–4,429, observation rows 607–5,029 | 4,423 over 73.70 s |
| Conversion through both packed surfaces, CPU access, unpack and resolve to the current buffer | 4,423/4,423 |
| Single observed earlier colour and depth binding | 4,415 (99.82%) |
| Earlier colour and depth changes, with a depth-free pass | 8 (0.18%) |
| Distinct viewports / changes between frames | 25 / 29 |
| Post-effects callback intervals, median / p95 / p99 / maximum | 16.660 / 18.149 / 19.385 / 20.941 ms |
| Intervals above 33.333 ms | 0 of 4,422 |
| First resolve to readable CPU map, median / p95 | 12.373 / 13.859 ms |
| Read map to write map, median / p95 | 1.336 / 1.497 ms |

These intervals are measured on the host. Time to the readable map includes intervening work and possible waiting. It cannot be assigned to GPU execution or treated as spare rendering time. The 10.014 s outlier spanned rows 5,030 to 5,031 after the last tactical pose. This test did not run the enhanced ship renderer or exercise its deadlines.

The eight exceptional game frames were 55, 813, 1,423, 1,513, 1,556, 1,860, 1,975 and 4,208. Each had scene flags 14, a change of colour target, a change of depth target and at least one draw without depth. Only frame 813 was also a viewport change. It reached the full 1,920-pixel width and had the longest tactical interval. Normal 1,720 × 1,020, full-width 1,920 × 1,020, reduced 1,680 × 980 and animated intermediate views all retained the final conversion. The 29 changes count frames of animation as well as completed transitions.

A conspicuous draw-count dip at 25.83–26.51 s coincided with a change of camera. On exactly frames 1,556–1,596, the first model's projected origin was at normalized horizontal coordinates +5.97 to +6.32, outside the visible range of −1 to +1. Both owners were still present in the poses. This is consistent with fewer visible surfaces. It does not prove culling, a grid toggle or a failed replacement. No grid or panel shortcut was labelled by the capture.

SFC exited normally with code 0. UE did not present frames or forward input, no draws were suppressed and no helper stayed running. The controller returned 8 because SFC exited before controlled removal. Startup verification and restoration, the copied proxy, both sets of seven critical hashes, launcher settings and all 593 baseline files passed. The observer DLL matched the 151131 proof. The layer, untimed calibration, two-mission zoom and B preflights passed again. All 247 related offline regressions passed.

### Which extra surfaces could matter

The earlier trace has more detail than the passive B sample. The [historical analysis](../../tools/ue_wrapper/pairing/layer_tail.py) now decodes clears separately from resource copies. Of the 13 earlier exceptions, 11 had secondary draws, five had colour clears and three had both. There were 16 clears and 30 distinct single-sample textures. Every secondary draw was a four-vertex pass without depth. In all 30 cases the next draw returned to the main scene with the new texture bound at pixel slot zero. Sizes were 32² (2), 64² (6), 128² (2), 256² (19) and 4096² (1). Bindings alone cannot prove shader usage.

The [new hidden fixture](../../tests/paired_texture_pass.cpp) used the same pinned translator, changed one, two or three RGB565 textures, then reused them. Each texture-count group ran with the foreground present, absent and present alongside a private branch. The private branch took the prefix before the known foreground draw. It reused each freshly converted texture on the corresponding private scene draw and left the native resource and its draw intact. All of this work precedes the UI. No ship, game window or game process was involved.

| Condition | Observed scene flags | Binding checks | Live frames with that pattern |
|---|---:|---:|---:|
| Reuse unchanged textures | 0 | 1 | 4,415 ordinary frames |
| First use or update of one | 14 | 3 | 5 |
| First use or update of two | 14 | 5 | 1 |
| First use or update of three | 14 | 7 | 2 |

The [sample check](../../tools/ue_wrapper/pairing/review_texture_pass.py) confirmed 36 conversions in 36 renders, with no conversion on unchanged reuse. All 12 private renders matched the independent foreground-absent references. All 12 native images matched the unmodified references. Each comparison set covered 294,912 RGBA and depth pairs. Independent colour and depth checks inside the exposed regions required the correct new version of each texture. These observations support a texture preparation explanation for all eight recorded patterns. They cannot identify a particular game texture, operation or purpose. Never automatically accept a draw because its counts match this table.

Reproduce from the repo root with the Windows Python defined above.

```powershell
& $py -B tools/ue_wrapper/pairing/review_layers.py artifacts/remix-runtime/runs/20261231-152125-241026-in-game
& $py -B tools/ue_wrapper/pairing/layer_tail.py
& tools/ue_wrapper/pairing/verify_texture_pass.ps1
```

The recording SHA-256 values are `f819b47d5958ad0ff25caeca6ce61c3a212d4110eddabd3b54f4426f1c4711d7` for the layer records, `a52004dff80b609ef597aafdf38307848ce772b559e060bc18dcdab1443b8949` for the poses and `b5d84fd891de49349290b9a8659122d8e1b28113350f26829a73619cf4b2c8be` for the image clock. Under `artifacts/engine-pairing/layers`, `texture-20261231-153256-170035` and `texture-20261231-153511-437329` produced the same uncompressed samples, SHA-256 `70ef0679e2e340df69e47dd28f2e5b7c80d29cfd41c8189655ae5843e69c4425`, and identical draw records. Raw images remain losslessly compressed outside Git.

## Clipped text and combined draws

The [translated scene](../../tests/paired_translated.cpp) now exercises nine foreground histories at three camera or viewport placements in twelve modes. The four additions use an artificial six-column letter with fractional coverage. They test clipping, ink over a shadow, a shadow over ink and ink matching the colour of the selected hull. These are explicit lab commands. The game font and its blending formula have yet to be identified.

The independent application writes the original RGB565 surface directly. [The private pass](../../tests/paired_hud_replay.h) replays the supplied commands on its own packed destination. The [offline reader](../../tools/ue_wrapper/pairing/translated_review.py) checks both original and ship-absent CPU writes independently and compares all eight colour and depth samples per pixel with separate renders. It also reproduces the older 105-render and 189-render reports unchanged.

| Test in the 324-render run | Verified outcome |
|---|---|
| Explicitly separated submissions | All 27 mirrors and all 27 removals matched before and after UI. Each comparison set covers 663,552 paired colour and depth samples. |
| Two submissions with tagged ownership | All 27 mirrors and 54 removals matched. Selection worked with the ship first or last. |
| Lost draw, unknown UI command, missing owner or expired frame tag | All 108 failures returned the intact matching original. All 270 experimental renders retained the original application image. |
| Reuse the original packed textures after removal | 24 of 27 cases disagreed with the correct independent image. The three no-edit controls matched. |
| Same-colour letter | In all three placements the packed original and its final image matched doing nothing. Removing the hull exposed a difference in all three. |
| Reverse the order of the ink and shadow | All three placements changed, on both the complete and ship-absent scene. |

One row above the clipped ink, the translator expanded unchanged packed words back to RGBA. At (18,14) the original red changed from (200,32,32) to (206,32,33). The exposed colour changed from (64,112,120) to (66,113,123). The preceding row at (18,13) stayed unchanged. The checks require these values and the correct depth on both surfaces. A simple mask of visibly changed texels misses this conversion behaviour.

The translator first delivered a single twelve-index draw and then unexpectedly delivered two six-index draws during the same test. The [private observer](../../tests/paired_translated_observer.cpp) now intersects each observed index range with the current ordered spans supplied by the lab. Of the 135 tagged trials, 119 arrived merged and 16 arrived split. Fifteen splits were deliberate controls. One occurred without a state fence. The reference reader validates the complete sequence, identity, frame and range. A live draw count alone cannot supply any of those tags. This proof covers two contiguous triangle lists in known order, with no permission to suppress a game draw.

The current lab record is `artifacts/engine-pairing/layers/translated-20261231-162947-861954`. Its uncompressed sample stream SHA-256 is `8d14f56bcfb94dcdaf97c03cb3906185d85f9b1fe725af69aac73ae0be9c4a0e`. An earlier 189-render run is retained at `translated-20261231-162410-820527`. Older reports remain readable, but qualification of this build requires the complete new test.

## Locating the pause label

The first recording had a fixed camera for frames 7–617. Its draw count varied and some frames contained additional texture conversions. It lacks a timestamped pause marker. A count difference cannot say which draw or CPU edit produced the text. The new native-only B-pause test asks a narrower question. At what point does the pause pattern first appear?

The [observer](../../tools/ue_wrapper/pairing/pause_observer.h) uses the existing resource checks. On every seventh Present interval it measures the resolved scene, the first packed surface before staging, that same surface after the CPU interval and the matching backbuffer at Present before later effects. The [pixel shader](../../tools/ue_wrapper/pairing/pause_reduce.hlsl) compares 96 stroke and gap pairs at each of two positions in a 228 × 48 region. Only four contrast totals and one changed-pair count per position return to the CPU. A four-slot ring polls with no wait. An unresolved measurement stays missing. The observer also records the size and selected state of up to 192 scene draws per observation. A longer list increments an overflow count and disqualifies draw comparisons for that interval.

- The two 128 × 48 positions start at (996,516) with the panel open and (896,516) with it hidden. Pairs need a six-bit green stroke of at least 39 and contrast of at least 8. Scores of 64–96 are candidates. Scores of 25–63 are ambiguous. A score of 24 or less means no clear signal. In 45 saved 1080p stills, 15 positions scored 79–92 and 75 scored 0–20. These stills informed the thresholds and include near-duplicates. They give no independent error rate.
- The earlier test log and pinned translator report feature level 10.1. A compute-shader prototype requiring 11.0 could not initialize there. The final version uses shader model 4.1. Texture resources can report a wrapper device while the immediate context reports the native one. Both identities are verified against known objects on the same device.
- The [hidden swapchain check](../../tests/paired_pause_control.h) submitted 84 intervals at 1920 × 1080 and eight samples. It checked all 24,883,200 pixels in 12 control images. It identified ten valid samples and rejected two deliberate wrong-plane submissions even though their pixels matched. The [actual translator check](../../tests/paired_pause_device3.cpp) separately checked 140 counts in 14 cases against locks on synthetic surfaces, including partial marks and blends. This offscreen test uses a private final resolve. The hidden swapchain test covers Present.
- The [archive test](../../tests/paired_pause_archive.py) inserted known signals into a copy of the 152125 timing sequence in memory. Each of three stages was identified separately at frames 136–311. Of 719 observations, 632 were in combat, 28 of those were outside the two selected viewport sizes, and none in combat exceeded the detail cap. The earlier game recording contains no such signals.

The observer has its own qualification and launch command. Keep the original layer observation and the B/C trials distinct. No game image, keypress, texture identifier or glyph bitmap is exported by the new measurement. The earlier pose trace, protected installation checks and recovery workflow still apply.

### Next gameplay check

B-pause and the [follow-up B-ink test](#live-replay-in-four-views) have both run.

With SFC closed, use the usual elevated Command Prompt from the repository root. Omit `--execute` for read-only preflight.

```bat
tools\ue_wrapper\pairing\check_pause.cmd --execute
```

Expect only native SFC. Use a single 1920 × 1080 skirmish with an FCA and another ship. Hold the camera still with a hull behind the pause text. Play for three seconds, pause for three and resume for three. Hide the HUD, let it settle, repeat the same sequence and restore it. Quit normally or at the two beeps. The grid and individual panels need no additional testing.

Look for `PAIRED-PAUSE-001` and `B-pause` with `pause-counts.bin`, `layer-route.json`, the original route, poses, image timing, controller and recovery report. With the pinned Python, run `tools/ue_wrapper/pairing/review_pause.py` followed by the new run folder. The [reader](../../tools/ue_wrapper/pairing/review_pause.py) checks the matching producer, thread, hashes, timing, recovery and pose alignment. A stable candidate needs a single matching position, the same camera, and observed play on both sides. Require at least four observations spanning half a second in each interval. Reject intervening missing samples or gaps over half a second. A truncated draw list cannot establish a signature difference.

- A scene signal directs investigation to the ordered native draws. Correlated draw signatures are leads only.
- A signal first seen after staging, with enough changed pairs, directs investigation to the CPU editing interval. Obtain the actual clipped operation and its coverage.
- A late, ambiguous, inconsistent or absent signal cannot justify removing a hull. Trace the unresolved interval and keep the native image available.

### Offline reproduction

From the repository root with the same Windows Python as above, run the following in order. These commands use hidden fixtures. None starts SFC.

```powershell
& tools/ue_wrapper/pairing/verify_translated.ps1
& tools/ue_wrapper/pairing/verify_layer_route.ps1
& tools/ue_wrapper/pairing/verify_layer_route.ps1 -PauseTrial
& tools/ue_wrapper/pairing/verify_pause_device3.ps1
& $py -B tests/paired_pause_archive.py artifacts/remix-runtime/runs/20261231-152125-241026-in-game --stills ../SFC-Remix-Return-Test
& tools/ue_wrapper/pairing/check_pause.cmd
```

The first qualified hidden route and pause tests were `20261231-163041-097195-layer-fixture` and `20261231-163111-747957-pause-fixture` in the local runs tree. The translator counts are in `artifacts/engine-pairing/layers/counter-20261231-163121-431979`. The isolated B-pause DLL SHA-256 is `19777710b8933090f27e6f61ce804894a67b049dc77edf61a2388b915e1dba7f`. The ordinary B DLL is separate.

The 201 pairing tests and 66 related session, recovery, zoom, storage and qualification checks passed. The 593-file baseline and read-only checks for B-pause, B-layers, B, C, UE-first pointer, two-mission zoom and untimed calibration passed after archiving. The archive at `D:\Project\SFC Modernization\SFC-Modernize Engine\Archive\PairedPause-20261231` contains only 21 superseded offline fixture folders from this session, with 263 files and 116,414,080 bytes verified by SHA-256. The duplicate raw comparison was verified against the retained lossless stream and the interrupted combined draw evidence was compressed and verified. No current proof depends on the external drive.

## Native pause and fleet observation

The user ran B-pause in four configurations on December 31. In `20261231-175925-051817-in-game` the pause pattern was already present **in the resolved scene before the CPU touched the packed frame**. The evidence points to a final additive draw. The [draw review](../../tools/ue_wrapper/pairing/review_terminal.py) correlates it with the pattern. This run recorded no isolated draw, key presses or image data.

| View | Native viewport x, y, width, height | Expected word origin | Samples with the last draw | Samples with only the earlier draw | Evidence |
|---|---|---|---:|---:|---|
| HUD visible | 200, 30, 1720, 1020 | 996, 516 | 143 | 134 | Direct scene pattern |
| HUD hidden | 0, 30, 1920, 1020 | 896, 516 | 38 | 49 | Direct scene pattern |
| Fleet open, HUD visible | 200, 30, 1680, 980 | 976, 496 | 41 | 35 | Draw sequence only |
| Fleet open, HUD hidden | 0, 30, 1880, 980 | 876, 496 | 36 | 37 | Draw sequence only |

The remaining six samples were transitional sizes. The fleet panel reduced both dimensions by 40 pixels, consistent with a 20-pixel shift left and up for centred text. The earlier observer only sampled the original two positions. An absent signal at those positions does not rule out text when the panel is open.

- All 519 tactical observations were available, with no truncated draw list. Each included one six-index draw with state `0x53110b` earlier in the sequence. This describes an additive ONE + ONE blend, depth testing disabled and a square 256-pixel resource in the first pixel shader slot. It identifies neither a texture nor an owner.
- For all 181 non-fleet positive samples, a second draw matching that description came **last before the resolve**. The pattern scored 85–91 of 96 at the expected position and stayed identical through the two packed observations and the pre-effects backbuffer. No sampled pair there changed during the CPU interval. All 183 non-fleet observations without the pattern lacked that second draw. Other draws appeared or disappeared too. The last matching draw was the common extra operation across the two stationary, bracketed non-fleet pauses.
- The first HUD-visible sequence at frames 272–951 contained camera motion. The fixed-camera sequences at 1252–1560 (45 samples) and 1931–2190 (38) scored 91 throughout. The 77 additional **inferred** fleet samples occurred at 2449–2729 and 3002–3247. The ranges give observed samples at stride seven, not exact key-down times.
- SFC produced 6,109 image callbacks. All 3,628 consecutive combat frames (5–3632, observation ordinals 2478–6105) completed the native conversion over 60.438 seconds. The viewport changed 52 times across 48 sizes. These include the menu animation. Frames 266 and 396 had extra earlier bindings (flag 14), without affecting that conversion. No tactical observations were lost. The 10.021 s gap at interval 6107 fell after combat.
- The 3,627 intervals between native combat callbacks had median 16.656 ms, p95 18.229 ms, p99 19.693 ms and maximum 21.639 ms. None exceeded 33.333 ms. Resolve to CPU read took 12.504 ms median and 14.026 ms p95. Read to write took 1.327 ms median and 1.604 ms p95. These spans overlap the native frame timeline. This run did not measure UE submission, scanout or enhanced ship flicker.
- SFC exited normally. The controller recorded exit 8 after the game ended, with no controller left running. Startup verification, proxy restoration and protected settings passed. The native-only result stays `LAYER_REVIEW_REQUIRED`. No game draw was suppressed.

Recheck the immutable record with the pinned Python. The second command adds correlation to the original review. The original `pause-counts.bin` SHA-256 is `acabe43f81c5951451e93526fe77e1a220e935e2ba805bc9d375fa986a63d660`.

```powershell
$observed = 'artifacts/remix-runtime/runs/20261231-175925-051817-in-game'
& $py -B tools/ue_wrapper/pairing/review_pause.py $observed
& $py -B tools/ue_wrapper/pairing/review_terminal.py $observed
```

## Isolating the last draw offline

B-ink tests whether the original operation itself can reproduce the text on another surface. This is a private native diagnostic. It leaves the ordinary launcher, game output, UE, inspector and transport unchanged.

1. On the same one-in-seven cadence, the [observer](../../tools/ue_wrapper/pairing/ink_observer.h) looks for the second matching command. It requires one indexed instance on a verified immediate context, no predication, geometry shader or stream output, a single 1080p 8× target and a compatible blend, depth and stencil state. Every original command still runs.
2. The [replay code](../../tools/ue_wrapper/pairing/ink_mirror.h) records immutable state and copies the live inputs to private GPU resources, including index, vertex and constant buffers and texture array, cube and volume views. The translator reuses these resources before Present. The observer saves the colour immediately before the command and the original just before resolve. A later draw, unknown route, wrong source, missing binding or failed copy setup disqualifies the sample.
3. Only after the verified frame reaches Present does the observer replay onto black and onto a copy of the same frame's prior colour. Every target belongs to the test. A [shader](../../tools/ue_wrapper/pairing/ink_reduce.hlsl) compares 16,588,800 RGBA8 samples with the original before packing. It also measures contrast before and after, isolated contrast and changed pixels for all four positions. Comparing the result over black catches visible contributions even when the actual destination is already saturated.
4. A four-slot nonblocking ring returns 80 aggregate bytes per completed sample. With the status header each extra record is 100 bytes, at most 4,682 records. The private channel verifies the same session token, producer, render thread and ordinal. No texture bytes, input, screenshots, resource handles or geometry go into this additional stream. Fixed private colour surfaces and reduction targets cost about 214 MiB plus a conservative 64 MiB input-copy limit per snapshot. Driver buffering can add to that. This is diagnostic overhead, never a performance baseline.
5. The [reader](../../tools/ue_wrapper/pairing/review_ink.py) requires a verified full route, exact replay, the expected anchor, low initial score, a strong new scene and isolated score, quiet competing anchors and enough actual changes. A window needs at least four observations spanning at least half a second, similarly bracketed on both sides by the earlier-only sequence in the same view. The reader checks every intervening recorded camera, including unsampled frames. A missing, ambiguous or moved window cannot count as success. Results never authorize replacement.

The first prototype replayed inside the native draw interval. Its hidden occlusion query counted 68,461,340 samples instead of 35,251,200 even though the image matched. The installed event layer does not report D3D11 query scopes. Moving all extra draws to Present fixed all four measured counts, including deliberate constant and texture reuse before Present. A native query spanning Present remains untested. The translator also exposed placeholder texture bindings that the simpler fixture did not exercise.

| Offline test | Result |
|---|---|
| [Hidden D3D11 swapchain](../../tests/paired_ink_control.h) | 224 intervals, 196 valid conversions and 28 deliberate wrong-plane submissions. All 66,355,200 original pixels in 32 checked frames matched. All four in-frame visibility queries retained the expected 35,251,200 samples. |
| Observed draw outcomes | 16 exact replays across four positions. The other 16 were four earlier-only sequences, four later draw rejections, four invalid conversions and four deliberate colour mismatches. Each corrupted frame produced 16,584,184 unequal samples. |
| [Device3 through the pinned translator](../../tests/paired_ink_device3.inl) | 12 reference and 12 observed renders. Zero differences in 199,065,600 compared colour samples. All 24 paired RGB565 lock regions matched. All four short patterns localized. Two deliberately ambiguous tall patterns were excluded. Saturated controls lit 4,116 pixels on black but changed zero pixels on the real receiver. |
| [Recorded timing challenge](../../tests/paired_ink_archive.py) | Synthetic counts in memory on the original poses accepted the four fixed-camera intervals and excluded the moving one. Removing a measurement invalidated just its interval in four fault trials. This is not live replay evidence. |
| Existing 1080p stills | 45 stills, 180 positions. Fifteen strong scores of 79–92, the rest 0–20. Simulating shifts of the existing pattern gave competing scores no higher than 20. These are calibration examples, with no independent fleet ground truth. |

Reproduce after the parent checks above. The offscreen Device3 fixture supplies an equivalent end-of-frame boundary because it has no swapchain. Only the hidden D3D11 fixture exercises Present.

```powershell
& tools/ue_wrapper/pairing/verify_layer_route.ps1 -InkTrial
& tools/ue_wrapper/pairing/verify_pause_device3.ps1 -InkTrial
& $py -B tests/paired_ink_archive.py $observed --stills ../SFC-Remix-Return-Test
& tools/ue_wrapper/pairing/check_ink.cmd
```

Current parent runs are `20261231-181228-160875-layer-fixture`, `20261231-181237-944925-pause-fixture` and `counter-20261231-182615-304310`. The new swapchain case is `artifacts/remix-runtime/runs/20261231-182938-748019-ink-fixture` and the translator case is `artifacts/engine-pairing/layers/inkcheck-20261231-182941-888332`. The isolated observer SHA-256 is `80119725ac8d4a5f07da62cb2324a7770485a80a7018ebdc3388f39fbf7fb4c1`. The launcher checks both receipts against their inputs.

The 212 pairing tests and 66 related checks passed. The 593-file baseline and eight read-only preflights passed, including B-ink, B-pause, B-layers, B, C, UE-first pointer, two-mission zoom and ordinary calibration. To restore the required reservation, 14 superseded offline controls were archived to `D:\Project\SFC Modernization\SFC-Modernize Engine\Archive\PairedInk-20261231`. All 203 files (87,009,758 bytes) were verified by SHA-256 before and after retiring only those local copies. Current receipts and gameplay evidence remain local.

## Next terminal draw check

Completed in the [four-view run](#live-replay-in-four-views). These are reproduction instructions only.

With SFC closed, use the usual elevated Command Prompt from the repository root. Omit `--execute` for read-only preflight.

```bat
tools\ue_wrapper\pairing\check_ink.cmd --execute
```

Expect native SFC alone. Start one 1920 × 1080 skirmish with an FCA and another ship. Centre a hull under the pause label. Let the view settle, then play for three seconds, pause for three and resume for three with the camera still. Repeat with the HUD hidden, the fleet panel open with HUD visible, and the fleet panel open with HUD hidden. Restore the HUD and quit normally, or exit at the two beeps. There is no need to repeat grid, individual panel or combat stress tests.

Review the `PAIRED-INK-001` / `B-ink` run with `tools/ue_wrapper/pairing/review_ink.py` and the run folder using the pinned Python. Retain `ink-counts.bin` alongside the pause and original route streams, poses, timing, manifest and recovery report. Check all four bracketed intervals, competing positions, mismatches, skipped observations and errors. Require the complete original and verified restoration. A match can isolate this operation only. It says nothing conclusive about other text, ship selection, shield order or writes that leave the original colour unchanged.

## Live replay in four views

**The final drawing command reproduced the pause label in all four views.** In native-only `PAIRED-INK-001` run `20261231-194617-495076-in-game`, all 193 isolated replays over the saved scene matched every RGBA8 sample in the original 1920 × 1080, 8× scene before packing. That is 3,201,638,400 equal samples. Rendering the command separately over black lit 4,899 pixels every time. The expected position scored 91 of 96 in isolation. No competing position exceeded 20. Scene scores went from 7–11 before the draw to 70 afterward. These comparisons describe one operation, before the later CPU work.

| View | Sampled source frames with the mark | Exact replays | Other samples with only the earlier matching draw | Steady play on both sides |
|---|---|---:|---:|---|
| HUD visible | 545–832 | 42 | 182 | Yes |
| HUD hidden | 1,112–1,525 | 60 | 17 | No |
| Fleet open, HUD visible | 1,812–2,134 | 47 | 48 | No |
| Fleet open, HUD hidden | 2,498–2,799 | 44 | 57 | Yes |

All four positive runs had a fixed recorded camera. In the middle two the camera or viewport changed on frames 1,530 and 2,140, before the next sampled controls at 1,532 and 2,141. Report the direct replay evidence separately from the two complete play/pause/play comparisons. Both previously inferred fleet positions now have direct evidence. Six additional unpaused samples were at transitional sizes. No further pause run is needed to locate this operation.

### Integrity and timing

- SFC produced 4,072 image callbacks and 4,071 measured drawing intervals. The recording has 3,522 camera records. Frame 5 matches ordinal 546. Source frame 6 has no camera record, although ordinal 547 completed its two resolves, 121 draws and normal conversion without an error. Its camera is unknown. Frames 7–3,527 line up with ordinals 548–4,068 without interruption. The producer reported zero lost or erroneous pose records. The reason no pose was offered for frame 6 is unresolved.
- The strict reader correctly refused to treat the entire session as continuous. [Segmented review](../../tools/ue_wrapper/pairing/review_layers.py) is opt-in. It requires matching positive jumps in both frame numbers and draw ordinals and a valid in-interval timestamp for each pose. It never interpolates a camera, joins pause controls or times an interval across a hole. Duplicate, reversed, displaced or mismatched sequences still fail. All 3,522 pose-associated intervals completed conversion. The earlier binding exceptions on 541 and 989 did not prevent it.
- Of 582 samples at a stride of seven, 503 aligned with poses, with 193 direct matches and 310 earlier-only controls. The 79 others comprised 77 unavailable cases, one different sequence before the first pose and one earlier-only sample in the gap. No truncated list, mirror failure or comparison mismatch occurred. The SHA-256 of `ink-counts.bin` is `1f7cfe3a0111e92f195a1335b4262dfcf9cd1bc7327a080bcbc94961b35c22fd`.
- Across 3,520 continuous native intervals, median / p95 / p99 / maximum were 16.668 / 19.355 / 20.249 / 35.315 ms. The earlier B-pause run measured 16.656 / 18.229 / 19.693 / 21.639 ms. The only interval over 33⅓ ms ended at frame 546, immediately after the first sampled replay. Of that, 31.119 ms elapsed between resolve and CPU read. The next interval after a positive sample had a median of 19.443 ms, against 16.845 ms following an earlier-only sample. This diagnostic adds work and the views differ. The data do not establish a cause or an enhanced return miss.
- Original drawing stayed on. No UE session, suppression or input forwarding occurred. SFC exited normally. Controller code 8 reported that the game had exited before controlled component removal. The independent startup checks, test proxy restoration, original files and launcher settings passed. No controller remained running.

```powershell
$ink = 'artifacts/remix-runtime/runs/20261231-194617-495076-in-game'
& $py -B tools/ue_wrapper/pairing/review_ink.py $ink --segments
```

The renewed reader checks used `20261231-195701-690600-pause-fixture`, `counter-20261231-195715-652852`, `20261231-195712-326722-ink-fixture` and `inkcheck-20261231-195724-392969`. The observer DLL still matched the gameplay build byte for byte. The translator repeated its 199,065,600 colour comparisons. These later checks did not reclassify the original gameplay receipts.

## Ship identity through batching

### What the two gameplay recordings can show

[The offline comparison](../../tools/ue_wrapper/pairing/review_ship_spans.py) checks each run independently. It reads the mesh packet and texture references for the pose's owner and revision, checks the source thread and creation frame and transforms the eye into local space. For each face it tests the native flat normal against the vector from the first corner to the eye. The positive faces predict an index count and a sequence of material changes. This estimates front-facing submissions, not screen visibility.

The observed pattern was a depth-writing indexed solid pass followed immediately by an indexed blended pass with the same count. Comparing cumulative index offsets permits extra translator splits while requiring all predicted texture changes. The hypothesis uses secondary IDs for the first pass and primary IDs for the second. Reversing them fits every KFF sample but fails on every paired FCA. These controls cannot identify the shaders. No owner is assigned by draw order. Contested, missing and surplus matches remain unresolved.

| Evidence | B-pause | B-ink |
|---|---:|---:|
| Sampled intervals | 519 | 503 |
| All observed pairs accounted for by pose candidates | 518 | 502 |
| KFF / FCA individually consistent | 519 / 518 | 503 / 502 |
| Additional splits beyond predicted changes | 2,258 | 1,974 |
| Earlier sample still fit after camera or instance data changed | 242 of 253 | 285 of 295 |
| Source frame with two pass pairs but just one pose owner | 6 | 13 |

In each unmatched sample, only the KFF was in the pose list. The two pairs had 732 and 8,736 indices per pass. A later FCA matched the larger count. That does not identify the earlier draw. In B-ink the FCA first joined the pose list on frame 15. This gap in ownership is distinct from the missing camera record at frame 6 in B-ink. The source of truth has to precede the translated graphics calls. **Do not promote this consistency check into a deletion rule.**

### Independent vertex comparisons

The [hidden vertex observer](../../tests/paired_vertex_probe.cpp) reads the currently bound vertex and index ranges in an isolated application. It expands each index with its stride, binding offsets and base vertex before the application can reuse the buffer. These synchronous copies and reads are strictly offline. Do not put them in a live frame.

- The unchanged [translated fixture](../../tests/paired_translated.cpp) produced 1,771 indexed calls. [Every one of 11,502 expanded 32-byte vertices](../../tools/ue_wrapper/pairing/review_vertices.py) matched the independent inputs, including 1,768 calls with nonzero offsets or starts. The 135 tagged cases included 119 merged and 16 split sequences. All 54 equal-count first/last swaps failed comparison as intended. The complete 324-render stream SHA-256 was identical to the reference, `8d14f56bcfb94dcdaf97c03cb3906185d85f9b1fe725af69aac73ae0be9c4a0e`.
- [The ship fixture](../../tests/paired_ship_submit.cpp) reconstructed front-facing triangles from the actual KFF and FCA meshes, UVs and camera poses at frames 545, 1,112, 1,812 and 2,498. It used synthetic colours, reversed vertex storage with compensating indices, repeated ships and alternating submission order. It did not capture the game's original transformed vertices or recreate its lighting or texture state. An initial one-stream check yielded 15 draws. The final run completed **four separate scenes**, each with its own drawing boundary.
- [The range checker](../../tools/ue_wrapper/pairing/review_vertex_ships.py) compared the planned owner ranges with 289 successful application submissions and all 60,939 translated indices in order. The translator delivered 18 indexed draws. Six contained more than one assigned owner. Intersecting each accepted range with its observed draw limits yielded 302 subranges. Tags and scene ends were supplied by the test harness. This proves the bookkeeping under these inputs only.
- Swapping equal-count FCA copies eight pixels apart failed the vertex comparison. Two coincident copies with identical inputs were indistinguishable. Altering their IDs in the accepted submission log failed the independent label check. Incorrect frame, owner, revision, starting offset, count, completion, order and truncation also failed in the unit controls. An incorrect label shared by both source and reference would still escape detection.

```powershell
$pair = 'tools/ue_wrapper/pairing'
$checks = 'artifacts/engine-pairing/layers'
& $py -B "$pair/review_ship_spans.py" $ink
& $py -B "$pair/review_ship_spans.py" 'artifacts/remix-runtime/runs/20261231-175925-051817-in-game'
& $py -B "$pair/review_vertices.py" "$checks/vertex-20261231-201352-364561"
& $py -B "$pair/review_vertex_ships.py" "$checks/mesh-20261231-201343-575062" $ink
```

Use [verify_vertices.ps1](../../tools/ue_wrapper/pairing/verify_vertices.ps1) with no arguments for a new synthetic comparison or with `-ShipRun $ink` for a new reconstructed comparison. Retain the private results under ignored artifacts. Draw splits may vary. The checks never start SFC or UE. Archive `D:\Project\SFC Modernization\SFC-Modernize Engine\Archive\PairVertexDrafts-20261231` contains three superseded offline trials, 52 files and 24,679,942 bytes verified by SHA-256. All gameplay evidence and current receipts remain local.

The 225 pairing and 66 related regressions passed. The 593-file baseline and eight read-only entry points passed after archiving. No change to ship appearance, inspector, normal renderer, lighting, filtering, 200% Adaptive with 8× Geometry AA, or the 50 ms first-second and 33.33 ms steady deadlines.

## Decision

Keep the live split parked at 5.1. The next useful observation needs original owner and revision at submission, including unready and unselected work. B-ink cannot supply them. Do not repeat it to answer that question. The [native layer observer](../../tools/ue_wrapper/pairing/observe_layers.py) explicitly excludes the old insertion sampler. Its sparse contexts are insufficient.

Use the [earlier drone span proof](2026-11-13-codex-sfc07-scene-consumer.md#november-14-batch-observer-checkout) as a starting point. The [append and flush observer](../../tools/effect_probe/effect_native.h) accounts for an older batch flushed during the new append. It tracked one selected quad. The [ship producer](../../tools/m1_component/m1_component.cpp) has semantic model scope, but its gate filters by qualification and can flush or suppress work. B-ink recorded `EnableGeometryHook=0`. Even enabled, the M1 geometry callback samples on entry, before the append returns, and cannot confirm acceptance or successful drawing. Do not enable that gate to gather passive evidence.

First qualify a separate bounded passive source observer offline. Carry the original session, frame, thread, manager, owner, revision and post-clip index intervals to successful submission. Account for every intervening primitive, orphaned or late span, flush and device change. Compare the exact submitted geometry in order with the original translated draws through frame completion. Preserve the complete matching native image and reject ambiguous associations. A real check is useful only when both sides can be collected in one session without synchronous readback or disturbing normal drawing.

Bound the next diagnostic by complete frames. The 503 pose-aligned B-ink samples contain 9,294,701 scene vertex or index references in 58,040 calls. At 32 bytes per expanded reference on each side, that would mean 594,860,864 bytes for geometry alone. Source frames 13, 545, 1,112, 1,812 and 2,498 had 19,397, 18,421, 18,451, 18,425 and 18,454 respectively. That is 5,961,472 bytes for the startup exception and four views. These are planning estimates from the recorded counts, excluding headers, staging and textures. Select equivalent events in a new recording by their state, never by the old frame numbers. Retain all operations within a chosen frame or flag the entire comparison as incomplete.

That proof must also preserve exact ship identity across batched draws, temporary texture updates, clears and effects in order. Measure full-size costs separately. Keep enhanced mode E and 5.2 on hold. The settings, rendering quality and deadlines remain unchanged. The close-up flicker is a separate question.

## Reusing the ship interception point

**Use the existing ship identity before translation.** Keep the game drawing its complete image. Copy the accepted drawing commands and replay the retained parts once onto a private colour and depth target after the original scene. This requires one traversal of the game and a second rendering of the retained work. It does not rerun the simulation or need an early response from UE.

### What is already available

The [player recorder](../../tools/m1_component/m1_component.cpp) sees the manager, count, owner and list at the polygon wrapper. `CoordinateAfterCapture` checks the selected owner, revision, source, model, caller and cohort offer. Its delivery decision runs once per eligible owner. A successful active insertion can close the preceding native batch and suppress both lists. That behavior is wrong for a passive copy.

The [x86 component test](../../tests/m1_player_replacement_component_tests.cpp) executed the actual recorder and coordinator on local synthetic objects. Two owners shared a mesh and revision. Four list entries produced **two** distinct receiver tickets with an immediate keep-original reply. Each owner retained both original arguments. There were no commits or changes to the synthetic manager. Removing the second owner from the offer still let the recorder see both lists and produced no request. Disabling delivery also yielded two entries with no request. All 152 checks passed. This is independent of the graphics fixture below. A successful primary ticket cannot tell us when either list finished, which triangles survived or whether a later graphics call succeeded.

The entry stub transfers to the original wrapper after recording. It has no corresponding return observation. The enclosing visual exit is later and can include unrelated work. The geometry sample is also an entry observation. Neither the existing sample ring nor the receiver alone supplies exact, accepted ranges. The earlier [batch observer](../../tools/effect_probe/effect_native.h) shows how an append can flush older work before adding a triangle.

### Offline reconstruction

The [range tracker](../../tests/paired_source_intervals.h) uses the player ticket contract with fixture identities. At each simulated list entry and exit it records `successful index count + 3 × pending triangle count`. A flush moves indices from the second term to the first without counting them twice. This measures the triangles produced after any splitting or clipping, provided they share one continuous indexed stream. A complete list pair, unbroken submission order, empty final batch and unchanged ticket are required. Only the retained copy is compacted. An independent [CPU check](../../tests/paired_source_tests.cpp) passed 23,139 assertions in 1,752 packing cases plus negative controls, including a full batch at entry, a flush in the first append, intervening work and partial packets.

The [hidden Device3 application and D3D11 observer](../../tests/paired_gate_split.cpp) used the B-ink poses, source meshes and UVs at 545, 1,112, 1,812 and 2,498. The views were wholly on screen. Positions were reprojected, with front faces selected offline. Colours, blend states, occluders, translucent foreground and checker texture were controlled inputs. Only owner 2, revision 2 (FCA), was eligible for omission in the alternate. The KFF and every other FCA stayed in order.

- The first sweep grouped solid work and then blended work. The range trial deliberately shared 72-triangle packets between owners. It split two packets per scene without requesting an early flush.
- The second sweep put each owner's two lists together as observed in gameplay. It sampled a generated RGB565 checker on ship UVs and the foreground. In the range trial the texture was overwritten after the original scene. The private draw used a separate immutable copy of the original bytes.
- Each sweep rendered four views six times per arrangement. The first arrangement used the two recorded owners. The other two added three same-revision FCAs to the first view only. One overlapped the selected one exactly and the other two overlapped each other eight pixels away. The depth control kept X, Y and order fixed and added 0.012, 0.024 and 0.036 to the three copies' projected Z.
- Compare the original and alternate separately to two independent renders with and without the selected lists. Check all **16,588,800 samples per output** at 1920 × 1080, 8×, in RGBA8 and raw D32 before packing. Separately compare the actual original immediately before and after the private draws. Any difference fails exact comparison, including a change only to alpha.

### Comparison results

Counts are exact pairs out of 24 unless a single output is specified. Both reference renders and correct owner accounting are required. The first sweep used synthetic ship colours. The second used the same test mesh data with a high-contrast texture and the paired order.

| Approach | Two owners | Extra hulls at different depths | Coincident hulls |
|---|---:|---:|---:|
| Immediate scope flag | 0 | 0 | 0 |
| Force a boundary at entry | 0 | 0 | 0 |
| Switch targets on each call | 0 | 0 | 0 |
| Force boundaries at both ends | 12 | 12 | 12 |
| Match the submitted queue inside translated callbacks | 18 | 12 | 12 |
| Replay intact retained commands after the scene | 24 | 24 | 19 |
| Replay with the original texture version after overwrite | 24 | 24 | 18 |
| Replay with exact spans in mixed packets | **24** | **24** | **19** |
| Textured ships, paired order, original repeated without replay | 1 | 3 | 3 |
| Textured ships, paired order, alternate alone vs omission reference | **24** | **18** | **18** |
| Textured ships, paired order, both outputs with ranges and frozen texture | **4** | **2** | **2** |

The last three rows separate the repeatability control, private result and joint result. Each comparison in the range route removed 16,626 indices. In the first sweep the tracker split 144 mixed packets. The five misses all came from view 545 with coincident copies. Each had exactly 48 samples differing by one alpha step. Independent draws of the same omitted reference also changed once. The second sweep had no mixed packets. Its private mismatches were confined to view 545 with extra hulls, including the separated copies. In all **144 range comparisons** the private replay left the original's colour and depth unchanged across the replay itself. No depth error occurred against either independent reference on the range path. The stricter colour comparison remains unresolved.

Reusing the changed checker by address caused at least 27,360 incorrect samples in every deliberate misuse. Preserve the contents used by each draw. Stale revision, missing list and capacity controls all preserved the native route and issued no private draws (432/432). All 216 first-sweep rejects matched the independent full reference. Only 30/216 did in the textured sweep. Route selection and independent image equality are distinct checks.

### Elapsed cost of the fixture

The timer starts before the original scene and stops after an offline blocking surface lock. It includes submission, queued work and synchronization, excludes the subsequent comparison and is **not a GPU timestamp**. The incremental columns pair each range trial with the repeat from the same view and cycle. Times are milliseconds. P95 is the nearest rank across 24 samples.

| Arrangement | Original median | With private replay median | Median increment | P95 increment | Largest increment |
|---|---:|---:|---:|---:|---:|
| Mixed, two owners | 1.629 | 2.138 | 0.605 | 0.838 | 1.056 |
| Mixed, separated | 1.735 | 2.270 | 0.597 | 1.219 | 2.040 |
| Mixed, coincident | 1.662 | 2.370 | 0.720 | 1.251 | 1.474 |
| Textured, two owners | 1.746 | 2.489 | 0.755 | 1.110 | 1.197 |
| Textured, separated | 1.784 | 2.575 | 0.819 | 1.648 | 2.300 |
| Textured, coincident | 1.797 | 2.698 | 0.876 | 1.536 | 1.557 |

These are the reconstructed scenes alone. The controller, actual resources, all game effects, CPU edits, UE shipping render, final assembly and presentation are absent. No gameplay cost or deadline qualification follows from these times.

### What changed between two original renders

With the two recorded owners, every textured private image matched the independent omission. The original changed against its independent reference by up to 338 of 16,588,800 samples in a range trial, with a maximum channel difference of 82/255. The repeated full control without any side work differed by up to 306 samples and 121/255. The same-scene before/after comparisons remained exact. This rules out the private draw overwriting the original in these trials. It does not explain the rendering difference.

The separate [translated order check](../../tests/paired_gate_order.cpp) reads only the hidden application's buffers. It expands indices with the original offsets and compares all 32 bytes per ordered vertex against the corresponding full or omitted reference. The independent scene markers and totals also have to match. This extra read stalls the test and changes the pixel results, so **do not use it for timings**. It showed zero differing vertices out of 1,865,664 compared references in 48 scenes. The translator chose different draw boundaries for 151 of the 192 compared streams. Matching vertex data does not certify pixel shader inputs, texture contents or coverage. This observation alone does not isolate the effect of splitting a draw.

In the [one-variable checks](../../tools/ue_wrapper/pairing/review_gate_order.py), replacing only the FCA UVs with one checker coordinate made the full repeat and pair match 24/24. Changing the KFF alone, clamping the FCA UVs, or making the FCA reciprocal W constant did not solve it. Distinct flat coordinates on alternating triangles also reproduced the differences. Assigning a different constant projected depth to each of those triangles still reproduced them. Pulling the labelled triangles inward substantially reduced the errors. That implicates colour differences around adjacent surfaces. It does not establish a defect in the ship art, the original driver, or the live game. These inputs were diagnostic only. No settings, shipped textures, geometry or tolerances changed.

### Changing draw boundaries without changing visible triangles

[The partition control](../../tools/ue_wrapper/pairing/review_gate_partition.py) used a grouping of 4,095 indices observed on this machine. Add zero-area triangles after each owner in the hidden input only. The full scene then uses 32,760 index references and the omitted version 8,190 including five marker rectangles. Add one extra invisible triangle per selected pass to offset the next draw. Both experiments retained the two real ships' original vertices and triangle order. Every expanded vertex matched its own reference, including the added points.

| Textured two-ship test | Same full draw sizes vs reference | Original repeat exact | Original in pair exact | Private omission exact |
|---|---:|---:|---:|---:|
| Aligned counts | 24/24 | 21/24 | 20/24 | 24/24 |
| One extra invisible triangle per FCA list | 0/24 | 3/24 | 1/24 | 24/24 |

This is a large change in repeatability with the same visible geometry. Draw sizes alone cannot explain the remaining misses. Even aligned, there were four full-colour differences in the pair, with at most 164 samples and a maximum 126/255 RGB delta. Both arrangements preserved all range-path depths and the original before and after replay. There is no evidence for using 4,095 as a game constant or sending dummy triangles to the player. Keep the comparison strict. These controls do not diagnose the close-zoom delivery failures or prove that users see this difference in SFC.

### Checking identical translated commands

[The same-draw control](../../tests/paired_gate_same_draw.cpp) copied the initial colour and depth onto three private surfaces. Each original indexed draw went to A and B with identical arguments, then to C in pieces of at most 141 indices. Buffers, constants, textures, shaders and viewport stayed bound. Each private draw restored the original targets before returning the original call. These are separate controls on each full and omitted input, prior to packing.

| Textured full image, exact matches | Original vs A | A vs B, identical commands | A vs C, split |
|---|---:|---:|---:|
| `fixed-draw-20261231-215639-858473` | 22/24 | 21/24 | 22/24 |
| `fixed-draw-20261231-215721-940079` | 22/24 | 22/24 | 23/24 |

Every textured omission and both mixed cases matched 24/24 in every column of both runs. Depth and alpha matched throughout. Identical commands produced up to 133 differing samples out of 16,588,800 and a peak RGB channel difference of 57/255. Records 89 and 91 differed between A and B in both runs. This narrows the investigation to repeatability even within a single translated submission stream. It does not establish a driver fault, gameplay flicker, or damage to the original image. Keep the exact check. No timings come from this observer.

### First difference within a frame

Two bounded diagnostic variants compared A and B immediately after **every** textured full-scene draw. The local `prefix.cpp` source, rows and verified file hashes are in `prefixes-20261231-220319-170771` and `prefix-state-20261231-220428-559862`. For reproduction, use the same-draw harness and compare side with scratch after restoring the original targets in `fixed_draw` when mode is Full and the first 48 records are complete. Log the next record number, call number, original index count, start index and the four comparison fields. The second variant also records blend enable, source and destination factors, depth write mask and sample mask. Each blocking read changes scheduling. Keep it out of the game and any timing study.

Both variants covered all 24 full textured scenes, each with 321 checks across those scenes. All final rows matched the corresponding end-of-scene comparisons. Attribution used the fixture's actual recorded owner order, two 8,313-index FCA passes, two 687-index KFF passes and five six-index rectangles. No observed draw crossed a pass boundary. This attribution only applies to the deliberately constructed inputs.

| View | First difference in the first run, record / draw | With state recording, record / draw | Final differing samples, first / second |
|---|---|---|---:|
| 545 | 49 / 11 | 49 / 11 | 26 / 26 |
| 1,112 | 91 / 7 | 91 / 7 | 29 / 33 |
| 1,812 | 53 / 11 | 77 / 10 | 33 / 32 |
| 2,498 | 79 / 8 | 79 / 8 | 0 / 0 |

**All eight first differences occurred during the FCA's second textured pass.** The four directly observed states showed source-alpha blending against inverse source alpha, depth writes disabled and the full sample mask. No depth or alpha differences occurred across 642 checks. In view 2,498 eight samples differed by one until a foreground rectangle covered them. Record 89 matched under the extra checks. Prioritise 49, 79 and 91 for further experiments. Both textured omission controls remained exact. This identifies the affected pass in a controlled checker scene. It does not prove that blending is the cause or that gameplay diverges. Next isolate the contribution of texture sampling, depth testing and overlapping blended fragments one variable at a time.

### Blending control

In `prefix-noblend-20261231-220637-106702` the observer saved the D3D11 blend state, factors and sample mask. It used the default overwrite state only on A and B for the full textured scenes, then restored the state before C and the original draw. The logged state is the restored state. All 321 A/B checks matched, including the 24 final images. A differed from the unchanged original in **24/24** textured full scenes as expected. Every textured omission still matched. Source, row counts, end results and stored hashes were checked. All three prefix experiments are local diagnostics with blocking reads. They add no code to gameplay.

The difference depends on the blended path in this fixture. Overwriting also hides earlier overlapping fragments. This control cannot distinguish blend arithmetic from ordering, coverage, sampling or accumulated contributions. Disabling blending would change the image and is rejected. A future test should preserve alpha blending and separate overlapping contributions on the private targets. Retain the untouched native original. No new gameplay capture is justified by this experiment.

### Rerun and evidence

The private outputs are under `artifacts/engine-pairing/layers`. The three full-size results are `gatepair-20261231-213651-885468` (two owners), `gatepair-20261231-213632-690482` (separated) and `gatepair-20261231-213613-203550` (coincident). The extended checks used the two-owner folder. Order, texture controls and draw partition used `gateorder-20261231-214701-104696`, `range-control-20261231-214718-465401` and `partition-20261231-214931-540866`. `source-m1-20261231` is the isolated x86 recorder test. Prototype receipts and build files are preserved in the D: project archive. The three local archive manifests cover 291 verified files. The earlier diagnostic which reused a trace filename is excluded from the comparison. The extended checks took the optional launcher above the development storage ceiling with its reservation. After normal game exit and restoration, one duplicate generated texture from the December 29 04:47 run was archived. The 56,018,944 bytes on D: and the copy still present from 04:38 matched by SHA-256. See `gatepair-space-20261231.json` beside the results. No recovery file, unique capture or setting moved.

Use the repository Python from the root. The commands below run only hidden lab applications. Check available space first. A new verification folder is created for each build. Keep the full branch and omission references in each run together.

```powershell
$pair = 'tools/ue_wrapper/pairing'
$checks = 'artifacts/engine-pairing/layers'
$ink = 'artifacts/remix-runtime/runs/20261231-194617-495076-in-game'
foreach ($setting in 'recorded','depth','twins') {
    & "$pair/verify_gate_pair.ps1" -ShipRun $ink -Arrangement $setting
}
$base = "$checks/gatepair-20261231-213651-885468" # or new recorded output
& "$pair/verify_gate_order.ps1" -Base $base -ShipRun $ink
& "$pair/verify_gate_order.ps1" -Base $base -ShipRun $ink -Controls
& "$pair/verify_gate_fixed.ps1" -Base $base -ShipRun $ink
$witness = "$checks/gateorder-20261231-214701-104696" # or new order output
& $py -B "$pair/review_gate_partition.py" $base $witness $ink --run
```

For read-only review, pass the chosen completed path and original B-ink folder to `review_gate_pair.py`. Pass the order or control folder, recorded parent and original B-ink folder to `review_gate_order.py`. Leave off `--run`. For the partition reader, replace `--run` with `--review` followed by the partition path. The [reader](../../tools/ue_wrapper/pairing/review_gate_pair.py) rebuilds input hashes and checks the translated parent, pinned dependencies, immutable control rows, both sweeps and exact counts. The `errors.txt` files are sample locations recorded for comparisons. For each fixed-draw result use [review_gate_fixed.py](../../tools/ue_wrapper/pairing/review_gate_fixed.py) with the fixed-draw directory, recorded parent and B-ink directory, omitting `--run`.

### Decision after the source check

Keep the proposed fork at the original polygon-list boundary. Reuse its semantic checks and leave every original call alone. Confirm the return of each list, the complete intervening stream and the success or failure of each actual graphics submission. Capture immutable state and resource versions including updates, clears and render-target changes. Treat unsupported topology, a different device, a missing interval, unready or retired owners and incomplete capture as reasons to retain the complete current image. Never infer a span from the next ship, a pose list or a translated draw count.

Before a new live trial, isolate why the second textured pass can diverge under identical submissions. Use the full and omitted controls separately. Check resource contents, sampling and target history without altering the player's rendering. Prove a bounded passive source record and translated completion in the same session with no extra flush, blocking readback or suppression. The original capture contains no return markers. Repeating B-ink would not provide them. Keep 5.1 open. This experiment supplies raw scene inputs only. Ordered foreground operations, packed surface edits, native effects, complete frame recovery and cost alongside UE still require independent checks. Keep E and 5.2 on hold. Preserve 200% Adaptive, 8× Geometry AA, 16× filtering, 50 ms for the first second per mission and 33.33 ms thereafter.
