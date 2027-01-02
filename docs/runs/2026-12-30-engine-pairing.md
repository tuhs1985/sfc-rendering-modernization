# Engine pairing trials

Branch `codex/ue-engine-pairing` at plan commit `315142f` plus local experiment changes. The [approved design](../../openspec/changes/evaluate-ue-engine-pairing/design.md) controls the trials. The comparison commit is `8fc82b507353b5625100d5e5076f3a6189bb672b`. No change to the default presenter, inspector or installed game.

## 1.1 Native control

On December 30 both [read-only preflights](../DIAGNOSTICS.md#extreme-zoom-and-gpu-clocks) passed, including the ordinary untimed launcher with recording off and the two-mission zoom trial with all 30 layouts. No game launched. The active desktop has a 1920 × 1080 primary at 60 Hz and a 1200 × 1920 secondary at 59 Hz. The RTX 4070 Ti reports 12,282 MiB and driver 621.01. The trial uses 200% scale, Adaptive, 8× Geometry AA and 16× filtering. The 33 independently watched settings files matched the pre-branch list.

[Pin and recheck](../../tools/ue_wrapper/pairing/pin_baseline.py) uses the established preflight and qualification checks and hashes 593 files, including the package, proxy, receiver, profiles and prepared data. It also records both installations' protected files, the established game-owned player name exception, registry paths and displays. The local record `artifacts/engine-pairing/native-control.json` has SHA-256 `e88b593f23ae22b1e4be814f9270262d093763db050b82819f256ee638c6467c`. Created once with `--freeze`, then verified afresh without arguments in the Windows desktop session. Both manifest tests passed. A sandbox registry denial cannot substitute for a successful check.

## 1.2 Frame and ownership audit

The local run `20261230-204600-307606-in-game` joins the native 10 MHz gate clock to the receiver through the exact frame, sequence and cohort hash. The two examples below are milliseconds since their own frame starts. Both had a 33.33 ms allowance. A readiness observation includes queueing and host scheduling.

| Boundary | Inserted 330, sequence 315 | Late 554, sequence 539 | Meaning |
| --- | ---: | ---: | --- |
| Gate start | 0 | 0 | Recorded before the offer |
| Two owners offered | 0.1352 | 0.1258 | Source pose includes both transforms and camera |
| Gate entered | 0.7548 | 0.8125 | Original draws can still be retained |
| Receiver observed offer | 6.4932 | 6.2263 | CPU observation |
| Submitted | 6.9125 | 6.6483 | Request for UE work |
| Completion observed | 24.8534 | 36.0767 | No individual pixel shader timing |
| Published | 25.3284 | 36.5722 | Receiver mask 3, both owners |
| Native ready | 25.3346 | 36.5784 | Publication alone cannot suppress the original |
| Inserted | 26.8591 | None | Late frame retains native rendering |
| Pre-effects callback | 31.2331 | 40.4001 | Last recorded point here |

The [receiver](../../tools/remix_runtime/d3d9_game_receiver.h) commits a qualified cohort, signals the GPU lease and records insertion. Later native draws can occlude the result. The [add-on](../../tools/remix_runtime/return_addon.cpp) filters the device, window and backbuffer and calls `step` in `beforePresent`. That stores the field named `presented` and retires stale ready slots. The overlay callback later retires resources. Native foreground order is inferred from the insertion site and prior gameplay, with no per-draw transcript in this run. ReShade effects, hardware cursor, actual DXGI display time and photons are outside this recorded interval. Publishing the first callback as final output risks dropping effects or cursor. A post-effects boundary needs independent validation.

SFC owns simulation, window, menus, keyboard, text, pointer, capture, audio and saves in A/B. Existing foreground samples show SFC in combat. The route from Win32 or device polling to each game command, cursor composition and actual audio in the background still need measurement. Neither the offscreen UE process nor the receiver should duplicate input or audio. The [coordinator](../../src/session/coordinator.py) and [graphics transaction](../../src/session/graphics_transaction.py) supervise launch and rollback. The game must exit before restoring copied files. On interruption the established recovery journal, game inventory and protected hashes govern retry. A paired presenter must cease input on focus loss or peer failure and cannot take ownership of unrelated processes or files.

## 1.3 Offline reproduction

[The read-only audit](../../tools/ue_wrapper/pairing/audit_zoom.py) takes the original run folder followed by `artifacts/bridge-simulator/zoom51/pair`. It rejects reordered or reused frames, stale offer identities, wrong budgets and missing or changed transforms. Six tests passed including the two baseline tests. The x86 and x64 offline gate executables each replayed 175 timeouts, with 167 historical ready times inside the former budget. This test does not enable that budget.

Of 1,133 offers the first 32 used 50 ms. Frames 45 and 46 missed. Frame 68 switched to 33.33 ms. The three missing poses were 36, 55 and 56. Of 836 close views, 173 timed out, including the 29 consecutive misses from 544 through 572. No other steady view missed. The 1,132 intervals between pre-effects callbacks measured 36.46 ms median, 41.78 p95, 43.71 p99 and 62.41 maximum. These are neither scanout nor input-to-photon data.

All 836 camera and both owner transforms matched across the ten retained standalone segments. There were 1,426 measured requests, 590 deliberate additional samples of a pose, both owners published on each and one missed deadline at pose 1065. Each repeat had a new request and publication. The single-mission trace cannot establish rearming. See the [retained analysis](2026-12-30-extreme-zoom.md#single-mission-regression).

## 1.4 Predeclared comparison

Keep the frozen control, 60 Hz primary, original frame cap, effects, lighting, 200% quality and prepared layouts. Use the same skirmish, two owners and approach where possible. Run serially, alternate order on repeats, separate warmup, and match camera, two transforms, viewport and footprint bands before attributing differences. Keep cold, unmatched, missing and outlier counts. Use the [design matrix](../../openspec/changes/evaluate-ue-engine-pairing/design.md#1-preserve-controls-and-test-one-difference-at-a-time).

- A measures existing insertion with SFC visible. B measures native-only SFC. C changes B's presenter alone. D changes A's presenter alone, only with asynchronous exchange and no cycle. E needs separately verified layers. Compare B/C, A/D, A/E and D/E where qualified. A/C cannot isolate enhanced costs.
- The no-argument UE41 NVAPI query reported no explicit global value and one setting on the exact Shipping executable, mode 1 at location 0 (Prefer maximum performance). The stub and a different path were unassigned. No power-profile edit or SFC-only driver trial is authorized. A relocated candidate does not inherit that setting by assumption.
- Use QPC with recorded frequency. Identify source/session, generation, mission, frame, sequence, view, slot and acknowledged image. Mark known control transitions and the first distinct displayed image containing each consequence. Count duplicate, skipped, stale, wrong and unmatched images separately. Compare median, p95, p99 and maximum source intervals, age, present proxy, CPU/GPU work, memory, utilization, clocks, misses and streaks. A CPU Present call or desktop sample cannot establish photons. Keep direct display timing unavailable unless measured.
- Require exact marked pixels at 1:1, correct ordering, one cursor and one audible session. Require exactly one action per intended input and no stuck controls or background delivery. Reject any uncounted stale image, missing current fallback, broken recovery, altered settings, lowered quality or extra deadline. Keep 50 ms in the first second only and 33.33 ms steady from the same origin. Judge unique tactical p95 separately against 33.3 ms, with no blocking control stall or exhaustion. Require improved delivery without worse matched responsiveness before advancement. Inconclusive or changed workloads cannot qualify a speedup. Record sponsor feedback separately.

## 1.5 Gameplay setup

The saved A control is a single human-played mission. [B](../../tools/ue_wrapper/pairing/native_control.py) passes the same source-only checks, disables replacement, game output and the admission gate, observes native poses and performance and starts no UE renderer. Eight Python tests passed and B cleared read-only preflight. Windows reports a medium-integrity parent. The established copied-game parent requires elevation. No second mission or matched A/B gameplay is claimed. The standalone reverse-direction checks below use separate test processes and do not depend on live approval of B.

## 2.1 Reverse image contract

The existing [export channel](../../src/rendering/ue/ue_export_channel.h) goes from D3D12 to the receiver, with ship-specific depth, normalization, coverage and member identity. Reuse the two-slot ownership pattern, bounded current-user mapping, QPC and integrity check. A completed native image needs a separate [contract](../D3D9_INTERFACE_CONTROL.md#experimental-paired-presenter-december-30) and no ship normalization. The installed 5.8.4 public D3D12 RHI supports wrapping a resource and signaling fences. Slate supplies the current backbuffer just before presentation. The installed ReShade SDK exposes `reshade_present` after its overlay. The old game log shows RGBA8 UNORM and an explicit DXGI fullscreen request. A hardware cursor is not necessarily in those pixels.

The [descriptor tests](../../tests/paired_contract.cpp) compiled with warnings as errors in x86 and x64. Both saw 208-byte descriptors and a 768-byte page, rejected 31 independently resealed corrupt descriptors plus checksum, stale sequence, wrong slot and epoch faults, and refused to recycle an unreleased slot. These are CPU checks only.

## 2.2 Standalone return to UE

[Build the isolated host](../../tools/ue_wrapper/pairing/stage_host.py) with the documented Windows Python and build the x86 fixture with `tools/ue_wrapper/pairing/build_native.ps1 -Part producer`. Run [proof.py](../../tools/ue_wrapper/pairing/proof.py) with `rgba bgra msaa adapter handle device session stale resize recreate` and again with `rgba --width 1920 --height 1080`. Raw final-backbuffer readback is enabled only for verification. Production delivery uses the GPU.

Under `artifacts/engine-pairing/proof/`, runs 220459–220824 UTC all passed with receipt `35bfd72b437ac27ad3365c6747378c09f49e08ed2df37db37ae28e05a76e6b63`. The first two attempts (220239 and 220402) required stopping a test helper after host startup failures. Delaying window binding until the first game frame and allowing the native 10-bit SDR backbuffer resolved them without changing the output settings.

- UE Shipping received four alternating images in each of RGBA8, BGRA8, 4× resolved solid primary colours at 640×360 and RGBA8 at 1920×1080. Every 8-bit output pixel matched the independently generated expectation. The ramp, single-pixel border and painted cursor check framing and colour, with a hardware cursor still unverified.
- Holding the two consumer slots forced a counted busy result. Transfer resumed after release. Adapter, device epoch, session, stale sequence and stale handle cases produced zero accepted images. Resizing a source and creating a replacement device each stopped after exactly two correct images. All eleven successful pairs exited with code zero on both sides. This tests fail-closed recovery, not transparent resizing.
- Re-presenting a held image counts as a repeat. For example, the 1080p capture saw 309 callbacks and 302 repeats for four new images and three initial callbacks. These proof-only readbacks deliberately stall the render thread. No display cadence or gameplay performance claim follows.

## 2.3 Post-effects image ordering

The private [observer build](../../tools/ue_wrapper/pairing/stage_present.py) adds one public `reshade_present` callback and its matching unregistration to an isolated copy of the current component. The [image observer](../../tools/ue_wrapper/pairing/paired_final.h) checks the active runtime, process and window before submitting the backbuffer. It discards the initial 1×1 probe. Its serial identifies a finished image only. It cannot be used as an admission origin or a tactical mission identifier.

Built with `build_native.ps1 -Part addon`. [The native test window](../../tests/paired_runtime.cpp) uses the pinned full-support ReShade 6.7.1 and the same observer as the isolated candidate. The first 640×360 attempt (221423) put the marker in every output. A reference calculated before the popup appeared disagreed at 45,188 pixels in rows 8–80 on frames 2–4. The comparison now reads the independent native sequential backbuffer **after** Present returns, still checks the intended frame, border and single-pixel marker drawn from the overlay callback, and compares the full image including the banner. Neither readback runs during game delivery.

At 221523 (640×360) and 221539 (1920×1080), all four real D3D11 Present calls per trial arrived in the isolated D3D12 Shipping host, with zero pixel mismatches and clean exits. See `proof/*-runtime/result.json`, observer `1515482d35402f81f7e7a9f71a7ba056d3341e06539a129bc95a8f4120293948`. The standalone overlay marker and actual popup establish ordering for this test stack. The copied game, its menu, hardware cursor, tactical effects and fullscreen behaviour still need their own comparison.

## Fullscreen and controlled input checks

[Supervisor](../../tools/ue_wrapper/pairing/paired_session.py), [game entry](../../tools/ue_wrapper/pairing/paired_game.py), [fixture](../../tools/ue_wrapper/pairing/presenter_test.py), [launch and recovery](../DIAGNOSTICS.md#experimental-paired-presentation). The host uses its own test directory, borderless fullscreen mode 2, no sound and one ownership-checked focus request. It never hides SFC. Its input route is armed only after a usable image, both window identities and a valid client extent. No desktop-wide hook. Ordinary play has no pairing switch.

Final candidate observer receipt `707194f652b713e6b380f301ffd783d79acdc6bc57d6f1a782d51ae1187168e1`, host receipt `f4f53f417ac5a49aeb544b46cfb61919bf375b66447da3e10edfa4c642cc96eb`. Artifacts are local to `artifacts/engine-pairing/session` and `proof`. The x86/x64 [focused Windows tests](../../tests/paired_input.cpp) each recorded 24 target deliveries and zero unrelated deliveries. The message route covered ordinary keys, separate text, drag, wheel, release on focus loss, changed tactical UI, letterboxes and four simulated DPI extents. The physical test display is one 1080p 60 Hz monitor in this comparison. Other display configurations remain unqualified.

- Initial peer close at 222248 was misidentified as a source fault. The corrected producer-close run at 222701 recorded peer loss. Closing only the presenter at 222704 stopped cleanly. The 222706 stalled producer issued 12 images, then 770 counted repeats before the two-second watchdog stopped the presenter. Cancel before handshake at 222745 retired the host. These independent failure cases did not touch SFC.
- The uncapped host ran 3,262 redundant callbacks on 90 fixture images at 222313. Requesting vsync alone still had 3,387 at 222411. The isolated host now limits redundant work to the control's existing 360 Hz upper bound and restores its local runtime value at shutdown. No change to the game, image quality, admission or player preferences.
- At 222654 and 222748, 90 of 90 distinct frames arrived with 439 repeat callbacks each. Native callback to UE command recording p95 measured 2.947 and 2.850 ms. Unique output interval p95 measured 19.103 and 16.776 ms. These are CPU-side intervals in the short fixture, without an input or display claim. Two B controls at 222742 and 222752 observed 90 events each without a host.
- At 222659, 222710 and 222755, actual packaged host messages went to the x86 fixture. Each expected key, text and mouse event was counted once, including two releases on modeled focus loss. The first 222710 switch dropped two native images while the slots were busy and one publication was pending on stop. The 222755 repeat published all eight events with seven recorded before stop. Neither short case is a sustained cadence measurement. Four 1080p images from the 222814 runtime proof matched independently captured post-overlay colour exactly. Negative trials also covered changed source extents and device recreation.

## First copied-game pair

B `20261230-223040-557246-in-game` and C `20261230-223714-956872-in-game` both exited normally. The controller recorded target exit before controlled removal (8) with no live helper left. The copied proxy was restored. Both accepted files and the original launcher settings passed, all 33 saved configuration hashes matched, and B, C, the normal untimed and timed two-mission zoom preflights passed afterward. Native admission and enhancement were disabled on purpose in both B and C. A remains the installed reference.

| Observed | B, native only | C, completed image to UE |
| --- | ---: | ---: |
| Post-overlay events | 13,759 | 5,272 |
| Recorded in UE | no UE host | 5,269 |
| Camera records | 1,688 | 4,180 |
| Pose trace drops / errors | 0 / 0 | 0 / 0 |
| Telemetry result | review required | partial |

B had 53 poses at the reference depth of 10 and 50 adjacent close-up intervals with p95 18.039 ms at the source offer. The A control had 836 and 835 respectively with p95 42.031 ms. Same viewport and camera projection. Different exposure to zoom and different work. These timings cannot prove a driver effect or a matched two-mission pass.

In C both client extents and screen rectangles were 1920×1080 at origin zero before handoff. SFC requested DXGI fullscreen, UE reported borderless fullscreen. The observer issued one focus request. UE was in front around 4–11 seconds, SFC regained focus through the beginning of tactical play, then the player switched to UE. The source kept advancing. Between 68.5 seconds and its last pose, 1,440 poses had 1,031 different owner-transform sets. All three full-slot losses were at startup (source 6–8), following 199.706 ms to queue source 4. Across the entire session 27,399 repeat callbacks were separate from the 5,269 new images. No pending publication, invalid timing, input send error or held input remained.

The observer stopped with code 8 two seconds after the last source image. B showed a 10,005 ms gap between leaving the last tactical view and the last two events before shutdown. C stopped producing images immediately after the last pose and exited normally about ten seconds later. This is consistent with an exit gap, which is not proof that every future stall denotes exit. Keep C partial and preserve the watchdog.

The sponsor saw one cursor with clicks below it after switching to UE. Audio was unobserved. The mouse was also unavailable on the Windows launch prompt before the handoff. The desktop tool could see SFC but could not drive the original game's cursor during B. Do not conflate pre-launch control with in-game hit testing. The sponsor will repeat C directly from the launcher with the control session disconnected. Keep gameplay, two missions, actual input response and paired overhead open. No D/E advancement on the strength of image transfer alone.

## Repeat from the player's own console

In C `20261230-224446-991058-in-game` the sponsor launched directly without remote input. UE stayed in front for the tactical interval. Both windows appeared during startup. With the pointer at rest, the **lower white Windows arrow** selected the button. The SFC arrow remained above it. This reproduces the defect independently of desktop automation. Suppressing the arrow over the true click coordinate would leave the player aiming at the wrong spot.

- 10,241 of 10,241 native images reached UE command recording, with 52,220 repeat callbacks, no full slots, no invalid frames and 8,413 routed events. Zero input send errors and no held input at shutdown. The 9,137 tactical poses include 1,130 close views. Between frame IDs 9,001 and 9,026 there is a 24-ID pose gap around 417 ms, without a matching break in native image delivery. Fifty poses used a 1680×980 viewport rather than 1720×1020.
- With UE foreground and continuous tactical poses, 9,135 distinct images over 152.243 s had a median interval of 16.668 ms, p95 19.416, p99 19.471, maximum 25.069. None exceeded 33.33 ms. Native event to host command recording took 3.574 ms median, 5.297 p95 and 7.047 maximum. The focus analysis only joins adjacent matching samples no more than a third of a second apart. It cannot associate a specific camera offer with an exact scanout or measure player response.
- Whole-device median 885 MHz at 33% load and peak 2,340.84 MiB used. Peak working sets were 343.55 MiB SFC and 696.21 MiB UE. Median CPU use was 41% and 137.67% of one logical core respectively. These native-image controls do not measure the enhanced ship path.
- Code 8 again followed cessation of frames near exit. Normal game exit, copied proxy restoration, no leftover helper and unchanged settings were independently verified. Keep the stall classification partial.

## Pointer isolation

The optional C `--pointer-check` copies only a small region of a previously submitted game texture to a private diagnostic file. The offline reader compares against local SFC cursor masks and their declared hotspots. Only stationary, unambiguous samples with matching frame identities enter the displacement estimate. There is no general desktop capture or image-driven steering.

At 225829 UTC the marked x86 producer sent clicks at (331,248), (955,500), (1503,758) and (1798,946) through the packaged borderless host. Each routed coordinate and all 36,864 pixels per region matched the independent image for sources 19, 34, 49 and 64. Client origins agreed at 96 DPI. The 225847–225912 repeat covered native-only, cancelled launch, 90/90 images, routed input, each peer closing, a stalled producer, handoff, and four exact 1080p post-effects images. Thirty focused tests and all five preflights passed. These fixtures validate the measuring tool. They do not recreate SFC's own cursor drawing.

## The shifted cursor in the copied game

C `20261230-230206-778700-in-game` used the pointer diagnostic. The player confirmed a manual switch back to UE near 20 seconds. It had first taken focus around 4 s, SFC reclaimed it around 9.5 s, then UE stayed in front from 19.8 to 105.4 s. Both clients started at (0,0) with 1920×1080 content at 96 DPI. The six dropped publications were at initial handoff or manual task switching. Out of 5,939 source images, UE recorded 5,933. There were 4,847 forwarded events, zero send errors, zero held controls and 5,187 poses without a frame jump. The no-new-image watchdog stopped UE after the last tactical image. SFC exited normally and the launcher restored the copied proxy. All 33 saved configuration hashes matched and all five preflights passed. Keep code 8 partial.

The [pointer reader](../../tools/ue_wrapper/pairing/pointer_review.py) found 24 cursor shapes. Seven stationary samples had matching image identities. The SFC hotspot matched Windows' translation into the live native client in **7/7**. The old forwarded click coordinate matched only the first, **1/7**. The first image had no displacement. The next six had the cursor 10 pixels left and 33 pixels above the click, consistent with gaining a window frame. For example a host point at (1,014,459) drew the Federation cursor at (1,004,426). The 17 moving samples cannot define a correction. Using either the startup rectangle or a constant offset across the whole run would be wrong.

## Staged window and pointer correction

C starts the independent UE host hidden. The observer records the serial of the first native left-button or Enter release while SFC has focus. The supervisor waits for a newer usable image, or the first tactical pose if no release is observed. Only a verified foreground pair can proceed. The host is shown without requesting activation. The foreground native producer gets one chance to transfer control. There is no retry loop, system input injection, mouse warping or game configuration edit. The original window remains available for recovery.

The host converts full-size client points through screen space for move, button and wheel events. The game supplies the pointer pixels. The trial suppresses UE's extra arrow in its own client, maintaining absolute mouse input. For matching, verified clients whose outer corner stayed fixed while a border appeared, the coordinator moves only the background native window to put both client origins together. This recovers the far edges. It does not change size, focus or window order. On focus loss or shutdown it restores the earlier position only if the original PID still owns that exact placement. The log keeps bounded geometry and restoration evidence. The new passive roster record in `zoom-poses.json` distinguishes the first observed intact cohort, confirmed owner retirements and a new intact cohort. It cannot establish a second enhanced mission budget reset.

- The previous routing code failed the new shifted-client test. Both x86 and x64 passed the correction with 37 deliveries each, four DPI scales, both signs of displacement, drag, wheel, releases, corners and no unrelated delivery. Both descriptor tests passed.
- The first framed fixture supplied an interaction serial at 231139. The stronger 231236 and 231427 cases posted a real click **only inside the fixture**. The observer saw release at source 20, a newer image allowed handoff and UE stayed hidden until then. The different (8,31) frame was measured and aligned to (0,0). Four click patches, four corners and restoration of the exact prior window position passed. The 231424 fixture separately exercised the tactical path without a menu event.
- Qualification from 231359 to 231433 passed all ten paired cases and the 1080p ReShade runtime proof. All four independent images matched. The sustained fixture recorded 90/90 new frames and 438 repeats. The brief switch and framed fixtures counted one and three busy-slot drops respectively. Abrupt peer loss and stalled-source tests gave the expected codes 9 and 8 with no stuck controls. Inspector rendering, ship insertion, 50 ms startup and 33.33 ms steady budgets remain untouched.
- Candidate receipts under `artifacts/engine-pairing` are `c6741f927b8870cf4ffea89122d53b59e0e96957f7ae397a14d2492b4e6d101e` (UE) and `74380fbc5d9a61695f56e25d05e74375bf085fcfc7f61613805acb71f9b9680d` (observer). UE Shipping SHA-256 `5f9fca89ca9f4ff921314bff63413147f70773ccc18551cac55d3dc141b10868`. Live verification remains mandatory.

## UE-first investigation

On December 30 the staged C run at 231634 recorded 3,374 native images and 3,367 queued to UE. The seven busy slots included three during handoff. The first 400 images were already queued while UE was hidden. SFC exited normally and the protected settings and proxy checks passed. The two-second image watchdog fired near exit (8), so the report remains partial. The 6,356 routed messages had zero delivery errors or held inputs at teardown. All 12 unambiguous stationary points out of 24 captured agreed with the native tip and the routed point. The origin reverted from (0,0) to (10,33) by 13.107 seconds even after verified placement. Physical edge reach, audio and two missions remain open.

For 3F.1, compare the ReShade full-support logs under the nine December 30 in-game folders, using the local log clock and the performance sample Unix timestamps (Eastern, UTC−5). Each created a windowed 1×1 probe and a windowed 1920×1080 discard chain on the same window, then requested fullscreen. First SFC foreground samples preceded that request by 2,153, 1,634, 1,821, 1,788, 1,700 and 1,789 ms in the six monitored launches from 204600 onward. Sampling shows process focus, not the first HWND. In the four C runs no post-source sample reported a hidden or minimized native window. Covered operation does not establish hidden startup. See [the source event](../../tools/ue_wrapper/pairing/paired_final.h) and [the earlier DirectDraw surface study](../m0/probes/M0-RT-001.md).

Rechecking saved raw images against the [independent oracle](../../tools/ue_wrapper/pairing/proof.py) confirmed the 220525 [windowless x86 producer](../../tests/paired_producer.cpp) matched 8,294,400 pixels in four 1080p frames. The 231433 post-overlay test separately matched 8,294,400 pixels against the native buffer. The real game still submits a presentation. [ReShade 6.7.1](https://github.com/crosire/reshade/blob/v6.7.1/source/dxgi/dxgi_swapchain.cpp#L258-L345) supports a fullscreen veto and emulated query. Its final-image event cannot cancel Present.

## UE-first launch order

The [opt-in C path](../../tools/ue_wrapper/pairing/paired_game.py) opens the silent UE host with a loading view, verifies its visible primary window and opens a private session. The isolated [startup launcher](../../tools/ue_wrapper/pairing/paired_start.h) keeps the existing suspended-child identity and hash checks. It flushes the PID notice before waiting for permission. The supervisor binds that PID and verifies two loading backbuffers, no native image, the foreground owner and 1920×1080 client geometry. The launcher repeats its own session, peer, HWND, controller and liveness checks. The eight-second launcher timeout applies only to a still-suspended process. No ship admission timing changed. A dry run exercises the actual launcher with `--check-game`. The trial uses the existing full-support graphics transaction. The shared coordinator is byte-identical to its qualification and the [launcher parity test](../../tests/test_engine_pairing_startup.py) checks its launch logic against the isolated path.

Initial tests from a background shell drew loading frames without receiving Windows foreground permission. In the control test at 235854 the host received 456 images with no input ownership. The standalone verification command launched in a regular visible console received focus normally. The [Windows activation rules](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setforegroundwindow) still apply. There is no forced activation loop, desktop input or change to Windows focus preferences.

At 000217 and 000222 UTC December 31 the first foreground trials passed but the synthetic app itself requested a nonactivating show. Requiring a normal show on a popup exposed an immediate takeover before the graphics device existed at 000559 and 000752. For a more representative comparison, the Orion Pirates 2.5.5.2 [startup reference](https://github.com/marinohardin/SFC2-decomp/tree/f44d5ef7a04112f225a0d33a3221d4074d569bf4/op/unsorted) uses a framed first window, the starter's show value and a later fullscreen style change. This informed the fixture. No code, binary layout or address was transferred. The local supported game is 2.5.6.4 and its first window behavior needs direct verification.

The framed test at 001031 kept UE in front at first and failed when the client changed its frame before full-size graphics initialization. Moving the activation guard to the device event exposed a second fixture issue. The test SDK normally unloads the observer between devices. The copied game registers it before the first window. The startup fixture now holds its own isolated observer for its full process lifetime. The [window policy](../../tools/ue_wrapper/pairing/paired_window.h) runs on the application's own UI thread and matches the verified client window. Only the real full-size swap chain can acknowledge emulated fullscreen. A 1×1 probe produces no game source, ownership or fullscreen acknowledgement.

At 001330 the four middle clicks and both lower corners matched the rendered pixels. The two upper 192×192 regions differed at exactly 13,408 and 13,116 pixels, matching the independent native startup banner footprints in frames 2–4 of 235809. At 001435 the stricter window-order check found that a visible native window can cover UE even with no recorded focus takeover. Only UE's own active loading view now uses temporary topmost order. It drops that order before game input or on cancellation.

## UE-first standalone results

All times below are December 31 UTC, still December 30 Eastern. Evidence is under `artifacts/engine-pairing/session` and `proof`. The nine retained December 30 ReShade logs register the SFC class on the same thread that creates the real swap chain and requests fullscreen. The target for the guard is the verified application's own UI thread. No desktop hook, physical input, game startup or driver change was used for these tests.

At 001856 and 002027 Windows left [no foreground window](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getforegroundwindow) after a rejected native activation. Waiting 56 ms did not restore it. At 002637 Windows declined UE's own foreground request. In 002751 the cooperating native thread successfully offered its vacant foreground to the verified loading host at first draw. The [one-shot request](../../tools/ue_wrapper/pairing/paired_final.h) requires a prior veto, a live image, no competing foreground owner and a verified peer. A refusal ends startup. The producer never retries. A normal start needs no request. Windows [activation policy](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setforegroundwindow) applies. The UE host waits for actual focus. No input is forwarded during the gap.

The banner was still present on frame 485, eight seconds into the test. Each upper patch exactly matched the corresponding marked native reference with its overlay. The [fixture add-on](../../tests/paired_effect.cpp) now reads both native upper patches at the final event before DISCARD, for at most 24 frames during the two upper clicks. The [checker](../../tools/ue_wrapper/pairing/pointer_review.py) compares every RGB pixel to the same source number, including the banner, and separately checks 64 underlying rows against the alternating pattern. The other six patches use the full original pattern. No added CPU pixel reads occur in the game path.

The first repeat fixture used a standard border and actually moved by (8,31). The live 231634 client used (10,33). The final test [recreates the additional two-pixel edge](../../tests/paired_runtime.cpp) and rejects earlier or partial receipts. The production alignment still derives the offset from current window coordinates. [The stored command](../DIAGNOSTICS.md#ue-first-startup-check) exercises this path without changing ordinary play.

Final UE host receipt `6f6f27185030e422f09f0bfd26c8a251ae39b27c56592304534dfd57a2e94386` and observer receipt `38e7865a41ab487ca4c35c69bd58feae2c2256f3c7728d196652bbb0b289c7c8` qualified together. The primary remained 1920×1080 at 60 Hz with 96 DPI. The packaged tests used synthetic 32-bit windows and an isolated UE Shipping host.

| Session UTC | Exercise | Verified |
| --- | --- | --- |
| 003717 first-repeat | Client origin (10,33), then the same native reset | 1940×1123 outer frame, two measured alignments to (0,0), one retry, verified restoration, 125 images |
| 003723 first-quiet | Native launch without an activation attempt | No request for focus, 106 images |
| 003728 first | Normal first show plus early and late activation attempts | Three blocked requests, one vacant-foreground handoff, 108 images |
| 003819 first-cancel | Deactivate the loading window before permission | Temporary order removed, zero native frames, launcher returned 5 without releasing the child |
| 003822 first-recover | Key, character, drag, wheel, held key and button on focus loss, then close UE | Exactly two held releases, no stuck input, native window available |
| 003825 first-stall | Stop native frame delivery after 12 images | Expected error 8 and native recovery |

The first three sessions each recorded four loading submissions before release. The 1×1 probe had no ownership and the full-size chain stayed windowed while the process saw a successful exclusive request. UE was above the producer and had dropped temporary topmost order at input readiness. Across these three starts the test peer counted 48 button messages for 24 clicks including 12 corners. Independent rereading of every 192×192 patch and routed/native positions found zero mismatches. There were zero native focus violations. The first and repeat trials exercised the single empty-foreground request. The quiet start required none.

The ten existing window checks from 003830 through 003858 also passed. The 003747 full-size test yielded four exact independent post-overlay comparisons (8,294,400 pixels). The remaining ten GPU tests through 003812 passed RGBA, BGRA, MSAA and expected failures for adapter, handle, device, session, stale frame, resize and recreation. Both x86 and x64 passed 31 invalid descriptor cases plus ordering and reuse, 37 input deliveries over four DPI scales and zero leaks. All 50 pairing Python tests passed. The isolated launcher accepted matching inputs and rejected an incorrect component hash before process creation. Untimed calibration, two-mission zoom, B, staged C and UE-first C preflights passed. The frozen 593-file manifest and protected settings matched.

Next is [3F.4](../../openspec/changes/evaluate-ue-engine-pairing/tasks.md) with the [player](../DIAGNOSTICS.md#ue-first-startup-check). No real SFC session was run for 3F.2 or 3F.3. The [startup timestamps](../../tools/ue_wrapper/pairing/paired_session.py) are relative to the release permit. `first_native_focus_ms` retains the original [Windows event time](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nc-winuser-wineventproc) when the verified native PID received foreground. `startup_observed_ms` records the supervisor's first nonzero observation of each startup field. The latter can lag, especially if exit processing blocks. Do not infer event order within a tick or confuse a requested return to SFC with a takeover. Synthetic messages cannot qualify physical mouse reach, sound, simulation or the player's actual task switch. D, private presentation and enhanced second-mission timing remain gated.

After verification, removed 86 disposable `dxgi.dll` copies from this session's completed synthetic tests only (367,403,008 bytes). Each matched the retained ReShade 6.7.1 dependency by SHA-256. The game directories, active builds, settings, rollback inputs, captures and logs were untouched. Rechecked the 16 window cases, 24 click patches, full-size captures and all five launch preflights after cleanup. The remaining allowances were 1,491,103,130 bytes overall and 790,109,682 bytes for the game evidence group.

## UE-first copied game stopped before the first image

OpenSpec 3F.4 remains open. Trial C `20261231-005458-452144-in-game` used the qualified host and observer with both `ue_first` and `pointer_check` enabled. The game ran for 162 seconds. UE had foreground and submitted four loading backbuffers before the launcher released SFC. The SFC process received foreground roughly 157 ms after permission, coincident with the presenter stop. There were no subsequent UE foreground samples.

| Approximate time from release | Evidence |
| --- | --- |
| +81 ms | Performance sample still showed UE |
| +116 ms | ReShade logged the SFC add-on registration |
| +128 ms | SFC registered its window class |
| +157 ms | Native foreground event and first supervisor observation of stop |
| +219 ms | Independent performance sample showed SFC |
| +286 ms | First logged D3D11 device request |
| +1,848 ms | First request for exclusive fullscreen |

Compare `launcher.log` release QPC against the first 30 paired monotonic and wall-clock samples in `performance/samples.jsonl` and local ReShade times. The foreground event uses the earlier permit as its reference, so treat these offsets as approximate. The [activation guard](../../tools/ue_wrapper/pairing/paired_window.h) cannot arm until graphics initialization. This takeover preceded that boundary. The earlier 000752 popup fixture also took focus before device creation. The passing 0037 fixtures exercised a framed first show. The triggering game call remains unknown.

The independent event count was one. The [violation counter](../../tools/ue_wrapper/pairing/paired_session.py) excludes events observed with stop or error already set, so its zero cannot qualify this launch. The 57 outputs all preceded a source image. No handoff, forwarded input, game image, placement or pointer patch was recorded. The later 8,503 pose records do not verify mouse alignment. The game exited with code 0 before controlled gate removal (controller code 8, no controller left running). Proxy restoration and the separate 593-file baseline check passed. The run is partial.

Before another player check, reproduce activation on first show ahead of any graphics device, distinguish a startup takeover from recovery in the report and verify that UE keeps focus while preserving intentional task switching. Keep the click and second-mission checks open.

## Focus protection at window creation

December 30 Eastern, December 31 UTC. OpenSpec 3F.3a passed offline. The copied game was closed throughout this investigation. The 005458 test remains the most recent live attempt.

### Reproduction and cause

The old guard first looked for the game window during D3D11 initialization. The 005458 process already had foreground 129 ms before the first such request. The [32-bit fixture](../../tests/paired_runtime.cpp) now requests activation on the first show, before any graphics device. Both framed `010917` and popup `010928` gave the verified child one foreground event, stopped with zero shown images and returned 28. These reproduce the ordering and the failure. They cannot identify which exact API the game called.

An early veto fixed the short runs but exposed a second failure. At `011723`, four attempts were blocked with zero foreground events. Windows temporarily had no foreground HWND. UE gave up at 2,049 ms after class registration, before the source could draw. In a separate `011659` run Windows never gave the UE loading view foreground and the child correctly stayed unlaunched.

For staged sessions 223714, 224446, 230206 and 231634, align the first QPC in `presentation/image-timing.bin` to local time using the median wall-clock offset from the first 20 monitor samples. The delay from the first logged class registration to the first source was about 2,191, 2,182, 2,116 and 2,062 ms. The long fixture reproduces the five preliminary D3D11 device checks, 1×1 probe and real fullscreen transition observed in 005458, then holds the first source until at least 2,200 ms from registration. These waits exist only in the test.

### Change

- The [private observer](../../tools/ue_wrapper/pairing/paired_window.h) queues one deferred registration for its own initial UI thread. It performs no USER32 setup or waiting inside DLL attach. The [Windows creation notification](https://learn.microsoft.com/en-us/windows/win32/winmsg/cbtproc) comes before the normal creation messages. Only the approved unowned game class on that process and thread can bind. The fixture uses a different class and an ordinary linked startup DLL. See [DLL initialization guidance](https://learn.microsoft.com/en-us/windows/win32/dlls/dynamic-link-library-best-practices).
- Keep the UE loading view above the native client. On a verified veto, the native peer can offer UE a vacant foreground once at the full-size fullscreen request. If no request was used and a gap starts later, the first displayed image remains a fallback opportunity. No action over another owner, on the tiny probe, after refusal or after control begins. No timer extension. The two-second unowned foreground watchdog and the 50 ms first-second and 33.33 ms steady gameplay budgets are unchanged.
- An activation veto can leave a brief period with no owner. This is distinct from an SFC takeover. The [supervisor](../../tools/ue_wrapper/pairing/paired_session.py) counts a native event before the first source even on the same stop sample. It also checks events drained at shutdown. An intentional recovery after playable frames remains separately identifiable. A late or failed guard cannot authorize input. See [the control record](../D3D9_INTERFACE_CONTROL.md).

### Final offline qualification

Host receipt `036be0d54a97bcbe2f11ea4c11d6d0d181b115644c71abdfcff6209bc3af7c4c`. Observer receipt `b0e6d24a42f78bdadb7222c56201d5c8f6625155789b1fd390e09748b04b9732`. Evidence under `artifacts/engine-pairing/session` and `proof`, UTC 012150–012437.

| Exercise | Observed result |
| --- | --- |
| Framed pre-device activation, 012150, 012408, 012425 | 2,203, 2,200 and 2,208 ms before drawing. Four activation attempts blocked per trial. UE in front before first image. Zero SFC foreground events. |
| Popup pre-device activation, 012157, 012414, 012432 | Five attempts blocked per trial. Zero native foreground events. |
| Fast normal launches, 012202, 012420, 012437 | No deliberate preparation delay. All three guarded before WM_NCCREATE. |
| Input and geometry | All 88 synthetic clicks in 11 UE-first runs matched mapped coordinates and sampled colours, including 44 corners. Verified the repeated (10,33) border reset and restoration. |
| Recovery | Quiet launch needed no focus request. Cancellation withheld release. Closing UE released both held controls. A stalled source returned the expected error 8 and exposed the native client. The test DLL verified removal of the activation guard after control began. |
| Other checks | 52 Python tests, x86/x64 contract and input checks, all 18 window cases plus six repeats, and 11 image and fault cases passed. All 8,294,400 pixels in four 1080p comparisons matched exactly. |

Ordinary calibration, two-mission zoom, B, staged C with pointer samples and UE-first C with pointer samples all passed preflight. The isolated launcher accepted the verified files and rejected a wrong component hash without launching the game. All 593 protected files still matched the frozen control. Removed only 38 duplicate fixture copies of the pinned graphics dependency from this run after matching their SHA-256, recovering 162,340,864 bytes. Kept the original dependency, captures, logs, receipts and active builds.

### Remaining live check

Use the [UE-first startup check](../DIAGNOSTICS.md#ue-first-startup-check). OpenSpec 3F.4 still needs real menu clicks, sound, task switching, two missions and normal exit. A delayed worker, a different window class or thread, or a longer gap before fullscreen can still stop the trial safely. Keep the first visible screen and user report separate from the timestamps. Synthetic clicks cannot prove physical pointer alignment. This native-image experiment does not test enhanced ship rendering or its second-mission deadline reset.

## UE-first live check after creation protection

December 30 Eastern, December 31 UTC. The player completed one mission. Run `20261231-030319-879031-in-game` under `artifacts/remix-runtime/runs/` is **partial**. It used C with `--ue-first --pointer-check`. This run measures the native image path. It provides no evidence for the enhanced renderer's second-mission deadline reset.

### What the presenter saw

- In the previous 005458 launch SFC took foreground at about +157 ms. This time UE had foreground and submitted four loading images before releasing SFC. The guard was observed at window creation (+156 ms) and first blocked activation before device setup (+203 ms). It blocked four attempts in total. The foreground watcher recorded zero SFC events and zero violations while monitoring.
- Of 44 samples after release, four showed UE active (+6 to +158 ms), 37 showed neither process reporting active (+208 to +2,025 ms), and three showed UE active again (+2,075 to +2,187 ms). The fullscreen return was observed at +2,078 ms and the first game image at +2,140 ms. Sampling and marker clocks differ slightly. The gap does not establish which window was visible. Uninterrupted foreground is unproven.
- At the first image both client rectangles were 1920×1080 at (0,0), 96 DPI. The earlier border offset was absent at that sample. `presentation.json` shows one distinct image and 50 repeats before stop. The input path requires two fresh images. There was no handoff, no forwarded input and no pointer samples. This does not test physical click alignment. Unlike staged 231634 (3,367 shown and 6,356 input events before stop), the presenter never reached interactive play.

### Why the mission continued

`gate-controller.log` recorded `M1StartW failed: 5` and the controller exited 7. `gate/M1-thread-transaction-failure.log` identified a startup `SuspendThread` failure on thread 21040 with Windows error 5 and zero rollback resume failures. The saved `ReShade.full-support.log` last recorded this thread compiling a shader at 22:03:23.873, about 45 ms before the failure receipt was written. A worker exiting during startup is plausible. These timestamps do not establish thread exit, a permissions problem or a ReShade defect.

The presenter reported no display or input errors and exited 0 during controller cleanup. No tactical poses were collected. The coordinator ended after 34.969 s with SFC still running. The copied game's log continued to 22:05:37.444. The user's mission ran beyond UE observation. Its clicks cannot count as paired input.

### Recovery and next check

Confirmed SFC and trial helpers had exited. The generic interrupted-session selector does not recognize `PAIRED-NATIVE-001`. Verified the exact run, manifest, component and launcher pins, receipt, protected files and backup, then used the paired session's own `Session._restore_graphics` cleanup. Only the temporary `dxgi.dll` differed before recovery. All seven critical files matched afterwards, including the unchanged configuration. Saved the final ReShade log and a separate `recovery.json`. Historical `result.json` remains PARTIAL. All 593 frozen control files matched and the calibration, two-mission zoom, B, staged C pointer and UE-first C pointer preflights passed without launching a game.

Keep [3F.4](../../openspec/changes/evaluate-ue-engine-pairing/tasks.md) open. Use a short [menu and pointer check](../DIAGNOSTICS.md#ue-first-startup-check) before investing another mission. If the presenter exits or SFC takes over, exit normally without switching back and report the first screen. A stable handoff needs real pointer evidence before sound, task switching and two missions can close the trial.

## Startup dependency investigation

### Assignment C030319-R

At 03:31 UTC on December 31, assigned one independent verifier (gpt-6.1-sol medium) a read-only review of the copied-game recovery and reporting obligations for the interrupted 3F.4 trial. The lead traces presentation startup separately. Checkout `C:/Project/SFC Modernization/SFC-Modernize Engine` on `codex/ue-engine-pairing` at `315142f813dc76c56774878b6b403bf7ec0d5af7`. The 49 relevant modified and untracked pairing, test, docs and OpenSpec files before this entry had aggregate SHA-256 `466672a44708e60e8a7f542fd8dc6ff45aededea7c6f6f1cacd4b60c9259805d`. Unrelated attachments and memory audit excluded. Read AGENTS, the verification brief, 3F.4 and the 030319 evidence. Report risks, file references and offline regression needs. No writable paths, game, GPU, recovery, builds, receipts, processes, publication or delegation. The lead owns those resources and all edits. Stop at completed review, ambiguity or 3% weekly remaining. Record elapsed time and integration needs separately from shared usage.

The independent verifier completed the read-only review at 03:32 UTC after about 64 seconds. No files changed. It identified two issues. Optional timing cleanup could interrupt rollback, and the generic recovery selector skips paired trials. The lead verified both findings, implemented the changes and ran the tests below. The reviewer did not run a second workload or access the desktop. Individual usage and comparable solo time were unavailable, so no savings estimate is claimed.

### UE-first startup without tactical capture

Live run `20261231-030319-879031-in-game` reached a first native image after 2,140 ms. Graphics startup reported `ready=1 startupRestored=1 startupVerified=1 error=0`. The independent camera controller exited with code 7 after Windows error 5. While the presenter waited for its second image, the passive tactical reader reported `Source process stopped or changed`. The coordinator then closed the presenter. The offline regression reproduced that one-image failure before the fix. The original Windows denial remains unexplained. There is no evidence requiring a privilege, driver or ReShade change.

[UE-first C](../../tools/ue_wrapper/pairing/paired_game.py) now starts the presentation and input path without configuring or starting the tactical camera controller or opening its reader. Both the verified game exit monitor and bound presenter remain mandatory. The wait still requires fresh images, correct geometry, foreground and input readiness. The observation period starts after handoff. The startup and recovery time limits, 285-second overall budget, render quality and 50/33.33 ms ship deadlines are unchanged. Native B and staged C keep the camera and pose traces. UE-first records `paired_control.tactical_pose_capture=false`. It cannot prove a tactical mission transition or the enhanced timing reset. The change is confined to the paired launcher and its recovery. There is no renderer or inspector change.

[Standalone verification](../../tools/ue_wrapper/pairing/presenter_test.py) now drives the real coordinator handoff with the packaged UE host and synthetic game window. The slow-start receipt binds all six supervisor inputs. The prior receipts correctly failed the new readiness check. Under `artifacts/engine-pairing/session/`, the ten sessions from `20261231-034313-899995-first-early` through `20261231-034358-889981-first-early` passed with one host and observer build.

| Offline case | Result |
| --- | --- |
| Slow startup ×3 | Four activation attempts blocked per run. First images after 2,207 / 2,203 / 2,206 ms. Input enabled at 2 / 2 / 3 images. Totals 108 / 108 / 107 fresh images. |
| Normal, popup, repeated border reset and quiet startup | These four and the three slow starts matched 56/56 synthetic clicks including 28 corner clicks with no focus violations. |
| Close, stall and cancel | Native recovery on close and stall, both held actions released on close, expected stall code 8. Cancellation left launch permission unset. |

[Cleanup](../../tools/ue_wrapper/pairing/native_control.py) reports timing or trace errors without erasing the original failure or interrupting restoration. [Paired recovery](../DIAGNOSTICS.md#paired-recovery) handles only a completed, deferred test transaction after game exit. It verified a disposable copy of the original report and backups in read-only mode and refused a second recovery of the actual run. Only the disposable fixture exercised restoration. The 62 engine-pairing, 17 startup safety, two recovery registration and three runtime support tests all passed. Removed 11 temporary, hash-identical local copies of the pinned graphics dependency from these sessions and the earlier 033940 rehearsal (46,993,408 bytes). Receipts, captures, logs, builds and original dependency retained.

All 593 baseline files matched manifest `e88b593f23ae22b1e4be814f9270262d093763db050b82819f256ee638c6467c`. Calibration, two-mission zoom, B, staged C pointer and UE-first C pointer preflights passed. No gameplay launch. [3F.4](../../openspec/changes/evaluate-ue-engine-pairing/tasks.md) remains open. Next is a short [live menu check](../DIAGNOSTICS.md#ue-first-startup-check) to establish physical cursor alignment. Sound, task switching, two missions and the staged comparison follow a usable handoff.

## One-image startup stall

### Copied game 035500

In `artifacts/remix-runtime/runs/20261231-035500-437328-in-game`, UE opened first and the control explicitly omitted tactical camera capture. No controller ran. The player saw a stalled image, then SFC continued on its own. SFC exited normally. The seven copied files matched the launch hashes, the accepted game and launcher checks passed, and the temporary proxy was restored. Result **PARTIAL**.

| Observation | Evidence |
| --- | --- |
| Startup and focus | Four vetoes, zero observed native takeovers and 36 polls with neither client active. The native UI returned vacant foreground on fullscreen. The two clients matched at 1920×1080 and (0,0). |
| First image | Supervisor observed it and the aligned route at 2,015 ms after release. One native event, one publication, one UE output. Source callback to UE recording was 4.586 ms. |
| Second image | No second source callback. Zero busy, pending or invalid transfers. UE repeated the first image 721 times, then hit error 8 at 4,015 ms. No input handoff, no clicks and no camera recording. The trial cannot establish alignment of physical clicks. |
| Earlier comparisons | From the first two source timestamps in each retained `image-timing.bin`, B took 318.14 ms. The four staged C runs took 233.42, 374.60, 219.00 and 208.03 ms. The prior UE-first camera failure ended before an equivalent measurement. |

The performance series shares the monotonic clock with the image records. During approximately +0.31 to +1.96 s from the first callback, SFC used roughly one core and held about 209 MB of working memory. The GPU was around 5–6% at 2,610 MHz. By +2.10 s the SFC working set was 258 MB and at +2.26 s it reached 297 MB. The SFC graphics log resumed texture work about 0.2 s after the watchdog. This is consistent with a native activation dependency. A long initialization step cannot be excluded. There is no evidence of a blocked second GPU transfer. The technical marker for the next test is the first successful native Present return and a second finished source image before recovery.

### Queue-local activation trial

A zero-size, never-shown test window received one each of WM_ACTIVATE, WM_SETFOCUS and WM_ACTIVATEAPP with its own [SetActiveWindow](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setactivewindow) call. It had no prior active window. The foreground stayed unchanged throughout. This establishes the Windows behavior on this PC. Only the copied game can confirm its response.

In the isolated UE-first observer, [afterNativePresent](../../tools/ue_wrapper/pairing/paired_window.h) uses the public `finish_present` callback. It may activate the verified UI thread's own window once after its first successful full-size presentation, provided a native request was previously vetoed, the UI queue has no active window, and the verified host still owns foreground. The existing guard stays in effect for other requests. No desktop focus request, synthetic activation message or retry is added. The observer records the result in the existing ReShade log. B and staged C keep their original behavior. The two-fresh-image requirement, two-second recovery, game budgets, renderer, inspector and saved profiles stay unchanged.

The [offline peer](../../tests/paired_runtime.cpp) now waits after image one for a real local activation in the slow-start case. The new `first-one` negative case withholds the second image regardless of activation and requires native recovery with no input. Recovery checks now require actual native foreground. The [reviewer](../../tools/ue_wrapper/pairing/paired_review.py) can check a camera-free trial against its timing file. It requires both the matching UE-first policy and report. The launcher distinguishes a missing second source image from an ordinary stall.

All 87 Python checks passed, plus x86/x64 input and transport tests. The ordinary calibration and zoom preflights passed, with all 593 frozen files matching. Observer receipt `9f9194a8b21c360325f28026cf7de0cb517157265cfe3bfa7a4c15d2d5e3b0e7` requires fresh image and window evidence. The pre-change desktop attempts at 040033 and 040058 stopped before starting the synthetic peer because Windows withheld foreground. No SFC launched. The [offline verifier](../../tools/ue_wrapper/pairing/verify_startup.cmd) now runs the missing four-image proof first, then the uncovered window cases. Do not use earlier receipts to clear the new build.

For the two cancelled rehearsals, verified the session receipts, absent peers and the dependency digest against the pinned source, then removed only their two disposable `dxgi.dll` copies (8,544,256 bytes). Kept both reports and the pre-trial observer rollback. The current paired build remains gated until the foreground test suite finishes.

### Foreground-safe activation notice

The packaged test rejected the first candidate. Under observer `9f9194a8`, the four 1080p comparisons passed, but `042430-first` and `042709-first-early` both stopped after one image. The observer reported a foreground change during `SetActiveWindow` and the supervisor recorded one native takeover per run. The invisible window test did not predict the behavior of this visible fullscreen client. These are offline failures of the proposed remedy. The earlier game run 035500 never used that remedy.

The isolated [observer](../../tools/ue_wrapper/pairing/paired_window.h) now delivers one synchronous [WM_ACTIVATE](https://learn.microsoft.com/en-us/windows/win32/inputdev/wm-activate) notice on the verified game window's own thread when startup activation was previously blocked. The full-size chain must have presented and published its first image. UE must own foreground. The creation guard continues to reject activation and blocks the [default keyboard focus attempt](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setfocus) during that notice. A changed focus stops the trial. There is no added foreground request, change to input routing or timeout extension. The local reference version of the legacy surface manager handles this message in its pause logic. Whether the installed game advances on that signal remains a live question.

#### Packaged offline checks

On December 30 Eastern, using UTC run IDs from December 31 under `artifacts/engine-pairing`, observer `885501c517d0b62224fe5e6dded2d1082f1d27aaf07121702239341b900f7df9` and unchanged Shipping host `036be0d54a97bcbe2f11ea4c11d6d0d181b115644c71abdfcff6209bc3af7c4c` passed all 19 window cases plus two repeat runs. No game, physical input or settings change.

| Exercise | Observed result |
| --- | --- |
| Image proof `043009-992860-runtime` | Four 1920×1080 comparisons, zero differences in 8,294,400 pixels. Both peers exited cleanly. |
| Delayed client `042933` and `043125` | Five graphics probes and first-frame waits of 2,211 and 2,209 ms. The [test peer](../../tests/paired_runtime.cpp) held frame two until the activation notice. Each received exactly one. Zero native focus events, keyboard focus or takeover. Source gaps of 4.449 and 4.648 ms followed by 106/106 and 108/108 images shown for the entire respective runs. Control began after three and two distinct images. The simulated gaps do not predict SFC loading speed. |
| One-image failures `042944` and `043120` | Each withheld frame two despite the notice. Exactly one image shown, 721 repeats, then error 8 at the unchanged two-second timeout. No input, command or held action. Both restored visible, active native control. |
| No blocked activation `042949` | No notice, no foreground recovery request, 107 images shown. |
| Other checks | 56 pointer sample checks including corners across UE-first and control trials. Repeated border shift corrected. All eleven UE-first attempts had zero focus violations. Deliberate recovery could return foreground. Cancellation, held control release, stalled and closed peers, staged handoff, native observation and repeat launch passed. |

The [qualification rules](../../tools/ue_wrapper/pairing/paired_game.py) reject missing or duplicate notices, notices on the quiet path, and a local active window or keyboard focus after the first presentation. All 87 Python checks and x86/x64 input and transport tests passed. The original 593-file baseline matched, including the 200% Adaptive, geometry coverage and 16× filtering settings. The five read-only checks passed for calibration, timed zoom, B, staged C pointer and UE-first C pointer. The 50 ms startup and 33.33 ms steady ship limits are unchanged. Removed only 26 disposable `dxgi.dll` fixture copies (111,075,328 bytes) after verifying exits and SHA-256 against the pinned dependency. Kept the source, both builds' reports, logs, timing and image evidence.

**Next [menu-only check](../DIAGNOSTICS.md#ue-first-startup-check).** Compare the first two actual source timestamps and the observer log against 035500. Verify sustained output before evaluating click alignment. OpenSpec 3F.4, sound, task switching, the two-mission trial and comparison with staged C remain open. The separate enhanced second-mission reset still needs real evidence.

## Waiting for the second image

### Copied game with the activation notice

The December 30 ET run `20261231-043909-701283-in-game` used observer receipt `885501c5` and host `036be0d5`. The native log confirms that the first full-size Present returned and the [one-shot notice](#foreground-safe-activation-notice) reached the game with UE still in front. The game made four blocked activation attempts. The supervisor first observed native output 2,046 ms after releasing SFC and a shown image at 2,062 ms. The first callback to UE submission took 5.798 ms. At 4,062 ms the trial reported error 8. It had one game image, 721 repeats, zero drops, zero focus violations, no input and no click sample. This repeats the failure in `035500` even though the notice was delivered. SFC resumed normally on its own and exited. Protected settings, proxy and launcher recovery passed.

In both runs, game memory stopped growing between the first image and recovery while the process continued to use CPU. In `043909`, the working set held near 177 MB, then increased to about 230 MB and 269 MB as SFC regained foreground. The next native graphics log activity was about 2.20 seconds after the first return. This timing suggests that activation matters, but loading and recovery coincided. Neither observation measures time to a usable menu. The first two images were only 208–375 ms apart in the native and staged comparisons.

### Diagnostic and control

The original host reproduced the early cutoff with a [synthetic peer](../../tests/paired_runtime.cpp) programmed to wait six seconds after its first image. Session `044529-492703-first-slow` stopped after two seconds with one image, 721 repeats, error 8 and zero input. The previous observer, host, receipts and sources are preserved in the verified local rollback `artifacts/engine-pairing/rollback/043909.zip`.

The [one-run option](../DIAGNOSTICS.md#ue-first-startup-check) only changes the gap after the first image in UE-first C. After two seconds it shows the loading view and counts those outputs separately. The supervisor keeps its original 18 seconds from presenter creation. The host keeps its 20-second backstop. Two fresh images, focus and aligned clients are required before control. The [observer](../../tools/ue_wrapper/pairing/paired_window.h) also records the second full-size return on the original chain after recovery, if one occurs. The [reviewer](../../tools/ue_wrapper/pairing/paired_review.py) distinguishes that return from a second image in the bridge. A missing marker is inconclusive. There are no new settings, CPU image readbacks or changes to the normal renderer.

### Packaged loading check

On the first two launches, `045305` and `045342`, UE could not acquire foreground. It stopped before creating a client. On a free desktop, the complete run passed all 22 cases with observer `e1e34f67` and host receipt `4965ae1d`. All twelve UE-first cases reported zero focus violations. The four 1920×1080 comparisons in `045526-460239-runtime` matched all 8,294,400 pixels. There were 56 isolated pointer checks.

| Fixture | Result |
| --- | --- |
| Original behavior, `045617-first-one` | One image, 721 repeats, no loading outputs, error 8 and zero input. Native control recovered. |
| Slow second image, `045542-first-slow` | First and second native returns 6,017 ms apart. The loading view resumed 2,000 ms after the first observed output. UE held foreground through 1,450 loading outputs, received all 106 images and accepted control after the second. All eight pointer checks passed. |
| No second image during the trial, `045622-first-timeout` | Stop at 18.002 seconds. One image, 720 repeats and 5,013 loading outputs with no input. After visible recovery, the fixture drew again. The observer measured a 15,948 ms gap, with native foreground and 10 ms since the recovery activation attempt. The bridge still counted only one image. |
| Stall after 12 images, `045642-first-after` | No loading outputs. Error 8 after 2,000 ms and visible native recovery. |

The observer's second return is timing evidence only. The fixture deliberately resumed after recovery. The copied game's response to the longer wait is unknown. The next test needs the sponsor at the actual menu. Run with `--loading-check` once and compare against `043909` and `035500` before considering any change to game activation.

All 89 Python checks and both architectures' input and transport checks passed. The original 593-file baseline and six read-only preflights passed, including normal calibration, timed two-mission zoom, B, staged C with pointer capture, UE-first C with pointer capture and the one-run loading variant. Quality remains 200% Adaptive, geometry coverage and 16× filtering. Ship deadlines stay 50 ms on startup and 33.33 ms steady. Retired only 26 disposable fixture copies of the identical pinned `dxgi.dll` (111,075,328 bytes) after checking hashes, location and process exits. Preserved proof images, session evidence, rollback and active builds.

## Native output resumed on recovery

### Copied game, December 31 ET

Run `20261231-050030-217838-in-game` used the 050030 rollback's observer receipt `e1e34f67` and the same host package `4965ae1d` as the [longer loading check](#waiting-for-the-second-image). The player saw the native game past the loading screen as soon as UE released it. The old control and the diagnostic both delivered the window activation notice. Both showed only one game image. No handoff or click test occurred.

| Observation | 043909 control | 050030 loading check |
| --- | ---: | ---: |
| First game image observed in UE after releasing SFC | 2,062 ms | 1,859 ms |
| Observed stop after releasing SFC | 4,062 ms | 16,781 ms |
| Distinct game images shown | 1 | 1 |
| Repeats / loading outputs after image one | 721 / 0 | 720 / 4,650 |
| Native focus violations / forwarded input | 0 / 0 | 0 / 0 |
| Reason | Two-second stall, error 8 | Supervisor startup limit, 18.0047 s from presenter creation |

The observer logged the first native return at 00:00:33.686 and the next at 00:00:48.623 on the same thread and swap chain. The second was 14,937 ms later, 24 ms after the first observed recovery activation attempt. The trial was already stopped and SFC was foreground. That second return cannot count as a paired image. The interval includes work before a possible second submission. This build measured returns only.

SFC used about one core during the wait. The working set stayed around 161–167 MB between +0.32 s and +14.80 s, then rose to about 239 MB at +15.11 s as native foreground returned. This repeat at a very different timeout points to an activation or visibility dependency. It does not prove that Windows blocked a particular call, that the game finished loading before the stop, or that activation alone caused recovery. Recovery changes focus, visibility and the bridge's state together. There is no evidence for another timeout increase.

The copied client exited normally in the 27.391 s session. All seven protected hashes matched in each installation, the launcher settings matched, the broad proxy was restored and UE exited with code zero. The session was partial. Checks against the recorded manifest and paired launcher matched. The base coordinator's `startup-launcher.bin` records the ordinary launcher. Use `paired_startup_launcher` and `paired_control.launcher` for this trial. A verified 56-file observer rollback is retained locally in `artifacts/engine-pairing/rollback/050030-observer.zip` alongside the unchanged host.

### Application activation comparison

Windows distinguishes [application activation](https://learn.microsoft.com/en-us/windows/win32/winmsg/wm-activateapp) from [window activation](https://learn.microsoft.com/en-us/windows/win32/inputdev/wm-activate). The [isolated observer](../../tools/ue_wrapper/pairing/paired_window.h) tests one additional notification on the game's own verified UI thread after the first successful full-size presentation. It checks for the paired host in front, a blocked activation attempt, no local active window, no keyboard focus and no enabled input. It supplies the paired host thread ID, then rechecks ownership, focus, visibility and session state before sending the original window notice. No OS focus request, desktop input, persistent setting or extra wait is added.

The observer also separates the next ReShade `present` callback from `finish_present`. This locates an attempted presentation at the monitored graphics boundary. Earlier DirectDraw operations and game-internal decisions are outside this measurement. If the attempt occurs before recovery but the return only afterwards, investigate the presentation path. If both first occur after recovery, investigate upstream inactivity. If markers are missing or ambiguous, leave the cause open. No presentation marker alone qualifies player control.

### Packaged application checks

The 32-bit fixture checked the ordering of the two notices and the host thread ID independently in its own window procedure. It required UE in front with no active game window, keyboard focus or control command. The supervisor separately checked timing and input. These are simulations of two possible client responses, not measurements of SFC.

| Packaged run | Result |
| --- | --- |
| `051101-312734-first-app` | One application notice before the usual window notice. The next attempt occurred 1 ms after the first return and finished at +10 ms. UE retained foreground. All 107 images were shown, the first command required two and all eight pointer checks passed. |
| `051107-756688-first-app-timeout` | Same notice order. The fixture withheld the next frame. The supervisor stopped at 18.004 s with one image and zero input. The recovered client attempted and finished the next presentation 7 and 10 ms after the native activation attempt. Both markers report the session stopped with SFC in front. |
| `050955-first-slow` and `051037-first-timeout` | Zero application notices. The slow control entered at +6,003 ms and returned at +6,005 ms, then completed 107/107 images. The missing-frame control retained native recovery. |
| Later stall | The original watchdog still fired after 2,006 ms without a new image following frame 12. |

All 24 packaged window cases passed on observer receipt `632d3c4999c80425c2eeaf5ae980ba6515ba47d3f1ee70f8446f8b9912cb8e70` and the unchanged host receipt `4965ae1d`. There were zero focus violations in 14 UE-first cases, 64 pointer checks and zero differences in four 1920×1080 reference frames. The review verified both new logs against the corresponding session receipts. All 90 Python tests and the x86/x64 input and transport checks passed. All 593 baseline files matched. Seven read-only preflights passed for normal calibration, timed two-mission zoom, native B, staged C with pointer checks, UE-first C with pointer checks, the loading check and the additional application notice. Removed only 25 disposable copies of the pinned fixture dependency after confirming paths, SHA-256, results and process exits (106,803,200 bytes). Retained images, reports, rollback files and current builds.

The [next real menu trial](../DIAGNOSTICS.md#ue-first-startup-check) uses the additional application notice. Keep [3F.4](../../openspec/changes/evaluate-ue-engine-pairing/tasks.md) open. This test touches startup of the copied game only. It does not change the standalone inspector, ship renderer, graphics settings or 50 ms / 33.33 ms admission deadlines.

### Application activation in the copied game

The verified client in `20261231-051428-146511-in-game` used the previous [application activation comparison](#application-activation-comparison) on observer `632d3c49` and host `4965ae1d`. Both notices completed in order with UE in front. In 18.00081 seconds the host showed one game image, repeated it 720 times and recorded 4,559 later loading outputs. It dropped no submitted image, saw no native takeover and forwarded no input. The second native presentation entered the public callback 14,690 ms after the first return, already stopped with SFC in front and 24 ms after its recovery activation attempt. It returned 3 ms later. The observed delay precedes entry to this callback. The earlier observation that SFC was already past its loading view on recovery is consistent with this timing. It does not establish exactly when SFC reached the menu.

The [offline reviewer](../../tools/ue_wrapper/pairing/paired_review.py) now separates the one-image wait from the first four seconds of native foreground in the controls. It omits the first 500 ms after the source timestamp, gaps over a third of a second and the change of focus. It checks the process identity and uses only pairs of available cumulative 3D counters. CPU values are per-process medians in units of one core. The duration is the sum of measured intervals.

| UTC launch | UE foreground sampled | SFC CPU | SFC 3D delta | UE 3D delta | SFC 3D after return |
| --- | ---: | ---: | ---: | ---: | ---: |
| 035500 | 1.347 s | 102.5% | 0 ms / 9 pairs | 245 ms | 729 ms |
| 043909 | 1.360 s | 102.7% | 0 ms / 9 pairs | 379 ms | 758 ms |
| 050030 | 14.186 s | 102.5% | 0 ms / 94 pairs | 10,255 ms | 1,209 ms |
| 051428 | 14.011 s | 102.4% | 0 ms / 93 pairs | 10,718 ms | 769 ms |

All four controls recorded an unchanged SFC 3D counter during the wait and activity after recovery. The staged 224446 run recorded 21,126 ms of SFC 3D activity across 1,135 measured pairs with UE in front during tactical play. These are sampled engine times. They neither identify a busy function nor prove whether focus or visibility is the cause. Repeating the notices or increasing the timeout would leave that question open.

The copied game exited normally at 29.64 s and UE returned zero. Both critical file inventories matched and the proxy and launcher settings were restored. The subsequent 051756 synthetic run delivered 107/107 images and eight pointer checks. In 051802 the synthetic hold expired at 18.001 s and forwarded no input. Both had zero focus violations. The menu and physical clicks remain unverified.

### Brief native focus behind the loading screen

The sponsor approved a separate startup experiment after 051428. Under `--brief-focus-check`, the [isolated presenter](../../tools/ue_wrapper/pairing/PairedDisplay.cpp) and [verified child](../../tools/ue_wrapper/pairing/paired_window.h) keep the existing launch sequence until a stalled first image has already returned to the UE loading panel. The presenter checks identity, client alignment and window order, raises the panel without activation and makes one [Windows foreground request](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setforegroundwindow) for its own child. A refusal, unexpected window, timeout or peer failure ends the test. The game can receive direct Windows input during this interval. The bridge forwards nothing.

The game can offer focus back once after the second presentation returns. The host leaves the loading panel in place while the grant is pending. The [supervisor](../../tools/ue_wrapper/pairing/paired_session.py) requires the actual native window event, restored foreground UE, a newer source shown after return and aligned clients before it starts forwarding. The experiment has a one-second cutoff within the same 18-second startup budget. The independent 20-second backstop, later two-second stall watchdog and 50 ms / 33.33 ms gameplay deadlines remain in place. A successful grant is separate from a strict UE-only launch. The inspector has no native-game window or startup handoff.

Before the isolated rebuild, verified all 58 entries of `artifacts/engine-pairing/rollback/051428.zip` against their source bytes. To fit the build reserve, retired only 53 disposable `dxgi.dll` copies from completed, passing experiment fixtures, 226,422,784 bytes. Verified paths, exits, reports, observer receipts and the pinned dependency SHA-256 before removal. Kept all reference images, reports, protected assets and controls.

The packaged synthetic client ran behind the UE loading panel. On the successful path it withheld the second presentation until its own window had real foreground and keyboard focus. All times below are relative to the first native return unless marked as a focus interval. Use the local `artifacts/engine-pairing/session/20261231-*` reports and the corresponding `proof/20261231-053314-663149-runtime` for the image comparison.

| UTC start and case | Second attempt / return | Observed focus interval | Result |
| --- | --- | ---: | --- |
| 053236 brief focus | 2,019 / 2,021 ms | 16.524 ms | Second presentation during grant. The client offered UE focus back 11 ms after activation. UE resumed on newer output, showed 108/108 images and passed all eight pointer points. |
| 053245 held despite focus | 3,011 / 3,014 ms, after stop | 1,000.477 ms | One-second cutoff plus polling. One image, no forwarded input, native recovery visible. |
| 053252 cancellation | 2,029 / 2,032 ms, after stop | 16.556 ms | Synthetic competing activation notice to the test host. One image, no forwarded input, native recovery visible. No physical Alt+Tab was attempted. |

The positive case recorded one grant and no early input. The supervisor recorded source 2 when UE regained focus and required newer output before switching. The application-notice control at 053438 delivered 107/107 images without the grant. The separate 053433 stream froze after 12 frames and the later watchdog stopped it at 2,010 ms.

All 27 packaged cases passed, including 17 UE-first cases, with zero unexpected focus violations and 72 checked pointer points. Four 1080p comparisons had zero mismatched pixels. All 38 malformed report variants were rejected. The 95 Python tests, x86 and x64 input and contract checks, 593 protected file comparisons and eight read-only preflights passed. The checks cover the normal launcher, zoom trial, B, staged C, strict UE-first, loading, application notice and brief focus. The Shipping presenter receipt was `1e7066230de07a559104974bef7a55fb87029790119a333d461c1a147045b9f9` and observer receipt `0c25bd477bc4c6c2efa21759492541bdfd3ae563db8bbdd4f32d8fdf43e73883`. After verification, another 28 identical fixture copies of the pinned dependency were retired, 119,619,584 bytes. The reports and reference images remain.

This demonstrates the diagnostic can detect the difference between a second return during the grant and one produced by recovery. Whether SFC needs that grant, stays active after returning it, flashes through the panel or responds to correctly aligned clicks still requires the [copied-game menu check](../DIAGNOSTICS.md#ue-first-startup-check).

### Copied game with a single focus grant

In `20261231-053848-066414-in-game` the player reported that the view stayed with UE and clicks lined up. They later noted a possible small startup flash. The window events show one authorized native foreground interval with the UE loading window above SFC. Both clients measured 1920×1080 at (0,0), 96 DPI, without a placement correction. There were no unexpected takeovers. This demonstrates visible UE continuity with a possible flash. It does **not** establish uninterrupted Windows focus.

| Event | 051428 application notices only | 053848 brief native focus |
| --- | --- | --- |
| First gap, SFC 3D work | 0 ms in 93 sample pairs | 0 ms in 9 pairs before the grant |
| Second native attempt / return after first return | 14,690 / 14,693 ms, after recovery started | 2,032 / 2,035 ms, during the grant |
| Offer to return focus / supervisor observed interval | No grant | 27 / 32.878 ms |
| Distinct images recorded by UE | 1 | 7,561 of 7,561 |
| Forwarded input events | 0 | 7,137, no errors or held controls at stop |

The first source reached UE, but SFC recorded no 3D progress during the sampled wait from 0.5 to 1.98 s after that source. After Windows actually activated SFC the second presentation returned before the grant expired. The supervisor saw UE regain focus at source 2. It sampled source 3 on screen with input still off, then enabled controls. With UE back in front, SFC recorded 1,165.8 ms of 3D work over the next 12.07 measured seconds (80 contiguous pairs in the 2.25–14.5 s comparison window). This strongly supports a startup activation dependency. It does not identify which part of SFC or its graphics stack waits for it.

The [pointer review](../../tools/ue_wrapper/pairing/pointer_review.py) found 11 usable stationary matches among 24 samples, including three left-button presses and eight hovers spanning 472 vertical pixels. Every game cursor tip, native position and routed position agreed exactly. Moving and ambiguous samples were excluded. UE recorded 14 loading-panel outputs between sources 1 and 2. At the 360 Hz host cap that is roughly 39 ms of output work and one plausible explanation for the reported flash. The monitor runs at 60 Hz. These counters cannot tell us exactly what appeared on the display.

After the second image, UE recorded 59.64 distinct images per second through the last image. All 7,561 native images were queued. No slot was lost, no publication remained pending and the 39,497 repeated outputs were excluded. The median and p95 from native post-overlay callback to UE output recording were 3.30 and 4.81 ms. These are CPU timestamps. They do not measure scanout or enhanced ship admission. The longest later source gap was 304 ms.

#### End of the stream

The final original image was followed by the two-second watchdog (error 8). The launcher correctly kept `PARTIAL` even though SFC and UE exited with code zero. [The offline reader](../../tools/ue_wrapper/pairing/paired_review.py) now measures how long the original SFC process remained observable after the last recorded native offer, including offers that could not be published. It checks the last bracketing process identity, creation time and sample spacing. This is a lower bound. It cannot tell when the user clicked Quit or whether the game kept drawing after observation ended.

| Run | Last matched SFC sample after last source | Watchdog after input |
| --- | ---: | --- |
| 223040 native B | 1.325 s | No |
| 223714 staged C | 10.180 s | Yes |
| 224446 staged C | 10.221 s | Yes |
| 230206 staged C | 10.242 s | Yes |
| 231634 staged C | 10.150 s | Yes |
| 053848 UE-first C | 10.147 s | Yes |

Each C trial returned a normal process exit after 68 matched samples beyond the last native source. The gap predates the new grant. Keep the timeout and failure visible until the last input, shutdown and recovery can be distinguished. Neither the elapsed time nor a normal exit alone proves a safe shutdown. The paired path still has native rendering enabled and no enhanced timing or tactical pose capture in UE-first mode.

Both seven-file inventories, the launcher settings and proxy restoration matched. All 593 frozen inputs, 97 Python checks and nine read-only preflights passed after this run, including the same diagnostic without pointer capture. [OpenSpec 3F.4](../../openspec/changes/evaluate-ue-engine-pairing/tasks.md) still needs [two missions and a controlled exit](../DIAGNOSTICS.md#ue-first-startup-check), including sound, targeting, UI changes, task switching and a comparison with staged C. The enhanced second-mission reset is a separate check.

## Forfeit and direct quit

The player confirmed a direct quit from combat in `20261231-055008-570204-in-game`. In `20261231-055328-011063-in-game` the player switched away and back, selected Forfeit, reached the menu in native SFC and quit there. Both used host `1e706623` and observer `0c25bd47`, without pointer capture. The two trials are partial, with no second mission.

| Observed quantity | Direct quit | Forfeit |
| --- | ---: | ---: |
| Run length | 192.89 s | 41.75 s |
| One startup grant, supervisor observation | 32.698 ms | 38.413 ms |
| Native sources | 10,597 | 1,261 |
| Unique UE outputs | 10,595 | 1,254 |
| Both source slots busy | 2 | 7 |
| CPU time from native callback to output recording, median / p95 | 3.26 / 5.28 ms | 3.72 / 5.02 ms |
| Routed events | 10,719 | 1,319 |
| Held at stop / routing errors | 0 / 0 | 0 / 0 |
| Last matching SFC sample after final source | 10.218 s | 14.209 s |

The direct quit had two busy events at sources 541 and 543. The other run had three observed trips outside the pair, returning to UE at sources 351, 564 and 836. The seven busy events were 371, 373, 780, 782, 849, 850 and 853. The last 408 sources arrived without a busy drop. UE remained foreground until the stall. The final image had already reached UE in each trial. The two-second image watchdog fired with no new source, code 8. No remaining descriptors, pending images, held keys or input errors explain the stop. Both processes exited normally in each run. The protected inventories, launcher settings and proxy restoration matched. Output recording measures CPU timestamps, with no scanout or enhanced ship timing claim.

The [native B control](#end-of-the-stream), `20261230-223040-557246-in-game`, pauses **10.005 s between native images 13,757 and 13,758**. Its previously reported 1.325 s tail only measured time after its last image. The gap precedes that tail. Native B had no UE presenter. In 055328 the SFC process showed essentially no CPU or 3D activity for about ten seconds after the final source. SFC 3D work then resumed in front for about four seconds. The player confirms that this was the menu. A [prior mission trace](2026-12-17-layout-arrivals.md) also records a similar pause. This evidence isolates premature presentation shutdown. It does not identify the internal game function causing the pause.

### Separate transition diagnostic

[3F.3e](../../openspec/changes/evaluate-ue-engine-pairing/tasks.md) adds [one explicit switch](../DIAGNOSTICS.md#ue-first-startup-check) to the same trial. The initial input and activation checks are unchanged. A recent completed selection is a heuristic. The old logs record aggregate input events only. A real freeze after a click can also qualify. The ordinary watchdog still fires at two seconds. If the native and displayed stream match, UE can switch to an input-free panel. One returning image can be displayed but cannot enable input. The next validated image and matching clients must arrive before another two seconds elapse and before a fixed twelve seconds from the pre-gap image. No new foreground offer, replayed click, camera process or grace reset is involved. See [the private interface](../D3D9_INTERFACE_CONTROL.md) for the trace extension.

The first simulated direct quit in `061214-976728-first-gap-exit` hit invalid source 2 as the client dismantled its window. The isolated native observer now retires only the matching destroyed swap chain during a wait. A resize still fails. The supervisor releases UE and checks for an independent normal SFC exit before accepting an exit. An unrelated source error or later quit after fallback stays partial. Both the earlier error and the repeat remain in the evidence.

Before changing the build, verified all 61 entries of `artifacts/engine-pairing/rollback/055328.zip` against their sources. Its SHA-256 is `3c4b994b216bd401c2db46d82d1326ea818b0038e963ede4e2221c9f1e82b88f`. To meet the 850 MiB rebuild reserve, losslessly compressed 64 duplicate raw synthetic images in the eight full-HD runtime proofs from 221539 through 012230 with matching pixels. Each folder retains `raw-frames.zip`, reports and logs. All entries matched both their original SHA-256 and the corresponding uncompressed file in `053314-663149-runtime`. The eight archives total 79,220,336 bytes, saving 451,621,264 bytes. No game captures or settings changed.

### Packaged transition results

The isolated Shipping host receipt is `8b07898b6047ed6a5e85f3960e321d1871773fcd526500a21c7d660086ec578c` with observer receipt `bfd743623af43e75668f3633e0f32a343784f74dfbd9f4f487dbfe85e218e7bb`. Each test used the same verified x86 fixture and x64 presenter. The images and timeline are synthetic.

| Case in artifacts/engine-pairing/session | Measured behavior |
| --- | --- |
| 061726-157103-first-gap | Source 107, then a 10.023 s native gap. The waiting panel replaced the image at 2.000 s. The first new output was 108. After 109 the client accepted the next click. Output 109 was recorded 10.278 s after 107, including a deliberate 250 ms pause after the first returning image. |
| 061744-444431-first-gap-idle | No completed selection. The regular watchdog returned native control at about two seconds without entering the wait. |
| 061752-725451-first-gap-timeout | Only one new image arrived, after 10.831 s. Input remained disabled. Native recovery at 12.002 s from the original pause. |
| 061813-050140-first-gap-cancel | A deactivation message to the verified test window cancelled waiting. The native window recovered at 2.019 s. No control was held. |
| 061457-163199-first-gap-exit | The test client closed its graphics source after 10.232 s. The observer recorded peer retirement 9, zero resumed streams and process exit codes 0 / 0. |

The successful transition produced 2,889 waiting outputs, a single held-key release and no input leakage. The routed event count was nine both when the pause was acknowledged and when the second image returned. The fixture saw only the two expected complete clicks. Direct test messages went to the isolated window, with no desktop-wide input. Standalone startup and recovery passed all 32 window cases, including 22 UE-first cases with no unauthorized foreground events and 72 checked pointer points across the suite. The reference test `061517-306046-runtime` matched all 8,294,400 pixels across four full-HD outputs. The fixture teardown removed 37 byte-verified disposable DLL copies (158,068,736 bytes) from successful tests only. The failed rehearsal, all session reports, raw test evidence and pinned dependency remain.

All 103 Python tests, both architectures' input and descriptor tests, the protected 593-file baseline and eleven read-only preflights passed. This includes ordinary calibration, timed two-mission zoom, native B, staged C and UE-first variants with and without pointer sampling. Settings, ship quality and the 50 / 33.33 ms budgets were unchanged. This is a native SFC display and control experiment. The ship inspector has no game-window handoff. Keep [3F.4](../../openspec/changes/evaluate-ue-engine-pairing/tasks.md) open for visible recovery from Forfeit, menu interaction, sound, a second mission and exit. Neither a resumed native stream nor a direct quit qualifies the enhanced renderer's mission reset.

## Task switching and shutdown

December 31, OpenSpec 3F.3f. The player selected SFC through Alt+Tab during the first run. The second run succeeded visually. Both older reports counted the approved startup grant a second time in the violation total, set a startup failure during play and ended as partial.

| Copied run | What the recording supports |
| --- | --- |
| `20261231-062313-923751-in-game` | 1,458 of 1,464 images shown. A switch away and back to UE recovered. Directly selecting native SFC stopped the trial around 29.11 s. SFC remained alive for at least another 24.45 s. This was a genuine takeover. |
| `20261231-062431-057903-in-game` | All 2,047 images shown. UE resumed twice after roughly ten seconds without a new source. The routed input counts stayed at 1,031 and 1,730 respectively until two fresh images returned. Native activation coincided with leaving fullscreen. Recorded game activity ended about 152 ms after the last image. This is consistent with a normal quit. |

Replayed the retained image rows, timing, input and focus counters. Both sessions had two raw events, one covered startup grant, no routing errors and no held controls. Applying the new counting rule to the saved pre-stop values leaves one event to investigate in each. Neither older recording contains the new signed-off retirement and exit observations. Their original reports and verdicts remain intact.

### Packaged task switching checks

The [native window contract](../D3D9_INTERFACE_CONTROL.md) scopes the style change to UE-first C. The ordinary launcher, native B, staged C, host, loading artwork and inspector are unchanged. The supervisor records the effective style on each window independently. The producer checks and restores its original task-switch bits on its own message loop. A genuine takeover still halts input immediately.

In an early rehearsal Windows declined a background foreground-window request. Another start failed safely before binding because UE did not have foreground. The final fixture activates its own thread's window and checks the real foreground identity, the observed event, the graphics chain and the independent process receipt. It sends no system shortcut.

| Standalone session on the final build | Result |
| --- | --- |
| `064851-662909-first-shutdown` | Approved grant plus native activation at displayed image 30. The same chain retired at +63 ms. Verified clean process exit at +94 ms. No further drawing, invalid images, held input or routing error. Two events retained and zero unresolved. |
| `064903-135691-first-takeover` | Same image count and activation, game still alive at the cutoff. Native task switching returned without a new image. One violation remained even after the later normal exit. |

The report test also covers 500 and 501 ms, failed exit, failed restoration, mismatched identity, tick wrap and drawing after stop. This is a post-stop classification check only. The enhanced renderer still has 50 ms for the first second and 33.33 ms in steady play. Only the real Alt+Tab list and player input can close the [quick live check](../DIAGNOSTICS.md#ue-first-startup-check).

Final observer receipt `f5e26febadb54ae138d660c1423232a2a26d6d36b012478f716a0a66f80c7e2b`, unchanged packaged UE host `8b07898b6047ed6a5e85f3960e321d1871773fcd526500a21c7d660086ec578c`. All 34 packaged scenarios passed. Of the 24 UE-first trials, one cancelled before the client was released. The other 23 independently observed native exclusion and UE availability, then recorded restoration. Twelve trials explicitly checked restoration without another image. All 72 pointer checks passed. The deliberate takeover was the only remaining violation. The `064925-455859-runtime` reference matched 8,294,400 of 8,294,400 pixels across four images.

All 120 Python checks, the x86 and x64 contracts and input tests, strict OpenSpec validation and 12 read-only preflights passed. Those covered 10 pairing configurations, calibration and timed zoom. Baseline `e88b593f23ae22b1e4be814f9270262d093763db050b82819f256ee638c6467c` still matched all 593 protected files and the saved 200%, 8× Geometry AA, Adaptive and 16× sampling settings. Verified the pre-change 75-file rollback under `artifacts/engine-pairing/rollback/062431-pairing.zip`. Removed only the 35 fresh disposable DXGI copies identical by SHA-256 to the retained dependency (149,524,480 bytes) in passing fixture directories. Kept the failed rehearsals, all measurements and the packed image evidence. No live SFC run was used to qualify this build. Leave 3F.4 open for the player.

## Live switcher and exit check

`20261231-065930-037728-in-game` ran UE-first C with the loading, activation, covered focus and transition checks. The player accepted the short menu test. UE was available and the verified native root excluded. The two away/back cycles observed at 8.474–10.599 and 11.255–15.895 seconds returned to UE. There were 1,415 routed events, zero input errors and zero held controls on exit. Of 1,365 native images, 1,363 went to UE. The two busy-slot misses were source 303 and 305 immediately after the first switch back. Nothing remained pending. Queue age from the final overlay call to the UE draw recording had median 3.178 ms, p95 5.695 ms and worst 29.860 ms. These timestamps end before actual presentation.

The two native focus events were the approved startup grant (32.652 ms observed interval) and the final activation at source 1,365. The exact chain retired after 31 ms, with no further drawing. A clean exit at 110 ms resolved the latter, so there were zero violations. Both exits and proxy restoration were verified. `TRIAL_REVIEW_REQUIRED` is the expected technical result. The player confirmed the test worked. Sound is a player observation only. Together with [062431](#task-switching-and-shutdown), the earlier controls and mission runs this covers 3F.4. Staged C required a manual foreground correction and exposed both tasks. UE-first kept UE visible with one intentional native focus interval. The quick test itself involved no second mission. The enhanced mission-start timing reset, which requires ship insertion, stays open.

## Private native target assessment

**Decision for 3F.5.** Keep the background native chain for C and retain B as the control. The bridge can share an image without native display submission when the application creating the image owns its texture. The current public integration cannot remove the game's presentation while preserving the verified end-of-frame behavior.

- **Private texture.** [The standalone D3D11 producer](../../tests/paired_producer.cpp) creates a device and textures without an HWND or swap chain. Retained `220525-016198-rgba` transferred four 1920×1080 frames exactly. The 235813–235834 series covered RGBA, BGRA, multisampling, invalid handles, device and target replacement, stale epochs and peer identity. The full-slot check rejects a new image promptly. This qualifies the transport, independently of SFC.
- **Actual source.** The quick run's ReShade log shows dgVoodoo's D3D11 two-buffer 1920×1080 chain for the verified game HWND. It requested fullscreen and returned from the second Present after 2,038 ms. [The observer](../../tools/ue_wrapper/pairing/paired_final.h) obtains the final UI and effects from the active runtime. In [ReShade 6.7.1](https://github.com/crosire/reshade/blob/v6.7.1/include/reshade_events.hpp), the three Present notifications have no cancellation result. The separate fullscreen override changes display mode only. The [DXGI implementation](https://github.com/crosire/reshade/blob/v6.7.1/source/dxgi/dxgi_swapchain.cpp#L866) skips the effects path for a [test-only Present](https://learn.microsoft.com/en-us/windows/win32/direct3ddxgi/dxgi-present). A hidden or covered window still has a real presentation path. Do not conflate either option with an offscreen texture.
- **Replacement boundary.** A backend owning the virtual primary/backbuffers would have to advance or reject flips, preserve [busy and retrace behavior](https://learn.microsoft.com/en-us/windows/win32/api/ddraw/nf-ddraw-idirectdrawsurface7-flip), pump messages, preserve the final post-overlay pixels, and recreate native presentation on failure. It must supply an equivalent successful return for startup, reset, menu and shutdown. Test exact outputs, pacing and independent native recovery on lost devices or peers before switching. An app-owned effect runtime also requires a supported graphics target. Neither skipping presentation nor substituting an earlier SFC surface proves this.
- **Cost question.** Measure native Present entry and exit alongside the existing after-overlay handoff, then use the same render frame number as Slate's UE Present markers. Keep repeats separate. Use matched B/C before attributing cost. Retain the working fallback and keep the longer-term wrapper-independent backend separate.

Verified the 76-file rollback `artifacts/engine-pairing/rollback/065930-pairing.zip`, SHA-256 `3f9045ba5dfe7e471e483453ac0c7f14d009c791fd38632c89467d6983de14d5` before the timing work.

## Presentation timing check

**4.1 qualified offline, December 31.** The [timing option](../DIAGNOSTICS.md#matched-native-and-ue-display-timing) keeps native presentation, the two slots and the existing handoff. No new wait, frame fallback, quality adjustment, graphics profile or gameplay deadline was added. Timing is private to this experiment. The normal launcher preflight reported recording off.

The [producer](../../tools/ue_wrapper/pairing/paired_window.h) records the public ReShade entry and return around the existing post-overlay event. [UE timing](../../tools/ue_wrapper/pairing/PairedTiming.h) tags a new source at the output pass with the same render frame counter that UE 5.8 Slate captures for its [latency marker callbacks](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/ILatencyMarkerModule). Verified the installed SlateRHIRenderer.cpp and D3D12Viewport.cpp call sites at 1312–1318 and 520–552 respectively. The marker on the RHI submission path brackets the presentation call. The [offline reader](../../tools/ue_wrapper/pairing/paired_delivery.py) checks the session, QPC frequency, source order, two slot epochs, times, receipts and raw-file hashes. [Review](../../tools/ue_wrapper/pairing/paired_review.py) separates foreground tactical spans by hull count, viewport and approximate target depth. A pose discontinuity or foreground gap breaks the interval series.

### Isolated evidence

- Shipping host receipt `38d2486bd57c3214882167e96c769e661a6209ab39acdc2d8d8dd44390fca62d`. Native observer receipt `0f3a57dbe3903db7f029045f71147f1df9ddf9d5d8aa528dfdaf0373a9b185df`. Both are isolated under `artifacts/engine-pairing`.
- B fixture `session/20261231-071933-227596-native` had 90 complete native returns without publishing any paired images. C fixture `session/20261231-071936-303868-first` produced 106 distinct marker pixels, all matching their source and cumulative click state. It repeated existing images 520 times. No source was dropped or left pending. Eight releases matched eight native receipts and the next changed image at sources 21, 36, 51, 66, 95, 98, 101 and 104. Median 17.56 ms and worst 18.16 ms from the simulated release at UE to the matching UE Present return. Only the synthetic case reads the marker pixel. Its readback and synthetic workload preclude a gameplay performance conclusion.
- The other 32 window cases created no delivery files. All 34 passed, including 72 pointer samples, foreground loss, timeout, transition and exit paths. The explicit takeover case stopped as intended. `proof/20261231-072107-845505-runtime` matched 8,294,400 pixels in four full-HD images. The 32-bit and 64-bit descriptor and input checks passed. All 133 Python checks, 12 presentation preflights, the ordinary calibration and two-mission zoom preflights passed. Reverified the unchanged 593-file control `e88b593f23ae22b1e4be814f9270262d093763db050b82819f256ee638c6467c`.
- A detailed run adds one 2,162,752-byte file plus a small summary. Removed only the 35 freshly created standalone copies of `dxgi.dll` after matching every copy to the pinned ReShade dependency. Freed 149,524,480 bytes. Kept the control, recordings, raw frames, checkpoints and rollback. Delivery receipts verified again after cleanup.

### Next gameplay evidence

**4.2 is open.** Use [B then C](../DIAGNOSTICS.md#matched-native-and-ue-display-timing) with the same two missions, camera sequence and game settings. The older B and C trials did not record both return times. In C the tactical reader starts only after the display handoff. The CPU return timestamp is neither a display scanout observation nor a GPU duration. Report engine busy time separately. Release to next source is a proxy in the real game. Only the marked synthetic case proves image causality. Never convert an absent marker, unmatched release, pose gap or partial recording into a pass. The enhanced A/D cost comparison, extreme zoom flicker and the second enhanced mission's 50 ms startup reset remain unverified.

### Matched native presentation runs

On December 31 the player ran B `20261231-073416-134253-in-game` then C `20261231-073621-616628-in-game`. Reproduce with the repository Python and `tools/ue_wrapper/pairing/paired_compare.py` followed by the two run folders in that order. The reader checks the manifests, protected settings, build, observer, extent, source and timing controls and reuses the verified binary delivery join. These are native ships in both tests. Neither enables replacement or measures the enhanced mission grace.

| Measure | B, native fullscreen | C, UE fullscreen |
|---|---:|---:|
| Returned unique images across the session | 5,500 / 5,500 | 5,311 / 5,311 |
| Repeated images, separate from panels | 0 | 29,009 |
| Tactical images in two continuous pose windows | 2,489 + 2,328 | 1,896 + 2,480 |
| Outside or on boundaries, kept separate | 683 | 935 |
| Tactical fresh interval median / p95 / p99 / max, ms | 16.660 / 18.383 / 19.659 / 21.397 | 16.668 / 19.391 / 19.470 / 22.344 |
| Tactical native Present entry to fresh owner return, same statistics, ms | 0.280 / 0.357 / 0.491 / 1.546 | 3.736 / 5.868 / 6.546 / 8.973 |
| Two hulls, maximum zoom, 1720 × 1020, frames / p95 interval, ms | 798 / 19.207 | 1,126 / 19.402 |
| Input release to next fresh return proxy, samples / median / max, ms | 15 / 16.419 / 18.356 | 12 / 17.064 / 22.690 |
| Tactical process CPU core equivalents / peak working set, MiB | 1.026 / 350 | 1.791 / 1,026 |
| Tactical summed process 3D counter ms per second | 295.5 | 724.4 |
| Device median MHz / utilization / median and peak VRAM, MiB | 705 / 29% / 2,255 and 2,279 | 1,140 / 25% / 2,518 and 2,635 |

No tactical interval crossed 33.33 ms. One slow image outside combat exceeded 50 ms in each run. Presentation cost increased by 3.456 ms at median and 5.511 ms at p95. In C, publication to observed readiness took 3.167 / 5.231 ms median / p95 including polling, queue time 0.170 / 0.215 ms and the UE presentation call 0.123 / 0.179 ms. The CPU observations cannot isolate GPU execution or scanout. The release proxy does not identify which image first showed the action. Input samples are small and differ by menu. The two runs shared camera bands but differed in transforms, duration and UI exposure, including just 63 C frames at the wider maximum zoom. Counters overlap between engines and hardware samples include other processes. The extra submissions, CPU and clock change make a controls-only speedup claim unsafe.

Both runs crossed two tactical sequences and exited SFC normally. C resumed after 10.020 seconds between 2,276 and 2,277. At the last gap the waiting panel was active, no controls were held, and the foreground sample changed from UE at about 7.62 seconds to an outside application at 7.77 seconds after image 5,311. SFC exited at about 10.17 seconds. No native takeover, protocol error or post-stop draw was recorded. The last source lacks the ordered retirement receipt. The reason focus changed is unknown. Keep C **PARTIAL** and B **TRIAL_REVIEW_REQUIRED**. Preserve the focus safeguard. The 4.2 measurement is complete, with the final transition unresolved. No adoption, enhanced flicker or clock verdict follows.

### Enhanced round trip in the simulator

On December 31, [the D simulator](../../tools/ue_wrapper/pairing/duplex_replay.py) kept the native receiver, placement, actual ship capture, importer and final presentation alive together. The same Shipping process does both UE jobs. The original offscreen A and the paired fullscreen D use the same executable and 360 Hz idle limit. Both resolve the native fixture's 8× surface after the insertion decision. Only D exports the resulting 1920 × 1080 image. The proof bus rejects gameplay, does not forward input and records render-frame joins through the D3D12 Present callbacks. The game and ordinary package are untouched. This simulates a native receiver and its timing. It does not simulate the cost of drawing all game content, the native DXGI Present, real focus competition, ReShade effects, sound, control response or physical scanout.

Reproduce from the repository root using `stage_host.py --duplex-proof` under `tools/ue_wrapper/pairing`, then `tools/ue_wrapper/build_bridge_simulator.ps1 -Duplex`, then `duplex_replay.py --all-segments --roles AD`. The first receipt is `118afa008e582f63ed7192921e47f3f131c7adff14735df1fe1f07632b1de137`, x86 fixture `2c0c6113f935c1738acf8e6d06317f5f264c5ba1aebe2c96392cc1859e67d0b0`. The 20 runs from `080926-567623-A-333-420-0-none` through `081213-467107-A-1089-1168-0-none` are under `artifacts/engine-pairing/duplex/runs`. Supply those folders to [duplex_compare.py](../../tools/ue_wrapper/pairing/duplex_compare.py). The ten interval pairs alternate AD and DA. Compare only the first 836 maximum-zoom camera poses 333–1168 from the retained two-owner KFF and FCA sequence. Each side used every pose and verified every measured camera, owner transform, hash and offer, the packed image path and both layouts. All 20 hosts closed normally. No geometry AA bypass occurred in measured frames. The source profile keeps 200%, 16×, Adaptive and 8× Geometry AA. This is the undamaged control.

| Measure across the ten matched segments | A offscreen | D paired fullscreen |
|---|---:|---:|
| Full ship decisions / measured requests | 1,478 / 1,478 | 1,434 / 1,437 |
| Native decision median / p95 / max, ms | 21.726 / 24.903 / 27.098 | 22.143 / 25.401 / 46.856 |
| First full result median, ms from fixture boot | 1,448 | 1,584 |
| Distinct final returns / late returns | unmeasured | 1,437 / 139 |
| Final age from original frame start median / p95 / max, ms | unmeasured | 29.927 / 34.462 / 65.791 |
| Interval between unique returns median / p95 / max, ms | unmeasured | 22.249 / 26.032 / 58.235 |
| Native + UE core equivalents / peak working set, MiB | 2.164 / 1,958 | 1.563 / 1,934 |
| Native + UE 3D counter ms per second | 776 / s | 558 / s |
| Graphics clock min / median / max, MHz | 2,850 / 2,865 / 2,880 | 2,850 / 2,865 / 2,880 |
| Device utilization median / peak VRAM, MiB | 83% / 5,196 | 84% / 5,240 |

Each source pose has one vote in the paired decision comparison regardless of repeats. D was faster on 209 of 836. Its median difference was +0.516 ms. It missed insertion at recorded poses 407, 489 and 900. All three returned late. Another 136 finished insertion in time but missed the final return deadline, leaving 1,298 timely enhanced images. The extra hop took 7.761 / 11.543 ms median / p95. Publication to observed GPU readiness alone took 7.205 / 10.904 ms. The final call took 0.182 / 0.240 ms. These are CPU observations, including polling. GPU commit medians across segments were 1.443 vs 1.720 ms. The process counters omit the separate receiver and may overlap. Both simulated owners kept high clocks. The cause of the low gameplay clocks remains open.

Keep startup separate. Each segment armed a fresh single-mission clock. No insertion miss in 436 A and 395 D startup offers. D had five late startup returns. All 772 D busy events occurred before the first offer in their respective sessions. D counted 11,408 repeats across whole sessions. A and D had 14 and 16 geometry AA bypasses during warmup respectively. None were omitted from the raw files. Do not grant a second budget to presentation or infer an in-process mission reset.

Fault checks and excluded evidence:

- In `080526-294467` the source paused for 400 ms. The longest fresh interval was 447.925 ms. Delivery resumed. Two ship timeouts in this run stay in the record.
- In `080635-462441` the final consumer stopped taking images for about 407 ms. The producer advanced 21 requests, filled both slots and counted 19 busy events. The receiver kept processing ships. On resumption images 200190 and 200191 were 415.086 and 397.458 ms old. A recovered queue can deliver stale work. This is a failed freshness result.
- In `080813-394923` the synthetic host stopped. After confirmed exit the standalone native participant made 123 more disconnected decisions in 2.07 seconds without inserting stale ships. The previous negative control `080646` correctly produced disconnected decisions but its normal process-cost summarizer rejected the missing process. The second run checks the failure explicitly.
- Exclude initial `080152` and `080358` from comparisons. Both hit the original ten-second exit watchdog and returned 1. The first D attempt also inherited an incorrect offscreen report label. D now requires its own package, fixture and run paths and reports synthetic duplex. No duration was changed. High CPU and flat 3D counters after completion do not prove why those two exits stalled.
- Before building, verified and losslessly compressed the 48 identical loose synthetic full-HD buffers in the 042425, 043009, 045526, 050938, 061517 and 064925 proof folders. Each archive entry matched both its original and the loose 072107 reference by SHA-256. Saved 355,639,650 bytes. Retained 053314, 072107, every gameplay capture, result, package and rollback.

### Scheduling the paired presenter

The native simulator can arm a passive event on the existing final D3D11 ready fence. A separate observation thread records when Windows woke it. This is an upper bound on completion time. The remaining time before UE noticed is a lower bound on pickup delay. Keep late wakes and missing tails visible. No extra GPU command or wait is inserted into the frame path. In `081638-552524`, 161 of 162 measured images had paired observations, all before UE. The median upper bound was 2.169 ms and the median lower bound after readiness was 5.187 ms. Exclude `081758`. UE 5.8 Shipping omits the command line device-profile override and the old report did not prove it applied.

Only the synthetic diagnostic package sets two process-local UE controls and reports previous and effective values from inside Shipping. See the installed UE 5.8 `Runtime/Engine/Private/DeviceProfiles/DeviceProfileManager.cpp`, `Runtime/RenderCore/Private/RenderingThread.cpp` and `Runtime/D3D12RHI/Private/D3D12Viewport.cpp`. Setting `r.OneFrameThreadLag=0` synchronizes the game and render threads more tightly. Setting `r.FinishCurrentFrame=-1` omits the optional viewport frame wait on this build. No change to shared-surface ready or release fences, source lifetime, presentation settings on disk, graphics quality or the absolute deadline. The presenter still uses both slots in order. With `--current-only`, a completed slot already superseded by a newer source retires without copying or presenting it. The release signal is still submitted. It counts as a miss.

The 082455 build (image `1c956fa2…`, receipt `b04a9a8f…`) ran this screen on intact poses 510–606 with the same 360 Hz limit and fence observation. Each row is a single diagnostic sample.

| Render thread lag / viewport wait | Run | Late / measured | Return p95, ms | Median lower bound after ready, ms |
|---|---|---:|---:|---:|
| Stock 1 / 0 | 082517 | 33 / 164 | 35.151 | 5.124 |
| 0 / 0 | 082527 | 51 / 160 | 35.028 | 6.025 |
| 1 / −1 | 082538 | 18 / 165 | 35.176 | 4.741 |
| 0 / −1 | 082549 | 0 / 170 | 32.138 | 4.581 |

The next comparison used `duplex_replay.py --all-segments --roles AD --current-only --latency combined`. Runs 082719–083007 alternated AD and DA over the ten intervals, without the observer. A retained 1 / 0. D ran 0 / −1. All 836 source poses matched. D won the insertion comparison on 477 poses with a median difference of −0.118 ms. This small difference does not establish a speedup.

| Measure | A | D |
|---|---:|---:|
| Timely ship insertions / measured requests | 1,471 / 1,473 | 1,465 / 1,471 |
| Decision median / p95 / p99 / max, ms | 21.752 / 24.995 / 26.188 / 44.835 | 21.587 / 24.661 / 25.676 / 44.738 |
| Final return age, same statistics, ms | Unobserved | 28.726 / 32.582 / 35.890 / 68.763 |
| Fresh return interval, same statistics, ms | Unobserved | 21.705 / 25.175 / 27.340 / 96.352 |
| Insertion to return, same statistics, ms | Unobserved | 7.055 / 10.406 / 12.470 / 31.939 |
| CPU cores / process 3D counter ms per second | 2.109 / 756 | 1.561 / 505 |
| Peak combined working set / peak device VRAM, MiB | 1,995 / 5,195 | 1,928 / 5,242 |
| Device median clock MHz / utilization | 2,865 / 83% | 2,865 / 85% |

A missed at poses 334 and 535. D missed at 361, 404–406, 1082 and 1084. Five of these returned late and 404 was superseded. Another 41 ship insertions returned late. Thus 1,424 timely enhanced returns and 47 missed out of 1,471. The longest D streak was three missed insertions and five missed end-to-end deadlines. At 404 the receiver waited about 75 ms for the export while adjacent device samples reported 2,865 MHz. A long wait spans several queues and does not identify one culprit. In the separate warmup, 429 A and 376 D startup offers had zero insertion timeouts and seven D returns were late. All 773 busy slots and 73 other superseded images preceded the first offer. Warmup contained 15 and 16 geometry AA bypasses. D repeated 11,003 images across all ten sessions.

- `082455` and `083025` both retired the two blocked frames without showing them. The latter advanced 20 requests while held for 407 ms. One retired image was already queued when the hold began. `083036` resumed after a 429.633 ms source interval. `083047` continued with 184 disconnected native decisions in 3.111 s after confirmed host exit. These exercise bounded stalls and controlled host loss.
- Light, medium and heavy damage on poses 510–606 all matched the prepared FCA layout with both owners captured. A/D insertions succeeded 167/169, 168/168 and 168/167 respectively, with no insertion failures. D had 3, 3 and 8 late returns respectively (083057–083147). The short runs cannot establish a damage penalty.
- Kept the previous two simulator binaries in verified rollback archives before overwriting the isolated build. The 053314 proof now keeps its eight full-HD buffers losslessly in `raw-frames.zip`. A further 603 corner fixtures in passing synthetic sessions before 070000 are in per-session `corners.zip`. Every entry matched its original and a retained loose reference. These two operations saved 175,990,290 bytes. No user runs were compressed.

### Presenter cadence, hidden preview and work order

The native ready fence and the start of every UE backbuffer callback were observed together, on the same QPC clock. `--intervals` writes a bounded trace on shutdown, with no game input, raw text or images. The extra timestamps are diagnostic only. Presenter cadence changes the isolated UE helper, never SFC or a frame budget. A retains its 360 Hz diagnostic limit. Each D sweep entry below ran poses 510–606, `--latency combined --current-only --observe-fence --intervals` and the indicated `--presenter-hz`. Effective timing was read back. The stages use process-local engine variables, with all previous and current profiles left alone.

| Run | Hz ceiling | Missed insertion | Late returns / measured | Return p95, ms |
|---|---:|---:|---:|---:|
| 083602 | 360 | 0 | 0 / 169 | 32.39 |
| 083613 | 480 | 1 | 7 / 169 | 32.16 |
| 083624 | 240 | 0 | 64 / 160 | 37.44 |
| 083635 | 600 | 1 | 5 / 171 | 32.32 |
| 083646 | 300 | 0 | 5 / 165 | 33.17 |
| 083657 | 720 | 0 | 13 / 169 | 34.29 |

The remaining 540, 450, 180 and repeated 360 Hz checks had 6/170, 3/172, 52/159 and 3/169 late returns with no insertion misses. In the first 360 Hz run the callback interval median was 2.75 ms, but the interval spanning the ready signal had median 6.82 ms. In all 168 matched samples the first callback after observation picked up the image immediately. The same pattern held on all 168 matches at 720 Hz, with a 6.39 ms median spanning interval. Doubling the limit reduced the typical idle interval without eliminating the long gap.

The registry adds its inspection widget before the paired presenter writes the game over it. Runs 084118–084235 compared attached, hidden, hidden, attached on the same segment. At stock timing the covered widget cost was plausible (52 of 328 vs 24 of 332 late returns). With both scheduling changes the attached version missed 13 of 337 final returns, compared with 17 of 338 late or superseded when hidden. Leave it attached in subsequent comparisons. No change to the player's renderer or inspector.

`--present-first` uses the Slate post-tick event after DrawWindows in the same engine tick. The camera, bindings, capture targets, render calls, owner and depth planes, copy fences and gate remain the same. On an overlapping request or missed same-tick callback the experiment fails. There is no wait for a peer. Trace stage numbers in `pair-stages.bin` are 1 game tick, 2 registry sync, 3 capture selected, 11 work start, 4 colour capture enqueued, 5 auxiliary capture and export enqueued, 6 export on render thread, 7 publish on RHI thread, 8 Slate callback and 9/10 UE present markers. Stages 1 and 8–10 use engine frame identity. The others use source frame identity. The native receiver and GPU fence are independent checkpoints.

The first ordering build crashed before measurement at 084457 in the Slate delegate broadcast. The delegate removed itself before reading its captures. UE 5.8 `MulticastDelegateBase.h` unbinds the instance even if list compaction is deferred. Keep the dump and the build, matching symbols and sources in `receipts/084457-proof.zip`. The replacement uses one weak listener, moves each work item to a local and unregisters in EndPlay. Reject unbalanced counts. Retain the failed proof separately.

In 084730, 084741, 084752 and 084803, the callback order was post, pre, pre, post. The two pre trials took the previous image before the next RHI export 0 of 336 times. Post did so 296 of 330 times, with median leads of 4.352 and 4.335 ms. Median return age fell from 28.22 and 28.85 to 25.06 and 25.04 ms. Late returns were 4 of 338 pre and 6 of 332 post, with no insertion misses. Faster median age alone cannot certify better tails. Use `duplex_order.py` on the trial folders to reproduce the event joins and the original deadline counts.

### Final image order and pacing

Keep the same 200% ships, 16× filtering, Adaptive, 8× Geometry AA, packed textures, layouts and absolute 50 / 33.33 ms budgets. The only variables in D are the isolated display schedule, ignoring already superseded publications and the order in which UE submits work. A always uses the normal offscreen controls at 360 Hz. The limits below govern UE polling, not the game's frame rate or the monitor. Each sweep covers all 836 camera poses in ten segments, alternating which arm runs first. Keep a single vote per pose for the paired decision deltas. Time distributions below give median / p95 / p99 / worst in milliseconds.

| Measurement | 084832–085118 A | Same sweep D at 360 | 085316–085604 A | Same sweep D at 300 |
|---|---:|---:|---:|---:|
| Successful insertion decisions | 1,474 / 1,477 | 1,449 / 1,450 | 1,463 / 1,469 | 1,416 / 1,420 |
| Decision from native frame start | 21.703 / 24.926 / 26.086 / 46.206 | 21.880 / 24.975 / 26.015 / 42.088 | 21.783 / 25.044 / 26.389 / 43.361 | 22.368 / 25.498 / 26.621 / 38.819 |
| Median first full from boot | 1,434 | 1,570 | 1,435 | 1,562 |
| Timely enhanced returns | — | 1,425 / 1,450 | — | 1,411 / 1,420 |
| Age at UE Present return | — | 25.093 / 29.761 / 34.860 / 64.113 | — | 25.932 / 29.552 / 31.894 / 52.102 |
| Extra after decision | — | 3.045 / 7.570 / 12.367 / 42.105 | — | 3.536 / 4.605 / 7.964 / 13.284 |
| Resolve and publication | — | 0.092 / 0.186 / 0.265 / 0.720 | — | 0.091 / 0.175 / 0.244 / 0.570 |
| To UE pickup | — | 2.448 / 7.026 / 11.684 / 41.462 | — | 2.953 / 3.994 / 7.396 / 12.429 |
| Queued until Present | — | 0.328 / 0.449 / 0.675 / 1.140 | — | 0.322 / 0.466 / 0.769 / 1.198 |
| Presentation call | — | 0.145 / 0.230 / 0.296 / 3.381 | — | 0.142 / 0.222 / 0.285 / 3.122 |
| Unique return interval | — | 22.005 / 26.767 / 31.774 / 61.351 | — | 22.549 / 25.969 / 28.299 / 48.614 |
| Two processes in CPU cores / peak working set MiB | 2.047 / 1,963 | 1.765 / 1,942 | 2.067 / 1,953 | 1.773 / 1,926 |
| Summed process 3D counter ms/s | 766 | 503 | 754 | 485 |
| Device median utilization / peak VRAM MiB | 83% / 5,168 | 85% / 5,250 | 83% / 5,138 | 84% / 5,256 |

The 360 sweep starts DA. D missed insertion at 1012. A missed 708, 750 and 927. D had 24 late returns including the insertion miss, plus one superseded image. D was faster on 314 poses with a median paired change of +0.282 ms. The 300 sweep starts AD. D missed insertion at 422, 423, 584 and 1023. A missed 418, 424, 512, 620, 822 and 973. D returned every measured image, nine late including those four. It was faster on 174 poses with a median change of +0.617 ms. The longest run of untimely or unavailable enhanced images was two in both sweeps. Only D has final return instrumentation. Its CPU Present return is a proxy. Neither scanout nor action-to-photon time is known.

All four arms ran at a median 2,865 MHz. The standalone process did not reproduce the low-clock gameplay symptom. A/D startup offers at 360 were 424 / 364 with 1 / 0 insertion misses and at 300 were 427 / 347 with 2 / 0 misses. Nine D final returns missed the startup budget in each sweep. Whole-session D repeats were 12,490 and 11,179. Before any offer the 360 sweep lost 781 busy and 70 superseded, the 300 sweep 775 busy and 71 superseded. Warmup AA bypasses A/D were 15 / 14 and 17 / 15. No measured bypass. Separate process starts do not verify another mission in one process.

The intervening screen at 085146–085241 used 300, 450, 360, 360, 450 and 300 Hz over poses 510–606 with stage markers. By cap, 300 missed 1 / 325 and picked up the prior image before the next RHI export on 307 / 323 transitions. At 360 these counts were 5 / 329 and 294 / 327. At 450 they were 54 / 332 and 112 / 330. Polling sooner can miss readiness and put the next capture ahead of delivery. Keep 300 as a lab hypothesis. It reduced tail cost in this set but increased typical ship decision time.

Reproduce with `duplex_replay.py --current-only --latency combined --present-first --presenter-hz 300 --all-segments --roles AD` or 360 and DA. These opens are fullscreen, isolated and synthetic. The [comparison](../../tools/ue_wrapper/pairing/duplex_compare.py) takes the 20 matching directories under `artifacts/engine-pairing/duplex/runs`. Do not pool across builds. Shipping image `4dee82936f795fbaa0e11d4a010318ee3fb74c7745d1b6f1d1e4865d8e2720a9`, receipt `520c395f455dcdc3ca4d843a0c4cf8e13c25155ea8d0d28911867084b103dfa7`. The original synthetic executable is in `receipts/20261231-084730-post.zip` with SHA-256 `41ec2d47a4a1862fd435acaf81342cd98611286d15593ee5b7316a4c517d7882`. The separate failure fixture adds an explicit departure receipt and uses `0ffb81c45c55d128b891b68ae9e62eb5b05e7f1304e07be3c4dbe9b1ae38cab6`.

### Independent failure and recovery checks

Runs 090321–090501 used the D 300 schedule above, poses 510–606, without UI input, a game process or a change to the normal launcher. Use one segment with `--roles D --fault departure`, `hold`, `pause` or `exit`. The synthetic producer and consumer use different processes. Neither waits for the other to take a final-image slot.

| Disruption | Independent observation |
|---|---|
| Source exits without shutdown, 090321 | A flushed receipt proves the isolated fixture left before Receiver::stop and its destructor. UE was still alive when the coordinator observed source exit. Before any controller shutdown, UE exited code 0 after another 768.85 ms, released its listener (−3), and left no stop, input, invalid or held flag. 264 images shown. |
| Host stops taking final images, 090332 | During 406 ms the source advanced and inserted ships 21 times. Twenty publications were busy, one superseded. None of these stale images returned on resumption. The next full image took 25.95 ms. |
| Source pauses, 090343 | There was a 421.49 ms gap between native starts. Full delivery resumed at request 200201. One of the 144 measured images was late. |
| Presenter exits, 090354 | With the UE process confirmed gone, 186 native decisions continued across 3.143 s (200216–200401). No stale enhanced insertion. This is a disconnected control and is excluded from performance comparisons. |

At 085656 the first test still signaled graceful stop on the ship channel. At 090152 the source really disappeared, but a check required error 9 even when UE had already released cleanly. Retain both failed attempts. [The scene reader](../../src/transport/source_scene_channel.h) checks the same process as the display. If its poll runs first, [TickRegistry](../../src/ue_wrapper/Plugins/SFCBridge/Source/SFCBridgeRuntime/Private/SFCRegistryMode.cpp) requests orderly exit. The [negative test](../../tools/ue_wrapper/pairing/duplex_metrics.py) requires a dedicated no-stop receipt, a living UE peer at observation, no controller intervention, no held input, completed shutdown, exit code zero and an observed wait within three seconds. It distinguishes clean exit from a recorded PeerGone. A clean exit alone cannot establish which tick won. This test imposes no live delay.

Matching A/D damage controls used `--roles AD --level 3`, then 2 and 1, at 090411 / 090421, 090432 / 090441 and 090452 / 090501. Both owners retained their prepared layout keys, FCA received the requested tier and KFF stayed undamaged. The verifier checked packed images, individual poses, applied AA and original deadlines. A admitted 167 / 168, 166 / 167 and 168 / 168. D admitted 162 / 162, 158 / 160 and 154 / 158. Its end-to-end timely counts were 161 / 162, 154 / 160 and 152 / 158. The last includes a superseded image in the denominator. These are short separate process checks. The different counts cannot rank damage costs.

### Phase 4 decision

**Revise.** D survived these bounded peer failures and improved tail delivery over the original D. It did not establish faster ship decisions, a gameplay clock fix, or better input latency. Neither a higher presentation count nor passing a synthetic p95 implies fewer visible switches. C added display cost and ended with an unresolved focus loss. Keep A available and keep D synthetic. Withhold enhanced gameplay, a default change and any release decision. First classify the last transition and obtain the player's account of controls, audio and effects. Verify the separate mission reset on A. Separately assess whether the current renderer can supply layers for E without losing a current native fallback.

### Native layer feasibility

**5.1 stops before live replacement.** A second target can preserve the original while known draws are applied again in a controlled fixture. There is no verified complete ordered stream for actual SFC. The saved native and UE inputs are insufficient even in a simple case with fixed geometry. Keep 5.1 open and park the dependent E work pending a nondestructive source. Do not re-enable the old shield replay.

- The [producer](../../tools/ue_wrapper/pairing/paired_final.h) sees the final image at the public post-overlay callback. [Frame](../../tools/ue_wrapper/pairing/paired_frame.h) has a single SDR image with its fences. B/C sample timing and tactical poses, not the missing per-draw colour, depth and input versions.
- At the existing [ship commit](../../tools/remix_runtime/d3d9_game_receiver.h) the native context still has the render target and depth view. It writes the qualified contribution there. The [component](../../tools/m1_component/m1_component.cpp) suppresses the matching original only after an insertion. Additive and comparison modes preserve the original draw. A snapshot here is a prefix, not a complete background. Other owners and effects can follow it.
- The [parked foreground capture](../../tools/native_foreground/README.md) has useful state and resource lifetime work, but no working general capture of the remainder of the frame. [Run 221](2026-10-29-codex-native-insertion-reassessment.md) recorded zero shield replay and an occluded pause overlay. The two December 31 timing runs add no evidence for a complete draw stream.

The [32-bit native fixture](../../tests/paired_layers.cpp) renders offscreen D3D11 RGBA8 and D32 at eight samples per pixel. Two 16 × 6 test histories have the **same** pre-hull samples, the same opaque result, the same final colours and depths and the same coverage. Remove one object and a previously occluded additive effect has different intensity. Another pair of draws had produced the same red on black, one additively and one with alpha. On the blue background the results differ by 16 green and 32 blue levels. Two regions with the same multisample histogram but opposite masks also diverge when the next depth-tested draw hits a particular subset of samples. One resolved value cannot preserve that ordering.

The fixture saves the full native fallback, builds an independent direct reference with one hull absent, then restores the earlier colour and depth to a spare target and applies all the defined later draws in order. A closer object, depth-tested effects without depth writes, a depth-independent UI patch, opposite sample masks and changed viewport bounds are explicit controls. The [CPU reference](../../tools/ue_wrapper/pairing/paired_layers.py) checks every sample independently, including alpha and exact depth, then compares the matched histories and the deliberately incorrect order. Readback is confined to this fixture.

| 091444-242627, under `artifacts/engine-pairing/layers` | Full | Inset |
|---|---:|---:|
| Samples changed by the hidden difference after removing the primary | 128 | 64 |
| UI samples corrupted per history by reversing the last two draws | 64 | 32 |
| Ordered reconstruction differences | 0 | 0 |
| Fallback colour or depth differences | 0 | 0 |

All 21,504 sample pairs across 28 targets matched the independent tables. Raw `samples.bin` SHA-256 `e4f31037257ccf12325170935862bdf9efee4505bd6b1fe25116065091ec5b3a`. Use [verify_layers.ps1](../../tools/ue_wrapper/pairing/verify_layers.ps1) to repeat. No game, UE, cursor, graphics preference, real ship or production target was used. This demonstrates information loss and the minimum evidence for a viable branch, not a general recorder.

This led to a [two-branch test](#native-mirror-and-callback-proof) using the same native draws on an untouched reference and a private target. The [layer contract](../D3D9_INTERFACE_CONTROL.md#native-layers-for-a-future-ue-compositor) defines the additional evidence required before enhancing anything. These layers remain outside the player.

### Native mirror and callback proof

The two-branch check above now runs in the **isolated fixture**. No graphics add-on was installed in SFC. Use [verify_layers.ps1](../../tools/ue_wrapper/pairing/verify_layers.ps1) with the project Python. Without arguments it uses only D3D11. `-Observe` adds the pinned ReShade 6.7.1 runtime in a fresh fixture folder. `-CallbackMirror` moves the second submission into the [SDK callback](../../tests/paired_layer_observer.cpp). The application supplies a known boundary and expected draw list in all three trials. Only the private target may omit anything. Native draws always proceed.

- Start with an opaque prefix. Copy its eight individual colour and depth samples per pixel into a private target. Retain the same viewport, scissor, sample mask, shaders, depth and blend states. In the callback trial, bind the private views, submit the second draw, restore both original views and check them before the application draw continues. This covers one immediate context with one colour attachment and one depth attachment. There are no active queries, UAV writes or predication in this fixture.
- Test both viewports, both hidden histories, five translations, retaining or omitting the three primary draws, and a complete or deliberately incomplete foreground. All 80 cases in each path matched the independent CPU reference across **184,320 colour/depth sample pairs per path** on the original, side and selected targets. All 40 incomplete branches chose the untouched original. None of the 40 complete branches were rejected.
- In 16 of 20 intact comparisons, missing one additive draw made no visible difference. In 20 of 20 comparisons with the primary absent, its loss changed the result. Even pixel equality on the intact case cannot certify draw completeness. The fixture checks membership in addition to appearance.

| December 31 UTC, `artifacts/engine-pairing/layers` | Application draw calls observed | Private submissions made in the callback | Total monitored callbacks |
|---|---:|---:|---:|
| `100222-564396`, direct control | SDK off | 0 | SDK off |
| `100226-954932`, observation only | 1,520 including 600 indexed | 0 | 2,880 |
| `100111-673252`, callback mirror | 880 including 400 indexed | 640 | 2,240 |

The first observation (`095306`) identified 880 updates without verified payloads. `095627` confirmed a non-null pointer, zero offset and **zero reported bytes** on every update. None of those pointers were read. For this known constant buffer the probe now copies its bound 32-byte GPU version into a preallocated staging buffer at the next source draw. The CPU reads the buffers only after observation ends. All 880 matched the exact eight floats for their draw, including padding. This extra verification work is offline only. It does not estimate gameplay cost.

The direct, observed and callback outputs have identical `samples.bin` and `mirror.bin` hashes. The mirror digest is `d7b15c9fb7d9520fcec25d33dc58c00104b2762fbec960c2e2145105bf90e4ec`. Both SDK paths have `versions.bin` digest `43f6d3a636c9a9cf1956ae8e8899b893b54ce0626b6f2b489ee83c1bdac95d0e`. Their event streams differ as expected. Each `verification.json` includes the binaries, test sources and evidence hashes.

### Observed game draw order

[Survey order audit](../../tools/ue_wrapper/pairing/survey_order.py) streams the complete 90-second Romulan [Run172](2026-10-25-codex-expanded-survey-review.md) from the local reviewed archive without extraction. It checks the [Run217 identity and shield counts](../reconnaissance/evidence/20261027-shield-native-boundary.json), checks the saved origin index, tracks device, context and view lifetimes, and counts nonempty draws only through completed Presents. It compares bound view identities including empty slots, not merely a common process, device or frame. The full trace SHA-256 is `881982ce5e5333b25a6f9cc6548481e91d27926d915f4a3b56b8fd91df6cb1f4`. The Federation result in [Run217](2026-10-27-codex-shield-boundary-characterization.md) is prior evidence only. Its original reviewed ZIP was unavailable at the indexed path.

| Question about the recorded D3D11 workload | Count |
|---|---:|
| Completed Present intervals / nonempty draws / maximum in one interval | 5,402 / 272,224 / 72 |
| Intervals with depth-tested nonwriting ONE/ONE blending followed by an opaque depth write on the same views | 5,372 |
| Such blended draws followed by a depth write | 6,470 |
| Sampled shield contexts followed by an opaque draw on the same colour and depth views | 71 / 206 |
| Maximum later opaque draws on those views after one sampled shield context | 18 |
| Intervals ending with two colour targets followed by one, both without depth | 5,374 |
| Sampled shield contexts before this two-draw ending | 206 / 206 |

These are sampled call contexts. They cannot identify the exclusive owner of every primitive in a batch. The single-target test also does not reproduce the two-target ending, resource transfers or any subsequent user effects. A future capture must establish the exact split point, distinguish original owners from batched neighbours, account for target changes and resolves, and prove the final processing happens exactly once. In particular, drawing all solids and then all shields would change the recorded order. Keep **5.1 open**. Do not insert enhanced ships through this experiment or disable the normal recovery path.

### Distinguishing a close from lost focus

The last C gameplay image was 5,311. The next foreground sample identified an outside application during the final wait. The old build had no record of the triggering window message. A player closing UE, a focus change and an unplanned handback cannot be distinguished from the stop bit and normal SFC exit alone. [The comparison](../../tools/ue_wrapper/pairing/paired_compare.py) still reports no window observation for either historical session. The original C result stays partial.

The new isolated C host records [one window event](../D3D9_INTERFACE_CONTROL.md#paired-window-stop) when it is the first reason for stopping. It releases input as before. The reviewer checks the session, process identities, clock and displayed source against delivery evidence. It cannot infer intent or override a failure. No saved preferences or game deadlines changed.

| Standalone synthetic check, December 31 UTC | Outcome |
|---|---|
| `092808-163510-first-gap-close` | Correct close signal and no held input. The original fixture rejected the native focus event after a deliberate return. Kept as a failed test. |
| `092957-876002-first-gap-close` | Source 100, phase 2, close at 8,032 ms. The same synthetic native window regained focus 15 ms later. Only this explicit close test allows the proven subsequent return. No relaxation in gameplay. |
| `093008-325482-first-gap-cancel` | Application inactive during the wait on source 100. Distinct from a close. No held control. |
| `093027-346781-runtime` and `093032-292567-first` | Four full-HD comparisons passed. 108 distinct markers, 527 repeats and eight matched releases. No missing image or timing record in the marker test. |
| Through `093422-076916-framed` | Both transition cases plus 32 further required window checks passed. Rechecked from the packaged receipts after archiving redundant files. |

C host SHA-256 `9fd68757f5884f50e266879f5879c19d38aed50ddd2e997ee307867cf4e5d64e`. Receipt `7d7a0982733b1b1636667f11f9e5eb04b6defe56251b611bf3246ee3a14d74ed`. The isolated host has no effect on the installed enhanced route or the independent D simulator. The new observer has no live result yet.

### Two-mission replay and enhanced control

The [reader](../../tools/ue_wrapper/pairing/audit_missions.py) matched two KFF/FCA cohorts in each native trial. The first intact owners 1 and 2 retired. Owners 3 and 4 arrived in the same SFC process. There are no enhanced requests in B or C. `enhanced_reset` is therefore `null` in both.

| Measured or modeled | B `073416` | C `073621` |
|---|---:|---:|
| First intact frames | 8, 2,647 | 8, 2,456 |
| Last retirement frame of mission one | 2,497 | 1,904 |
| Gap in recorded poses, ms | 12,891.188 | 19,582.006 |
| Native image timestamps between rosters | 153 | 555 |
| Longest measured native image gap, ms | 10,027.448 | 10,019.659 |
| Hypothetical offers per replay | 4,819 | 4,378 |
| Startup offers with two windows / one window | 122 / 61 | 120 / 60 |

[Verify missions](../../tools/ue_wrapper/pairing/verify_missions.ps1) compiles the x86 [timer driver](../../tests/paired_missions.cpp) against the unchanged native `MissionWindow`. It reuses both recorded timelines, including the camera poses and owner epochs, and compares every budget and deadline with the expected start of frame. The 10 MHz inputs are real. Offer acceptance, the one-tick offset and empty-scene observations are modeled. Across 45,985 modeled offers, observing the empty roster after the interruption triggered the new window whether or not emptiness was observed before it. Emptiness only before the gap, no empty observation, or filling the gap with continuous scene notifications left only the first window. These tests identify a dependency worth checking in live play. They do not prove which callbacks SFC sends in the gap. Driver digest `fe6a7814c062a8af8f77973ce927ba0639b4d8c9166a11a2f4771a429c8bd89e`.

Only the opt-in enhanced zoom trial also records bounded passive [roster transitions](../../tools/ue_wrapper/run_break_material_trial.py). It reuses the already observed owners and camera. It adds no rendering work, requests, waits or changes to the gate. Verification requires distinct owners, retirement evidence, two intervals of counted requests, the first counted offer in each interval and the subsequent steady period. A real timeout counts. An unsubmitted pose does not start the clock. Match the camera by frame, sequence, cohort hash and offer tick, and the model by owner epoch and revision. Keep missing poses, missed insertions, resource samples and the deadline review separate. An insertion indicates the decision before native effects. It cannot tell us what the player saw.

Replaying the analysis on A `20261230-204600-307606-in-game` reproduced 1,133 offers, 32 startup and 1,101 steady. The first five seconds had two misses in 191 offers. The on-axis FCA at maximum zoom had 173 misses in 836 offers. The longest sequence was 29 frames from 544 through 572. The median graphics clock in 367 focused samples was 1,290 MHz. This is the old single mission. The new roster evidence and the second enhanced startup window are still required. The [next test](../DIAGNOSTICS.md#enhanced-two-mission-control) uses A with normal presentation.

### Fragment retirement in the mission recorder

An offline [regression test](../../tests/test_engine_pairing_session.py) exposed a false mission start. The recorder could count a break piece with identifier `2147483939` as an intact ship. Because these identifiers have the high bit set, subsequent intact ships could also be missed. The [passive recorder](../../tools/ue_wrapper/pairing/native_control.py) now waits for every observed piece to retire and uses only intact identities to detect a new mission. This change leaves the renderer, fragment activation and deadline policy untouched. B and C contained intact ships and the previous recordings still give the same transitions.

An isolated run passed eight synthetic poses through the recorder, its files and the mission audit. The first ship appeared at frame 10. Five fragments held the roster open until frame 14. The next intact ship appeared at frame 25. Both missions had two startup and two steady offers. Substituting a steady allowance for the second startup produced exactly two reported errors at frames 25 and 26. A real two-mission A run is still required.

### Validation and retained evidence

On December 31, 162 pairing tests and 62 related simulator, gate, zoom, shutdown, separation, calibration, evidence and play tests passed. Native 32- and 64-bit contract checks covered 31 faults plus ordering and leases. Both input fixtures delivered 37 events across four scales with zero leaks. The untimed and timed enhanced preflights plus 12 B/C variants passed. The protected control verified 593 files, manifest SHA-256 `e88b593f23ae22b1e4be814f9270262d093763db050b82819f256ee638c6467c`. Settings remain at 200%, 16× anisotropic, Adaptive and 8× Geometry AA. Live game tests here were the two sponsor recordings only. The remaining work used the local replay, synthetic windows, test surfaces and read-only checks.

All 34 packaged window cases were current after the recorder correction. The 18 affected sessions from `102048-121888-first-early` through `102347-150214-first-gap-exit` passed again with `native_control.py` SHA-256 `c73aa6793ee62bdea95fdd56f4312dd7360253cea30d50fb653e99e9e0692dd2`. The revised evidence inventory left 616 MiB under the artifact cap against a 544 MiB preflight requirement.

Keep the following local evidence under `artifacts/engine-pairing`. Archives were compared with their source contents. None are launcher dependencies.

| Artifact | Contents | SHA-256 |
|---|---|---|
| `duplex/receipts/20261231-090501-secondary.zip` | 1,516 files across 138 secondary runs, 219,380,519 bytes reduced to 47,856,530. The separate 101,245,440-byte duplicate D stage was retired after matching the retained package. | `030e0eec9bb6abcef6ad554bd13cf15efa66419d8f6893c920e3a01e62d8b202` |
| `rollback/0922-before-window-trace.zip` | 53 source files before the stop diagnostic. The previous C executable remains separately recoverable in `rollback/host-a39fb49607d3ccdd77ef367c73177b688f47e32de9719df53e068cbf8f4a4a9d.zip`. | `02ea0785c96398319bd8e537ffcfa94d6a8e48a637f8da885c85bcdc6a0dc040` |
| `session/20261231-093422-fixtures.zip` | 135 duplicate helpers and isolated debug symbols, indexed by the adjacent JSON. A first preflight rejected the index in the receipt directory. It now lives with its archive. | `b449fb2ccf0f8978c9e642347b7cf2da4ed218e59e02b93fd02895c9e1863d0b` |
| `session/20261231-102048-reused-fixtures.json` | Recovery paths for 72 further duplicate helpers, 88,307,712 bytes. Each file matched a verified entry in the fixtures ZIP above. All session logs remain in place. | `7cbfb724cea587612b0a46d1be9c8939eef43e7aa8354804f5f4399bedc6a6cf` |
| `proof/20261231-093027-346781-runtime/raw-frames.zip` | Four native and four returned raw frame buffers, 66,355,200 bytes reduced to 7,184,329. Individual content hashes verified. | `a8c3be9847dd0e6b897c998c064ec397959c8f135117b0f133bd89ef04674d53` |

### Release dependencies after the comparison

- [Pairing](../../openspec/changes/evaluate-ue-engine-pairing/tasks.md) 4.2–4.4 are measurements and a decision to revise. The [A/B comparison](2026-12-31-zoom-baseline.md#control-comparison-and-evidence-checks) completes 1.5. Keep 2.3 and 3.3 open for sponsor review of the native-image experience. Keep 5.1 and downstream replacement and release tests open. Leave D in the simulator. There is no E candidate to time or send to the inspector.
- [Image quality](../../openspec/changes/improve-ue-ship-image-quality/tasks.md) 3Z.4m passed [both enhanced windows](2026-12-31-zoom-baseline.md#mission-timing). Keep 3Z.5 and 3SR.5 open for close-up timing, startup misses and the remaining Ultra checks. Keep 4.3 open for player review of enhanced edges, motion, depth, UI and shields.
- [Damage layouts](../../openspec/changes/automate-library-damage-layouts/tasks.md) 5Q.B8a–d and the [5/5 live KCL result](2026-12-30-fragment-qualification.md#live-retest-and-safety-audit) remain valid within their tested scope. Keep 5Q.B8 open for live submission tails and the separately tracked first-use geometry coverage bypass. KFF/FCA timing does not qualify KCL breakup.
- The [5P development preparation](2026-12-22-roster-handoff.md) remains distinct from 5Q.1 onward. Finish quality and sponsor review before packaging a redistributable roster, then verify ordinary launch, modified and new ships, inspector agreement, recovery and release. No merge or release decision is implied.
