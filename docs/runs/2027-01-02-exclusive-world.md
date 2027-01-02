# Independent UE tactical world

## First input

OpenSpec [5.1a](../../openspec/changes/evaluate-exclusive-ue-tactical-rendering/tasks.md) moves the first slice of A before further native text or suppression testing. The [closed recording](2027-01-02-exclusive-contact-recovery.md) supplies real primary draws and views. This is an offline developer experiment on the engine pairing branch.

[world_replay.py](../../tools/ue_wrapper/exclusive/world_replay.py) verifies a frozen input set from CONTACT-001 run `20270102-061312-088521-in-game`. It uses the existing primary reader and exact dispatch poses rather than rebuilding a scene from the list of loaded ships. The scene clock supplies a view for frame zero and for the first pre-offer placement in mission two. All 6,736 views and 11,340 placements matched the four local revision bindings. A missing frame, incompatible revision or camera, duplicate owner in this narrow fixture, or unresolved piece cannot silently enter a render. The general formation contract still applies to fleet work.

Original gate packets and texture references decode through the existing source reader and definition publisher. KFF and FCA each produced the same content identity in both missions. Cross-check identities before reading results. The second mission uses owners 3 and 4 after retirement of 1 and 2 at frame 6006. Reuse the pinned December 31 130448 calibration. No original framebuffer, depth, silhouette, alternate camera feed or finished presentation enters the renderer. CONTACT-001 lacks the enhanced damage and light state and has no verified fragments. Do not infer pristine gameplay from the base material.

The initial offline fixture tests failed with the missing world adapter, then passed for startup, leaving and returning, changed draw order, retirement, rejected identities and missing inputs. The first 20 selected views prepared locally under `artifacts/ue-exclusive/world/first`. Raw captures, generated definitions, textures and private settings stay out of Git.

## First rendered scene

The first Shipping attempt accepted the KFF mesh but produced no image. The process exit code was zero. The next attempt recorded one eligible mesh and zero render-ready membership after 600 unconstrained ticks. The offline runner now lets deferred work progress on elapsed time while waiting for the first complete cohort, captures three complete passes and has a separate finite test timeout. An isolated repeat admitted the first ship in 88 ticks. This does not establish a shader or driver cause. [The runner](../../tools/ue_wrapper/exclusive/render_world.py) checks for explicit rejection, missing planes, short data and wrong receipts even after a clean exit. No player scheduling or deadline changed.

[The isolated Shipping host](../../tools/ue_wrapper/exclusive/stage_world.py) feeds [the existing registry and captures](../../tools/ue_wrapper/exclusive/WorldReplay.inl) an ordered series of real placements. Twenty 3840 × 2160 colour, linear depth and source-row index sets came back. [The offline output test](../../tests/ue_exclusive_world.cpp) passes these through the current depth and owner normalization, Adaptive, Geometry AA and depth-aware resolve on an empty 1920 × 1080 8-sample D3D11 target. Only the postprocess fixture uses a local reference member. The original scene sequence serves as its nonzero test tick, including for source frame zero. There is no live replacement, game framebuffer or dependency on the paired presenter.

The FCA was visible and lit at frame 1400 in `artifacts/ue-exclusive/world/first/resolve-1400.png`. Frame 2239 also demonstrated a real distinction between submitted and visible ships. KFF had 189 depth samples beyond the active rectangle in the oversized buffer. The final viewport correctly excluded it. The black outside the ships is a missing world layer. This establishes ship rendering only.

## Matched output checks for 5.1c

The fresh `trial-001` replay verified 20/20 views and 32 primary placements. It compared the actual linear depth and owner-row samples with bounds independently projected from each captured mesh, pose, view and projection. The 31 onscreen placements accounted for 1,733,725 active samples. The largest difference at a projected edge was 1.009 underlying pixels or less at 200%. One fully clipped owner accounted for the other 189 samples in the allocation and none in the display rectangle. All final images had lit pixels for each onscreen bounding box and no stray colour outside the viewport or the one-pixel padded boxes. This is a bounds and membership check for these separated objects. It does not prove individual triangle coverage, colour parity or mutual occlusion.

Check source frames 0 and 3 for initial arrival, 75 and 76 for exit, 331 for partial clipping, 1400 for approach, 1548 and 1549 for abrupt target change, 1618 and 2239 for return and reversed order, 2800 and 2940 for resized views, and 6006, 6197, 6199 and 6290 for the new mission. The two old owners retired before mission two. World readiness on the first view took 12 ticks on this repeat and 3 on each subsequent view. These sparse, repeated captures with blocking readback and separate output checks are unsuitable for FPS or deadline claims.

Run from the engine root in the documented Windows environment. Use a new trial number. These steps never start SFC.

```powershell
$ex = 'tools/ue_wrapper/exclusive'
& $py -I -B -m unittest discover -s tests -p test_exclusive_world.py
& $py -I -B "$ex/stage_world.py"
& "$ex/build_world_resolve.ps1"
& $py -I -B "$ex/render_world.py" trial-001 --ships-only
& $py -I -B -m unittest discover -s tests -p test_exclusive_scenery.py
& $py -I -B "$ex/world_scenery.py" "C:/Project/Blender SFC Mod Import Export/addon/io_scene_sfc_mod/mod_format.py"
& $py -I -B "$ex/render_world.py" trial-002
& $py -I -B "$ex/render_scenery.py" trial-002
& $py -I -B "$ex/render_world.py" trial-003 --matched-control
& $py -I -B "$ex/review_world.py" trial-002 trial-003
```

The existing private reader stage, Shipping content, built AA shader header, CONTACT-001 folder and calibrated reference are local prerequisites. Each successful trial preserves source identities, three compressed UE planes per view, full PNG output, and a final verified receipt under `artifacts/ue-exclusive/world`. Open `trial-002/review.html` locally. The viewer uses relative paths to the two verified runs and no external resources. The historical `trial-001/scenery-a` was a separate sky calibration. Use fresh trial numbers for new work. No native suppression claim.

## Environment motion and orientation

[Scenery audit](../../tools/ue_wrapper/exclusive/world_scenery.py) and [background render](../../tools/ue_wrapper/exclusive/render_scenery.py) for 5.2. The plain geometry reader rejected 89 of 103 scenery models. The existing break decoder agreed with the Blender reader on the 107 detail levels, all 849,696 corners and 793 referenced textures. There were 436,296 corners with upper bits set. Keep the upper word and index vertices with the low word for this route. No change to the production MOD reader.

The 411-model lookup matched each alternate first submission to one local geometry candidate using the recorded position fingerprint and counts. The counts alone cannot separate the skies. SPACE08 matched 6,010 times and SPACE23 matched 732 times. Six initialization draws fall outside the tactical set. Each of the 6,736 tactical frames had the recorded projection, viewport and camera rotation of the ship view with the translation cleared. The unlit UE pass used the recorded alternate view.

Trial 002 sampled 988,378 independent rays across 20 GPU views. Of these, 670,989 crossed a sky triangle and 53,452 had colour. There were 94 differences above one level, all explained by a neighbouring texel. Applying the existing bottom-origin convention once resolved the initial orientation discrepancy. Texture references came from the selected local model. Device texture lifetimes do not prove the source bitmap contents. Neither the untextured sky pass nor additional stars have a pixel reference here.

The D3D11 output check compared against the sky-free foreground and the isolated UE background at the same viewport. All 510,492 fully covered pixels stayed exact. All 34,648,629 empty pixels were within one level of the resolved sky. The 24,879 partially covered pixels agreed with the eight-sample coverage within 1.438 levels. Use the measured alpha when comparing. A single, apparently interior pixel on the FCA in the first check actually had six covered samples.

## Recorded missiles

[Source and placement](../../tools/ue_wrapper/exclusive/world_ordnance.py) and [comparison](../../tools/ue_wrapper/exclusive/review_world.py) for the opaque portion of 5.3. All 957 non-primary model submissions in the primary camera matched the missile mesh, observed pose and two device ranges in order. The 1,914 ranges referenced observed texture generations and upload attempts 173/171 then 172/170. Frame 5521 through 5535 had one missile and 5536 through 6006 had two. Owner slots 5 and 6 are local to the replay. Draw order cannot prove simulation identity or the life of a projectile across cuts.

Trial 002 produced 28 independent UE views. One of the 48 primary placements was correctly clipped. The 47 visible hulls accounted for 2,616,503 depth samples and 14 missile placements for 355 samples. The largest projected bound difference was 1.012 underlying pixels for hulls and 2.049 for missiles. These bounds checks alone cannot prove the resolved missiles were visible.

Trial 003 replayed the same 28 camera positions and primary placements with missiles removed. Depth and ID planes were byte-identical for each of the 20 non-missile views. All 14 missile boxes showed a final colour change on 5–18 pixels above one channel level with peak differences of 42–117. Outside padded boxes, 45 pixels changed above one level across four views, all inside ship bounds and at most six levels. The first, shorter 20-view run is an unsuitable control after adding intermediate poses. The final review used the full matched timeline. A local headless browser verified all 76 available layer combinations, the two-missile detail, full PNG dimensions, keyboard navigation and three widths.

This covers the opaque geometry and local diffuse and illumination candidates. Native sprite colour, trails, transparent effects, weapon timing, shield impacts, destruction and the native interface remain unverified. The results establish neither suppressibility nor the full A verdict.

## Calibrated damage control

[world_damage.py](../../tools/ue_wrapper/exclusive/world_damage.py) uses only the December 31 130448 run for this separate comparison. Its FCA owner 4 referenced the retained hull mesh from owner 2 and a layout specific to owner 4. Reconcile the packet identity, projection, prepared lookup and damage cards, eight source changes and actual applied tier before replay. The frame clock and offered sequence differ by 490 here. Match both. Never apply this damage timeline to CONTACT-001.

Run `& $py -I -B "$ex/world_damage.py" damage-003` with a fresh number after staging the renderer. The isolated offline host receives the recorded five words per owner. UE uses its normal material code, the saved 0.15 s transition and the calibrated strength of 5. The first experiment stalled because the harness waited for a settled material before the capture that advances it. The final proof discards captures during the transition. No changes to runtime timing. The test checks settled states and does not attempt to match the original fade frame by frame.

Both arms of `artifacts/ue-exclusive/world/damage-002` rendered the same six poses. The clean control changes only the damage scalar. The material receipts verified the expected atlas, rest root, weights and 27 texture hashes. Every depth and owner image matched. The pre-hit view at 3478 matched exactly. Frames 3479, 3550, 3673, 3800 and 3812 changed 181, 148, 171, 432 and 2,937 display pixels respectively by more than ten levels in at least one channel. Open `observed/frame-3812.png` and `clean/frame-3812.png` for the closest matched comparison. This recording contains the onset of light damage only. It cannot establish repair or a native destruction sequence.

## Recorded KFF breakup

[world_break.py](../../tools/ue_wrapper/exclusive/world_break.py) uses the closed WORK-001 recording from January 1 at 181415. Run `& $py -I -B "$ex/world_break.py" break-005` with a fresh number after staging the renderer and building the resolver. This is a separate battle. The local KFF breakup model, five indexed groups, position fingerprint, source ranges and submitted transforms accounted for 1,285 fragment draws in 257 consecutive views (4534–4790). Source order changed across frames. The replay associates each child with its own recorded epoch. The five groups contain 345, 138, 41, 28 and 28 triangles.

The first control failed in the private resolution helper. A high-bit child identity exceeded the asset table limit. Retain the full identity, use a separate compact asset index and keep the existing limit. After that fix the current resolver reproduced all 28 saved foreground pictures and 20 sky composites byte for byte in RGB.

The final control `world/break-004/results.json` includes the last intact view, seven full breakup views and seven views with the fourth piece isolated. All 237 samples of that piece in frame 4534 were behind nearer geometry. Two of 235 showed through in 4535 and two of 229 in 4540. At 4590 all 239 showed. No missing depth, displaced depth, ties or extra samples in these seven checks. The previous independent run gave the same occlusion counts. This checks physical visibility and correct pose, without a live delivery or timing claim. Use `frame-4533.png`, `frame-4534.png` and `frame-4590.png` for comparison.

The replay uses base BRK materials. The earlier recording lacks the damage data to prove a prepared final layout or identify the native overlay resources. It cannot establish explosion sprites, point lights or repair. No hit from a different battle was inserted.

## Destination-dependent text

[world_ink.py](../../tools/ue_wrapper/exclusive/world_ink.py) and [the x86 comparison](../../tests/ue_exclusive_world_ink.cpp) read 140 local BFT font files containing 35,452 entries. They compare the reusable CPU writer with the verified, temporary private reference compiled from the original OP routine range. The test never changes the decomp tree or saves local font payloads in source control. A controlled set of 35 clipped and overlapping operations exercises colour, shadows and real coverage in 555 and 565 on black, white, a pattern and five saved UE views. Run `& $py -I -B "$ex/world_ink.py" 'C:/Project/SFC2-decomp/op/unsorted/fn_00538000.cpp' trial-002 ink-002` with a fresh output number.

All 16 outputs in `world/ink-001/results.json` matched over 33,177,600 packed words, with no writes outside coverage. Comparing the text result with the original white destination missed 2,038 pixels in 555 and 2,083 in 565 that affected the black destination. A difference mask loses visible text on a new background. Retain original drawing operations and their ordering. The labels here are synthetic. CONTACT-001 cannot reconstruct the actual live text or prove where rejected glyphs landed. Keep native HUD and surface work intact.

## One combined world check

[CONTACT-003](../../tools/ue_wrapper/exclusive/observe_contact.py) is the next **single native skirmish** for 5.4c, 5.3 and 3.1d.3e.12. It replaces the request for a separate text-only run. CONTACT-001 already has camera, zoom, mission boundary and opaque mesh evidence. Its journal has zero usable glyph destinations and lacks the projected vertices of the grid and transparent effects. Recorded counts cannot reconstruct those pixels. Keep SFC drawing normally and run UE independently against the closed sample. This is private, local single-player testing.

Close SFC and the UE test application first. Use an elevated Command Prompt. Omit `--execute` for read-only preflight.

```bat
cd /d "C:\Project\SFC Modernization\SFC-Modernize Engine"
tools\ue_wrapper\exclusive\check_contact.cmd --world --execute
```

From another directory use `"C:\Project\SFC Modernization\SFC-Modernize Engine\tools\ue_wrapper\exclusive\check_contact.cmd" --world --execute`. Pick an FCA and a KFF if available. Leave grid and HUD on, keep a ship in view, exchange close-range fire for a shield hit if possible, open and close Fleet, pause briefly and resume. Exit normally and wait for cleanup. No mandatory kill, close zoom or second mission. No additional testing just for MCP. The existing read-only MCP camera and primary reader uses the closed recording. It has no access to the private glyph keys, no new game control and no server enrollment.

From the repository root, review the closed evidence in the documented Windows environment. Use the actual run directory name and a fresh output number. Retain recovery checks, private input pins and all rejections. Inspect the independent translated review even if a partial render succeeds.

```powershell
$ex = 'tools/ue_wrapper/exclusive'
& $py -I -B "$ex/review_contact.py" $runName
& $py -I -B "$ex/world_session.py" $runName sample-002
```

[Sampling](../../tools/ue_wrapper/exclusive/contact_world.h) uses existing callbacks and a private v74 journal. The v73 default and `--text` remain available. No player protocol change. For the first 288 eligible views take every twelfth, then every 96th up to 90 routine samples. Reserve room for the first shield, missile and pause submissions and the following eligible view of each. A trigger can coincide with an existing sample. At most 96 views, 1,024 glyphs and 2,048 expanded vertices per view, within the existing journal limits. A sample starting in the middle of a scene cannot recover preceding draws. If the original limit is reached, report missing data. CONTACT-001 first reached pause, shield and missile work at scenes 3,876, 5,571 and 5,977. Uniform sampling would have ended at 1,596. The x86 calendar control recovered all three late triggers and their following views.

[Command checks](../../tools/ue_wrapper/exclusive/world_commands.py) bind each shape to a consistent accepted family, device request, applied state and return. A successful submission alone says nothing about final visibility. Text requires matching pen, destination, map generation and ordered record. Keys can identify letters through the local fonts. Keep this private even though these extra records contain no game screenshots, raw strings, pointers or input events. Preserve unknown and clipped work.

[Offline composition](../../tools/ue_wrapper/exclusive/world_session.py) and [layer checks](../../tools/ue_wrapper/exclusive/world_layers.py) combine the independently rendered scene with grid and eligible bitmap operations. Use `& $py -I -B "$ex/world_session.py" control sample-003` with a new number for the synthetic operation control. The live-data reader selects up to eight distinct frames, preferring different effects and viewports. It excludes unqualified membership and breakup views. The check does not replay all HUD surfaces or reorder live draws. Textured triangles are compared with UE depth only. Do not infer a texture, a blend mode, a lifetime or the final pixels of an effect from that test.

### Offline results

- [x86 controls](../../tests/exclusive_contact_world.h) and [qualification](../../tools/ue_wrapper/exclusive/verify_contact.py) verified one two-point grid, six indexed shield vertices, twelve letters and six deliberately rejected destinations over two views. The independent graphics check matched all 18,432 pixels in six small hardware frames. In the separate synthetic cost control the median overhead was 1.014 ms and p95 was 1.369 ms across 64 pairs of 10,000 fans and 1,250 submissions. This is not an in-game cost measurement.
- `sample-001` applied controlled operations on actual UE views 1400, 1549 and 2800. Grid lines changed 2,687, 2,762 and 3,024 pixels without changing opaque foreground or coverage. Each view painted 34 of 35 test glyphs with one clipped or blank. The two depth extremes yielded equal foreground and hidden counts of 373,324, 66,865 and 48,252 respectively. No invented effect artwork. Actual game labels and transparency remain open.
- The receipt is `cde2998677a6aeb60c91ebcbc6a3620db006d49c1fa0d063767ef1569b29b26d` under `artifacts/ue-exclusive/operations/source/contact-003/receipts`. All 73 qualification tests passed. Broader discovery passed 241 exclusive and 85 MCP tests, including overlapping cases. The v73 receipt reopened and the original v72 recording passed both the translated and MCP reviews again. The 7,699 unlinked placement records remain separate. No new mission was run.

### Local storage

Kept `trial-002`, `trial-003`, `break-004`, `damage-002`, `ink-001` and `sample-001` locally. The earlier `first`, `trial-001`, `break-001` through `break-003` and `damage-001` experiments above are archived. Verified 423 superseded generated files (251,826,223 original bytes) by SHA-256 before retiring their local copies. Archive `D:\Project\SFC Modernization\SFC-Modernize Engine\Archive\ExclusiveScene-20270102\world-initial.zip` is 130,497,484 bytes, SHA-256 `f9f3fabe13e84b00466d2dcd3e21c718afa0ffb1afe7acfc737a72fb89bbf293`. The member index remains in `artifacts/ue-exclusive/world/receipts/initial-trials-archive.json`. Original gameplay captures and active builds remain in place.
