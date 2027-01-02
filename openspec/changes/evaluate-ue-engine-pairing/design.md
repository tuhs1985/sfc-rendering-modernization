# Design

## Context

The [proposal](proposal.md) and [presentation requirements](specs/ue-paired-presentation/spec.md) cover an experimental output path. Preserve the comparison commit `8fc82b507353b5625100d5e5076f3a6189bb672b` and identify every candidate by commit and package digest. SFC is a 32-bit process. The packaged UE wrapper is 64-bit. Both already communicate through the DLL interface. A future direct producer is independent of this work.

Today the [UE output contract](../../../docs/contracts/UE_OUTPUT.md) transfers completed ship colour, depth and owner information toward SFC. The [native contract](../ue-native-insertion/specs/ue-game-output/spec.md) keeps later effects in native draw order and permits suppression only on a qualified commit. The [quality change](../improve-ue-ship-image-quality/proposal.md) excludes whole-scene replacement. Keep those rules on the original path. A paired compositor needs its own explicit layer contract and approval before replacing any native responsibility.

## Goals / Non-Goals

**Goals**

- Test whether moving foreground presentation to UE improves delivery at the same quality and whether SFC can remain a fully playable producer.
- Isolate the cost of moving a finished image from the cost of moving scene composition. Preserve original controls, logic, timing, native effects and saves.
- Keep the existing launcher, inspector, prepared roster and standalone DLL usable independently of the experiment.

**Non-goals**

- Embedding the x86 binary in UE, recompiling SFC, rewriting the UI or migrating the simulation.
- Making a GPU vendor API, driver override, editor, capture recorder or monitoring daemon a gameplay prerequisite.
- Replacing all scenery, removing dependency compatibility, enabling new AA, bloom or frame generation, or promoting a release.

## Decisions

### 1. Preserve controls and test one difference at a time

Freeze the packaged baseline, source layout identities, launcher selections, two mission transitions, viewport, display mode, effects and test-copy hashes. Use the [zoom procedure](../../../docs/DIAGNOSTICS.md#extreme-zoom-and-gpu-clocks) and [recorded poses](../../../docs/runs/2026-12-30-extreme-zoom.md#single-mission-regression). The historical 173/836 misses and 1/1,426 offline misses describe different workloads. They motivate a controlled comparison and do not establish driver causality.

| Trial | Visible presenter | Content | Question |
| --- | --- | --- | --- |
| A | SFC | Existing UE insertion | Can we repeat the original failure? |
| B | SFC | Native game only | What is the cost and responsiveness of the original frame? |
| C | UE | Same native image as B | What does the handoff, input routing and new presenter cost? |
| D | UE | Existing insertion plus finished image handoff | Does presentation ownership alone change delivery under the existing UE workload? |
| E | UE | Matched native layers and UE ships composed in UE | Does moving composition remove the costly return trip? |

D is a diagnostic control only. Keep its producer and presenter asynchronous so UE never waits for an SFC image while SFC waits for that same UE render. Reject a cyclic dependency. If D cannot run safely, record the confounder and withhold any claim that presentation alone fixed the clocks. Never compare A with C as proof of an enhanced-render speedup.

A separate baseline run with an SFC-only GPU preference is optional, requires explicit permission and must precede any paired comparison. Record and restore the exact previous value or inheritance, including recovery after interruption. Verify restoration before the matrix. With no permission or unsupported hardware, leave the profile untouched and use A as installed.

### 2. First prove the reverse image path

```text
Native-image trial
SFC simulation → native frame with UI → shared image → UE fullscreen output

Candidate compositor
SFC simulation → camera, ships, damage and events → UE ship render ┐
SFC scene      → native layers, depth, UI and complete fallback    ┴→ UE output

UE window      → focused controls and mapped cursor → SFC simulation
```

Audit [the current Present callback](../../../tools/remix_runtime/return_addon.cpp) and [receiver](../../../tools/remix_runtime/d3d9_game_receiver.h). The callback is before ReShade effects. Identify the observable frame boundary for stock UI, custom effects and hardware cursor independently. An available backbuffer alone cannot prove final colour parity. Verify exact framing, channel order, gamma, alpha, MSAA resolve, aspect, UI sharpness and cursor visibility with marked inputs. Present display-ready colour once without another exposure, tone-map or AA pass. Select an effect boundary that applies the user's existing processing once. Report unsupported combinations.

Evaluate existing UE texture import, public RHI facilities and the [current GPU exchange](../../../docs/contracts/UE_EXPORT.md) first. Share a resolved GPU texture and completion synchronization across the actual native graphics device and packaged UE device on the same adapter. Keep the CPU off the pixel path. A screenshot can verify output independently. Window parenting alone leaves render ownership ambiguous.

Version a separate reverse direction. Bind producer and consumer processes, adapter, session, mission, frame, sequence, source view, viewport, target and device generations, colour space, format, slot epoch and ready/release fences. Start from the existing bounded two-slot pattern. The producer owns resources until the reader releases them. Qualify handle widths across processes. Never reuse an in-flight slot, import stale handles or block the game on a slow presenter. Account for busy slots and skipped frames. Drain or invalidate old generations on true device or target changes. Reuse the [maximum viewport strategy](../../../docs/runs/2026-12-29-maximum-viewport.md) for UI-only changes.

### 3. One user-facing window with recoverable focus

Use the [session coordinator](../../../src/session/coordinator.py) to start and supervise only trial-owned processes. Keep native presentation available until the host has a usable image, working controls and an independent recovery route. Test background progress, occlusion, device loss, menu transitions, sound and paused states before hiding anything. SFC normally runs fullscreen. Report the actual underlying presentation mode separately from the visible fullscreen window. Any necessary trial-only window changes must be reversible. Stop if the game stalls or requires permanent configuration changes.

Determine how SFC receives keys, text, relative mouse input, wheel events, capture and cursor changes. Use one process-scoped path per input type. Map client coordinates through DPI, letterboxing and the full native image before applying tactical viewport offsets where appropriate. Preserve menu hit testing and avoid double scaling. Release capture and held keys on focus loss, process exit and recovery. Keep audio owned by SFC. No desktop-wide hooks or persistent focus stealing.

#### C with UE visible first

Keep staged C and native B reproducible. The separate UE-first mode must put a loading view on the qualified borderless primary before releasing a verified game child. Check session, peer identity, controller, geometry, foreground and the initial output while startup is still cancellable. Bound the wait independently of the unchanged gameplay deadlines. A failed handshake leaves ordinary launch available.

Handle activation and graphics separately. A native window can request focus before creating its real swap chain. Keep the game's client aligned behind UE without minimizing it, permanent profile edits, repeated focus reclamation or a desktop hook. Scope fullscreen emulation to a verified real output. Ignore probe surfaces and unrelated runtimes. Keep a visible recovery route independent of game rendering. Record any early focus loss, frame gaps or mismatched extents. Fail closed if a supported output cannot be maintained. Keep input disabled until the presented image and route are ready. Release held controls on focus loss and restore the native route on a peer failure.

The 005458 trial measured a native takeover before graphics initialization. Observe only the verified process's own startup UI thread from window creation. Require positive creation evidence before arming input. Use the verified full-size fullscreen request as the first opportunity to return a vacant foreground after an activation veto. A later gap may spend the same single opportunity when an actual image is visible. Never extend the two-second unowned foreground limit or reacquire over another application. Stop guarding once controls are active or the trial retires. Exercise pre-device activation, the recorded sequence of device probes, a delayed first frame and ordinary operation with no activation request.

The optional `--loading-check` in UE-first C isolates the premature first-image stop seen in 035500 and 043909. Hold all other conditions fixed. After two seconds with only one completed image, continue the existing UE loading panel under the original 18-second startup limit. Count its outputs separately from game images. Keep control disarmed. Once image two arrives the usual two-second stall rule applies immediately. Retain native recovery, foreground validation, failure handling, the host backstop and both gameplay budgets. Compare the first two source timestamps and the first subsequent native Present return, including after recovery if observable. Keep the ordinary control reproducible without the flag.

Run 050030 returned a second image only after native recovery. Isolate application notification with an optional `--app-active-check` on the existing loading check. On the verified native UI thread, send one [application activation notice](https://learn.microsoft.com/en-us/windows/win32/winmsg/wm-activateapp) immediately before the existing window notice. Keep UE in front and input disarmed. Do not request OS activation, set keyboard focus, deliver keystrokes or change other windows. Check identity, liveness, focus and the guard again between notices. Log the next presentation attempt and successful return independently, even if recovery happened between them. A synthetic success qualifies the mechanism only. Compare the copied-game behavior against 050030.

Run 051428 showed one image despite both notices. Compare a separate `--brief-focus-check` layered on that same control. Leave creation protection and full-size surface validation in place. When UE is already showing the loading panel after the first image stalls, verify the visible game and UE identities, their order and alignment, and the absence of input. Raise the UE loading panel without activating another app. Allow exactly one native foreground transition and one return by the verified foreground child. Count the real Windows event, the second presentation and its relation to recovery, the new source after UE regains foreground and the first enabled input separately. Bound the focus interval to one second. The 18-second startup limit, 20-second backstop and gameplay deadlines are unchanged. If Windows denies the handoff, the game remains stalled or another application gets focus, end the trial visibly without retries. This measures startup causality. It does not approve a production focus exception.

In 055328, Forfeit returned to the native menu after the two-second watchdog ended pairing. Native B independently paused 10.005 seconds. Add `--transition-check` only to the brief-focus diagnostic. A completed left selection or Enter release within four seconds before the last frame is a hint, never a mission signal. The final input bursts in the trace were roughly 3.2 and 1.5 seconds before the pause. Require a fully delivered source, clean transport and aligned, foreground UE. Expire the hint on focus loss. At the same two-second cutoff release held input, replace the stale view and count waiting outputs separately. Keep input off through the first new image. Require a second new image before either a further two-second pause or twelve seconds from the pre-gap image. Never grant focus again. Treat a client exit as an exit and verify a real menu and second mission separately. A genuine stall after a recent selection can also qualify, so keep the check explicit and cancellable.

Compare C variants before D. This trial still permits a native Present behind UE. A true private texture producer must separately prove DirectDraw presentation semantics, pacing, final colour, foreground and fallback before replacing it. Neither trial changes the 50 ms first-second or 33.33 ms steady budget.

#### UE-first task switching and terminal focus

Keep the game drawing behind UE. Use temporary [window styles](https://learn.microsoft.com/en-us/windows/win32/winmsg/extended-window-styles) on the verified native window only. Leave keyboard shortcuts to Windows. Closing UE, a lost peer or a failed trial must restore the original shell behavior independently of the game producing another frame. Record the native style change and verify recovery with the test client. Ordinary SFC and staged C are comparison controls.

Keep raw native focus events, the brief grant and unexpected takeovers separate. Stop routing immediately on a new takeover. A shutdown classification requires the same active window and final image, a matching retired graphics source without a resize, no further native frames and the existing process monitor and launcher confirming normal exit. Bound this check to teardown after input stops. It never gives a frame more time. A successful launch or eventual clean exit alone cannot excuse lost presentation.

### 4. Separate display cadence from simulation work

The [3F.5 assessment](../../../docs/runs/2026-12-30-engine-pairing.md#private-native-target-assessment) retains native submission in C. Time the public before/after Present boundaries and distinguish effects, publication, GPU-ready observation, import, UE composition and the UE Present call. Correlate the same Slate render frame with the UE latency markers. Validate with a controlled visible change on an isolated fixture. A gameplay input-to-next-image interval is a proxy. Do not label it a visible response, a photon time or the admission cost of a tactical frame. Require a shared session, increasing identities, complete samples and distinct matching workloads. Keep all additional collection opt-in and bounded, with no text, keycodes, desktop inputs or pixels in the normal gameplay trace.

Measure A–D before building E. Timestamp source start, scene offer, UE scheduling/submission, native frame ready, shared-resource completion, UE import, composition, presentation and any observed display event against a calibrated clock. Distinguish CPU observation from GPU duration and presentation calls from actual display. Pair input receipt with the first uniquely marked frame showing its effect. Use a camera or independent display timing for input-to-photon claims. Otherwise report input-to-present as a proxy with its limitations.

Keep one absolute budget measured from native frame start under the [mission timing policy](../../../docs/runs/2026-12-30-mission-startup.md). Preserve first-offer arming, 50 ms for one second and 33.33 ms steady. No extra window for a transfer, present, retry, pause, resize or new ship. A new mission needs validated teardown and a fresh intact owner. Count late images, repeats, missing controls and aged frames even if the display cadence looks smooth. A faster clock cannot compensate for more latency.

### 5. Require reconstructible layers before moving composition

#### Visual references for phase 5.1

Establish the reference set offline before testing enhanced composition. Use the player's previously calibrated direct replacement path (A) for the ship. Start with [the two-mission zoom control](../../../docs/runs/2026-12-31-zoom-baseline.md) and earlier successful calibrated runs. Record the run, build, frame, owner, profile and asset hashes, and image or clip provenance. Verify UE insertion for the depicted ship. Exclude native fallbacks, timeouts, stale images and ambiguous transitions from the visual reference set while retaining them in timing reports. Timing logs and prepared textures alone cannot establish appearance. Where original pixels are missing, replay the saved inputs through the pinned direct replacement build offline and label the reconstruction separately. Leave unmatched cases open.

Match camera, viewport, zoom, hull pose, damage layout and level, lighting, exposure, colour conversion, render scale, filtering, AA and capture stage. Compare stills and motion at normal and maximum zoom for shading, highlights, illumination, shadows, damage, lettering, silhouettes and shimmer. Keep calibration fixed. Check native scenery, shields, weapons and HUD against B at the same view, accounting for intended ship occlusion. Test the fallback against the untouched native image from the same frame.

Keep exact checks on original-image preservation, identity, submission completeness and depth. Record repeat-to-repeat variation in independently redrawn native scenes as a diagnostic. It cannot substitute for comparing calibrated UE ships or excuse a visible regression, lost transparency or incorrect ordering. Phase 5.1 establishes these references and proves layer safety. Apply them to the enhanced candidate in 5.2 and retain the matched comparisons for 6.4.

The finished native image already contains ship decisions. Copying it cannot undo a fallback. For E, first prove access to a clean scene behind the ships, native depth and visibility, native foreground contributions in order and UI, plus a complete current native image for recovery. Explore a separate render target or saved draw contributions at the existing insertion boundary. A flat final colour image, a ship mask or a subtraction of two images cannot recover hidden background and translucent ordering in general.

The [translated references](../../../docs/runs/2026-12-31-native-layers.md) establish two separate constraints. A translator can batch two owners into one later callback. An opaque same-value UI write can disappear from a before and after pixel comparison. Require draw attribution at submission and enough UI information to reproduce the operation on the alternate scene, including destination reads, or independently render the full ordered sequence there. Preserve the untouched current native image through final processing. A passive B observation may check the order, resources and frequency of the conversion without reading mapped contents or altering draws. Report scene target exceptions independently from the final conversion. A matching sequence grants no replacement authority.

The [clipping and ownership checks](../../../docs/runs/2026-12-31-native-layers.md#clipped-text-and-combined-draws) require the full ordered submissions, even if the translator splits a previously merged batch. The supplied index ranges are local to one frame. They cannot be reconstructed from draw count alone. A separate B-pause observation may use asynchronous local contrast counts before and after packing to locate the likely stage of the pause label. Keep its resources and observations private. No label score, missing sample or draw signature authorizes a game draw omission.

The [native pause observation](../../../docs/runs/2026-12-31-native-layers.md#native-pause-and-fleet-observation) puts the search before the first scene resolve. B-ink may snapshot one candidate into private GPU resources before SFC reuses the inputs. Defer all diagnostic draws to the same frame's Present boundary. Validate the isolated operation on black and the complete result against the untouched multisampled scene. Check all four settled viewport positions independently. A common draw description also occurs in play. Missing commands, later draws, ambiguous scores, unsupported state and any mismatch disqualify the observation. Keep native output intact. This experiment cannot qualify an enhanced frame.

The [live replay and offline attribution checks](../../../docs/runs/2026-12-31-native-layers.md#ship-identity-through-batching) distinguish a confirmed terminal contribution from a candidate ship range. Use front-facing triangle counts and material boundaries only for diagnosis. Record the source's owner, revision and frame with each accepted post-clip interval, including a prior flush inside a new append. Keep unselected and unknown work in sequence. Check the indexed stream through merging, splitting and rebasing with independent completion boundaries. Identical vertices cannot disambiguate coincident twins or establish semantic identity. Keep synchronous fixture reads offline. Failure, ambiguity or missing attribution keeps the complete original image.

[The two-output experiment](../../../docs/runs/2026-12-31-native-layers.md#reusing-the-ship-interception-point) favors reusing the semantic ship checks before translation. Keep the full native path unchanged. For a single uninterrupted indexed stream, locate each list by counting accepted indices plus pending triangles converted to indices at both ends. Accept only successful submissions with immutable draw inputs. Defer the private branch until the complete scene is known. The active gate can close the batch or suppress a list, and it skips ineligible ships. Its receiver alone cannot be the recorder. Require independent original and omission references, repeated original controls, and preservation of the actual full image across the replay. Keep all blocking comparisons offline. Test-only limits and assumptions do not become game settings.

Use the existing UE scene, prepared assets, camera, damage and ship resolve. Keep owner-qualified replacement for supported draws only. Join layers with the same identity and generation and convert depth using the source projection. Test an additive diagnostic before exact replacement. Reject late, partial, duplicated or mismatched inputs. Prefer the intact matching native frame. If that is missing, count a missed presentation, release pending work and recover to native operation. Never overlay stale ships on a new scene. If obtaining separate layers requires destructive suppression without a fallback, stop at the image trial and document that result.

Gameplay window and input ownership are player-only. Share all changed ship shading, camera, filtering and resolve behavior with the inspector. Verify matched output, manual placement, atlas progress, image export and applicable MCP controls. Keep window management out of the reusable DLL.

### 6. Compare matched evidence

Use the same warmup, frame cap, display resolution, 200% scale, 16× filtering, Adaptive interior AA, 8× Geometry AA, lighting and materials as the qualified trial, without editing saved profiles. Replay all 836 maximum-zoom poses with both owners, then exercise low, representative and high fleet workloads. Separate cold startup, normal zoom, large projected areas, weapon lights, damage, fragment arrivals and UI resizes. Alternate run order, report sample counts and repeat outliers. Compare common camera and coverage bands. Keep unmatched frames visible in the totals.

For each run report median, p95, p99 and worst delivery, unique tactical frame time, queue age, input response, fallback count and longest streak, CPU/GPU cost, RAM/VRAM, GPU clocks, utilization and focus where available. Report full transfer and synchronization overhead. Use vendor-independent timing as the primary measure. Keep detailed recording bounded, optional and local. Reject incomplete telemetry as evidence of success. Review side-by-side images and motion against the untouched baseline, including worst cases.

### 7. Decision rule

Recommend adoption only after a repeatable reduction in visible switching at equivalent load, no recurring ordinary-view failures, intact controls and effects, successful recovery and sponsor acceptance of both missions. Report input latency deltas and measurement uncertainty. Withhold a pass if the candidate regresses responsiveness, masks misses with older frames or only works with vendor overrides. Apply [KPP-3 and the approved gate allocation](../../../docs/requirements/README.md) separately from the internal admission deadline. The final tactical p95 threshold is 33.3 ms on the designated system with zero control-blocking stalls or resource-exhaustion failures. An experimental success on one PC does not qualify a release.

Choose **revise** for a specific remediable gap with a bounded retest, or **park** if layer fidelity, stability or timing cannot be preserved. Keep the native path available for all outcomes. Default selection and release need a later decision.

## Risks / Trade-offs

- **Background throttling or capture stalls** → verify native simulation and sound with UE foreground, then fail back on stalled updates. Exercise failure while a menu has focus.
- **GPU copies or extra buffering hide cost** → compare B/C, A/D and D/E, record frame age and memory, and prevent unbounded queues.
- **UI and effects lose ordering** → keep complete native imagery through the proof, inspect asymmetric markers and fail individual cases explicitly.
- **Dependence on a specific wrapper or vendor** → document each supported combination. Keep existing dependencies for the baseline and track independent presentation as a separate compatibility objective.

## Migration Plan

Use isolated development outputs under the repository artifacts area and copied-game verification only. Keep the normal executable, active packages, qualification receipts, profiles and release inputs untouched. Test faults before any live session. On loss of the host, stop forwarding controls, expose SFC if healthy and release resources. If safe return is impossible, provide an independent visible stop path. Confirm SFC exited before normal test-copy restoration. Recheck protected hashes and both preflights. Exclude the experiment, captures and planning tools from the release package.

## Open Questions

- Which supported frame boundary includes the intended effects and cursor without applying either twice?
- Does SFC advance with the visible UE host when the native swap chain is occluded?
- Which input and display markers can be measured on this hardware? Report the unresolved latency components.
- Can the original layer boundaries provide a complete native fallback at acceptable cost during destruction?
