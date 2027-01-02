# CONTACT-001 replay and CONTACT-002 text check · January 2, 2027 UTC

## Decision

The original [two-mission observation](2027-01-02-exclusive-contact-review.md) passes the updated offline review. Device shutdown and repeated texture preparations are accounted for. The missing text was a diagnostic problem. The new observer recognizes offset destinations in both 16-bit formats offline. The old stream cannot supply the rejected coordinates, so confirm the text path in one short skirmish. The combined control still records the read-only MCP inputs.

Keep native rendering and UI enabled. No UE display, draw omission, live MCP input or server enrollment. The changes do not alter the 50 ms startup or 33.33 ms steady deadlines, appearance, launcher profiles, the earlier pairing path or the separate translator proof.

## Reproduce the closed review

Use the documented project interpreter and this checkout. This command reads the sealed streams in place.

```powershell
& $py -B tools/ue_wrapper/exclusive/review_contact.py 20270102-061312-088521-in-game
```

The [reviewer](../../tools/ue_wrapper/exclusive/review_contact.py) returned zero with both translated and MCP sections and no failed review steps. Archive reads require the original v72 receipt `c50023c67d5fabda4de30899b520e41d976ec767b8d94d5fd8f278471e47b02b` and the matching probe ID. The old build and receipt remain in `artifacts/ue-exclusive/operations/source/contact/`. The v73 launch checks can only accept the new build. A successful read verifies the checks described here. It does not authorize suppressing game work.

## Device and texture lifetimes

The [game reader](../../tools/ue_wrapper/exclusive/source_maps.py) separates the initialization Present, closed displays and terminal callbacks. The first five devices had zero Presents and created 40, 42, 42, 42 and 39 resources. The first had one clear. The other four only created and destroyed resources. The sixth created 518 and delivered the initialization Present followed by 7,388 display intervals.

- All 723 generations retired. Each of the six devices reported two actual buffer destructions after its end. No active map, delayed image destruction, overlapping lifetime, generation reuse or new work after end is accepted. The offscreen, direct and readback fixture rules are unchanged.
- All 1,806,786 map pairs closed, including two buffer unmaps after the final Present. The external display resource 262 lacked a creation callback. Its initial copy and subsequent resolves went directly to a matching Present. It cannot stand in for an ordinary resource.
- The [versioned target audit](../../tools/ue_wrapper/exclusive/surface_routes.py) retains each observed boxed upload, immediate indexed consumer, possible prior contents, subsequent bindings and final physical retirement. WORK-001 still requires a fresh target. All 216 preparations had a consumer and later use. There were 115 resources and 101 rewrites. Mission one prepared 113. Mission two used 101 existing and two new targets.
- There were 660,252 slot-zero bindings, with 659,999 in a later display than the **current write**. The earlier 660,118 compared against the first write to each resource. The 119 difference comes from how reuse is counted. No preparation disappeared. A boxed upload alone cannot establish a total replacement.

## Source and translation

The [offline comparison](../../tools/ue_wrapper/exclusive/contact_replay.py) uses scene boundaries before testing command lengths. It intersects accepted primitive ranges in order, checks the effective texture slot, birth, observed upload, intermediate cuts, native return clocks and translated draw times. It keeps the submitted range distinct from the caller that triggered the flush.

| Recorded fact or constrained fit | Count |
| --- | ---: |
| Native intervals with geometry and matching translated route | 6,742 |
| Source device calls with complete range walks | 1,394,150 |
| Indices plus direct vertices | 132,548,111 |
| Translated draws fitting the native sequence | 766,523 |
| Translated draws combining more than one native call | 180,322 |
| Translated cuts inside a native call | 27,051 |
| Candidate draws associated with a linked primary | 696,028 |
| Candidate direct primitive draws | 50,291 |
| Candidate draws from other lists | 20,204 |
| Observed preparations associated with a source binding | 216 |

The recording contains 7,699 unlinked placements from other views and same-view missiles. All 11,340 primary placements linked. No candidate draw mixed a linked owner with another owner or class in this sample. The 115 observed source texture births remained consistent with 115 prepared resources. Three births (167, 171 and 174) had no native upload in the recording. Their bindings remain observable, their initial contents unknown.

Preserve the leading six-vertex draw in each of the 6,742 intervals, all 14,760 conversion draws and ten draws in the eight exceptional intervals (1, 385, 6,464, 6,465, 6,589 and 7,386–7,388). The first interval has layer flags 276. No primary drawing interval used those exceptional routes. The fitted spans do not establish translated vertex or index equality, complete inherited state, executed GPU pixels, or a safe UI/world cut. Verified removal candidates remain zero. Keep 3.1d.3e, 3.2b and 4.1 open.

## CPU text destinations

The copied-client layout routine at `005381A3` prepares the destination at the glyph pen. The 565 and 555 calls at `0053850D` and `00538542` pass nine stack arguments. Both use the signed X and Y offsets, two bytes per pixel and the current row pitch. The earlier observer compared the destination with the surface base alone. That rejects an ordinary offset letter and can accept an incorrect base when the pen is elsewhere.

Of 673,404 combined v72 misses, **at least 672,840 were text rejections**. Every failed identity lookup emits a zero token. Only 564 fields could have been such failures, all from rebind backing values, which can also be legitimate zeroes. The null texture binding passes literal zero and bypasses identity lookup. The old stream contains no positions for rejected letters. No historical destination was filled in.

[The v73 observer](../../tools/ue_wrapper/exclusive/contact_native.h) checks the signed pen calculation in wide arithmetic against a single active lock generation, pitch, backing and image. It reports no data, empty extent, missing lock, wrong pitch, unmatched destination and ambiguity separately from key lookup failures. It never reads the destination to test an address. No text strings, pixels, masks or pointers are exported. An associated destination does not prove that clipping and coverage allowed any pixels to change.

## Independent checks

- The new [x86 fixture](../../tests/exclusive_contact.h) uses the actual observed nine-argument entry for both formats. It verifies the return, stack balance and last error. All 48 expected destinations matched (24 per format, 40 offset, 16 with a negative coordinate). Eight wrong pen addresses, eight wrong pitches and eight uses after unlock were rejected in their own categories. Front, back and nested locks were exercised.
- The retained original writer reference passed 24,576 clipping cases and 24,576 lookup entries. Six hidden hardware draw pairs matched 18,432 of 18,432 pixels, 2,772 nonzero. This checks drawing integrity separately from the text destination test.
- The release check discovered 69 offline tests, including modules without a script entry point. Broader discovery passed 213 exclusive tests and 24 MCP recording and work tests. These counts overlap with the release check. The MCP duplicate-file case required Windows hard-link permissions in its temporary fixture.
- The synthetic stress check recorded 330,415 events without loss. The 64 measured pairs of 10,000 fans and 1,250 submissions added 0.469 ms median, 0.502 ms p95 and 0.527 ms maximum per synthetic batch. This does not measure in-game text overhead.
- The MCP view and boundary summary remained identical on replay, including the fresh second epoch, 11,340 placements, 52 viewport changes, and the earlier 4.046-second close hold. This is native recording evidence only.
- The normal calibration, WORK, full contact and short text preflights passed. The contact launchers were checked from System32. All 267 watched profile, settings and test files matched. The private v73 receipt is `09a7933597e0bcde9fc124e5635bd33f2adac07f296d765f81c162792bf77f85` in `artifacts/ue-exclusive/operations/source/contact-002/receipts/`.
- To satisfy the unchanged evidence cap, the November Run286 `closed-game-generated-inputs.zip` (68,315,416 bytes) moved to `D:\Project\SFC Modernization\SFC-Modernize Engine\Archive\ExclusiveScene-20270102\player-replacement\run286\`. Verified the archive, its index and all 1,893 decompressed members against the index before retiring the C-drive duplicate. The local index remains. Counted usage was 19,152,157,938 bytes with 805,437,440 reserved. No drive is required to run the control.

## One short check

The [combined world check](2027-01-02-exclusive-world.md#one-combined-world-check) supersedes this standalone request. Keep this older option for an isolated text diagnostic only.

With the game and UE closed, run this from the usual elevated Command Prompt. The optional `--text` plan reuses the full observer with a single mission. Omit `--execute` to check without launching.

```bat
cd /d "C:\Project\SFC Modernization\SFC-Modernize Engine"
tools\ue_wrapper\exclusive\check_contact.cmd --text --execute
```

Keep a ship in view with the HUD visible. Open and close Fleet, pause and resume, then exit normally after about 15 seconds of combat. Wait for console cleanup. No need to repeat the zoom or mission transition. Review the new directory with the same reader. Check actual glyph associations by role, generation, format and offset, all rejection reasons, key failures, finished lifetimes, MCP camera and protected-file restoration. A failed check stays unresolved. Do not omit any original drawing.
