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

### 4. Separate display cadence from simulation work

Measure A–D before building E. Timestamp source start, scene offer, UE scheduling/submission, native frame ready, shared-resource completion, UE import, composition, presentation and any observed display event against a calibrated clock. Distinguish CPU observation from GPU duration and presentation calls from actual display. Pair input receipt with the first uniquely marked frame showing its effect. Use a camera or independent display timing for input-to-photon claims. Otherwise report input-to-present as a proxy with its limitations.

Keep one absolute budget measured from native frame start under the [mission timing policy](../../../docs/runs/2026-12-30-mission-startup.md). Preserve first-offer arming, 50 ms for one second and 33.33 ms steady. No extra window for a transfer, present, retry, pause, resize or new ship. A new mission needs validated teardown and a fresh intact owner. Count late images, repeats, missing controls and aged frames even if the display cadence looks smooth. A faster clock cannot compensate for more latency.

### 5. Require reconstructible layers before moving composition

The finished native image already contains ship decisions. Copying it cannot undo a fallback. For E, first prove access to a clean scene behind the ships, native depth and visibility, native foreground contributions in order and UI, plus a complete current native image for recovery. Explore a separate render target or saved draw contributions at the existing insertion boundary. A flat final colour image, a ship mask or a subtraction of two images cannot recover hidden background and translucent ordering in general.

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
