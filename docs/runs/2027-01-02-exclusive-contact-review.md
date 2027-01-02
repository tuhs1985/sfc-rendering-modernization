# CONTACT-001 · Two native missions, January 2, 2027 UTC

## Decision

**Subsequent offline review** · [The revised reader and CONTACT-002](2027-01-02-exclusive-contact-recovery.md) resolve the device and preparation errors described below. Exit 1 refers to the original reviewer. Retain the original receipt.

[The combined observation](2027-01-02-exclusive-contact.md) supplied the missing live ship and camera evidence. The read-only MCP reader recovered both missions. **Keep native drawing enabled.** Source to translated ownership, the complete UI and the strict resource checks remain open. Review the existing data before requesting any more play.

Closed folder `artifacts/remix-runtime/runs/20270102-061312-088521-in-game` used the qualified contact receipt `c50023c67d5fabda4de30899b520e41d976ec767b8d94d5fd8f278471e47b02b`. Native SFC owned the screen and input. The launcher recorded normal game exit, original graphics proxy restored, unchanged settings and protected game files, no remaining controller and no session error. Controller exit 8 corresponds to target exit before controlled removal, as recorded in its log. No in-process unload was observed.

## Ships and device calls

The source, scene, layer and translated clocks agreed on the process, thread and 10 MHz timer. The producer closed 7,382 scenes without skipped sequence numbers. The source stream retained 7,862,279 records, with no overflow, cross-thread work or outstanding callbacks. There were 450 events before the first tracked anchor. The 456 unnumbered initial scenes had no scene fault flags.

| Check | Result |
| --- | --- |
| Main ship placements | All 11,340 linked to an owner and revision. 11,336 had positive post-clip output. No BRK fragments were recorded. |
| Other lists | The 7,699 unlinked lists are 6,742 alternate-view calls and 957 same-view `missile.mod` calls. No main ship fell into these groups. A name or different view alone does not assign a final image role. |
| True device returns | All 1,394,150 observed calls returned success and their submitted lengths matched the accumulated ranges. The source supplied 129,854,952 indices and 2,693,159 direct vertices. Four of nine instrumented device sites fired. |
| Batching | 1,055,316 calls contained main ship ranges. None mixed a primary with another owner or another class in this sample. Other primitive ranges did coalesce. There is no general guarantee against later mixed submissions. |
| Effective binding | The most recently observed slot-zero bind agreed with every device record. The sampled first cached handle differed on 659,042 calls. All 721,388 observed bind calls addressed slot zero. No verified second-stage state or complete depth lifetime follows from these observations. |
| Native UI | 227,146 lock-depth changes, 11,573 paired writer calls and 29,528 cursor records. No accepted glyph records. The combined untracked counter reached 673,404. It combines rejected glyph destinations and identity lookup failures. Its exact split is unknowable from this stream. |

**Why successful returns are insufficient.** The main ship calls at frames 375, 983, 2,180 and 2,239 returned success with zero post-clip fans. At 2,180 the camera was about 0.001 SFC units from that ship's origin. Both passes on the 6,370-face list reported success without a fan attempt. Other scene work was present. This is evidence against treating the list return as visibility. It does not establish why SFC omitted those faces.

## Translated evidence and limits

The standard [reviewer](../../tools/ue_wrapper/exclusive/review_contact.py) correctly refused to qualify the translation under its existing contract. To reproduce the result, use the documented Windows Python environment and run the following command. Exit 1 is expected on the current reader.

```powershell
& $py -B tools/ue_wrapper/exclusive/review_contact.py 20270102-061312-088521-in-game
```

The error `Unclosed access at device end` occurs at the **first startup device end**. The [v69 lifetime check](../../tools/ue_wrapper/exclusive/source_maps.py) tests both the display ordinal and outstanding access in the same condition. It expects one device lifetime covering every display. This stream contains five earlier lifetimes with no displayed frames and a sixth covering the entire game. The check failed at ordinal zero with the maps already balanced.

Independent read-only accounting over the original journal retained all 5,303,435 translated events. It checked monotonic time, display order, separate device lifetimes, each resource creation and retirement, and every access by generation and subresource. Each device closed before two final buffer release callbacks. All twelve such callbacks were present before the next lifetime or end of recording. The creation and destruction totals matched in each lifetime at 40, 42, 42, 42, 39 and 518, for **723 resources**. All 1,806,786 map/unmap pairs closed. Two buffer unmaps occurred after the last display. These results do not change the strict reader.

- Excluding the initialization display, 7,380 of 7,388 intervals followed the expected conversion. All 6,742 main scene intervals followed it. Intervals 1, 385, 6,464, 6,465, 6,589 and 7,386–7,388 contain ten draws outside the usual sequence. Keep them intact.
- In complete intervals, 773,265 main draws, 216 offscreen preparations and 14,760 conversions were recorded. All translated counts are API observations. They cannot establish final pixel contribution or a one-for-one mapping from the native calls.
- The [prior observer](2027-01-01-exclusive-surface-routes.md) assumed the prepared target was new for each write. This run has **216 preparations on 115 targets**. The first mission used 113. The second reused 101 and introduced two. Each of the 216 had a boxed upload and an immediate indexed consumer. There were 660,252 bindings in slot zero, 660,118 later than the target's **first** preparation. Every target retired after its final observed use. Count writes separately from resource lifetime. Do not assume the boxed region or a repeated target defines all contents.
- For independent review, walk the closed display range using the recorded initialization Present and `graphics-ops.json` close offset. Pair `operation_trace.frames` with the route packets and use `work_join.check_pair`. Count writes to a distinct target before the first resolve and follow the next draw, shader input slots and destruction through the terminal records. Preserve each write on a reused identity. The existing single-write validator still rejects this case.

## MCP and zoom

The recorded primary and camera readers recovered 10,520 placements in the first battle and 820 in the second. All 6,731 offered camera records matched exactly. One initial draw preceded the numbered frame clock. All 11,340 placement distances were independently checked by inverting the view and measuring from the model origin. Maximum disagreement was under 0.000052 SFC units.

- Frames 1,305–1,548 give 244 consecutive observations at about 33.72 units over **4.046 seconds**, with accepted ship geometry in every frame. By frame 1,618 that owner was about 80.65 units away. Another hold ran 7.795 seconds at 35.91 units. The single-frame minimum at 2,180 should not define a sustained zoom test.
- The reader recorded 52 viewport transitions, including normal and full-width views, and a view rotation of about 165 degrees. These are observations of view changes. They do not count keypresses or confirm individual HUD controls, the grid, Fleet, pause or the absolute zoom stop.
- Owners 1 and 2 retired after frame 6,006. The next battle first drew owner 3 at 6,197, offered the new roster at 6,198 and drew owner 4 at 6,199. The measured pose gap was 13.609 seconds. No old owner carried over. The second battle included a 7.316-second steady view.
- This is read-only replay through the MCP reader. It did not enroll the run with the server, exercise automated input, confirm weapon damage transitions or test UE history reset. The recording cannot certify those separate tasks.

## Next work

1. Use this recording to test multiple device lifetimes, late buffer retirements and repeated writes without allowing missing closes, undeclared reuse or cross-generation carryover.
2. Reconcile device ranges with translated draws using execution order and state. Preserve alternate views, missiles and all offscreen dependencies until their roles are proven.
3. Separate glyph rejection reasons from identifier accounting. Test the actual text call convention, destination offset, pitch and active surface generation offline. Only request another combined test if an essential fact is absent from every retained source.

[OpenSpec](../../openspec/changes/evaluate-exclusive-ue-tactical-rendering/tasks.md) records collection under 3.1d.3e.8. The parent proof and 4.1 remain open. No settings, renderer, MCP permissions or deadlines changed.
