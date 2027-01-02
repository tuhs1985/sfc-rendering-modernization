# Exclusive rendering · Who actually submitted each triangle?

January 2, 2027 UTC. [OpenSpec 3.1d.3](../../openspec/changes/evaluate-exclusive-ue-tactical-rendering/tasks.md#3-experiment-b--offline-suppression-and-recovery) · [Previous surface review](2027-01-01-exclusive-surface-routes.md) · [WORK-001 control](2027-01-01-exclusive-operations.md#first-native-work-recording)

**The separate offline observer works. The game capture is still blocked.** Keep the original traversal, track the geometry it accepts after clipping and preserve all 116 texture preparations. Use the compact source records for further development. Full per-draw GPU copies distort the timing we need to measure. A partial sample cannot certify ownership of a complete frame.

No SFC session, UE presentation or live suppression was run. All drawing tests used isolated fixtures. The separate source checks do not change the installed renderer, the 5.1 work, DxWrapper, Fleet 005, WORK-001, or the gameplay MCP.

## What the decomp investigation changed

Checked the January 1 OP rendering handoff against the two local clients and read-only matched reference revision `5ca12364918b76fbac77cc978038cafd785b7026`. All eleven supplied files matched the handoff archive. Reproduced 382 function-range comparisons, including 364 unchanged and eight changed among the 372 manifest entries, all 126 dispatch slots and a byte-identical 120,576-byte backend. The camera, shields, sky and interface have changes outside it. Keep the 2.5.6.4 version check. The private handoff and game files stay out of Git.

| Question | Verified evidence | Consequence |
| --- | --- | --- |
| Can we skip the tactical traversal? | Selection rectangles, visibility, effect state and lazy preparation are produced along that route. | Keep one traversal. Only consider isolating verified raster work downstream. |
| Can we count a list at its return address? | Optional main, damage and fragment paths can skip a call but reach its continuation. A two-pass list can return the second pass's success after the first fails. A face counter advances before the append returns. | Pair each actual call and return. Keep individual results, including successful empty, failed, and absent calls. |
| Where does ownership survive? | An accepted fan adds its final corner count and three indices per triangle. A texture change or equality at 72 triangles can first drain an earlier owner's work. The indices retain fan order even when vertex traversal reverses. | Use post-append bounds, material/pass and revision. Retain all pending ranges through the actual device return. A flush marker is insufficient. |
| Does a shared texture identify a producer? | Thirteen unresolved associations have candidates. Four account for 24,014 of 24,711 unresolved bindings. One atlas can feed pause, shields and weapons. | All 13 remain hypotheses. Require the source, upload, handle generation and consumer chain. |
| Can we recover UI by comparing images? | Three different writes can produce the same packed value over the old background and different values over the new one. A grid or a 3D overlay may be present before the CPU lock. | Preserve display order, correct destination, actual text, panel and cursor operations. Never infer UI intent from changed pixels alone. |

### What the existing recording can prove

WORK-001 `20270101-181415-254161-in-game` contains 5,352 displays and 4,794 intervals with model activity, including 4,788 primary ship intervals. The main route saw 611,359 indexed and 20,687 non-indexed draws. Of the indexed draws, 128,960 exceed 216 indices, with a largest draw of 1,896. Five pairs share all of the compared frame, target, range and draw keys. Matching these keys or counts cannot disambiguate producers.

All indexed callbacks arrived by the native scene-end **entry** in this control. The last indexed callback in each model interval was followed immediately by a buffer map. Waiting for scene end to decide to copy a still-bound range is too late. Expanded indexed vertices would require 3,256,952,160 bytes over the recording. Peak indexed work was 8,828 triangles or 847,488 bytes in one interval. Those figures establish observed sizes only.

Median CPU callback intervals were 1.520 ms from scene start to the first resolve, 0.0263 ms from scene-end entry to that resolve and 12.0614 ms from resolve to the CPU read. None establishes available GPU time.

The original v68 control **still fails** strict shutdown review. Two buffers each have 645,512 opens and 645,513 closes. The first recorded event for each was already a close at display 556. Both have a close after the last display, alongside 257 destruction events. A map already open when observation started is plausible. This trace cannot prove that. Never repair it by forgiving the tail or borrowing evidence from a later experiment.

## Separate observer checks

The [range tracker](../../tools/ue_wrapper/exclusive/source_ranges.h) and [typed adapter](../../tools/ue_wrapper/exclusive/source_intake.h) retain local identifiers, successful pending ranges, state and device results. The [callback fixture](../../tools/ue_wrapper/exclusive/stage_source_callback.py) uses the existing private M1 dispatch, with synthetic inputs and simulated call completions. It never installs the observer. Three eight-scene runs linked 6, 6 and 10 known list entries. They kept 2, 10 and 10 unresolved observations, including deliberately unsupported cases. Reusing a child address must not reuse a previous fragment lifetime.

- The 32-bit range fixture passed 27,369 checks covering 2,880 cases, 765 early drains and 20 equality cases. The surface fixture passed 1,336,293 checks, including 15 negative controls, nested locks, loss/recreation, pitched clipping, overlapping keyed copies and front/back cursor save and restore. Single rounding differed from separate rounding in 311,496 channel comparisons.
- The [hardware fixture](../../tools/ue_wrapper/exclusive/stage_source_hal.py) matched 90 original synthetic frames, 4,423,680 color/depth samples and 276,480 edited words. The 63 correct cases passed. All 27 deliberate failures were detected, including a wrong half with the right count, hidden execution and an undeclared fully clipped draw.
- The [ordered vertex audit](../../tools/ue_wrapper/exclusive/stage_source_order.py) compared 96,768 bytes for 1,008 triangles through actual Device3 translation. Its 459 calls became 315 indexed submissions, with 144 joins and no observed splits. The bounded matcher passed 28,387 checks and has room for 10,922 triangles. Different owners with indistinguishable triangles are ambiguous and must remain unresolved.
- Inline and deferred matching each accepted 81 geometry streams, covering 414 calls, 288 draws and 918 triangles. They rejected the same nine undeclared calls. The inline checker had seen three returns at the mismatch and the deferred checker four. Both stopped after six corners. The reader checks both exact negative receipts. The independent source and execution tests still catch 18 other faulty frames that pass the geometry-only comparison.

## Recovered renderer checks

The [optional reference build](../../tools/ue_wrapper/exclusive/stage_source_recovered.py) verifies the approved source revision, extracts five matched functions during compilation and removes the private include afterward. The recovered list, selector, fan, texture and flush bodies run in an isolated 32-bit adapter. The test supplies synthetic quads, camera inputs, clipping outcomes, identities and state setters. Device calls on the 90-frame path use the real hidden translator. The separate CPU controls use simulated device outcomes. This is a functional comparison, not a running client or proof of its complete object layout.

Eleven branch controls included the second pass masking the first pass's failure, a failed texture bind, an absent texture, a rejected append counted early, reversal, threshold equality, clipping and a failed draw. The recovered run observed 495 list calls, 450 actual reported device returns and nine additional deliberate negative calls. Its 3,555 records matched the independent recipe exactly. Two runs produced identical producer records, native vertices, translated vertices and compressed image data.

All 90 color, depth and packed surface results matched the earlier control. The recovered code uses a different fan index layout, so the reader requires the correct index sequence for each producer, including the deliberate additional draw. It rejects substituting the earlier quad layout. The new 459 calls became 324 translated draws with 135 joins. All nine grouping changes occurred in the extra clipped-call cases, while the images remained identical.

The [text control](../../tools/ue_wrapper/exclusive/stage_source_ink.py) also compiled the recovered 555 and 565 writers and their table builder. Constants in both local images matched. All 24,576 table values and 24,576 clipped writes matched the independent integer calculation including guard regions and row padding. All 90 real 565 lock cycles matched the earlier hardware images. The nested lock was simulated. Fifteen equal packed values retained different underlying samples. At 720 sites, leaving a word alone, drawing opaque ink and blending at 128 diverged over the new background. All 2,211,840 depth samples were preserved.

## Texture and surface lifetimes

The [v69 control](../../tools/ue_wrapper/exclusive/stage_source.py) begins at device creation, before the first display. It matched 27 maps, including 14 buffer maps, two early opens and two late closes. All ten resources retired. The six displays included one deliberate bad route.

The [no-display texture test](../../tools/ue_wrapper/exclusive/stage_source_texture.py) replayed all 116 preparations in 23 bursts, including a peak of 83. Of 162 cases, 161 stayed identical. Skipping the update left 6,768 stale color samples on delayed reuse. A new generation under the same numeric IDs required 116 conversions and 464 primitives and restored all expected pixels. Depth stayed intact.

All 6,575 buffer maps closed. The SDK saw 1,678 creations but only 1,676 retirements. Independent destruction notifications owned by the fixture confirmed every release. The last two arrived 1.6887 and 1.7108 ms after SDK shutdown. An idle check reproduced late releases. This is a different observation from WORK-001's two unmatched **unmaps**. A destruction receipt cannot supply an unseen opening map.

## Cost and storage

The [matched 1080p experiment](../../tools/ue_wrapper/exclusive/stage_source_burst.py) alternates logging off and on over 672 synthetic frames per method. Each load has 80 measured pairs after warmup. All full recordings contained 1,409,776 source records with no reported losses. Each complete geometry comparison checked 201,012 calls over 336 observed frames. These are measured synthetic loads. They provide no guarantee for a live battle.

| Added median wall time, ms | 125 calls | 132 calls | 894 calls | 1,250 calls |
| --- | ---: | ---: | ---: | ---: |
| Compact labels only | −0.266 | 0.028 | 0.119 | 0.082 |
| Full geometry, nonwaiting map | 1.996 | 2.278 | 15.301 | 20.602 |
| GPU-local staging, one final copy | 1.867 | 2.156 | 14.329 | 19.818 |
| Rotating sample, incomplete | 0.353 | 0.916 | 0.518 | 0.638 |

At the highest load the compact record path added 0.377 ms of median CPU submission time, 1.019 ms at p95. The small negative elapsed measurement at low load is noise. The full geometry path added 0.813 ms in CPU submission but 19.468 ms at the existing packed-surface lock. Its median wall-time increase was 20.602 ms, p95 24.150 ms. An earlier trial measured 21.751 ms at the median. Nonwaiting access to the completed data did not prevent the preceding GPU copies from delaying that lock. The rotating sample covered every ordinal over repeated synthetic frames, but verified only 5,207 of 201,012 calls and zero complete frames. Do not use that sample as a pass condition.

The [bounded journal](../../tools/ue_wrapper/exclusive/source_channel.h) has 320 MiB of addressable records through paged views. The version 71 compact stream has separate logical, physical and post-exit archive limits. Version 70 and the compact reader agreed byte for byte after decoding. Stored raw/compact streams were 56,391,040 / 6,253,520 bytes before archive compression and 7,660,199 / 61,755 after. The synthetic inputs repeat heavily. Overflows, truncated records, wrong threads, secondary writers, stale versions and incomplete closure reject the trace.

The [storage test](../../tools/ue_wrapper/exclusive/source_budget.py) used every recorded indexed length with three **synthetic** regroupings. Save sizes in decimal MB were 16.77 / 43.68 / 74.96 under the raw scheme and 1.09 / 3.32 / 3.38 compact. All compact round trips matched. The larger raw cases exceeded the 32 MiB archive allowance. No real labels, surface operations or revision churn were inferred from this projection.

The prior recording reservation of 771,817,472 bytes plus 33,619,968 for this journal leaves 26,771,797 bytes under the 20 GB evidence cap at this checkpoint. That does not reserve room for any further streams. Check allocation again against both caps before staging a new control.

Two completed archive packages moved from `artifacts/player-replacement` to the corresponding `D:\Project\SFC Modernization\SFC-Modernize Engine\Archive\ExclusiveScene-20270102\player-replacement` directory. Both ZIPs and all 2,411 members were verified before removing their C-drive duplicates. Local indexes remain. Gross space freed for counted evidence was 61,417,869 bytes. Separate experiment builds and results also use space in the overall artifact budget.

| Package | Members | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| `run286/historical-performance-inputs.zip` | 1,525 | 39,530,726 | `3bc0b181bbb715735049401cac1f86e3ff7239be5069b3b0377fc9d0f2a0ad0b` |
| `run287/closed-fixture-inputs.zip` | 886 | 21,887,143 | `be426b0296409329f453ecc031bc3f02ea9155a7849439f24f9f67c45db1aee2` |

## Recheck without gameplay

The [read-only experiment review](../../tools/ue_wrapper/exclusive/review_source.py) pins the 14 fixture IDs, checks their local inputs and replays their results from the saved evidence. It does not run any saved executable. The [build script](../../tools/ue_wrapper/exclusive/build_source.ps1) keeps builds in ignored `artifacts/ue-exclusive/operations/source`. The optional recovered source controls require the matching private reference only to build. Do not put private source fragments, game binaries or captures into Git.

```powershell
$py = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$ex = 'tools/ue_wrapper/exclusive'
& $py -B "$ex/review_source.py"
& $py -B "$ex/source_budget.py"
& $py -B -m unittest discover -s tests -p 'test_exclusive_*.py'
& $py -B -m unittest discover -s tests -p 'test_engine_pairing*.py'
& $py -B -m unittest discover -s tests -p 'test_gameplay_mcp*.py'
```

The 185 exclusive, 239 pairing and 85 MCP checks passed in the Windows user session. The normal untimed calibration and existing passive capture preflights passed with SFC closed. All 593 protected files matched manifest `e88b593f23ae22b1e4be814f9270262d093763db050b82819f256ee638c6467c`. Render scale 200%, Adaptive interior AA, 8× Geometry AA and 16× anisotropic filtering remain unchanged. The 50 ms first-second and 33.33 ms steady deadlines still apply.

## Remaining producer gap

The existing [M1 staging path](../../tools/ue_wrapper/exclusive/stage_observation.py) observes the list entry. It cannot return the individual selection, accepted fan, effective texture, Device3 result or destination writer records required here. The old effect sample and the translated graphics journal each lack part of that chain. The recovered source tests supply controlled inputs and labels themselves. A repeat with the old launcher cannot recover missing fields.

1. Connect the separately qualified reader to the actual caller, pass, material result, post-clip range and device return. Retain unknowns. A request is not a successful bind, and the later cache value can hide a bind failure.
2. Verify the same surface generation from successful scene end through original text, panels, retained copies and the separate cursor. Validate resource generations and actual shader use. Capture opens before first display and retain observers through retirement.
3. Keep exact GPU copies on bounded correctness controls. Measure normal timing separately. Require independent complete execution evidence for any proposed omission. A rotating diagnostic sample never suffices. Recheck sizing, protected inputs and recovery before a live test.
4. Only then request one combined passive session with MCP, zoom, UI changes and mission turnover. Keep 3.1d, 3.2b, 3.3b, 4.1 and 4.2 open. No omission is authorized by this evidence.
