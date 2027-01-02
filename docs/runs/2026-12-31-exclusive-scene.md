# Exclusive tactical rendering proof

[Plan and decision criteria](../../openspec/changes/evaluate-exclusive-ue-tactical-rendering/design.md) · [Checklist](../../openspec/changes/evaluate-exclusive-ue-tactical-rendering/tasks.md)

## 1.1 Control before the first edit

The engine pairing checkout was at `315142f813dc76c56774878b6b403bf7ec0d5af7` with 17 modified paths, 167 untracked and nothing staged. A private manifest in `artifacts/ue-exclusive/control/inventory.json` records the status, toolchain, 73 pairing files in place and the SHA-256 of each entry in `overlay.zip`. Its 2,889 entries include 181 changed project files, local receipts, profile and preparation metadata. The unrelated attachment, root result and Windows audit remain untouched. Read back and compared every archived entry with the source and manifest. Overlay SHA-256 is `1353257a05ad1b4d300a5783ca3917883e3d96773182946ddafdccdcf7910e70`.

Recovery uses the identified Git tree plus the verified overlay in an isolated checkout if needed. The existing binary, cook, prepared data, settings and test copy remain in place. Verify against `engine-pairing/native-control.json` (SHA-256 `e88b593f23ae22b1e4be814f9270262d093763db050b82819f256ee638c6467c`) and the local inventory before reuse. Never unpack over new work or replace game-saved player names. A fresh install from Git alone cannot reproduce this control.

The experiment owns only `artifacts/ue-exclusive` for trial output. Archived 187 inactive files from the prior rollback sets for ue34, ue38 and ue42–45 to the project archive on D: under `ExclusiveScene-20261231`. Verified every SHA-256 before removing its C: copy. Archive manifest SHA-256 is `96d7c251753394e2fc8960aa9a3d128e4119d41ca33014ae7b234a9f04283cd8`. Reclaimed 2,249,362,558 bytes. Immediately afterward the aggregate had 2,852,134,450 bytes free and the UE evidence allowance had 812,440,169 free. Reserve 570,425,344 bytes for launcher checks. No archive is a runtime dependency.

The protected control check passed for 593 files. Untimed calibration, paired B and transfer52 BRK fleet (30 layouts) passed read-only preflight. No game started. The machine has UE 5.8.4 CL 58902052, RTX 4070 Ti with 12,282 MiB on driver 621.01, primary 1920 × 1080 at 60 Hz. Keep the calibrated profile, 200% scale, Adaptive interior AA, 8× Geometry AA and 16× anisotropic filtering.

### Consumers to retain

| Candidate | Live callers and evidence | Disposition |
|---|---|---|
| Anchor-bound ship snapshots | `m1_component.cpp` and `m1_live_scene.h` publish through `multi_scene_wire.h`. `SFCLiveSource.cpp` consumes them in the existing UE registry. The simulator, source channel tests and return fixtures also read them. | Keep the current wire for the launcher, simulator and rollback. Use a separate trial record. |
| Per-owner reply and timed gate | `SFCRegistryMode.cpp` calls `SFCGameOutput.cpp`. `return_addon.cpp` includes `d3d9_game_receiver.h`, which uses `gate_wait.h`. | Preserve normal replacement, its receipt and mission timing. Bypass only in an isolated world trial. |
| Cross-engine depth and ship composite | The D3D9 receiver uses `ship_replacement_compositor.h`. Spatial, triangle, placement, bloom and native effects probes exercise it. | Still needed by the current renderer and regression tools. |
| Alternate native image and final image exchange | `tests/paired_gate_split.cpp` and the 5.1 replay fixtures test the alternate image. `paired_final.h` and the paired presenter carry the completed image for control, menus and recovery. | Keep the independent 5.1 tests and all presentation consumers. No removal or change of defaults. |

## 1.2 Frozen fixtures and limits

Private `artifacts/ue-exclusive/control/references.json` hashes 58 inputs and identifies five earlier December screenshots solely for context. SHA-256 `fc29a554f1dc50da1c2475b0619c8157c41ac654aa23fd96d709268f18d7dec2`. The six December 31 captures contain 24,333 pose records, **zero** with an empty owner list. A missing record cannot settle whether the view was empty. Owner presence does not establish visibility.

- [Calibrated direct replacement](2026-12-31-zoom-baseline.md), 130448. Rechecked the original gate and pose logs. Use the opening two-owner poses at 40 and 1932, switches 65/66 and 1964/1965, retirement at 1453, the four-owner fleet at 3479 with light damage, approach 3815 and the entire 3861–3902 sustained maximum zoom interval. Keep both full mission windows, first offer through last, and first five seconds separately. The last 42 frames are misses and give camera inputs only. The earlier direct renderer rearmed correctly in mission two. This remains to be proven in the new pathway.
- [Paired controls](2026-12-30-engine-pairing.md), 073416 and 073621. [UI observations](2026-12-31-native-layers.md), 152125, 175925 and 194617. Use these to compare order, transition, pause and viewport changes. Keep the translated 151107 reference fixture separate from gameplay. No recording establishes the complete set of surface writes or native execution on hidden targets.
- The calibrated direct build and poses are the visual reference inputs. No matching captured gameplay colour buffer exists here. Require successful insertions or separately labelled direct-build renders at identical pose, damage, viewport, lighting and capture stage before grading images. Keep the 5.1 [comparison rules](../../openspec/changes/evaluate-ue-engine-pairing/design.md#visual-references-for-phase-51). No fallback frame, screenshot from another angle or timing result is a visual pass.
- The [existing simulator](../../tools/ue_wrapper/bridge_simulator.py) verifies three October 23 FCA inputs by hash. Its 1571–1800 filter returns **42** sampled rows (last 1797). Treat intervening movement, extra owners, concealment, visibility decisions, asset readiness, empty and resize transitions as synthetic. Do not infer visibility from registry membership.
- Offline replay requires exact identity, event order, camera and viewport words, revisions, counts and resource associations. Zero stale, hidden, duplicated, partial or mixed deliveries. Match live events by observed action and first corresponding source frame, never by a nearest-frame guess. A missing causal link stays unverified. Keep 50 ms from source start in the first second from first qualified offer, then 33,333 µs. No extension for empty views, pause, resize, missing assets or retries. Report unique deliveries, rejections and missing data separately. Match load, display and fleet, separate instrumented work from timing, and report median, p95, p99 and worst case where samples exist.

## 1.3 Reproduced legacy failure

Built [the x86 test](../../tests/exclusive_scene_legacy.cpp) with VS 18, C++20, /W4 /WX and /Brepro. It drives the actual `multi_scene::Source` into a local protocol 4 mapping and calls the UE `sfc_source_view::snapshot` reader. Two ships on frame 1 published. The empty moving camera at 2 and resized empty view at 3 both dropped. The reader still reported latest frame 1 in both cases and for the intentionally missing 4. Only owner 1 returned at 5. A forced, checksummed empty packet at 6 was rejected. Continuity failed as intended (exit 1). The explicit `--expect-anchor-gap` control passed (exit 0).

The ship and BRK wrappers call `LiveScene::updatePersistent`, which samples once per frame, iterates the tracked registry and requires a prepared anchor to wake the consumer. [Source::publish](../../tools/d3d9_proof/multi_scene_wire.h) obtains frame and sequence from that selected owner. [PollScene](../../src/ue_wrapper/Plugins/SFCBridge/Source/SFCBridgeRuntime/Private/SFCLiveSource.cpp) reads the camera from row zero. Deleting one validation would leave both the time and camera undefined. The fixture omits owner 2 explicitly. It cannot establish that live SFC reports concealment.

## 2.1 Optional contract

[Producer and operation accounting](../D3D9_INTERFACE_CONTROL.md#optional-tactical-scene-observation-december-31) and [UE observation v1](../contracts/UE_SOURCE.md#exclusive-scene-observation-v1) define a bounded camera and visible-owner subset. Operation, environment and effect evidence is still required separately for suppression. Strict OpenSpec validation and whitespace checks passed. No released contract version changed.

## 2.2 Passive source and packaged replay

**The old packet loses the camera when its last ship disappears.** The separate SXS1 proof carries a camera with no owners. The [native review](#native-camera-and-visibility-review) verified the camera during ship submissions. The [one-ship check](#one-ship-is-the-live-camera-minimum) passed in native play. Empty scenes passed in the simulator. Complete owner accounting remains open. No native world work was turned off. The original 5.1 and DxWrapper efforts remain independent.

### What the existing game captures establish

[Outer event audit](../../tools/ue_wrapper/exclusive/boundaries.py) verified two original M0 captures by digest. The first has 4,000 complete cycles and the second 3,190. Each ran outer scene begin at depth zero, scene end at depth one, engine presentation at depth zero and surface presentation, in that order. All 28,760 events matched the expected callers and the same thread and graphics context within each run. Neither trace contains the camera or visibility decisions. A presentation may corroborate a scene, never create one.

The separate [reference review](../../tools/ue_wrapper/exclusive/review_observation.py) projected every recorded model origin in the six frozen December controls. Of 24,333 poses, 7,197 include a registered centre outside the projected view or behind the camera. All samples still include at least one centre inside. Projected centres cannot determine pixel visibility, partial hull intersections, cloak or an empty view.

### What passed offline

- [Native diagnostic](../../tools/ue_wrapper/exclusive/native_observation.h) and [independent Python reader](../../tools/ue_wrapper/exclusive/observation.py). Version 61 is a private field recorder, separate from the SXS1 semantic wire. It records an independent sequence before the old owner gate arms. It samples the manager at begin, first and last proposed views, first unbound submission, qualified primary submissions and scene close. It checks outer depth, caller, thread and device continuity. A proposed view still needs confirmation after installation. The 32,768 rows hold up to 32 owner IDs and stage masks each. Maximum mapping is 42,467,392 bytes. Drops, abandoned starts, orphan ends, overflow, camera changes and mixed contexts are reported. No image capture, shared texture edits or suppression.
- [Synthetic x86 process](../../tests/exclusive_observation.cpp). Eleven begins yielded ten sealed rows and one abandoned interval. Wrong depth, torn camera, foreign thread and saturation were identified separately. Two callbacks could share a clock tick. The reader preserves ordinal order and declines ambiguous pose joins. Offers require a unique match strictly inside the interval and the same source frame.
- [Staged component test](../../tests/exclusive_component.cpp). Eight intervals through the actual recorder dispatch, including a pre-gate frame, a device change, two ships, two camera moves without a primary submission, a resize and one return. The last two no-draw intervals still contained an owner visit. No suppression, second frame-clock increment or game process was involved. The validity of a new camera or owner decision in the game remains a separate test.
- [x86 packet fixture](../../tests/exclusive_scene.cpp), [independent decoder](../../tools/ue_wrapper/exclusive/verify_replay.py) and [packaged consumer](../../tools/ue_wrapper/exclusive/PassiveReplay.cpp). UE 5.8.4 Shipping, isolated diagnostic with NullRHI. Exact agreement on 86 cases, including 42 recorded FCA transform samples. 48 visible, three explicitly empty, one absent, 34 rejected. The integrated callback replay then carried the last four synthetic intervals across the same boundary. Two visible and two empty scenes matched the recorded matrices and viewports. With the independent scripted visibility evidence withheld, all four became uncertain. These are **94 packet checks**, including invalid inputs, with no GPU, image-quality, suppression or live-performance claim.
- Private receipts under `artifacts/ue-exclusive`. UE reader `24a9c271144c9cc3a5f3ce20fd56ffe44b6e24135428075c9be45f98fc5d1f33`. Observer `df83a185f1caa02c454c024bb22866911936b7527f5137e8590e117649a50692`. Replay hashes `12c5087729ef8ca463115e2ca6bf95f07ade3856ca343a471bebfae6d4dcbf19` and `291cc5d731b36aa2a70af75304e756fd88213633a73170bc85e22b10e169fadd`. The Shipping compilation reported the inherited C4701 warning in SFCSceneData.cpp. The isolated replay used the existing production decoding types without modifying the normal module.
- The qualified native-light component remains at its original path and digest. The [staged variant](../../tools/ue_wrapper/exclusive/stage_observation.py) is specific to the approved copied client. It reuses the same opt-in recorder, verified startup, native presentation and restoration. Its listener cannot be selected by normal play. Twenty Python tests passed, including the normal controller configuration writer and failure cleanup. Existing x64 source mapping and ABI clients passed. The protected 593-file baseline and the untimed, B, 30-layout fleet and new passive preflights passed. No desktop input or gameplay was used.

### Reproduce offline

Run from the active repository with the project Windows Python interpreter. These checks use private Windows mappings accessible from the same account. The separate Shipping replay package must have its own qualifying receipt. If it needs rebuilding, use [stage_replay.py](../../tools/ue_wrapper/exclusive/stage_replay.py) before the packaged steps. Keep the normal launcher installed.

```powershell
$py = Join-Path $HOME '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$proof = 'tools/ue_wrapper/exclusive'
& "$proof/build_fixture.ps1"
& "$proof/build_observation.ps1"
& $py -B "$proof/verify_observation.py" --qualify
& $py -B "$proof/verify_replay.py" --packaged
& $py -B "$proof/verify_replay.py" --callbacks --packaged
& $py -B "$proof/boundaries.py"
& $py -B "$proof/review_observation.py" --references
& "$proof/check.cmd"
```

### Required camera observation

Use [check.cmd](../../tools/ue_wrapper/exclusive/check.cmd) with no arguments for read-only preflight. Only the explicit `--execute` argument in an elevated Command Prompt starts the test copy. Expect native SFC alone. Use one short FCA versus Klingon skirmish, preferably with both on screen initially. Orbit and zoom to change which ship is in frame. Keep one ship on screen, move the camera until the other leaves and bring it back. Hide and restore the HUD while following one ship. Switch targets if convenient. The simulator covers zero ships. Pause and resume. Exit normally within two minutes of entering combat or at the two beeps. No second mission or destruction required for this narrow check.

Use `review_observation.py <timestamp-in-game>` with the printed run folder name only. First check the original layer review, native exit, hashes, proxy restoration and image timing. Then review `outer-scenes.json`, its bounded binary rows and pose associations. The outer status remains independent of the original layer result. Review partial data with `observation.py <timestamp-in-game>` only as a diagnostic. Check the first divergence, including unarmed starts, repeated views, different cameras at close, changed contexts, secondary-only draws, unbound geometry and offscreen or missing owners. A quiet interval is never automatic proof of an empty visible set. This is a 2.2 measurement, **not** the full 4.1 operation audit. No suppression until identity, visibility and recovery meet the plan.

### Native camera and visibility review

**December 31 local, EXCLUSIVE-SCENE-001.** Run `20270101-030404-379139-in-game` used SFC's original renderer and the passive recorder. No Unreal process, ship replacement, input forwarding or native draw suppression was part of this trial. The earlier packaged UE checks were offline. The [independent audit](../../tools/ue_wrapper/exclusive/review_observation.py) returned `SCENE_REVIEW_REQUIRED`, the expected request for interpretation. The game exited normally before controller removal. The controller then exited, the proxy was restored, the launcher and original settings matched, and the separate control check verified 593 protected files.

| What we checked | What the trace establishes |
| --- | --- |
| Outer scene | 6,461 complete observations, no drops, order gaps, observer faults, abandoned begins or orphan ends. All 845 excluded records had legacy frame zero. Ordinals 842–844 had an identity view and no ship. Ordinal 845 already had a primary submission, one scene before legacy frame 1. Preserve the independent ordinal. |
| Camera | Across frames 1–5,615 (93.56 s), the installed view, projection and viewport at both outer boundaries equalled the primary ship camera every time. 3,150 view changes, 176 viewport changes and 80 viewport configurations. No disagreement between ships. All 5,612 available pose cameras matched. |
| Camera selection | The first proposed camera never matched. An unassigned draw on every ship frame used the same rotation and projection with translation zeroed. Keep its purpose unclassified. The last proposed sample differed in projection on 1,050 frames. Use the installed camera at begin and check it at close. |
| Actual ship submissions | 5,263 single-ship and 352 two-ship frames. The submitted set changed 34 times. One display boundary separated each adjacent pair through frame 5,615. Timing corroborates order only. |
| Startup | Both owners were visited on frames 1–2 but only owner 1 drew. Both drew from frame 3. Legacy poses were absent on frames 1, 2 and 4, and the FCA was absent in nine available packets on frames 3 and 5–12. Its first pose was frame 13, about 165 ms after its first numbered submission. Missing data must remain distinguishable from an empty view. |

**Why the rosters disagreed.** Only 342 of 5,612 pose lists equalled the ship submissions. In 5,261 the roster kept a second ship. Its recorded origin was behind the camera 4,423 times and beyond a side of the view 838 times. Its transform even changed in 4,645 of those 5,261 observations. The other nine differences were the startup omissions above. Membership, updates and drawing are separate signals.

**Offline geometry check.** Decode the two captured assets with [the existing mesh reader](../../src/assets/mesh_decode.py), check owner, capture thread and revision, then transform each model's indexed points by the recorded model, outer view and projection matrices. For each ship with a pose, test its vertices against the six homogeneous clip planes. Check [front-facing triangles](../../tools/ue_wrapper/pairing/review_ship_spans.py) using the recorded normals. Compare the result to the primary bit for that owner in the same sealed scene, without filling holes in the pose stream.

| Captured model | Submitted, with a whole front-facing triangle inside | Omitted, all geometry outside one plane |
| --- | ---: | ---: |
| KFF, owner 1 | 785 | 4,827 |
| FCA, owner 2 | 5,169 | 434 |
| Total | 5,954 | 5,261 |

All 11,215 comparable ship observations agreed. On frames 479, 747 and 813 the KFF origin was past the left or right edge, yet clipping its front-facing triangles left projected spans about 6.4, 8.9 and 7.0 pixels wide. A centre-only rule would wrongly discard it. Local bounding boxes also agreed on this sample. Neither test establishes actual lit pixels, occlusion, cloak state or an exhaustive owner list. Retain SFC's explicit decisions.

### One ship is the live camera minimum

The player confirmed that ordinary SFC camera controls keep at least one ship in view. Use two ships → one → two for the manual check. This is a constraint on what to ask the player to do. Keep the zero-owner case as a required simulator check. Do not assume that a particular ship will always be present, that its asset is ready, or that every packet has a usable first owner.

Rechecked the recorded outer scenes, primary owner bits and the independently matched pose data. Both passages below have consecutive scene and frame identities, the same device generation and both registered poses throughout. The FCA remained in the draw list. The KFF dropped out, then returned exactly once on each return frame.

| Both drawn | FCA alone | Both drawn again | Camera changes within the FCA-only interval |
| ---: | ---: | ---: | ---: |
| 249 | 250–441 | 442 | 97 |
| 479 | 480–746 | 747 | 230 |

Across all 5,263 one-ship frames there were 3,018 view changes and 176 viewport changes between adjacent frames with the same sole ship. Those intervals covered all 80 viewport configurations. No resize occurred within the two specific departure and return passages. The run also switched directly between the FCA and KFF as the sole drawn ship 28 times. The installed camera matched through all of them.

Separately, re-decoding the two saved x86 streams reproduced all 86 and 8 corresponding packaged UE reader results. The standalone sequence distinguished two moving empty frames, including a resize, from a missing interval and then accepted one returning ship. The callback sequence produced counts 2 → 0 → 0 → 1, and rejected all four when explicit visibility evidence was withheld. These are synthetic transitions. Frame 5,616 of the gameplay trial followed a 10.05 s gap and roster retirement. It supplies no live empty-camera evidence.

**Disposition.** Task 2.2 passes for the independent boundary, passive capture and replay. For 2.3, resolve the early FCA pose omissions and prove when the owner list is complete before suppression. Check the unassigned draw separately. No repeat camera trial is needed. In the later plain-background experiment, zero executed native world draws is a separate measurement from how many ships the simulation says are visible.

Recheck with the project interpreter and `tools/ue_wrapper/exclusive/review_observation.py 20270101-030404-379139-in-game`. The command verifies the run, timestamps and observer. The geometry cross-check above is a separate offline analysis. Private inputs remain in the run folder. Outer SHA-256 `99f066600c4a44228437b8ef520de9b121e1e3151a62a11f603b914da812a2da`, poses `baf69d1ddabb63725a9a21a5883087e0349c5e1732f770a55d071788871872a8`.

## 2.3 Negative controls — live transitions pending

The packaged controls reject mismatched session, process, generation and frame, partial and incompatible records, duplicate owners, unknown visibility, invalid transforms, expired submissions and stale assets. The missing asset case first exposed acceptance of a late retry. The corrected reader consumes the request once, including failed requests. A new frame may recover. Full 256-owner capacity passed, 257 was rejected. Pause and device changes did not renew startup. A simulated second mission restarted grace with no prior-owner reuse. Original presentation and the camera with ships now have native evidence. Live device loss, second mission and visibility completeness remain unverified. Keep 2.3 open.

## 2.3 Startup draw and asset readiness

**December 31 local.** One short passive gameplay trial is needed. [The original camera run](#native-camera-and-visibility-review) recorded outer scenes, meshes and the reader's prepared poses. It did not save the full roster when the bridge sent it. Comparing that first run to a later, identical scenario is useful for understanding the mechanism. It cannot recover individual records that were never written.

### What the existing evidence resolves

[The startup reviewer](../../tools/ue_wrapper/exclusive/review_startup.py) reruns the original layer, settings, recovery and scene checks. It verifies mesh data and references with the existing decoder, joins the session thread, owner, revision and frame, and compares all 16 transform coefficients after native affine expansion. The saved meshes were present at each ship's first primary draw.

| Ship | First scene / frame | Mesh origin | First prepared pose | Gap to the first matching offer |
|---|---|---|---|---|
| KFF, owner 1 | 845 / 0, before the old frame clock | (300, 200, 0) | 3, exact matrix | 50.96–53.06 ms |
| FCA, owner 2 | 848 / 3 | (−300, 200, 0) | 13, exact matrix | 151.27–164.81 ms |

Version 61 timed the scene's first primary callback and its close. The table bounds the gap using these two timestamps. The older pose trace has no sample at all for pre-clock scene 845 or frames 1, 2 and 4. On frames 3 and 5–12 it contains a KFF but no FCA. The first recorded offer is sequence 1 on frame 3 and the next is sequence 3 on frame 5. Those intervals cannot establish asset loading times, the missing pose on frame 4, or how the renderer would have presented the ships. Do not interpolate.

There are three separate opportunities for disagreement.

1. [The continuous source](../../tools/m1_component/m1_live_scene.h) builds its roster only on the first eligible update in each numbered frame. A later primary can register a ship after that list was sent. Publication also requires an anchor. A registered owner can stay present offscreen.
2. [The v3 reader](../../src/transport/multi_scene.py) examines the latest sealed frame. Several source updates can arrive between reads.
3. [The UE source reader](../../src/rendering/ue/source_reader.py) puts a validated pose awaiting its asset in preparation metadata. [The older trace](../../tools/ue_wrapper/zoom_timing.py) records only prepared instances. A later match cannot establish exactly which of these cases applied to an earlier frame.

### What changed for the next test

[EXCLUSIVE-SCENE-002](../../tools/ue_wrapper/exclusive/observe_scene.py) uses the same callbacks as 001 and the existing copied-game procedure. No extra interception points, renderer, presentation change, driver adjustment or asset wait. The original v61 files, receipts and first packaged comparisons are retained. Version 62 adds a bounded [draw journal](../../tools/ue_wrapper/exclusive/native_draws.h) to the private mapping. It preserves the 1,296-byte outer rows. Up to 196,608 entries of 128 bytes plus two counters bring the map to 67,633,224 bytes. This is independent of the v3 and SXS1 layouts. Scope matching data stays inside the recorder. The saved entries carry no game pointers or images.

- For each wrapper, check its native outcome. Record the ship's model transform twice at primary submission and retain a stable value apart from any asset completion. Require the current model, list, thread, owner and related identity for a revision. Zero revision stays unresolved.
- Record the first roster update boundary, its retained owner transforms, whether an offer was actually sent, and the anchor's exact frame, sequence, checksum and timestamp. A draw after that boundary with no roster entry is separately counted. The ordering alone cannot establish why the entry was absent.
- Keep at most 8,192 current pending identity records in the private reader. [Post-exit analysis](../../tools/ue_wrapper/exclusive/draw_visibility.py) joins the exact offer to prepared and pending owners, checks camera and matrix agreement, and reports unsampled offers and unexplained omissions separately. An unstamped, partial, overloaded or contradictory trace cannot pass. No stale transforms are reused.
- The unbound route is a candidate for the [previously observed alternate Model0 path](../m1/evidence/M1-C01-RT-006-20261013-wrapper.md). Require its known return, class, thread, manager, caller, polygon count, list and mode together. The match identifies a call path only. It says nothing about whether the draw contributes sky, other world content or UI. Unresolved calls and scope faults stay visible. Wrappers measure submissions. GPU execution, occlusion and cloak decisions still require separate evidence.

### Verification

- **36 Python checks** including the real v3 reader, a late definition, a skipped intermediate offer, rejected reappearance, pending metadata, stale, duplicate, invalid, truncated and saturated samples, independent closure and the controller configuration. The x86 recorder exercised ten sealed intervals and one abandoned start. Its separate callback fixture included a known alternate and a deliberately wrong count. Existing 64-bit read-only source clients passed.
- **94 packaged UE comparisons** with the isolated Shipping reader, offscreen with NullRHI. The 86-case suite includes 42 saved FCA samples. The eight callback cases include a two-ship draw with the second ship absent from the first roster, two empty views and a one-ship return while the registry retains both. All three submitted transforms passed through the x86 packet and returned the expected UE matrix hashes. Four repeated intervals with visibility withheld remained uncertain. Visibility labels, catalog IDs and clocks were synthetic. This did not render gameplay or measure GPU cost.
- Rebuilding the fixture reproduced the exact packaged input. The native consumer rejected a partial record, missing close, invalid owner and doubled journal. Baseline SHA-256 `e88b593f23ae22b1e4be814f9270262d093763db050b82819f256ee638c6467c` matched all 593 protected files. The normal untimed, paired B, transfer52 30-layout fleet and passive preflights passed. No changes to calibration, shader quality, startup grace, steady deadline or the inspector.
- Receipt `879e6e6e7ae4a54b101e34c95dd1343f09201b6f5225fb307dabc71892a5d8db`, passive component SHA-256 `c33bf74585a0ae09560fc51454d98fe166c791d18302252ed543f440ff30af59`. The first 86-case replay hash is unchanged. The new callback replay SHA-256 is `215e680b3a585b4b7dae5cc1e58ec8ab4bd7757d236cf324531536752a9e5e48`. Its private files are under `artifacts/ue-exclusive/input/draws/<receipt>/`. Use [the offline commands](#reproduce-offline) for a new qualification. See the [subsequent live 002 review](#23-native-startup-result).

### Required startup observation

Completed with 002. The launcher now runs [the model test](#required-model-observation). The following instructions are historical.

From an elevated Command Prompt run `"C:\Project\SFC Modernization\SFC-Modernize Engine\tools\ue_wrapper\exclusive\check.cmd" --execute`. Expect **original SFC only**. In one short FCA versus Klingon skirmish, leave the opening view alone for five seconds. Show both, take one out of view and bring it back while keeping the other in view. Pause, resume and exit normally within two minutes. No need for an empty view, destruction or a second mission in this capture.

Use the pinned interpreter with `tools/ue_wrapper/exclusive/review_startup.py <timestamp-in-game>`. Compare with `20270101-030404-379139-in-game`. Inspect `opening_draws` in scene, frame, owner, revision and state order. Check every submission's identity, the first mesh transform, the availability of all later poses, any additional or missing scopes, and all unbound calls. Check both the bootstrap and numbered frames. Recheck the protected baseline. An identified alternate is still outside the ship set. Keep 2.3 open until traversal completeness is supported. Keep native drawing intact. Live device loss and second-mission behavior remain separate verification items.

## 2.3 Native startup result

Reviewed `20270101-035759-414747-in-game` (EXCLUSIVE-SCENE-002, December 31 local). Original SFC drew the game. Neither UE nor a replacement ran. The original client, proxy, startup files and launcher checks passed after normal exit. The controller reported exit 8 because SFC exited before controlled removal. No controller remained. This establishes recovery after process exit only.

### What the bridge knew at startup

The [startup reviewer](../../tools/ue_wrapper/exclusive/review_startup.py) matches the native primary callback after mesh export, first staged roster, actual publication and prepared reader row for each owner and revision. Both initial transforms matched their saved meshes and first prepared poses exactly.

| Hull | First draw | First list | First offer with this hull | First offer seen ready | Draw to first offer | Additional wait |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| KFF | Pre-clock 0 | 1 | 8 | 8 | 140.960 ms | 0 ms |
| FCA | 3 | 4 | 8 | 14 | 91.861 ms | 100.996 ms |

- The FCA drew after the sole roster update on frame 3. Its matrix was already available. Frames 4–7 held both ships. The first seven numbered lists were staged without publication. The recorder does not identify the exact reason the first offer waited until 8.
- Every offer on frames 8–13 included owner 2, revision 2 as waiting. Frame 14 included its first prepared pose. The 192.857 ms interval is measured from the native callback to the source timestamp of the first offer observed ready. It includes frame boundaries and waiting. It is neither a GPU timing nor a measurement of texture decoding alone.
- All 8,073 published snapshots were sampled. Every primary had a valid current transform and revision. Of 14,448 submissions, 14,446 had a matching staged transform and the remaining two were the pre-clock KFF and the frame 3 FCA. No duplicate primary, mismatched pose, stale revision or unexplained roster omission. The older run's missed frame 4 remains unmeasured.
- Use the current native submission and its revision for scene membership. Keep readiness and the offscreen registry separate. Never promote a previous transform or invent an empty frame to cover missing data.

### Camera and display accounting

8,646 sealed outer records with no dropped, abandoned, orphaned or faulted rows. Ship scenes ran from outer 565 through 8,645 inclusive. The pre-clock draw and all 8,080 numbered ship frames had the same camera at entry, primary draw and exit. All sampled offers matched. The last no-ship record after a ten-second gap remains a retirement observation.

The original paired review expected one display per scene. [Independent delivery review](../../tools/ue_wrapper/exclusive/review_delivery.py) matches the scene boundary to the same thread, offer, paired transfer and post-effect timestamps. All 8,081 ship scenes matched separate displays. Between these, 18 additional displays appeared across 16 gaps near frames 7,766–7,786 and 7,863–7,884. Each contained a single unindexed draw with stage 1, flags 66 and no paired transfer. Keep their original ordinals. The exact intervening pattern is required. Unexpected operations, overlapping intervals, missing or repeated scene numbers and changed device generations fail. Existing paired controls are unchanged.

The linked post-effect intervals measured 16.648 ms median, 18.543 ms p95, 20.029 ms p99 and 48.572 ms maximum. These intervals span any intervening displays. The 26 primary displays with flags 14 include target changes and a missing depth binding during some operations. Retain them and the intervening displays for 3.1. No graphics deadline, GPU execution or output quality conclusion follows.

[Indexed hull review](../../tools/ue_wrapper/exclusive/review_geometry.py) now repeats the 11,215 earlier comparisons and checks the current direct poses plus staged owners outside the draw set. The new run covers 16,159 comparisons.

| Hull | Submitted with a complete front triangle in view | Submitted outside | Omitted completely outside |
| --- | ---: | ---: | ---: |
| KFF | 7,140 | 0 | 941 |
| FCA | 7,305 | 3 | 770 |

On 2,167, 2,206 and 2,535 the nearest FCA vertex was 5.250, 10.381 and 2.043 pixels beyond the right edge. The first was on entry and the other two on departure. An origin-centred sphere enclosing all the points covers these exceptions but also predicts a KFF submission on 1,381 that SFC omitted. Keep the original decisions. No observed in-view omission among available poses. This check cannot prove that every entity was captured or that a submitted triangle survived rendering.

### Additional models

The known alternate path was the first wrapper on all 8,081 ship scenes, once each, plus three preceding scenes. Its first-set camera retained the exact rotation, projection and viewport and removed translation on every ship scene. A distant background would behave this way. Its semantic role remains unconfirmed.

In addition, 3,564 unassigned draws occupied 2,311 frames. All carried outcome 3, no alternate match, and a rejected visual plus unknown model in the same scene. These facts alone do not establish a per-object association.

| Numbered frames | Seconds from first numbered scene | Additional draws per scene |
| --- | --- | --- |
| 4,772–5,529 | 79.52–92.13 | 1 → 2 → 3 → 2 → 1. Three for 503 frames from 4,961–5,463. |
| 6,132–7,488 | 102.18–124.78 | 1 |
| 7,885–8,080 | 131.67–134.91 | 1 until the last combat frame |

The player recalled drones and a mine during the first group, then a shuttle and possibly a mine. Treat this as context. Neither filenames nor individual extra poses were saved in 002. The only saved ship meshes are KFF and FCA. Do not infer a count of unique entities from calls.

Outer SHA-256 `22e40fb55177a9a96e2f369554fbb455cd0b1b7aed740d98fee26083935a886d`, owner draws `fb3159cabb91cc860b88ac6ecd664d8ec7054d6fe4f33c9358c1439957ac444e`. Recheck both run IDs with the project Python and `tools/ue_wrapper/exclusive/review_startup.py`. Keep the raw runs private.

## Required model observation

**OpenSpec 2.3 remains open.** Run EXCLUSIVE-SCENE-003 for the additional models. This changes the evidence we collect. The camera and startup tests do not need repeating.

From an elevated Command Prompt run `"C:\Project\SFC Modernization\SFC-Modernize Engine\tools\ue_wrapper\exclusive\check.cmd" --execute`. Without the flag it only checks readiness. Expect the original SFC display. Use one short skirmish with the same matchup. Try to show drones, a mine and a shuttle separately for a few seconds, then together if practical. Normal exit. No destruction, forced camera sequence or second mission required for this question.

[Private model samples](../../tools/ue_wrapper/exclusive/native_models.h) keep v61 scenes and the v62 journal intact. Version 63 adds up to 32,768 records of 168 bytes and two counters. Total mapping 73,138,256 bytes. Only the isolated developer recorder uses it. It observes existing callbacks without altering admission, presentation or roster updates.

- Compare both historical visual routes from [October](../m1/evidence/M1-C01-RT-007-20261013-private-copy.md), other unowned visuals and the existing alternate independently. Require an uninterrupted current visual, validated Model0 lacking a ship owner, matching manager, mode, caller, count and polygon list. Clear the candidate at every boundary and consume once.
- Export a lowercase model basename only if the source link and bounded visual filename agree at model selection and dispatch. Never export directories or addresses. An unnamed draw stays in the totals. Stable transform reads and camera equality are separate checks. A model name cannot prove a gameplay type, lifetime, or permission to suppress a draw.
- [Post-exit review](../../tools/ue_wrapper/exclusive/review_models.py) requires one supplementary sample per unbound wrapper with matching scene, frame, ordinal and tick. Review the first 64 contiguous intervals of model multiplicities, the total interval count and all unmatched, unnamed or differing-view submissions. Preserve all raw rows. Check against player observations. Keep shared visuals, alternate passes and uncertain operations distinct. The older `unknown_calls` count stays available for comparison.
- Recheck the live folder using `review_startup.py <timestamp-in-game>` and the baseline pins. If any actor is missing or unclear, keep the visibility check open. Do not suppress anything. Live mission reset and device loss are independent outstanding checks.

### Offline qualification for 003

The [offline commands](#reproduce-offline) passed 50 Python tests, the x86 sample and callback cases, both x64 transport checks and all 94 packaged UE reader cases with graphics disabled. The separate model fixture distinguished three simultaneous submissions, two different positions using the same visual and both October paths. A closed scope, changed visual, broken source link, changed name and wrong polygon count all stayed unnamed. The saved-file and timing tests reject partial, duplicate and cross-frame data. The x86 replay regenerated the exact UE input and rejected four damaged journals. Neither gameplay nor GPU image rendering ran in this qualification.

All 593 baseline files matched. Normal untimed, paired B, 30-layout fleet and passive launchers passed read-only preflight. Active build in `artifacts/ue-exclusive/observer-models`. Receipt `77ba602732c09669a924cc94736bdc742960f77a24990c0bfdfd45abd7000fb7`, passive component SHA-256 `e3a10e220496dde054aa87b4a4c107ece79dbc222d1d5a3a06275aab19080b23`. The 86-case and eight-case replay hashes remain unchanged. The native graphics component, 5.1 controls, DxWrapper, player, inspector, stored calibration and timing limits are unchanged.

## 2.3 Fleet engagement result

**Native SFC only, partial visibility evidence.** EXCLUSIVE-SCENE-003 run `20270101-042844-416964-in-game` lasted 126.44 seconds in combat. The saved manifest, recorder receipt, game PID, mesh capture thread, layer route and presentation clock agree. Startup verified and restored. The game exited normally before the controller could unload the observer (controller exit 8, no process left running). The copied and accepted settings checks passed. SFC supplied the displayed images throughout. UE was closed.

### What survived

- 11,226 outer scenes and 11,229 recorded display routes. Combat spans scene numbers 3,639–11,225 and display ordinals 3,640–11,226. All 7,587 consecutive combat scenes, including the pre-clock scene, had the same installed camera at start, primary draw and end within each scene. It changed across 7,401 successive pairs. There was one stable device epoch. All retained pose cameras agreed with their own scene. These checks are independent of owner-list completeness.
- 243,064 wrapper calls including 199,610 primary, 2,635 secondary and 40,819 unbound. Peak primary count was 65 over frames 3,214–3,265. At least 47,286 primary submissions repeated an owner already drawn in the same scene, counting only the 6,798 scenes with complete ID lists. The peak of 29 unbound calls per frame ran from 5,037 through 5,358. None of these counts establishes how many drones, mines or shuttles were present.
- 62 distinct owner IDs retained. 59 had a primary submission. Owners 31, 50 and 52 appeared only at the visit stage in the saved lists. Owner 60 appeared only in frame 7,041 (117.35 s), a complete row with 23 primary owners and 51 primary draws. Owner 59 captured an ICL in the same frame. [Live capture](../../tools/m1_component/m1_live_scene.h) admits one new mesh attempt per frame. This is consistent with a lost opportunity for 60. The missing journal prevents confirmation of call order or the object's type. No mesh substitution.
- All 58 captured mesh and reference pairs decoded, with 18 distinct model basenames. LPFT ×12, RFT ×10, KFT ×6, FFT/HFT/IFT ×4 each, LDD ×3, FCV/KCA/KCL/ICL ×2 each, and one each of FCA, HCV, ICV, HCL, HDD, RFA and RLN. The FCA first drew at 3, captured at 8 and first appeared on the ready list at 26. The retained timestamps bound the delay from first submission to that ready offer at 394–405 ms. This measures the passive preparation path.
- Native display intervals averaged **59.99 FPS** across 7,586 intervals. Median 16.65 ms, p95 18.46, p99 19.85, worst 37.67. Only frames 4 and 113 exceeded 33.33 ms (37.67 and 37.23). The 163 intervals ending in a frame with at least 50 primary draws had p95 19.15 ms and a maximum of 20.72 ms. These are post-effect presentation intervals. They do not establish GPU execution time, UE deadlines or replacement performance.

### Why visibility stays open

| Stream | First known loss or bound | Effect |
| --- | --- | --- |
| Per-scene identity list | 32 slots, first full at frame 547 (9.13 s) | 789 incomplete lists in 547–1,011, 3,188–3,373 and 4,822–4,959. Camera and total call counters survived. |
| Prepared poses | 8 MiB, last saved frame 3,081 (51.37 s) | 3,076 packets with 108,720 instances saved. 4,505 packets dropped. The 53 pending samples had no drops. |
| Draw journal | 196,608 records, exceeded by frame 5,544 at the latest | Wrappers and closes alone require 254,290 entries, before staged owners. Post-exit validation rejected the saturated journal after opening its output. Zero bytes survived. |
| Supplementary models | 32,768 samples, exceeded by frame 6,324 | The old save routine stopped at the draw error. Even the model prefix was lost when the private channel closed. |

The unmodified run is 37,462,297 bytes. Recheck the original layer and timing summaries using the retained offer ticks, then use [the outer reader](../../tools/ue_wrapper/exclusive/observation.py) on `outer-scenes.bin`. For each primary row use the first route ending at or after scene finish. Verify begin, first route operation, primary, finish and resolve order within that presentation interval. Exclude every capacity fault from owner-set comparisons. The strict joined review must continue to reject 003. No invented journal, labels, empty frames or actor IDs.

| File | SHA-256 |
| --- | --- |
| outer-scenes.bin | `e9953af5558f4a4afcd0c1a1453cd0169eb1299128c6c529c1d36234ea9e694b` |
| zoom-poses.bin | `1248cc896bcad307544f1559ff8a463ee8233a8aca0ef11510d7dd850d7e1654` |
| layer-route.bin | `19e89023c2373494d00010635a6867ed2210cdb5576fb7c3fea6b344e3799402` |
| image-timing.bin | `62e021040b9c332a6920a7163483a201fcc6e41fbfe5d5782265f5521e6d6ffd` |

## Fleet recorder and next test

**EXCLUSIVE-SCENE-004** stays on the same copied SFC client and callbacks. The [private recorder](../../tools/ue_wrapper/exclusive/native_observation.h) now follows the existing 256-owner budget. It retains repeated primary ordinals and distinguishes an occupied capture slot from an explicit capture failure for a matched identity with no revision. Other missing revisions remain unknown. Production mesh pacing, SFC drawing, the packaged scene protocol, 5.1, DxWrapper, appearance and 50 ms startup / 33.33 ms steady deadlines stay unchanged.

- Up to 32,768 scenes, 2,097,152 draw, registry and close records, 262,144 extra model samples and 64 MiB of prepared poses. The independent pagefile-backed mapping reserves 394.5625 MiB. The [x86 writer](../../tools/ue_wrapper/exclusive/native_storage.h) maps at most 17.375 MiB of current blocks plus the header. A failed or full stream seals its prefix. It never wraps or replaces a record.
- [After exit](../../tools/ue_wrapper/exclusive/fleet_storage.py) save independent lossless streams. Check the lengths, digests, session binding and counters before the cross-stream joins. Recording adds at most 64 MiB of compressed payload and 64 MiB of pose bytes to the existing 544 MiB reservation. No gameplay compression. A missing or corrupted stream, lost records or ambiguous identities cannot qualify visibility. A partial read is diagnostic only.
- [Offline fleet stress](../../tests/exclusive_fleet.cpp) exercised 11,226 scenes including 7,600 active scenes, 494,000 primary submissions, 7,600 repeated primaries, 471,200 staged rows, 45,623 additional samples, 15,200 validated synthetic filenames and 1,022,049 events in total. Each active scene intentionally included two unowned model selections and two missing mesh revisions. The reader distinguished all 7,600 occupied-slot cases and all 7,600 simulated failures. One scene reached 256 distinct IDs. An independent overflow test preserved the previous block and the next stream. A separate 62-owner pose test kept 7,587 of 7,587 packets, up from 1,805 with the old allowance.
- The [offline commands](#reproduce-offline) passed 57 Python tests, the x86 sampler, callback and fleet cases, both x64 transport checks and 94 packaged UE reader cases with graphics disabled. The callback replay remained byte-exact and rejected four corrupt journals. The first two recorded runs still matched their 11,215 and 16,159 geometry comparisons. The 593-file control, normal, paired B, 30-layout fleet and passive preflights all passed. Active trial `artifacts/ue-exclusive/observer-fleet`, receipt `b3245b23b441a7b82de2a4bffe7fb2833deed9afedf08f477afaaa1045400f0c`, observer SHA-256 `72eaf2e40152703057fdc88849c9674f6170ed2c3437ceb7218cde9d070ee961`.
- **Live check required.** Run `tools\ue_wrapper\exclusive\check.cmd --execute` from an elevated Command Prompt. Repeat one similar mixed fleet battle for roughly two minutes. Include drones, a mine or a shuttle if convenient. Exit SFC normally. Allow the post-exit check to finish. Run `review_startup.py <timestamp-in-game>` with project Python. Require complete streams and compare the actual named and unnamed submissions, repeated owners, current transforms, missing revisions, display and recovery. Live device loss and mission reset remain separate checks. Keep OpenSpec 2.3 open and do not suppress native draws.

## 2.3a Fleet recording and visibility

The [fleet recorder](#fleet-recorder-and-next-test) ran on the copied game as EXCLUSIVE-SCENE-004. Run `20270101-050325-518376-in-game` used SFC for all drawing. The player used the overhead view. They remember the Romulans fighting the ISC on the far side of the map and do not identify the destroyed ships. The timing below measures native display, with no UE gameplay or suppression.

| Measurement | Native evidence |
| --- | --- |
| Recording | 13,031 outer scenes, 1,152,185 events, no dropped, abandoned or orphaned rows, no sequence gaps |
| Display | 8,269 linked scenes including one before the numbered clock. 8,268 numbered scenes, 8,264 matching pose samples, 65 intervening displays in 60 intervals |
| Numbered scene cadence | 58.81 FPS, 16.7005 ms median, 19.4305 ms p95, 23.2459 ms p99, 49.8801 ms worst. Ten intervals over 33.33 ms |
| Owners | 80 visited, 75 submitted. Five visited only. 75 mesh captures across 18 model names |
| Journal | 571,074 primary submissions, 3,702 secondary submissions, 37,499 other draws, 526,879 roster rows and 13,031 seals |
| Storage | 194,019,248 uncompressed stream bytes preserved in 22,129,083 compressed bytes. 39,431,496 pose bytes |
| Exit | Normal. Controller exit 8 after target exit, no controller left running. No separate live unload demonstrated. Original game files and launcher settings matched |

The earlier [003 battle](#23-fleet-engagement-result) averaged 59.99 FPS. These are different battles. The difference does not isolate recorder cost. Five primary calls preceded the numbered clock. A trailing owner retirement is not an empty camera view. The camera and display join is independent of whether the older reader admitted a ship.

### Formation and visibility findings

The high point was **180 primary submissions for 72 owners** at frame 1,950. Grouping by outer scene and owner yields 219,768 groups. Every repeated group had distinct model translations. A renderer using one position per owner would lose 351,306 submissions. These are observations accumulated across frames, not that many distinct fighters.

| Draws per group | Group observations |
| --- | ---: |
| 1 | 100,134 |
| 2 | 1,208 |
| 3 | 5,180 |
| 4 | 113,246 |

Across 36 repeated owners, the 119,563 groups with a current asset were HFT, KFT, IFT or FFT. Another 71 repeated groups had no current asset. Owner 8 began with four distinct positions on frame 4 and first had a fully replayable scene on frame 10. Three appeared at 3,747, two at 3,756 and one at 3,931. This proves multiplicity and changes in the number drawn. It cannot assign persistent identities, a combat loss or a damage state to individual members. Of 350,992 pose differences against the staged owner, 350,985 occurred inside repeated groups. The seven singleton differences were X/Y movement on KCV and KCA, at most 0.064385 source units. Use the submitted transform.

The mesh check accounted for 878,673 comparisons. Of those, 561,777 were submitted in view, 7,975 submitted outside, 693 submitted uncertain, 629 submitted without a current revision, 306,855 omitted outside, one omitted uncertain and **743 omitted in view**. All 743 were RCA owner 28, visited without a model submission. Its roster coordinates changed. Intervals were 1,921–2,383, 5,037–5,116, 5,118–5,142, 5,386–5,559 and 6,058. Another RCA drew normally. No evidence establishes cloak, destruction or sensor status. A camera test or roster entry alone would incorrectly expose this ship.

There were no failed captures. Four submissions lacked a revision before the clock, and 625 encountered an occupied capture slot. The older pose feed also recorded 804 draws after sealing, 111 waiting for assets and 69 outside the sampled offers. The one-per-frame capture policy remains unchanged. The new observation can compare a pending geometry signature with a later mesh, without backdating readiness.

### Which other draws were in the picture

- 14,361 unowned draws had a matched visual and source named `xmn.mod`, with eight stationary positions. A further 92 named `xwp.mod` used three stationary positions. The latter name alone cannot distinguish a waypoint, weapon or other role.
- 8,272 alternate calls selected 134 polygons and a different camera. The library contains 24 space backgrounds with that count. No geometry fingerprint was recorded by 004.
- The other 14,774 submissions formed 7,387 adjacent equal-pose and equal-count pairs. At frame 5,730 five pairs began exactly at the last KCA owner 55 transform from frame 5,729. The sizes 32, 40, 70, 225 and 327 match all five KCA break ranges. They leave and return separately. These account for 7,036 pairs. The 351 pairs at 77 polygons on frames 6,877–7,227 fit a range on both RFT and GCX. Neither the matching counts nor the nearby battle prove parentage. An overlay must never become a second physical fragment.

Reproduce with `tools/ue_wrapper/exclusive/review_startup.py 20270101-050325-518376-in-game`. Local reports are under `artifacts/ue-exclusive/fleet-review/20270101-050325-518376-in-game/`. Keep all local game data out of Git.

## 2.3b Formation replay

The original x86 SXS1 reader correctly returned `duplicate` for two different owner 8 positions. Preserve that rule. The [SXI1 producer](../../tools/scene_bridge/passive_instance_source.h) and [reader](../../src/transport/passive_instances.h) separate unique owners from their ordered primary submissions. The isolated [packaged reader](../../tools/ue_wrapper/exclusive/PassiveReplay.cpp) puts each pose in its own UE snapshot instance with the original owner, revision and source ordinal. Secondary draws, roster-only entries, unowned calls and the five pre-clock primaries are excluded by design. A submission is not permission to suppress an original draw.

The input came from 004. The supervisor, single mission, revision catalog and per-scene envelope are synthetic. The original camera, model transforms, order, scene ticks and first offer are retained. Close markers stand in for unpublished offers. The existing 50 ms first second and 33.33 ms steady limits still apply. These tests establish data fidelity and rejection behavior. They do not measure live GPU performance, preparation readiness or image quality.

| Offline comparison | Result |
| --- | --- |
| 32-bit producer and reference reader | All 8,268 numbered scenes. 571,069 primary positions, 219,763 owner definitions |
| Isolated UE 5.8.4 Shipping reader, graphics disabled | 8,206 complete scenes. 567,386 individual owner, revision, ordinal and matrix comparisons matched the independent decoder along with the camera and viewport |
| Missing assets | 62 scenes with 625 unresolved revisions withheld in full, including 3,683 positions. Both readers rejected them. This does not establish render readiness of the remaining assets |
| Coverage | Peak of 180 submissions, both sides of formation changes, last frame and the full stream. 24 bounded UE batches with a one-frame overlap, 8,291 comparisons including repeats. Continuous x86 replay throughout |
| Controls | Original 94 packaged checks plus nine new rejection cases covering checksum, missing count, invalid slot, ordered identity, late delivery, overflow, wrong version, duplicate ordinal and stale retry |

The [verifier](../../tools/ue_wrapper/exclusive/verify_instances.py) compares every decoded primary tuple byte for byte on x86. It independently decodes the original float matrices to check UE double-matrix hashes. Run it with `20270101-050325-518376-in-game --full` for the whole comparison or `--packaged` for the 31-scene sample. The separately packaged sample matched 1,675 positions. See `instances-full.json` for per-batch hashes. Complete ordered record SHA-256 `96fc406c91608ebcadde57aa1b12e642e6263ac8cab939a7583c259b90061e84`. The isolated Shipping receipt is `a1eceda9157aff5a375900554f54b598968906def034912202d3fbd4ec0e5ad1`. These files never enter the player launcher.

## 2.3c Model and breakup trial

The next live question is which native model and pass produced the 14,774 unlabelled submissions and 8,272 alternate submissions in 004. The earlier log did not record the required associations. Use **EXCLUSIVE-SCENE-005** on the test copy only. It retains the 004 capacities, the three bounded streams, the independent presentation record and the original native clock. SFC still handles all drawing. No UE window is expected.

- Existing breakup callbacks feed an independent observer registry. Validate parent, child epoch, current indexed model, cumulative piece range, manager and primary or secondary list. Pair the overlay only on matching identity, range, adjacent ordinal, frame and actual pose. A reused address starts a new epoch. Do not retire the original ship, register a live fragment or change a dispatch. All production replacement, rendering and break switches remain off.
- On the alternate camera path, require the same model, polygon count and list at selection and submission. Save a bounded position fingerprint. Use the same method on a primary awaiting a revision, without changing the actual capture schedule. Read finite point data twice in 1,024-vertex chunks. Changing data or an unsupported source stays unresolved. The indexed path retains the pre-existing BRK layout limits. Raw assets and addresses never enter the extra evidence fields.
- [The offline lookup](../../tools/ue_wrapper/exclusive/review_origins.py) scanned 411 local model files, including eight above the initial 8,192-vertex trial size. All 75 retained ship position streams matched. The library contained 369 distinct position/count keys, 339 with one candidate. All 32 space background keys were individually unique. The KCA, GCX and RFT breakup ranges each resolved uniquely in their offline fixtures. An equal vertex stream cannot distinguish materials or prove execution on the GPU. Preserve all matches. Use the observed parent and epoch independently of the local names.
- Version 65 reuses the unused field of an alternate or indexed model observation. The prior 168-byte stride is unchanged. A negative storage test caught an older hardcoded version check. The reader now validates the outer stream against its manifest and rejects mismatches in both directions. Legacy 001 and 002 geometry counts remained 11,215 and 16,159. The 004 replay still matches. Preserve partial 003 separately.
- Offline qualification passed 62 Python tests, 1,022,049 synthetic events, the x86 callback simulation and 94 original packaged cases (86 protocol plus 8 callback). The simulator checked two complete breakup pairs with different lifetimes at a reused address, eight invalid or stale fragment calls, one valid alternate and one count mismatch. Invalid ranges, changed points and partial writes cannot supply provenance. The 593 protected files, normal, paired B, 30-layout BRK and passive preflights passed. Control SHA-256 `e88b593f23ae22b1e4be814f9270262d093763db050b82819f256ee638c6467c`. No player settings, graphics, quality or deadlines changed.
- The private 005 recorder is under `artifacts/ue-exclusive/observer-origins`. Receipt `621bc8b3cf4bea264f147130ef65b4902e378dff71996648f53ce92f72767e83`, observer SHA-256 `6dfb6e367f812c90f86b9ff94e640ebc3364e2a28601a4d64f627932abfbb33c`. The earlier 004 build and receipt remain separate. Isolated rollback files are under `artifacts/ue-exclusive/prior/` by prior receipt.
- The evidence allowance lacked 56,328,197 bytes for the next trial. Archived only the two October `closed-fixture-support*.zip` bundles from `artifacts/player-replacement/run220` under `D:\Project\SFC Modernization\SFC-Modernize Engine\Archive\ExclusiveScene-20270101\player-replacement\run220`. Verified both ZIPs and SHA-256 copies against their source and the saved manifest, then removed the two redundant C: copies. Recovered 172,728,653 bytes. No runtime reference to the archive is needed.

### Next live check

Run `tools\ue_wrapper\exclusive\check.cmd --execute` from an elevated Command Prompt. Use one mixed battle in overhead view for about two minutes. Keep a ship in view as it breaks up, ideally for several seconds afterward. Fighters are useful. No need to count, identify or follow every object. Exit SFC normally and let the recorder finish. Use the project Python with `tools/ue_wrapper/exclusive/review_origins.py <timestamp-in-game>` and `review_startup.py <timestamp-in-game>`. Reconcile evidence loss, pending geometry, parent and child lifetimes, both passes, alternate view, asset ambiguity, display and recovery. No old fingerprint can be retroactively assigned. Keep 2.3c and 2.3 open until confirmed. Live device loss and a second mission remain separate. No suppression test yet.

## 2.3c Fleet result and fragment identities

Native recording `20270101-054951-183832-in-game` ran EXCLUSIVE-SCENE-005 with the receipt above. It passed the [provenance check](../../tools/ue_wrapper/exclusive/review_origins.py). All 142,037 submissions outside the normal ship path have a direct source in **this** recording. Keep 004's 77-polygon piece unassigned. A similar piece in a later mission cannot identify an earlier one.

| Evidence | Finding |
| --- | --- |
| Capture | 12,721 outer scenes, 1,459,936 owner events and 142,037 additional model calls. No lost, abandoned or orphaned records, sequence gaps or reported read failures. Three streams compressed from 250,016,480 to 30,366,751 bytes. |
| Native display | 8,696 linked ship scenes including one before the numbered clock. Every numbered scene had its installed camera and matching display. All 8,689 sampled poses matched the camera. Six missing samples did not erase the direct draws. |
| Battle timing | 8,695 intervals at 59.90 FPS. Median 16.6427 ms, p95 18.8459 ms, p99 20.3901 ms and maximum 27.3387 ms. No extra presents inside the interval. These timings belong to SFC. |
| Ordinary ships | 816,032 primary submissions. Each of the 33,110 second passes followed a primary under the same owner. The 71 owner IDs included four without an exported mesh. All 67 exported meshes matched at least one position signature in the local model index. |
| Additional visuals | 45,411 `xmn.mod`, 22,845 `missile.mod` and 150 `fms.mod` calls on the main camera. The 5,690 scenes carrying flag value 130 in the original ship checks were exactly the scenes with these separately linked visuals. Keep the original exclusions. |
| Alternate view | 8,699 calls, all first in their scene, matched one local mesh, `space/SPACE13.MOD` LOD 0. This includes three calls before the first ship scene. Geometry does not establish the texture state, final pixels or complete environment behaviour. |
| Debris | 32,466 indexed draws paired with 32,466 overlays. Every pair shared its scene, adjacent order, manager, child lifetime, piece range and transform. All 33 observed child identities matched one break model and range apiece. |
| Exit | Normal game exit. The controller reported 8 as the target had already exited. No controller remained. Proxy restored, original critical files and launcher settings verified. Live removal from a running game remains a separate check. |

### Breakups in order

The recorder linked each fragment by the observed creation and draw callbacks. Each of the 33 pieces first appeared on the frame immediately after its parent last submitted an intact model. Times are measured from the first ship scene. Counts include appearances across frames.

| Parent ID | Intact model | First frame | Seconds | Pieces observed / declared | Draw pairs |
| ---: | --- | ---: | ---: | ---: | ---: |
| 59 | RFT | 5,793 | 96.81 | 3 / 3 | 4,398 |
| 51 | LPFT | 7,165 | 119.68 | 4 / 4 | 6,124 |
| 52 | LPFT | 7,236 | 120.86 | 4 / 4 | 5,840 |
| 43 | LPFT | 7,303 | 121.98 | 4 / 4 | 5,572 |
| 14 | HCV | 7,838 | 130.89 | 6 / 6 | 5,148 |
| 45 | LPFT | 8,026 | 134.02 | 4 / 4 | 2,680 |
| 46 | LPFT | 8,171 | 136.44 | 4 / 4 | 2,100 |
| 44 | LPFT | 8,545 | 142.67 | 4 / 4 | 604 |

The 77-polygon RFT piece stopped drawing after 6,176 and returned at 6,483. Its two siblings stopped after 6,147 and returned at 6,496 with the same child epochs. Preserve each identity independently across gaps and draw only the current submissions. All six HCV pieces had the same rotation as the last intact pose. Position differed by at most 0.00001526 source units. Exact pose equality would have missed the parent. An overlay is never a second physical piece.

### Readiness and visibility

The 498 primary calls without current revisions included four before the numbered clock and 494 while the capture slot was occupied. There were no capture failures. The new signature matched a later mesh for the same owner on 438 calls. The other 60 covered three four-member IFT groups (IDs 27, 28 and 30 on frames 82–85) and one ICV (ID 29 on frames 82–93). Each geometry had a single match among 411 local files, with no skipped files. Their short-lived owners never exported their own meshes. A local match is not proof of available materials, readiness or shared identity. Keep these calls unresolved for rendering.

The geometric comparison covered 847,002 submissions and omissions. Of 30,970 roster-only observations, 21,616 were outside the view and 9,354 had front-facing geometry inside it. The latter were KCL 4 (761), KCL 41 (1,283) and RLN 42 (7,310). Use actual submissions. The capture does not establish cloak, sensor state or any other simulation reason. A roster-based renderer could reveal hidden ships.

The separate x86 and headless UE Shipping replay matched all 8,695 numbered primary outcomes. The high point was 151 positions from 65 owners at frame 529. Among 816,027 positions, 812,472 matched on 8,646 complete frames. Both readers withheld 49 incomplete frames containing 494 pending and 3,061 otherwise available positions. All occurred by frame 528 (8.83 seconds). No missed revision coincided with a breakup. Whole-frame rejection is an offline completeness check only. Production still needs independent handling of unready content. The primary replay excludes additional models and does not test drawing fragments in UE.

Local evidence is under `artifacts/ue-exclusive/fleet-review/20270101-054951-183832-in-game/`. See `startup.json`, `origins-reviewed.json` and `instances-full.json`. The 25 overlapping UE batches and nine negative cases passed. Ordered packet SHA-256 `e8cc3fcb63396368051cb3b68839df5e298a233844cd41675b2a654b2ebd742b`. Neither source identification nor the replay authorizes suppression.

## 2.3d Two missions in one session

The previous battle proved the fragment links. The next question is whether the recorder can follow SFC from one battle through the menus into another without carrying the first roster forward. A pause, zoom change, empty view or long gap alone must never count as a new mission.

### Historical replay

[verify_turnover.py](../../tools/ue_wrapper/exclusive/verify_turnover.py) replayed the following three older recordings through the isolated x86 producer and the packaged UE Shipping reader with graphics disabled. Each stream used its observed camera, poses, owner epochs, frame numbers, publication sequence, offer times and roster retirement. Only the previously admitted poses were available. Mission labels, the fixed device ID and the request schedule are synthetic. These captures lack the independent outer scene and display records required for this check.

| Recording | Retired at frame | First intact frames | Gap between poses | Poses | Positions | Poses in first second | UE batches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Native B `20261231-073416-134253-in-game` | 2,497 | 8 and 2,647 | 12.891 s | 4,819 | 9,630 | 61 and 61 | 14 |
| Native B `20261231-073621-616628-in-game` | 1,904 | 8 and 2,456 | 19.582 s | 4,378 | 8,252 | 60 and 60 | 13 |
| Enhanced `20261231-130448-440498-in-game` | 1,453 | 17 and 1,928 | 18.313 s | 3,563 | 9,365 | 33 and 37 | 11 |

The independent x86 and packaged reviews agreed on all 12,760 recorded poses and 27,247 positions. The producer ran continuously for each recording. Adjacent UE batches overlap by one frame so each transition reaches a single reader. Each recording also passed 12 synthetic timing and identity checks. A 40 ms sample qualified at the first offer and at 999 ms, then missed at exactly one second. Replacing the start timestamp after a pause or a device change failed. The second mission earned a fresh first second. Old missions and devices failed, then the next valid sample passed. Evidence lives under `artifacts/ue-exclusive/turnover/`. Reproduce with `tools/ue_wrapper/exclusive/verify_turnover.py --packaged 20261231-073416-134253-in-game 20261231-073621-616628-in-game 20261231-130448-440498-in-game` using the project Python.

### Acceptance and next recording

- [review_turnover.py](../../tools/ue_wrapper/exclusive/review_turnover.py) requires retirement, a clean interval with no owners, distinct displays in between and fresh intact epochs. Each fragment must have a preceding primary draw in that same mission. A later draw cannot qualify an earlier fragment, even within one scene. Keep device changes separate from evidence of device loss.
- [verify_instances.py](../../tools/ue_wrapper/exclusive/verify_instances.py) preserves game frame numbers and outer sequence IDs over the menu. Use the first sealed publication for each mission as the replay anchor. A close marker cannot start grace. Verify the producer's absolute deadline on every packet. These are offline checks. The enhanced game's live reset, GPU timing, device loss and safe removal still need their own evidence.
- The complete one-battle regression in `instances-timing.json` reproduced the 005 packet hash, all batch hashes, primary outcomes and negative controls above. There were three scenes before the first offer, 61 in the first second and 8,631 steady scenes. No gameplay clock or presentation behaviour changed.
- The two-mission selector uses the same v65 observer DLL. New qualification receipt `11978c9f21ca6219cbc282ecacb357b0a04428cd6416069f44f1aafdd12c0b24`. The original 005 receipt remains available. All 77 offline tests passed, including the compressed two-mission round trip. The 1,022,049-event stress fixture also passed. The protected baseline matched all 593 files. Read-only checks passed for calibration, native B, BRK and both passive modes.

From an elevated Command Prompt run `tools\ue_wrapper\exclusive\check.cmd --two-missions --execute` once in the project. The game draws normally. Use the same FCA and Klingon in two small skirmishes. Play about 20 seconds each. Pause and resume in the first, then Forfeit back to the menu. Start the second without closing SFC, orbit, exit normally and let recording finish. Finish within the 150-second observation window including menus, or exit at the two beeps. No destruction, forced reset or desktop switching is required.

Run `review_origins.py <run>`, `review_startup.py <run>` and `verify_instances.py <run> --full` from the exclusive tools with the project Python. Reconcile both display intervals, the intervening menu, fresh owners, deadline anchors, draw order and recovery. Keep 2.3d and 2.3 open pending the appropriate evidence. The live game still draws all original content.
