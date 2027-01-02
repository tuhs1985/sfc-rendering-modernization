# Design

## Context

The [paired display](../evaluate-ue-engine-pairing/specs/ue-paired-presentation/spec.md) forwards the foreground UE window's own events to a verified SFC window. Its [input route](../../../tools/ue_wrapper/pairing/paired_input.h) accepts no agent requests today. The [inspector](../../../tools/model_inspector/inspector_mcp.py) already serves local MCP clients over standard input and output. The gameplay server can reuse that protocol pattern while keeping the game and art tools independent.

## Goals / Non-Goals

**Goals** include repeatable, interruptible local tests, evidence that a client can check against a particular frame, and useful replay analysis even if live control proves unreliable.

**Non-goals** include changing the rendering architecture, adding a simulation API, writing game memory or qualifying unattended background play. The [paired presentation decision](../../../docs/runs/2026-12-30-engine-pairing.md#phase-4-decision) stands independently.

## Decisions

### 1. One local server with capabilities per source

Use a separate development entry point and strict tool schemas over stdio. Extending the art server would couple it to game lifecycle and privileges. A network listener adds no value to this local workflow. Reuse the [coordinator](../../../src/session/coordinator.py) for verified test-copy launch, process ownership, timeout, cleanup and recovery. Limit launch choices to named, qualified trials. Accept no arbitrary executable, shell command, window handle or filesystem path.

| Proposed tools | Evidence or effect |
|---|---|
| `list_sources`, `get_session`, `open_recording` | Source type, available tools, stage, generation, limits and missing channels |
| `get_game_frame`, `get_visible_ships`, `get_camera`, `get_performance` | A recent game frame on demand, observed owners, camera and time-aligned counters where available |
| `start_trial`, `stop_trial` | Start a preflighted copied-game session or stop automation and release control. Request normal exit only for an owned trial |
| `arm_control`, `release_control`, `click_ui`, `send_game_key`, `drag`, `zoom` | A locally enabled control session and bounded game actions through a qualified adapter |
| `wait_for_observation`, `get_trial_report` | A bounded check for an expected result, or a report with missing evidence and the last verified step |

Recorded runs support inspection only. A uses native presentation with enhanced ships. B uses native ships and native presentation. C displays native ships in UE. Start live observation with existing evidence for each mode. Qualify control in C first. A or B needs its own proven route before advertising control. Never require enhanced UE presentation or infer enhanced admission from C.

### 1.1 Reuse a recording before asking the player to repeat it

Before a gameplay request, list the question, existing fixtures and compatible observations already scheduled. For every completed recording, document the supported channels, missing evidence and review outcome. If the capture is useful, verify its original exit, recovery, identity and clocks, pin the exact inputs under a short ID and replay them in a fresh offline client. Reuse the source files in place. Never auto-select a newest capture, trust client paths, enable unsolicited logging or couple the game to MCP. Keep incomplete records for the original investigation and explain any unavailable channel. Only ask for a further run when a specific gap cannot be answered by these sources.

For EXCLUSIVE-WORK-001, reuse the 005 primary journal, original route and operation verifier. Join by validated native display interval. Preserve the distinct frame, display, observation and offer clocks, including draws before readiness. Separate translated attempts, source viewport and camera evidence from player actions and GPU completion. Expose measured changes in the camera-to-model distance, orbit and viewport. Do not identify an intentional zoom, pause, HUD, Fleet menu or click from those changes alone. Bound client replies and preserve the original operation evidence limits.

### 2. Observe without delaying the frame

Reuse [pose traces](../../../tools/ue_wrapper/zoom_timing.py), [delivery analysis](../../../tools/ue_wrapper/pairing/paired_review.py) and the [mission audit](../../../tools/ue_wrapper/pairing/audit_missions.py). Read published snapshots through the owning session. A second active bridge reader could interfere with the producer. Return frame identity, capture stage, view generation and timestamp alongside pixels. Match observations only on compatible identifiers or explicitly label sampled time offsets. A submitted ship may be occluded. Return visibility as unknown unless supported.

For requested images, qualify a bounded asynchronous copy of a game-owned surface. Drop excess requests with an explicit reason. Streaming full frames into the client every tick would distort the performance test. Record image requests and compare with capture off. If copying interferes with the existing budget, disable live image capture in that mode and keep the measured counters.

### 3. Act on a checked view

Bind the controller to the local operator's opt-in, the coordinator's run identity, verified process lifetime and current mission and view generations. Arm separately from observation. Validate freshness, focus, route ownership and generation at dispatch. Map clicks from the returned image through its actual content rectangle and client coordinates. Reject bars and stale views. Limit keys, gestures, rate, duration and outstanding work. Use normal game controls for camera moves. Direct camera writes would bypass the behavior under test.

Use one bounded action at a time with a request ID and a retained result per control session. Refuse conflicting reuse and reconnection to an obsolete session. A submission receipt means delivery was attempted. Confirm the expected effect only on a newer matching observation. On ambiguous outcomes, stop the sequence and return evidence. Never retry a blind click. Keep player input independent and give manual takeover priority. Disarm on cancellation, focus loss, stale output, changing sessions or lost peers. Retain the normal recovery route even if the client hangs.

### 4. Measure what happened

Drive a bounded sequence with observed checkpoints, since fixed delays would fail during loading and Forfeit. Retain only the action trace, selected images and evidence references within the existing local run budget. Use the [two-mission control](../../../docs/DIAGNOSTICS.md#enhanced-two-mission-control) for the reference workload. Report arm, settings identity, unmatched data, missed offers, fresh returns and player observations separately. Keep simulated results, packaged synthetic runs and real gameplay distinct.

## Risks / Trade-offs

- Wrong menu or duplicate action → Require a current observation, invalidate old coordinates and stop on uncertain progress.
- A presenter repeats a frame during a transition → Check source sequence and freshness independently of display updates.
- The focused window accepts physical input only → Leave that mode observation-only and report the unsupported operation. Never redirect desktop input or force focus.
- Timing changes under capture → Compare matched trials with observation disabled and enabled. Retain quality and both deadlines. Make expensive captures optional.

## Migration Plan

Introduce replay first, then live observation, then opt-in game control and a supervised scenario. Keep registration local to development. Exclude server code, credentials, test fixtures and evidence from the player package. Roll back by disarming, releasing held controls, detaching the server and returning to the ordinary launcher. Keep recovery under coordinator ownership through verified game exit. Recheck protected hashes, saved profiles and both normal launch and inspector operation.
