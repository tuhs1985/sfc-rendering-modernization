# One recorded skirmish on independent UE targets

January 2, 2027 UTC. Exclusive rendering, CONTACT-003. [OpenSpec checklist](../../openspec/changes/evaluate-exclusive-ue-tactical-rendering/tasks.md) · [Previous world controls](2027-01-02-exclusive-world.md) · [Earlier isolated Pause](2026-12-31-native-layers.md#live-replay-in-four-views)

**The requested gameplay recording is complete.** The player ran the original SFC display with private observation. After normal exit the packaged UE host rendered twelve selected camera views on independent targets. UE supplied the opaque geometry, environment, colour, depth and object IDs. A separate offline compositor added the grid, candidate transparent effects and recorded text. This proves a partial replay. A live handoff, a full original HUD and removal of native world draws remain open. No repeat of the text, zoom or second mission controls is needed.

## Review

Open `artifacts/ue-exclusive/world/sample-007/review.html` locally. The 32 PNGs and private inputs remain outside Git. Toggle the layers at the same pose, select a target to magnify it and use the arrows to change frame. The review was checked at four widths, with no external requests.

| Frame | What to check |
| --- | --- |
| 0, 480 | The first visible ship, then both ships with grid and HUD text |
| 2,438, 2,688 | Separate missile geometry and projected effect, then a shield hit |
| 2,784, 2,880 | Two overlapping waypoints, a very small missile, then the shield crossing behind the FCA |
| 3,168, 3,264, 3,360 | Two mine placements, a change of submission order and one remaining mine. The recorder missed the text at 3,168 |
| 4,224 | Fleet view. The tactical viewport changed from 1,720 × 1,020 to 1,680 × 980 at 4,186 and returned at 4,404. The panel artwork itself is absent |
| 4,574, 4,800 | Pause and later flight with the view turned into a black area of the backdrop |

## Closed game and MCP checks

Source `artifacts/remix-runtime/runs/20270102-170546-584746-in-game`, CONTACT-003 with the v74 world sample. The source journal SHA-256 is `1ff3ed0f27f0cbf40c0df237d32db7eb97a1673907c009615b5417e0e729146e`. The [reader](../../tools/ue_wrapper/exclusive/review_contact.py) checked the source, translated graphics and closed MCP view. No game control, live MCP registration or export of sampled operations to MCP.

- The one mission contributed 4,875 tactical views and 9,747 primary placements. 9,746 had numbered positions. No missing revision or recorded fragment. The largest measured turn was about 140 degrees. The [earlier records](2027-01-02-exclusive-world.md) still supply the breakup and damage cases.
- 7,134,947 source events, 5,639 scene pairs, 1,139,215 device calls, 101,783,220 elements and 32,987,158 accepted fans. No drops, foreign thread or outstanding calls. All 602 tracked assets retired. A call outcome cannot prove the GPU wrote a particular pixel.
- The translated review matched 4,878 intervals. It preserved 116 texture lifetimes, including three with unknown native contents. It counted 139,769 merged draws and 20,576 interior cuts. Verified GPU executions and verified owner spans remain unavailable. Retain all the preparations and the original exceptional intervals.
- The opt-in schedule captured 78 eligible samples with 15,334 projected vertices. 3,875 grid requests, 46 shield batches, 12 drone effect quads and four Pause quads were present. This sparse sample cannot show the entire effect lifetime. The whole journal records 250,673 grid ranges in 4,875 scenes, 20,242 shield ranges in 1,170 scenes, 901 drone ranges in 901 scenes and 197 Pause ranges in 197 scenes.

## Local placement and missing letters

The [closed encounter review](../../tools/ue_wrapper/exclusive/world_encounter.py) joined submission order, scene, pose, owner, time and revision. All 7,752 unlinked lists separate into 4,878 sky submissions, 1,985 other models (901 missiles, 807 mines and 277 waypoint markers) and 889 otherwise valid primaries. Of the 9,747 primary submissions, 8,858 already had native links. All 889 missing links followed a mine (741) or waypoint (148). These affected 643 scenes, 643 FCA and 246 KFF submissions and 100,169 accepted ranges. The independent placement journal was sufficient to replay the primary pose. It cannot certify the original list.

An earlier rejected visual and unknown model leave issue bits 128 + 2 set until scene end. The [callback](../../tools/ue_wrapper/exclusive/stage_source_callback.py) passes these cumulative bits to [Links](../../tools/ue_wrapper/exclusive/source_link.h), which refuses a binding. The [sample collector](../../tools/ue_wrapper/exclusive/contact_world.h) requires a linked primary before recording ink and effects other than the grid. In 246 scenes neither ship obtained the label. These scenes contained 36,426 associated 565 calls. Only two such scenes landed on the sampling schedule. Frames 3,072 and 3,168 retained counts of 151 and 142 respectively but no letter keys. Leave them blank.

The [separate presence check](../../tools/ue_wrapper/exclusive/world_presence.h) uses a fresh local primary check solely for sample admission when the exact inherited bits are present. It preserves every issue and the original unresolved link. [The x86 fixture](../../tests/ue_exclusive_world_presence.cpp) replayed each recorded order as eligible, using synthetic model memory, callback arguments and one-pixel glyphs. The selector accepted all 4,875 eligible orders including the 246 without a linked primary and rejected 22 invalid variations. This result is conditional on valid local evidence. The v74 observer remains unchanged. A future recorder must signal this distinction explicitly to its matching reader. No glyphs were recovered and no suppression eligibility changed.

## Text over changing destinations

490,811 offset pens matched a locked 565 back surface. No font lookup failed. Of 200,945 unassociated attempts, 154,612 had a null source or destination. Both recovered OP routines return early on these arguments. The remaining 46,333 were 555 calls with no exact active display address match. A matching pitch is insufficient to identify a destination. The sampled rejection counter combines 1,943 no-data events and 683 unmatched destinations. Preserve the two reasons in the complete journal.

The [HUD comparison](../../tools/ue_wrapper/exclusive/world_hud.py) built the local x86 writer reference temporarily and verified all 6,125 selected glyphs. 75 samples carried text. Every one matched over black, white and patterned buffers, plus ten UE images with text. All 487,296,000 packed words matched in `hud-002`. 2,588 pixel visits changed the dark control while leaving the bright control unchanged. This rules out inferring the UI solely from changed pixels. The test does not prove that every observed pen performed a store during play.

## Rendering and occlusion

- The visible sky can be completely black during a camera turn. The [scenery check](../../tools/ue_wrapper/exclusive/render_scenery.py) requires real coverage, an entirely black active output, black texels for each potentially visible clipped triangle with a filtering margin, and at least one coloured view of the same scene track. An inserted off-grid coloured texel failed the check.
- Additional objects use the real `.mod` mesh and a per-view occurrence number. Reuse of a slot across views implies no persistent identity. The local waypoint resource uses three solid RGBA fields in the materials table. The recovered loader supports that interpretation. Its lighting remains a candidate. No ship profile or game asset was edited.
- At 2,784 and 2,880 the rear marker showed 1,248 of 5,021 samples and 1,289 of 5,548 samples respectively. The front marker showed all 5,125 and 5,674. Separate UE renders explained all 8,032 hidden samples by nearer depth. Zero ties, holes, extra samples or depth changes at surviving positions.
- At 2,784 the missile tip extended 2.7 render samples past the last lit row. The earlier projected rectangle check stopped the trial. An independent triangle test matched the exact 87 covered pixel centres including their positions. An equally sized but shifted mask fails. The general 2.5-sample bound remains in place unless every centre of a small, unclipped footprint is verified. No rendering quality or deadline changed.
- The [effect replay](../../tools/ue_wrapper/exclusive/world_effects.py) uses captured screen coordinates, reciprocal W, depth, UV, colour and submission order. Depth comes from UE at 200%. On 2,880 the shield had 536 triangles. It lost 43,830 samples behind opaque geometry, kept 7,249 over geometry and covered 104,528 over space. The candidate changed 21,374 final pixels. The grid is a separate underlay. This does not establish arbitrary interleaving of grid, transparent and opaque work.
- `shields.bmp`, `fx0.bmp` and `fx1.bmp` are local candidates for shield, drone and Pause respectively. They match the expected cells and observed bindings. Birth and upload labels were (160,160), (178,0), (175,0). A zero upload label cannot prove an image and a nonzero one records an attempt. Bilinear sampling, flipped V and additive colour are diagnostic assumptions. Impact and destruction effects, non-sampled batches, native material state, interface sprites, cursor artwork, targeting and inset content remain open.

## Comparison against the earlier Pause measurements

The December 31 B-ink run used depth disabled and additive ONE + ONE for this draw. It isolated the operation on black in 193 measured views. The [new check](../../tools/ue_wrapper/exclusive/world_pause.py) used the four actual matching quads from CONTACT-003 without importing any reference pixels. All four had the same origin (996,516) and extent 128 × 48. The same prior score function picked the correct position in all four layout controls. Moving the recorded quad to the other three viewport centres is an offline control only.

| Layout | Observed reference frames | Origin | Native lit pixels | Candidate lit pixels | Native / candidate stroke score |
| --- | ---: | --- | ---: | ---: | ---: |
| Normal | 42 | 996, 516 | 4,899 | 4,901 | 91 / 92 |
| HUD hidden | 60 | 896, 516 | 4,899 | 4,901 | 91 / 92 |
| Fleet | 47 | 976, 496 | 4,899 | 4,901 | 91 / 92 |
| Fleet, HUD hidden | 44 | 876, 496 | 4,899 | 4,901 | 91 / 92 |

The net difference of two lit pixels does not bound how many pixels differ. The original counters also report different contrasts at non-winning positions. Keep the candidate provisional. Only the 46 shield, 12 drone and four Pause operations in the sampled recording were checked for shape, binding and coordinate validity.

## Reproduction and retention

Use the documented Windows Python in the actual engine project. Run the offline controls with SFC closed. Select unused output numbers in each command when reproducing. No `--execute` here.

```powershell
$ex='tools/ue_wrapper/exclusive'
& $py -I -B "$ex/review_contact.py" 20270102-170546-584746-in-game
& $py -I -B "$ex/world_encounter.py" sample-007
& $py -I -B "$ex/review_encounter.py" sample-007
& $py -I -B "$ex/world_hud.py" sample-007 hud-002 'C:/Project/SFC2-decomp/op/unsorted/fn_00538000.cpp'
& $py -I -B "$ex/world_presence.py" sample-005 presence-001
& $py -I -B "$ex/world_pause.py" sample-007 pause-001
```

The presence check also accepts the newer encounter receipt. The offline project host SHA-256 is `4f394d64c45f7bb02c65d551ab4c4727f073f30af187e379c267d108baf53169`. The calibrated input hash is `b958bd6889f1e0be3e39cf6ffa49ae3c0f70b8cc6c83a439e97058eeea7c60e7`. Receipt `sample-007/results.json` has SHA-256 `a61a207bf81b347b3463a7a967cb821bebe48b0dff41c5fdc3c54c29fade387e`. The diagnostic host starts multiple processes and compresses readbacks. Its wall time cannot be treated as a gameplay frame time.

Keep original gameplay and current successful comparisons. `sample-004` is the first eight-view grid and text control. `sample-005` is the eleven-view comparison before markers. `sample-003` and `sample-006` stopped on checks described above. Neither is a qualification.

For preflight headroom, the four already inventoried preliminary Remix ZIPs from `artifacts/player-replacement/run208` were verified and archived under `D:\Project\SFC Modernization\SFC-Modernize Engine\Archive\ExclusiveScene-20270102\player-replacement\run208`. All 1,842 member names and SHA-256 values agreed. The index remains on both drives. Retiring the local archive copies freed 64,186,569 bytes. An additional 62,375,764 bytes came from the abandoned temporary directory created during the failed replay. No settings, original recordings or current binaries were moved.

## Overhead fleet replay

The separate [fleet control](../../tools/ue_wrapper/exclusive/world_fleet.py) used the closed `fleet-005` trace and its own packets from `20270101-054951-183832-in-game`. Frame 528 has 151 placements but four unavailable revisions. Rejection is intentional. Frame 529 is the first peak with all inputs ready. The Shipping host admitted 65 recorded owners, 14 distinct meshes and 151 placements, using the captured model matrices and submission order. Private occurrence numbers exist only to address the replay host. They do not establish fighter identity across frames or authorize merging identical draws. No input from a later revision was substituted.

| Frame | Calls | Extra coincident calls | Distinct poses | Poses with pixels | Behind nearer depth | No strict sample centre | UE samples |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 529 | 151 | 84 | 67 | 38 | 26 | 3 | 5,622 |
| 530 | 151 | 84 | 67 | 38 | 26 | 3 | 5,621 |
| 625 | 151 | 84 | 67 | 37 | 23 | 7 | 5,644 |
| 1,250 | 151 | 48 | 103 | 94 | 1 | 8 | 5,971 |
| 1,580 | 151 | 48 | 103 | 92 | 2 | 9 | 6,099 |
| 2,300 | 138 | 40 | 98 | 94 | 0 | 4 | 6,576 |

Coincidence requires the same mesh content and the full model matrix. Every original call stayed in the renderer. For a pose with no returned sample, the audit projects the original triangles into the active 200% viewport, tests both windings and compares perspective-correct distances against UE depth at every strict interior centre. The 214 centres on the obscured poses all had nearer active geometry. A tie along an exact triangle edge cannot be resolved by this test. A single returned sample can establish coverage but cannot establish that the object is recognizable after AA.

The first run stopped on the old absolute 2 cm depth bound. The retained probe confirmed three carrier samples at about 52 km, one each in 529, 530 and 1,250. Their depths extend 2.31–2.98 cm past the nearest projected vertex. One 32-bit step there is 0.5 cm. Each sample lies inside the expected triangle footprint with a 2.90–3.07 cm difference from its independently projected depth. The fleet audit keeps these exceptions explicit and accepts them only with triangle support and within eight representable steps, capped at 4 cm. Other views, the regular verifier, graphics, timing and the game are unchanged. This check does not assign the error to any one GPU stage.

Reproduce with `& $py -I -B "$ex/world_fleet.py" fleet-003` using the setup above and a fresh tag. Retain `artifacts/ue-exclusive/world/fleet-001/probe` and `fleet-002/results.json` (SHA-256 `d24fd3d4f83e535540fbae6777b76952cd4422f78e72056803b933b64faaa801`) with the six full-resolution images. The sky is rendered separately and composed with the player AA helper. This measures the recorded primary poses in an overhead view. It does not establish the cost of a live fleet, exact subpixel rendering, or an independently delivered HUD.

## Where SFC can still paint

The [ordering test](../../tools/ue_wrapper/exclusive/world_paint_window.py) checked tactical scenes 764 through 5,638 only, including the Fleet resize. This is the hardware client we observed. The newer read-only `SFC2-Graphics-Engine/stock-2552/FRAME.tsv` rows hwEnd, paint, capture and display are useful for interpreting the order. They do not establish execution. The software path has different lock semantics.

Every one of the 4,875 tactical scenes ended device work successfully after its final drain. The application entered its post-scene callback, entered the mouse guard and made a successful outer back lock before any observed pen. All 1,139,201 tactical device results precede device end. The lock pitch was 3,840 bytes. All 166,078 guarded surface records stayed on the same back mapping within each outer interval, with nesting up to three. No measured back-surface edit preceded this lock. The 490,811 recognized pens and 199,819 unresolved or null tactical attempts were inside that interval. This accounts for their order without inferring their actual stores.

After the guard the manager returned. The pre-flip cursor call enclosed all 4,690 recognized transparent copies to the back surface and another 18,760 surface events. 185 cursor intervals had no such copy. The hardware flip, manager return and post-cursor events followed. Two ordinary front copies with four lock events followed the last tactical frame. Exclude those from the cursor and HUD counts.

The device end and guard timestamps are from the same low 32 bits of the source clock. The code checks order and allows rollover. The recording measures the whole guarded interval including lock acquisition. It does not separate the wait, text, other widgets, driver or screenshot costs.

| Measured interval in the live control | Median | p95 | Maximum |
| --- | ---: | ---: | ---: |
| Device begin return to entry into the guard | 1.856 ms | 2.205 ms | 12.197 ms |
| Device end return to entry into the guard | 0.9 µs | 1.3 µs | 35.9 µs |
| Inside the guard | 13.133 ms | 14.943 ms | 19.705 ms |
| Guard exit to hardware flip return | 0.897 ms | 1.111 ms | 2.641 ms |

**Candidate boundary.** At the first successful guarded back lock, after device end and before SFC's paint callback writes, supply the complete matching UE tactical rectangle. The original UI, cursor and optional screenshot logic can then use their own destination. Issuing work for the first time on manager return would be too late. The measured 13.133 ms is not a rendering allowance. Continue to require a complete scene and a ready result for the correct mission, image, generation and viewport. Nothing here adds a wait or authorizes a live overwrite.

## Private hardware paint control

[The test](../../tools/ue_wrapper/exclusive/world_paint_slot.py) used the [hidden x86 hardware client](../../tests/ue_exclusive_paint_slot.cpp), the current pinned translator, a private configuration, the original local OP bitmap writer and the installed Federation cursor. The UE world view is the independent input, before projected overlays. Each 1,920 × 1,080 surface starts with a controlled black or white clear. Copy just the tactical rectangle to the successful 565 lock, paint the original sampled pens, save what is behind the pointer, apply the keyed cursor, then restore the saved region. The pointer positions are controls, including a clipped corner and a straddle of the tactical border. The source journal establishes neither the cursor position nor which cursor art was active. The 12 camera poses include 10 with text. Two have no sampled letters. No panel artwork was invented.

- Both `paint-001` and `paint-002` passed 36 trials each. Each pass compared 149,299,200 packed words to the independent oracle, covering the cursor's drawn and restored states. Seven invalid placements were rejected without writing. Padded rows and changed Fleet extents were checked.
- A direct decode of the packed surface changes 16,843 to 336,924 pixels per tactical view by up to 7 channel levels. In the second pass we retained full RGB from UE where no known operation wrote and used the packed result only for the actual text coverage, the keyed cursor and retained margins. All 62,684,877 uncovered tactical pixel observations stayed byte-exact. This restored 4,203,903 observations otherwise rounded, and all pixels still encode to the exact hardware result.
- 14,352 covered tactical pixels retained their original packed word. For 667 the high-precision colour would have been wrong if a difference mask alone had decided whether to keep UE colour. Complete writer evidence remains necessary for this method. No claim of full colour recovery from arbitrary UI output.
- Over the 24 later trials in 12 isolated processes, median and p95 times for copying **already available** UE words were 0.499 and 0.749 ms. Lock acquisition was 2.865 and 3.466 ms. The first lock of each process had a 6.582 ms median. These small descriptive samples exclude live transport, native panels, shader costs, GPU readback, scheduling and final presentation. No live timing or settings changed.

The receipts in `artifacts/ue-exclusive/world/paint-001` and `paint-002` have SHA-256 `fc0c3e9200d406e2f01bed69e86a24414339e1a70aec73f951a3a9ec4755ebf4` and `c8d4644f0e5c46e202a9bdf29e7ad9d22b51e0b7d95da9762b7630d4ed196373`. Compare the two controlled pointer images per frame in the latter directory. Rerun with `& $py -I -B "$ex/world_paint_slot.py" paint-003 'C:/Project/SFC2-decomp/op/unsorted/fn_00538000.cpp'`. Use a new tag. The helper compiles only the already verified private text range and discards the temporary copy.

## Fixed input costs

[The matching harness](../../tools/ue_wrapper/exclusive/world_costs.py) replays the same six fleet and twelve skirmish cameras in the private Shipping host at 200% with Adaptive interior filtering, 8× Geometry AA and the existing calibration. The standalone GPU test consumes just the colour, depth, owner and sky targets with the matching geometry, poses and viewport. It uses the existing binary as a control on the same bytes. Reference screenshots are read separately for comparison. No native game image is an input.

The pre-existing resolver, a fresh uninstrumented build and [the timing build](../../tests/ue_exclusive_world_meter.h) produced identical resolved colour and alpha on each common input. Re-rendering in UE has a separate, small variation. Compared with the earlier saved fleet PNGs, 154 out of 12,441,600 RGB pixels differed by up to two channel values. The encounter had 111 out of 24,883,200 differ by at most five. Those are independent UE launches. Do not require the controls to explain a changed upstream source.

Each pose had eight warmups and 24 measured iterations, with exact pixel repetition required throughout. GPU timestamp intervals exclude UE rendering, exporting these input textures and their initial upload. Wall time ends at a complete 565 buffer on the CPU. It includes GPU work and a synchronous map, so adding it to GPU time would double count. No original HUD, effects, transport or presentation is measured. Total local usage reported for this process at the end of each pose ranged from 527.0 to 527.4 MiB.

| Earlier per-member resolve | GPU median / p95 / p99 / max | Time to 565 median / p95 / max |
| --- | --- | --- |
| 12 skirmish views, 288 trials | 1.30 / 2.08 / 2.55 / 2.60 ms | 3.50 / 4.83 / 6.74 ms |
| 6 fleet views, 144 trials | 20.51 / 21.58 / 21.85 / 22.45 ms | 24.07 / 25.46 / 32.02 ms |

The fleet geometry and composite interval alone took 19.80 ms at the median. [The original geometry pass](../../tools/remix_runtime/ship_triangle_coverage.h) already draws all the indexed meshes and records each winning sample. The old return path still needs a viewport draw for each member because SFC can insert other draws between them. A private complete world has no such intervening draws.

Local receipts under `artifacts/ue-exclusive/world` are `cost-001` (fleet, SHA-256 `2d01c51b5914f2ed2edcf5c5e27ce942216ba350871240bd935369d4560364c0`) and `cost-002` (encounter, `23e66c1d86c06ad3e5fd3009b6f21451f75bc6f8e512b1c1a9d906d66d884ada`).
