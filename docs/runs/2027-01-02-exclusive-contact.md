# Connected OP observer, January 2, 2027 UTC

## Decision

The dedicated native control is ready for one gameplay test. [OpenSpec 3.1d.3e.6 and .7](../../openspec/changes/evaluate-exclusive-ue-tactical-rendering/tasks.md) cover implementation and offline qualification. **3.1d.3e.8 and 4.1 remain open.** Nothing in this check proves how often SFC executes a particular path in a battle. It authorizes no removal of native draws.

## One combined control

Use the verified test copy with the ordinary game and UE closed. In Command Prompt run the following from the repository root. Omit `--execute` for a read-only check. The checks may take a minute.

```bat
tools\ue_wrapper\exclusive\check_contact.cmd --execute
```

SFC owns display, input and drawing. No UE window, replacement, changes to player options, or live MCP connection. Leave the console open through cleanup. Keep the battles short because all four measurements share this session.

1. Use two small skirmishes in one launch. Prefer the same two ships both times. In the first, orbit with a ship in view, hold maximum zoom for three seconds and pull back. Fire and let a shot hit if practical. Toggle the HUD and grid off and back on, open and close Fleet, pause and resume. Aim for about 25 seconds of battle.
2. Forfeit to the menus. Start the second skirmish without restarting SFC, orbit for about 10 seconds, then exit normally. Wait for the console to finish and print its evidence directory. No destruction or screenshot required.

After exit, review that directory by name with the project Windows Python runtime. Do not register an unreviewed run with the MCP server.

```powershell
& $py -B tools/ue_wrapper/exclusive/review_contact.py '<run-name-ending-in-game>'
```

Check the process, thread, timer, scene boundaries, placement order, accepted ranges, returns, lifetimes, translated intervals and CPU destinations independently. A pass can fail inside a successful list. A queued fan is not a device submission. An accepted Device3 call does not guarantee visible pixels. A copy attempt is not proof of texture contents. The reported range match checks lengths and ordering only. Preserve differences between renderer stages, unassigned work, drops, unclosed calls, unseen state and unsupported routes. Report gaps even if a view looks correct. Measure the observed camera range and gap between missions, without claiming that a key was pressed or a particular zoom setting was reached from the camera data alone.

## What changed

- [The derived build](../../tools/ue_wrapper/exclusive/stage_contact.py) checks the copied OP 2.5.6.4 executable and instruction spans. A separate x86 diagnostic reuses five existing entry points and adds 52 observation sites. It does not edit the executable or change the normal observer. The operator starts this control explicitly.
- [The source journal](../../tools/ue_wrapper/exclusive/contact_native.h) records scene and draw ordinals, available owner and BRK identities, deferred fan ranges, immediate work, queue drains, texture stages and device results separately. It samples surface roles and backing generations, nested maps, writers, text, cursor and presentation gates. Only the private lab build contains the contact sites. Pre-attachment work is unknown. A missing binding, depth attachment or writer cannot be inferred from a subsequent successful return.
- The old scene clock records when the two calls that begin and end a scene are entered. The new close is the **return** from scene end. The [reviewer](../../tools/ue_wrapper/exclusive/review_contact.py) requires the new close to follow the old end stamp and precede the next scene. Device calls and accepted ranges may cross owners or passes. No identity is inferred from matching positions or time alone.
- [The launcher](../../tools/ue_wrapper/exclusive/observe_contact.py) inherits the native test transaction and its recovery path. It binds the scene v65, source v72 and translated v69 streams to the same session. The read-only MCP primary and camera readers operate on closed files. No control endpoint or new server access is enabled.
- [The bounded writer](../../tools/ue_wrapper/exclusive/contact_pipe.h) maps a 5 MiB block at a time in the copied process. The source archive allows at most 320 MiB of compact records and 16,777,216 logical events, compressed to at most 32 MiB after exit. The translated archive remains limited to 64 MiB. Missing closes, overflow, changed files or incomplete recovery cannot qualify a run. Incomplete recordings do not change the native display.

## Offline evidence

The [qualification](../../tools/ue_wrapper/exclusive/verify_contact.py) seals its inputs and results under `artifacts/ue-exclusive/operations/source/contact/receipts/`. The initial passing receipt was `c50023c67d5fabda4de30899b520e41d976ec767b8d94d5fd8f278471e47b02b`. It covers 189 files and the unchanged WORK and scene parents. These tests used artificial objects or closed evidence. They did not launch SFC.

| Check | Result |
| --- | --- |
| New x86 staged callbacks | 8 scenes, 20 placements, 40 passes, 66 accepted fans, 41 ranges, 6 device calls, 396 indices. Ten intentionally unresolved placements stayed unresolved. |
| Failed pass and device | All 20 first-pass failures survived 20 successful list returns. All 6 device failures retained their result. The fixture also distinguishes 8 failed binds and 32 map depth changes. |
| New hidden Device3 control | [The same observer path](../../tests/exclusive_contact_gpu.cpp) against a direct hardware draw on a hidden 64 × 48 RGB565 surface. Six pairs matched in all 18,432 pixels, including 2,772 nonzero pixels. This exercises the indexed drain, not every site. |
| Independent translated controls | Rechecked the existing v69 six-display capture, including one negative, two early maps and two late closes. Rechecked the independent 495-list control with 450 returns, 459 requests and 324 translated draws. Neither is a simultaneous source-to-translation observation from SFC. |
| Timing and capacity | 330,335 events, 82,500 additional submissions, 992,080 compact bytes, 25,153 compressed bytes, no loss. Alternating 64 measured pairs of 10,000 synthetic fans and 1,250 submissions added 1.138 ms median, 1.446 ms p95, 2.938 ms maximum per batch. These are CPU fixture timings. Live overhead and compression remain unknown. |
| Closed MCP controls | WORK-001 yielded 4,788 scenes and 9,319 placements with one missing revision. The two-mission recording yielded 3,264 scenes, 6,420 placements and a retirement at frame 1,922. |
| Integrity | 13 new tests plus the existing compact, map, WORK, operation and recovery suites passed. The calibration, WORK and combined preflights passed. The new command was checked from System32. All 267 watched settings and test files matched before and after. |

The control reserved 805,437,440 bytes against 19,167,790,763 bytes in use, leaving 26,771,797 bytes beyond the reservation under the 20 GB evidence limit. Recheck on each launch. Do not bypass the check or remove evidence. Normal quality, user settings, the 50 ms startup allowance and 33.33 ms steady deadline are unchanged.

## Rebuild only after a relevant input changes

Use the documented Windows Python runtime and the isolated developer checkout. Keep the public build and old evidence in place.

```powershell
& tools/ue_wrapper/exclusive/build_contact.ps1
& $py -B tools/ue_wrapper/exclusive/verify_contact.py --qualify
& tools/ue_wrapper/exclusive/check_contact.cmd
```

The build compiles a private component and a process fixture. The hardware comparison uses only verified translator copies in a short-lived lab directory. The private test never edits the game configuration. If a live run is interrupted, use the existing [recovery procedure](../DIAGNOSTICS.md) after confirming the game exited.
