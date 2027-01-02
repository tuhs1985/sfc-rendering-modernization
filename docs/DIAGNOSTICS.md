# Diagnostic tools reference

## Gameplay MCP diagnostics

Start with [the replay client](../tools/ue_wrapper/gameplay_mcp/README.md#read-a-recorded-trial). Check `missions-005` frames 2,140 and 2,288 for an empty interval and a real draw before its first pose offer. Use the [measurement limits](runs/2027-01-01-gameplay-mcp.md#11-what-the-clocks-prove) when comparing returns. Keep handoff, enhanced admission and player-visible evidence separate. No player setup or registration. Use only the standalone fixture for new images and the private receiver for generated input. A supervised C observation requires its own launch and preflight. Never attach to a current game or restart an uncertain action. Review the closed recording for [offline reuse](../tools/ue_wrapper/gameplay_mcp/README.md#native-operation-replay) before considering another gameplay test.

## Current private effects trial

Use [the one-mission procedure and evidence limits](runs/2027-01-02-exclusive-split.md#one-combined-effect-check) for `tools\ue_wrapper\exclusive\check_contact.cmd --effects`. Without `--execute` this performs preflight only. It observes native OP and retains a private bounded sample. After normal exit, review the closed run with `review_contact.py`. The previous v74 recording remains sufficient for the [first HUD comparison](runs/2027-01-02-exclusive-encounter.md). [Fleet, zoom and repair controls](runs/2027-01-02-exclusive-delivery.md) use independent UE rendering offline.

## Exclusive UE world replay

**CONTACT-003 is complete.** Start with the [closed replay, tools and exact limitations](runs/2027-01-02-exclusive-encounter.md). Open `artifacts/ue-exclusive/world/sample-007/review.html` locally. Use the receipt at the same location to verify inputs. Missing text on frame 3,168 is a sampling problem. Keep the original source-link failures. No native omission or promotion of the presence fixture. The following launcher instructions are historical.

### Native recording procedure

[CONTACT-003 procedure](runs/2027-01-02-exclusive-world.md#one-combined-world-check) supersedes the short text request below. Check `tools\ue_wrapper\exclusive\check_contact.cmd --world` before adding `--execute`. Use a private single-player mission only. The observer saves local glyph keys and projected geometry. The MCP reader uses separate closed files. Verify clean exit, restoration, the two independent reviews, missing destinations, limits and event ordering before relying on any screenshot from the replay. Use the verified `trial-002/review.html` for earlier ship, missile and environment results. The grid, labels and triangles in `sample-001` are test operations on UE backgrounds.

## Connected native OP observer

[CONTACT-002 and the corrected reader](runs/2027-01-02-exclusive-contact-recovery.md) supersede the old device and preparation restrictions for game observations. For the specific remaining text question use `tools\ue_wrapper\exclusive\check_contact.cmd --text` for preflight. Add `--execute` only for the authorized single skirmish. The ordinary contact command retains its two-mission plan. Review either closed session with `review_contact.py <run-name>`. Distinguish reported destinations, actual writes, accepted ranges and pixel execution.

[CONTACT-001 results](runs/2027-01-02-exclusive-contact-review.md) explain why the first device end fails the strict reader and why a texture can be prepared twice. Reuse this closed recording before scheduling more gameplay.

Use [the combined control](runs/2027-01-02-exclusive-contact.md#one-combined-control) when a new rendering and read-only MCP recording is needed. `tools\ue_wrapper\exclusive\check_contact.cmd` checks the copied client and proof without launching. Only `--execute` starts the native test. The earlier WORK command has no post-clip source record. Never treat a completed capture as permission to hide an original draw.

## Offline source observer

Use the [read-only reproduction steps](runs/2027-01-02-exclusive-source-observer.md#recheck-without-gameplay) with SFC closed. The 14 fixtures check the recovery of native ranges, translated execution, text and texture lifetimes, explicit negative controls and overhead. The recovered source builds require the private matched reference. Replaying existing receipts does not. Retain the raw control, old strict rejection and all early and late events.

The [remaining gap](runs/2027-01-02-exclusive-source-observer.md#remaining-producer-gap) needs actual producer and device results. Do not relaunch the old recorder for these fields. Do not use full geometry capture for timing or partial samples for ownership. Recheck both evidence budgets, settings and independent recovery on a new diagnostic before requesting gameplay.

## Passive translated work

[EXCLUSIVE-WORK-001](runs/2027-01-01-exclusive-operations.md#next-passive-control) adds a separate bounded operation record to the 005 primary scene observer. Use `tools\ue_wrapper\exclusive\check_operations.cmd` without arguments for read-only preflight. Append `--execute` only for the authorized native skirmish. Keep the terminal open until cleanup completes. Run `tools/ue_wrapper/exclusive/review_work.py <run-name>` with the documented interpreter. Retain the raw streams and receipts even if the review fails. Check losses, secondary threads, range records, target changes, dependencies, unsupported calls, display alignment and the final incomplete interval. This observes attempts. It cannot label a mixed batch or certify execution. Never apply its rules to 005 alone.

[The first run](runs/2027-01-01-exclusive-operations.md#first-native-work-recording) has two terminal buffer unmaps. Keep the strict rejection intact. Use the [observation-only check](runs/2027-01-01-gameplay-mcp.md#13-first-native-work-replay) on the exact closed recording. This checks the complete tail separately and cannot authorize live suppression. No new run is needed at this stage.

Use the [offline route checks](runs/2027-01-01-exclusive-surface-routes.md#reproduction-and-retention) to reconcile that recording with geometry, separate B-ink evidence and hidden texture-reuse tests. The original preflight fits again. The reader grants no source identities or draw omissions. Keep the game closed. Recheck storage for any extended capture.

## Exclusive tactical scene observation

For [two missions in one session](runs/2026-12-31-exclusive-scene.md#23d-two-missions-in-one-session) run `tools\ue_wrapper\exclusive\check.cmd --two-missions` to preflight. Add `--execute` last in an elevated Command Prompt. Start two small battles in the same process. Pause, resume and Forfeit the first. Orbit in the second and exit normally. Use the same ships. There is no UE window. The observer remains EXCLUSIVE-SCENE-005 with `scene_missions=2` in both manifest and result. Without a witnessed retirement and clean menu interval, retain the incomplete result. No elapsed-time heuristic can replace that evidence.

[The passive origins test](runs/2026-12-31-exclusive-scene.md#23c-model-and-breakup-trial) checks fragments, the alternate view and pending models. Run `tools\ue_wrapper\exclusive\check.cmd` for read-only preflight. Append `--execute` in an elevated Command Prompt for one copied-game battle. Expect native SFC. Use overhead view and keep a ship in view as it breaks up. Allow a few seconds for debris, then exit normally and let saving finish. Keep `fleet-storage.json`, three `.bin.z` streams, both pose files, gate assets, layer logs and receipts together.

Use the project Python and `tools/ue_wrapper/exclusive/review_origins.py <timestamp-in-game>`. It validates the underlying run first. Inspect parent IDs, piece indices, child lifetimes, geometry candidates and unsigned calls. Use `review_startup.py` in the same folder for display, admission and overlay counts. Use `verify_instances.py <timestamp-in-game> --full` for the [recorded primary-only replay](runs/2026-12-31-exclusive-scene.md#23b-formation-replay) on a compatible fleet recording with the private Shipping reader. The preflight and native test do not launch this reader. A repeated owner is not necessarily a duplicate pose. Roster membership, filename, geometry and count alone never authorize a draw.

[Run 003](runs/2026-12-31-exclusive-scene.md#23-fleet-engagement-result) has only the original raw outer rows and a pose prefix. Its zero-byte draw file and absent model log are evidence of a failed save. Do not join another run to it. Earlier 001 and 002 files remain readable. In 004 use `fleet_storage.inspect(folder,partial=True)` and `fleet_storage.load(folder,name,partial=True)` only for isolated diagnosis after exit. The normal reviewer rejects partial data. [Offline checks](runs/2026-12-31-exclusive-scene.md#reproduce-offline) use a separate build.

Use the [recorded two-to-one-to-two transitions](runs/2026-12-31-exclusive-scene.md#one-ship-is-the-live-camera-minimum) for the live camera check. Keep one ship in view and verify the other leaves and returns. Test empty views and missing records separately in the simulator. Never require the player to move the camera off every ship.

## Experimental paired presentation

**5.1 private scene replay.** See [the full-size comparison and rerun commands](runs/2026-12-31-native-layers.md#reusing-the-ship-interception-point). Start with the independent full and omitted controls, then check the original before and after replay. Read both sweeps. The adjacent textured passes can differ across independent original renders. A clean private match alone cannot qualify either image. The order observer reads buffers synchronously, so its timings are unusable. Never install a lab add-on in the game. B-ink cannot collect ship list returns.

**5.1 isolated pause draw.** [B-ink is complete](runs/2026-12-31-native-layers.md#live-replay-in-four-views). Review the saved folder with the pinned Python and `tools/ue_wrapper/pairing/review_ink.py <folder> --segments`. Default review requires an uninterrupted camera sequence. The optional report splits at matching draw and frame gaps. Keep direct matches separate from windows with stationary play on both sides. Check the skipped observations and recovery too. Extra GPU work makes this trial unsuitable for performance qualification. [Original collection instructions](runs/2026-12-31-native-layers.md#next-terminal-draw-check) are for reproduction only.

**5.1 ship attribution.** [Review the two saved sessions and the hidden fixtures](runs/2026-12-31-native-layers.md#ship-identity-through-batching). With the pinned Python, run `tools/ue_wrapper/pairing/review_ship_spans.py <folder>` separately for B-pause and B-ink. Never infer ship identity from a match. The offline vertex checks use a separate lab executable and add-on with synchronous readback, which must stay outside the game. They require no desktop interaction, game installation changes or new gameplay capture.

**5.1 pause label.** To reproduce the completed B-pause observation, use [the native pause trial](runs/2026-12-31-native-layers.md#next-gameplay-check). Run `tools\ue_wrapper\pairing\check_pause.cmd` for read-only preflight and append `--execute` in an elevated Command Prompt to collect B-pause. Use the same stationary play, pause and resume sequence for both HUD states. Review the run directory with `tools/ue_wrapper/pairing/review_pause.py` using the pinned Python. Require matching camera, route, producer and timing. Missing samples and ambiguous scores cannot support a conclusion about draw ownership or UI intent.

**5.1 passive layer observation.** The December 31 native observation is complete. To reproduce it, use [the separate native check](runs/2026-12-31-native-layers.md#run-and-interpret) for one short skirmish. With SFC closed, run `tools\ue_wrapper\pairing\check_layers.cmd` for preflight. Append `--execute` in an elevated Command Prompt to test. Expect native SFC alone. Pause with text over a hull, resume, hide and restore the UI and take a shield hit if practical. Exit normally when done or at two beeps. Inspect the B-layers manifest, `layer-route.json`, its binary observations, poses, presentation and recovery result together. A matching conversion does not establish ownership or UI intent. Keep this separate from the B/C comparison below.

The [December 31 observation](runs/2026-12-31-native-layers.md#live-observation-and-temporary-textures) is complete. Recheck its original records from the repository root with the documented Windows Python. No new game session is needed.

```powershell
& $py -B tools/ue_wrapper/pairing/review_layers.py artifacts/remix-runtime/runs/20261231-152125-241026-in-game
```

For the separate offline translator proof, run `tools/ue_wrapper/pairing/verify_texture_pass.ps1` in PowerShell 7. This exercises temporary texture updates and reuse against independent image and depth controls. Never use the number of bindings to classify an unknown draw as safe to skip.

Development only on the [frozen 1080p control](runs/2026-12-30-engine-pairing.md). Keep the usual calibration launcher for play. Both B and C use the copied game, its native ships, its audio and its existing display and effects settings. Neither produces enhanced ships. A restored copy, pinned display and matching standalone receipts are required.

1. From this checkout, run `tools\ue_wrapper\pairing\check.cmd B` or `tools\ue_wrapper\pairing\check.cmd C` to verify readiness without launching anything. For an approved live run, append `--execute` in the usual elevated Command Prompt. Run one at a time. No automatic elevation.
2. B observes native fullscreen without a UE process. C stages an isolated, silent UE 5.8.4 borderless fullscreen presenter behind the game. Start in SFC and use the menu normally. With two new frames and a bound input route, the presenter waits for an image following a menu click or Enter release, or the first tactical pose. SFC can request one handoff from its own active window. It remains available by Alt+Tab. Record any manual focus changes.
3. Check a single cursor, menu text, click, drag, sound and unpaused play. Repeat the same skirmish, zoom sequence and UI changes as the [zoom control](#extreme-zoom-and-gpu-clocks). Test orders, targeting, pause and release of held controls on task switching. If usable, try a second mission in the same process. Exit normally after the observations or two beeps. The complete diagnostic budget is 285 seconds including menus and cleanup.
4. In staged C, use Alt+Tab to SFC if the image or controls fail. Closing the UE window ends presentation and leaves SFC available. The presenter stops on peer loss, device or extent changes, or two seconds without a fresh image. This watchdog is unrelated to ship deadlines. Exit SFC normally and wait for restoration. Never replace files while SFC is running. For interruption, follow the [recovery procedure](#paired-recovery) below.

### Enhanced two-mission control

After [the December 31 B/C comparison](runs/2026-12-30-engine-pairing.md#matched-native-presentation-runs), use **A** to verify actual enhanced admission. Leave the installed appearance profile, timing and graphics settings alone. From the project root in the normal elevated Command Prompt run the following line without `--execute` for a read-only preflight. Wait for any prior test to finish cleanup first.

```bat
artifacts\bridge-simulator\transfer52\check.cmd --two-missions --zoom --execute
```

Use two short FCA versus Klingon missions in one process. Observe the first five seconds, zoom all the way in before and after damage, pull back and check shields, orders, motion and the interface. Forfeit the first, return to the menu and start the second without quitting SFC. Try to finish within 150 seconds from the first tactical start. Exit normally after the second, or at the two beeps. Record visible switches and what preceded them. The original SFC window is expected in A.

With the documented Python, run `tools/ue_wrapper/pairing/audit_missions.py` followed by the session folder. Check the roster transitions in `zoom-poses.json` and the complete native gate stream. Require a retired roster, new intact cohort, separated counted intervals and observed steady budgets in both. Measure from the first counted offer even when it timed out. Require 50 ms for the first second and 33.33 ms thereafter, always from the original frame start. Do not treat a missing camera join as an inserted frame or a timeout as a visible switch. Inspect the actual fallback counts, streaks, maximum-zoom owners, profile and focused performance samples separately. An incomplete auxiliary review requires follow-up even if the budget selection was correct.

Check `requesters_before_pose` when a new ship joins. A native request can name an owner while the prepared camera snapshot still contains only the existing ships. Verify the same owner and revision in the native unavailable counters and the later pose in that mission. Use the receiver mask and gate result to identify which ships actually returned. Never backfill a later pose into the earlier frame. See the [frame 2937 example](runs/2026-12-31-zoom-baseline.md#control-comparison-and-evidence-checks).

For a counterfactual replay use `tools/ue_wrapper/pairing/verify_missions.ps1 -B <native-timing-folder> -C <paired-timing-folder>` in PowerShell. It runs the native x86 mission timer against five scripted variations of each recorded transition. See [the limits of this replay](runs/2026-12-30-engine-pairing.md#two-mission-replay-and-enhanced-control). A native-only B/C session cannot confirm the enhanced mission reset.

### Matched native and UE display timing

Use the [checked timing build](runs/2026-12-30-engine-pairing.md#presentation-timing-check) from this checkout in the usual elevated Command Prompt. Omit `--execute` for read-only preflight. Finish the first run and wait for cleanup before starting the second.

```bat
tools\ue_wrapper\pairing\check.cmd B --timing-check --execute
tools\ue_wrapper\pairing\check.cmd C --ue-first --loading-check --app-active-check --brief-focus-check --transition-check --timing-check --execute
```

1. B uses native fullscreen. C uses the same native game image through UE. Both should show original SFC ships. Wait for the menu before clicking. C can give SFC brief keyboard focus under the loading screen.
2. Repeat the same FCA versus Klingon setup, difficulty, game speed and UI choices. Stay in the game. Hold the starting view for five seconds, zoom all the way in for ten seconds, orbit, hide and restore the UI once and zoom out. Use the same actions and approximate durations each time.
3. Forfeit to the menu and repeat in a second mission within that launch. Quit normally from the game. Aim to finish both missions inside the 150-second observation period. If two beeps sound, exit normally. If C stalls, Alt+F4 on UE returns control to SFC. Record any flash, delay, pointer, audio or handback issue and which run it affected.

Run `tools/ue_wrapper/pairing/paired_review.py` with the project Python and both run directories. Verify the paired control and protected baseline, delivery digests, matching roster, foreground, full viewport and zoom bands before interpreting deltas. Require complete measurements and report unmatched periods. Tactical summaries stop at gaps in observed poses or foreground samples. The roster distinguishes a recorded teardown and new intact cohort from a long wait. This comparison cannot qualify the enhanced ship deadline reset. Reversing order on a repeat reduces warm-cache bias.

The detailed trace is off unless requested. Use it without `--pointer-check`. The extra files are `delivery.bin` and `delivery.json` beside `image-timing.bin`, at the run root for B and in `presentation` for C. See the [private trace layout and timing limits](D3D9_INTERFACE_CONTROL.md#paired-delivery-timing).

Compare the timing pair with `tools/ue_wrapper/pairing/paired_compare.py <B-folder> <C-folder>`. Check the final `window_stop` separately from the gameplay intervals. If the ending of C remains unexplained, repeat C only with its full timing command and report any switch, close or spontaneous handback. The new [stop observation](D3D9_INTERFACE_CONTROL.md#paired-window-stop) distinguishes the first terminal message during the wait. Historical records cannot supply it. The usual focus, control release and native recovery requirements remain in force.

### UE-first startup check

**Quick task-switch and exit check.** Use the two-mission command below. For this check, stay at the main menu. Once the menu responds, open Alt+Tab. Among the two game processes only UE should be selectable. Switch to another application, return to UE, check one menu click and audio, then quit normally from the game menu. Alt+F4 on UE is emergency handback. Do not use it to test a normal quit. If SFC returns on its own, finish there and report when the switch happened.

In `presentation.json` verify both `task_switch` flags, the first/last focus times, `brief_grants` and `focus_violations`. A single covered startup grant can be expected. If focus returns to SFC on quit, require `shutdown_focus` with matching graphics retirement and verified normal exit. Retain the raw event count. An unexplained event, extra draw or an exit after the check window still fails. See the [shutdown evidence](runs/2026-12-30-engine-pairing.md#task-switching-and-shutdown).

This optional C variant tests a single visible screen from launch. SFC still runs, draws the original ships and UI, and supplies sound behind the silent UE window. It still has a native window for recovery. Check [the standalone evidence](runs/2026-12-30-engine-pairing.md#foreground-safe-activation-notice) first. From the checkout in the usual elevated Command Prompt run `tools\ue_wrapper\pairing\check.cmd C --ue-first --pointer-check` for read-only preflight. Append `--execute` only for a live test. The optional `tools\ue_wrapper\pairing\verify_startup.cmd` checks which standalone receipts are missing, runs the four-image full-HD proof if needed and then exercises the remaining window cases. Run it from a normal foreground console. It needs a free desktop and no game.

**Menu and pointer control.** Use the [brief native focus diagnostic](runs/2026-12-30-engine-pairing.md#brief-native-focus-behind-the-loading-screen). From the active checkout in the usual elevated Command Prompt, run `tools\ue_wrapper\pairing\check.cmd C --ue-first --pointer-check --loading-check --app-active-check --brief-focus-check` for preflight. Append `--execute` for the live test. Keep hands off the controls until the menu is ready. The game may briefly receive keyboard input behind the loading panel. Leave UE in front. Once ready, let the cursor rest on at least four controls spanning 200 vertical pixels before clicking. Look for an SFC flash, a second cursor, or a click that lands away from the pointer. Exit normally from the active menu. If SFC takes over, let it reach the menu and exit there. Skip combat.

The additional switch tests one foreground grant only if the first image stalls. It cannot qualify uninterrupted UE foreground. In [paired_review.py](../tools/ue_wrapper/pairing/paired_review.py), compare `brief_grants`, `second_attempt`, `second_present`, `brief_return`, `focus_interval_ms` and `resume_after` with the actual input and focus records. A return with `stopped=true` belongs to recovery. Omit only `--brief-focus-check` to reproduce the 051428 application-notice control. [053848](runs/2026-12-30-engine-pairing.md#copied-game-with-a-single-focus-grant) confirmed input and image progress. Keep the possible flash and terminal watchdog separate from menu success.

**Two-mission test.** In the checkout use `tools\ue_wrapper\pairing\check.cmd C --ue-first --loading-check --app-active-check --brief-focus-check --transition-check` for read-only preflight. Append `--execute` in the usual elevated Command Prompt to run. The cursor sampler stays off. Keep hands off until the menu appears because SFC may receive keyboard input for up to one second. Use short missions. Check targeting, camera, UI, pause and sound. In combat you can switch away and return to UE. Select Forfeit with a normal left click. Keep UE in front while waiting. Do not click through the panel. Verify the menu and first click in UE, enter a second mission and quit normally. If the timer beeps twice, exit normally. Report which window held the menu and any flash, stuck input or audio change.

The [transition check](runs/2026-12-30-engine-pairing.md#forfeit-and-direct-quit) is an opt-in experiment. After a recent completed left click or Enter release, two seconds without images can show a waiting panel. UE blocks input until two new images and aligned windows return. Alt+F4 on the waiting panel releases the trial. A lost foreground, missing peer or a pause reaching twelve seconds returns control to native SFC. If native SFC returns, exit normally there. The original two-second stop is reproducible by omitting only `--transition-check`. Review `transition`, the exit receipt and `source_tail`. A gap or a client exit alone cannot confirm a second mission.

The loading check applies only to this UE-first launch. After one image UE can wait past two seconds for the next one within the existing 18-second startup window, measured from presenter creation. No input is forwarded during this wait. After two images the normal watchdog applies unless the separate transition check qualifies. Use only `C --ue-first` for the original startup behavior. Focus loss, cancellation, peer failure and invalid images retain their recovery paths.

1. Leave the loading view in front. Expect UE to open first and display the SFC menu without manual switching. Watch for any native window flash, duplicate pointer or loss of focus. A startup failure ends the attempt. If SFC takes over, leave it in control and exit normally.
2. Let the pointer rest for a second on controls near the top, middle and bottom before clicking. Check single sound, typing, drag, orders, targeting and pause. Toggle the UI and repeat the same close zoom and pullback. Away from startup, switch to an unrelated application and return directly to UE. Verify held actions release. Try a second mission without restarting if time permits.
3. Exit normally after two missions or the two beeps. Use [paired recovery](#paired-recovery) if necessary. Review `presentation.json` for `start`, `pre_switch`, `geometry`, `placements`, `focus_violations`, `startup_failure` and final counters. A foreground event after recovery differs from a native takeover during display. Review the [pointer samples](#pointer-alignment-measurement) separately. A successful native-image trial still leaves the enhanced second-mission deadline reset unverified.

The UE-first trace counts milliseconds from permission to release the native client. `first_native_focus_ms` is the native foreground event timestamp, when one was received. `startup_observed_ms` marks when the supervisor first saw each counter become nonzero. The `guard_armed`, `native_created` and `veto_before_device` observations are cumulative. A poll can record multiple milestones together. Check `windowGuard` in the [control layout](D3D9_INTERFACE_CONTROL.md) against `interaction`, `fullscreen`, `switchRequest` and `nativeEvents`. A startup foreground event before the first source counts even on the stop sample. A delayed observation of `stop` may follow the focus event even on intentional recovery. Use the stop reason, user report and activation counters together.

Before counting clicks, check for two distinct shown images, the input handoff and actual input events. Loading frames and repeated presentations do not qualify. [UE-first startup](runs/2026-12-30-engine-pairing.md#ue-first-startup-without-tactical-capture) deliberately omits the tactical camera process. Verify `paired_control.tactical_pose_capture=false` and the presenter report. B and staged C still collect poses.

For [one image followed by error 8](runs/2026-12-30-engine-pairing.md#one-image-startup-stall), run `tools/ue_wrapper/pairing/paired_review.py <run-directory>` with the project Python. Compare source events, publications, output, repeats and `first_gap_ms`. Search `ReShade.full-support.log` for `SFC paired`. The [one-time notice](runs/2026-12-30-engine-pairing.md#foreground-safe-activation-notice) can be delivered, skipped or followed by a focus failure. A missing log line is inconclusive. A delivered notice alone does not establish that the app resumed. Require a second distinct source image, zero `focus_violations` and verified `pre_switch` before checking input. For a repeat stall verify error 8, one image and zero game input before native recovery. If UE cannot obtain foreground, leave Windows preferences alone and retry the offline verifier on a free desktop.

For the loading check compare `startup_observed_ms.loading_panel`, `second_source` and `second_output` with `startup_timeout_s`. The review reports `loading_outputs` separately. The observer can log a single `second_present` on the original swap chain even after the trial ends. Check `stopped` and `native_foreground`. The optional `recovery_attempt_ms` measures time from the first observed native activation attempt after stop to that return. An attempted activation alone does not prove a focus change. A missing or ambiguous marker is inconclusive. A native return after recovery cannot count toward a UE handoff.

For the activation comparison, verify `app_active_check` in both the trial and the presenter report. Check `app_notice_delivered` and inspect the two notice messages in `ReShade.full-support.log`. The reviewer reports `second_attempt` at ReShade's pre-presentation callback separately from `second_present` at successful return. Compare both with the recovery attempt, actual foreground and paired counters. A gap before reaching this callback could originate in SFC or an earlier graphics layer. A gap between the markers places it inside the observed presentation path. The [050030 control](runs/2026-12-30-engine-pairing.md#native-output-resumed-on-recovery) measured only the return. Omit `--app-active-check` to repeat that notification policy.

### Paired recovery

Confirm the game and the trial-owned processes have exited. Inspect the exact `artifacts/remix-runtime/runs/*-in-game/result.json` for normal exit, protected hashes, launcher settings, proxy restoration and helper retirement. The generic selector skips `PAIRED-NATIVE-001`. For a completed, deferred paired rollback only, use the [paired recovery tool](../tools/ue_wrapper/pairing/recover_trial.py) from the checkout with the project Python.

```powershell
& "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -B tools/ue_wrapper/pairing/recover_trial.py "artifacts/remix-runtime/runs/<exact-run-folder>"
```

The default is read-only. Append `--execute` only after a successful check for the same pending transaction. Stop and review any mismatch. The tool rechecks the closed game, frozen configuration and backups, restores only a recognized temporary proxy, then records `recovery.json`. It preserves the player name and historical result. Recheck the frozen control with `pin_baseline.py` and the B, staged C, UE-first C, calibration and timed zoom preflights. A partial run stays partial.

Use `presentation.json`, the associated `image-timing.bin` (inside `presentation/` for C), the performance samples, pose trace when enabled and actual player observations together. Separate the UE foreground interval from SFC and other applications. Count fresh images and repeats independently. Output recording is a CPU timing proxy. It cannot establish scanout or input-to-photon latency.

### Pointer alignment measurement

On the qualified 1080p display, run `tools\ue_wrapper\pairing\check.cmd C --pointer-check` without execution for preflight, then append `--execute` from the usual elevated prompt. Only this diagnostic samples up to 24 small patches of the local game image (192×192 per patch, under 3.6 MB total). No desktop image, audio or typed content is recorded by this probe. Expect one game cursor in the active UE client. The original offset measurement retained both arrows.

Wait for UE to own the game view. Let the pointer rest for a second at each of several positions in the top, middle and bottom areas, away from screen edges. Click a few known buttons after pausing. Repeat in combat if possible and exit normally. Run `tools/ue_wrapper/pairing/pointer_review.py <run-directory>` using the project Python to compare cursor tips with the client, forwarded and Windows-translated positions. Unclear matches, movement and mismatched frame IDs cannot set a correction. Keep sampling off for timing trials.

Compare `reveal`, `geometry` and `placements` in `presentation.json` to the stationary samples. Check the copied game's shifted client and restoration separately. An independent game-mode change can supersede the temporary placement. Do not force the window back or change any display settings. For native B or staged C, in `zoom-poses.json`, an observed empty roster followed by new intact owners is evidence for a transition. Only enhanced gameplay can verify the second mission's 50 ms period.

For a timing-only comparison use `tools/ue_wrapper/pairing/paired_review.py <B-run-directory> <C-run-directory>`. It cross-checks the original counters and splits tactical spans when focus, capture continuity or camera availability is uncertain. Inspect excluded intervals and startup separately.

## Mission startup timing

In the usual elevated Command Prompt, run `"artifacts\bridge-simulator\transfer52\check.cmd" --two-missions` from the repository for preflight. Append `--execute` for the live test. Use two short skirmishes in one SFC process. Watch the first seconds, zoom in and out, forfeit the first and start the second from the menu. Exit normally after the second observation or at the two beeps. Allow up to 150 seconds including menus after first tactical detection, within the existing workflow limit. Without the option the original 90-second breakup trial is unchanged.

Join native requests with nonzero offered timestamps by frame, sequence and hash. Check adaptive_budget_us for 50000 during the first second and 33333 afterward in each mission. Verify a fresh roster and correlate native timeouts with receiver decisions. Do not infer a mission from a gap alone. [Validation](runs/2026-12-30-mission-startup.md)

### Extreme zoom and GPU clocks

Run `"artifacts\bridge-simulator\transfer52\check.cmd" --two-missions --zoom` from the repository for preflight. Append `--execute` in the usual elevated Command Prompt for the live test. The same temporary selection, flash profile, 150-second maximum observation and shutdown cues apply. The normal launcher and the original breakup test do not collect this trace.

1. Wait five seconds in the main menu. If convenient, switch to the desktop for five seconds and return before starting combat. Skip the focus control if changing windows interferes with fullscreen.
2. Use FCA versus KFF. Hold the distant view for five seconds, zoom all the way in before damage and hold for five seconds. Fire while close, repeat the close hold after taking damage if practical, then pull back. Note any flashes, shields or UI problems.
3. Forfeit and start the same matchup without closing SFC. Watch the first five seconds, repeat the zoom and exit normally after the second observation or at two beeps.

`zoom-poses.bin` holds up to 8 MiB of validated view, projection, viewport and owner transforms buffered until shutdown. Inspect `zoom-poses.json` for dropped or malformed poses. Read with `zoom_timing.read_poses` and join by frame, sequence, cohort hash and offered QPC. Do not infer insertion from a missing pose. Use native outcomes and receiver receipts. Distinguish a fresh mission from a pause or lost focus.

The separate performance child samples at 150 ms with the existing first-asset 25 ms burst for four seconds, bounded by the existing 8 MiB sample budget. Use `zoom.foreground` for the active trial role and `notification_state` for the Windows notification heuristic. Compare these with recorded DXGI fullscreen requests. No unrelated window titles or process identities are retained. Device data includes raw P-state, clock reason mask and enforced power limit in mW. Missing readings are unknown. For each stable PID and creation time, difference the cumulative `running_3d_100ns` across complete intervals using the midpoint of the counter read. Exclude absent or regressing counters. This estimates process engine activity, not the GPU duration of a specific frame. Compare the [offline controls](runs/2026-12-30-extreme-zoom.md).

## Standalone bridge simulator

From the active Windows checkout with the existing Shipping, native receiver, interior shader and captured FCA inputs, run the following commands serially. Close other bridge sessions first. Supply an existing profile and a fresh run name.

```powershell
& .\tools\ue_wrapper\build_bridge_simulator.ps1
& "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe" -B tools/ue_wrapper/bridge_simulator.py --profile artifacts/rim28/flash.json fleet01
```

Default order is recorded playback then 1, 2, 4, 8, 16, 32 and 64 FCA owners. Append e.g. `--case replay --case 16` to select cases. The captured inputs are pinned in the script and stay local. Missing or changed inputs require reviewing capture provenance. Never substitute unverified assets or regenerate player qualification for this diagnostic.

Read `artifacts/bridge-simulator/runs/<name>/summary.json` and the per-case frame tables and native logs. Check full versus attempted frames, timeouts, AA bypasses and failures before comparing timings. Negative elapsed time is warmup. Cost excludes pacing sleep. A completed run can still have missed frames. The recorded case holds the last pose between updates. See the [first controlled sweep](runs/2026-12-29-bridge-simulator.md) for scope and interpretation.

### Fleet cost controls

To compare an isolated renderer, build with a fresh directory under `artifacts/bridge-simulator/builds`. The optional `--candidate` accepts a local build name and checks its Shipping receipt and executable digest. It leaves the standard package and qualification files in place. Confirm identical engine, cooked content and intended source differences before comparing. Use the same profile, settle interval, damage plan and cases for both halves. Alternate the order on repeat runs.

```powershell
$py = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
& .\tools\ue_wrapper\build.ps1 -Configuration Shipping -SkipEditor -OutputPath .\artifacts\bridge-simulator\builds\trialA
$pair = @('-B','tools/ue_wrapper/bridge_simulator.py','--profile','artifacts/rim28/flash.json','--costs','--settle','20','--damage','synchronized','--case','32','--case','64')
& $py @pair controlSync
& $py @pair trialSync --candidate trialA
& $py -B tools/ue_wrapper/bridge_costs.py artifacts/bridge-simulator/runs/trialSync/64 --verify-cycle
```

Use `-SkipEditor` only for runtime code changes with current cooked inputs. Source-based launcher freshness will reject a different package until the matching source and package are restored or the new package is qualified. Never edit a receipt to bypass that check.

`--verify-cycle` checks the first 120 measured requests of a settled synthetic damage plan, including timeouts. It requires each owner to start at medium on a prepared layout, checks the counts at each level and joins the request by frame, sequence, owner and revision to the applied UE event. A missing, late, duplicate or unexpected event, changing binding or dropped telemetry invalidates the comparison. Compare `incomplete` with `misses`. The first includes all attempts without a full fleet, including those that never reached the queue. The second counts only deadline timeouts. The check excludes replay, the draw-count stress run and early windows while surfaces are still being bound. The event span measures elapsed time between owner records and includes logging and scheduling. Use the separate process samples for CPU cost.

Use a fresh label per command. The default synthetic schedule is the original stress fixture. Its clock counts successful **ship draws**, which advance faster at higher counts. Do not use it alone to estimate a playable fleet limit. The recorded case replays poses, not historical damage. The following controls change synthetic inputs only.

```powershell
$py = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$base = @('-B','tools/ue_wrapper/bridge_simulator.py','--profile','artifacts/rim28/flash.json')
& $py @base controlA --case 16 --case 32 --case 64
& $py @base costsA --costs --case 16 --case 32 --case 64
& $py @base areaA --costs --matched-area --settle 12 --case 16 --case 32 --case 64
& $py @base exportA --costs --watch-export --settle 20 --case 64
& $py @base quietA --costs --no-damage-log --settle 20 --case 64
& $py -B tools/ue_wrapper/bridge_costs.py artifacts/bridge-simulator/runs/costsA/64
foreach ($mode in 'medium','synchronized','staggered') {
    & $py @base "grid-$mode" --costs --damage $mode --settle 20 --case 32 --case 64
}
```

- `--costs` collects process and engine counters, receiver and worker timings, card validations and GPU insertion queries. `--watch-export` adds the existing read-only export observer and UE process/thread cycle samples. Missing phase observations are unknown. The active UE thread with the earliest observed creation time has no guaranteed role name.
- `--settle` renders for 0–30 extra seconds before the timed window. Check library and surface work in `workers.json` and actual atlas hits. The extra interval alone cannot prove preparation finished. `--matched-area` changes grid depth to approximate the projected area of 16 standard FCAs. Confirm actual covered pixels.
- `--damage medium` holds a damaged hull throughout. `synchronized` and `staggered` use medium during warmup and alternate medium and heavy every 60 source requests per owner. One changes the fleet together. The other distributes the same number of transitions over 120 requests. Compare full cycles. `legacy` reproduces the original draw-based stress. `--no-damage-log` omits only the diagnostic event file.
- Compare the changed-owner counts in `frames.csv` with the bounded UE `applied-damage.jsonl` and its dropped-event counter. The former is offered input. The latter can also include material binding updates. GPU insertion is measured for completed submissions. Neither process CPU, GPU busy time nor the time between fence events is interchangeable with wall latency. See the [cost analysis](runs/2026-12-29-bridge-costs.md).

## UE gameplay window

Native output defaults to offscreen. Run `tools/ue_wrapper/run_export_watch.py`
with the project Python for read-only preflight. Append `--execute` for a timed
copied-game checkout. Add `--ue-window` to either command to request the separate
UE window for that invocation only. It can introduce severe presentation delays.
Use it to diagnose the preview, and omit it for gameplay timing. No profile edit
is required. The inspector has its own preview.

The offscreen export-watch checkout requests `-SFCPaceOffscreen` from the
diagnostic replacement renderer. Verify `ue-source/offscreen-pacing.txt` in
the run. It reports the previous and effective UE tick limit. The trial caps
the UE helper at 360 Hz between SFC updates, respecting any lower limit. It
does not set the SFC frame rate. Ordinary play, standalone inspection and
`--ue-window` omit this trial. Compare results against the same offscreen
workload with the flag absent before attributing changes to pacing.

## Combined layout checkout — December 17

Use `tools/ue_wrapper/start_layout_session.cmd --preflight`, then omit the flag for gameplay. [Timing, layout trace and mission review](runs/2026-12-17-layout-arrivals.md#checkout-and-retention). This diagnostic observes existing assignments and has no inspector or game wire change.

## Mapped loading and retained-image checkout — December 11
`start_loading_checkout.cmd` reuses the existing 90-second performance session
with the unchanged surface-rim-proof-20261211 profile. It records bounded native
timing and 1 Hz performance samples; normal appearance play remains untimed and
recording OFF. No screenshots or profile writes are added by this wrapper.

`compare_model_load.py` accepts `--exe`, `--content`, `--order`, `--modes` and
`--late-member` for bounded matched comparisons. It prepares missing archival
damage bounds in memory, leaving captures intact, and requires all six applied
surface bindings plus normal UE exit. Streaming late arrival withholds a real
transfer until 20 prior owner insertions, with release evidence. First parent
observation measures an owner insertion, not first visible pixels or a full
frame. Selected package/receipt hashes are recorded; native fixture clock is
separate. Keep historical unmapped comparisons scoped to base delivery.

Registry image_reads/image_reuses/image_reused_bytes count application work,
not physical disk traffic. json_total_ms/image_total_ms are overlapping worker
totals. Diagnostic-only extended shutdown observation is not a timeout fix.
[Measured results and remaining uncertainty](runs/2026-12-11-codex-ue-loading-path-followup.md).

## Optional damage-projection qualification

`tools/ue_wrapper/qualify_damage_projection.py` is development-only.
Use `--modes Volumetric` after the positional arguments to isolate the
new material in `live` and `pieces`. The mirrored `compare` includes all four modes. Its `prepare`,
`compare`, `live`, `pieces`, `invalid` and `pattern` commands reuse saved source
packets, original images, existing receiver and bounded standalone GPU fixtures.
No SFC launch. Fresh output directory required. Private profile copies isolate
static tier/emission/grid checks; saved settings and game art remain unchanged.
Live proof checks IPC/pixel identity and retained resource counts. Pattern proof
compares unambiguous interiors only, not every occluded/world-birth relationship.
`tests/ue_damage_projection_math.cpp` exercises the portable normal helper and
can consume the private saved-face fixture. Normal play does not import these
tools or record their images/timestamps. The optional application rest qualifier
runs once per geometry pair, only when that mapping is selected.
[Commands/results/limits](runs/2026-12-11-codex-damage-projection-implementation.md).

## Damage live-control qualification

qualify_damage_controls.py uses the existing bounded offline live-appearance
fixture with optional SFCLiveDamageManifest/Tier and maximum16images. It renders
undamaged/heavy original maps under private isolated-lighting profiles, checks
live SI gain/restoration, duration readback, rejected feather updates and stable
resource counters. No SFC launch or normal-play pixel logging. Existing source
mode returns before this offline branch; flags require SFCDiagnostics. Post-stream
[evidence](runs/2026-12-10-codex-damage-tuning-ui.md). Normal appearance calibration
now enables accepted damage but remains untimed and recording OFF.

## UE destruction checkout

Development-only tools/ue_wrapper/start_break_session.cmd enables existing native
indexed pieces and UE cohort replacement, keeping current lighting/damage/maps.
Two friendly F-CAs destroyed in sequence exercise reuse.90s tactical window and
existing285s preparation ceiling; exit normally at cue or earlier. No new discovery
hook. source-breaks.jsonl logs first-source/retirement only within2MiB; aggregate
changing poses and exact native owner counters diagnose movement/suppression.
Retained in the run's ue-source directory; no screenshots. Other inherited damage/
weapon logs remain bounded. Diagnostics are not imported by normal calibration.

Standalone qualify_breaks.py <fresh output> reuses archived eight original packets,
original game-copy images and a synthetic common camera/pose for four actual GPU/
native piece fixtures. No SFC launch. Scene metadata reports unavailable visual
lifetime epoch as null; do not substitute visual pointers or a canonical asset's
parent. [Evidence and scope](runs/2026-12-10-codex-ue-break-lifecycle.md).

## Unreal MCP development editor

Use [the MCP procedure](UE_MCP.md) and tools/ue_wrapper/start_development_mcp.cmd.
Existing Epic server, port18058/loopback; no SFC launch. One captured ship/camera
and actual automation test verified. Close editor before other GPU campaigns.


## Budgeted source assets — December7

Development cohort checkout prints each unavailable binding once. Session image
cache messages include used/incoming/limit bytes; this is distinct from a per-image
size limit. Current default cache512MiB/source estimate1GiB replaces the initial
128MiB cache after saved-fleet measurement. No per-frame logging added.

`tools/ue_wrapper/build_asset_stream.ps1 -Output artifacts/ue-foundation/<fresh-name>`
is development-only CPU/IPC qualification: x86/x64 preallocated capture and actual
x86 worker -> Python larger-than-slot transfer, with hash comparisons. It never
launches SFC or a GPU renderer. `qualify_asset_stream.py` runs the already-built
fixture. Current source budgets live in asset-preparation.toml and freeze before
launch. They are functional admission settings, not diagnostic toggles.

Chunk ACKs are transport progress, not admission proofs. Counter collection and
the effect-survey anchor remain diagnostic-only; the latter requires a final chunk.
The standalone GPU stream tool validates strict private exportv3/320bytes (oldv2
is rejected). [Evidence/limits](runs/2026-12-07-codex-budgeted-source-assets.md).

## UE cohort owner counters — December 7

Development cohort additive/replacement checkouts retain one shutdown snapshot
of the existing native per-owner counters in
`result.json: source_inspection.native_owner_counters`. Decoder:
`tools/ue_wrapper/cohort_diagnostics.py`; only AdmissionCheckoutService imports it,
after stop. No normal-play/default-service import or per-frame sampling.
Uses two bounded reads without retry, exact PID/session/layout/binding joins.
Absent/unstable/mismatched records are inconclusive. Inserted/suppressed counts
are not GPU pixel proof and do not capture every early eligibility rejection.
Use model filenames to identify a reported individual fallback before narrowing
its upstream eligibility or rendered-subset boundary. No heavy capture required.

## UE additive native checkout — November 23

Development only, default off. The existing copied game, verified graphics
transaction and unique configured F-CA are required. Read-only preflight:
python tools/ue_wrapper/run_additive_session.py. The prepared gameplay command
is tools/ue_wrapper/start_additive_session.cmd from Administrator CMD.
Original meshes stay on. Ninety-second source-activity cue, 285-second prepared
ceiling, 8MiB detailed gate records within the 32MiB logs bound and no continuous
images. Source assets/definitions are required working files. Unknown or
unqualified interrupted transactions remain refused by normal recovery.

qualify_live_output.py exercises fresh transfers/UE registry/GPU pool and
independent source pixels; optional --native-insertion adds actual native
compositor/effects/state checks. qualify_native_gate.py drives the real native
Receiver Acquire/Commit from tests/ue_native_gate_fixture.cpp, without SFC.
Its generated hash receipt pins the prepared development checkout. Fixture
cadence/readbacks never enter normal gameplay. Correctness readbacks are slow
and must be excluded from timing conclusions. [Evidence and command](runs/2026-11-23-codex-ue-additive-insertion.md).

## UE standalone source and GPU qualification — November 22

These are development tools, not Remix alpha launchers. They do not launch or
modify SFC. Use the documented Windows Python and the current Development or
Shipping package under `artifacts/ue-foundation`; run GPU checks serially in the
desktop session. Choose a fresh output directory per invocation.

| Tool | Question and output |
| --- | --- |
| `tests/ue_texture_origin_tests.cpp` | UE-only vertical upload convention with asymmetric cells, preserved source/U/channels, padded rows and byte bounds. Compile/run x86 and x64. Current UE pixel qualification selects bottom-origin sampling; the old proof keeps its historical default. |
| `tools/ue_wrapper/qualify_inspection.py EXE SCENE OUTPUT` | Explicit actual-Slate-widget pixels versus centered aspect-fit source coverage. Default 1280×800; `--width 960 --height 960` checks square letterboxing. Bounded window/target BMPs, no SFC. This catches inverse-opacity misuse that source RGB-only comparisons miss. |
| `tools/ue_wrapper/qualify_source_reader.py` | Replays retained packets through real source IPC, verifies original arrays/images, camera-before-assets, shared assets and retirement, then publishes a fresh original-image definition. Local paths appear in `source-reader/result.json` and `fresh-definition.json`. |
| `tools/ue_wrapper/qualify_live_reader.py EXE SCENE OUTPUT` | Packaged read-only source replay with late base admission and independently changing model/camera. `--delay 0` tests immediate admission; default 1.5 seconds tests passive lifetime. One final diagnostic image is compared independently. `--fault` selects wrong identity or stop before first asset. This is explicit replay, not live gameplay. |
| `tools/ue_wrapper/qualify_registry.py EXE SCENE OUTPUT` | Fourteen source-IPC stages: retained shared owners, revisions, retirement, reused pointers/slots, world recreation, material-slot/texture-extent identity, unqualified pose and captured fragment revision. One bounded image per stage is compared against independent source pixels. |
| `tools/ue_wrapper/qualify_registry_timing.py EXE SCENE OUTPUT --owners 128 --frames 600` | Standalone source/scene CPU costs, nonblocking GPU-fence completion and resource totals; bounded numeric samples, no image readback. `--normal` removes all UE diagnostics and checks source-stop cleanup/no recordings. Completion includes polling and queue latency, not pure GPU execution time. |
| `tools/ue_wrapper/qualify_source_service.py EXE SCENE OUTPUT` | Actual asset transfer/ACK through original image preparation, one-time definitions and UE catalogue consumption; 20 bounded timing samples, no SFC. |
| `tools/ue_wrapper/qualify_source_lifetime.py EXE OUTPUT` | Passive cancellation, independent supervisor death and immediate fresh-session relaunch against the packaged consumer; no SFC or images. |
| `tools/ue_wrapper/run_source_session.py` | Read-only build/component/client/storage preflight. `--execute` is explicit copied-game observation through the established parent/recovery; no native output or suppression. Administrator CMD entry: `tools/ue_wrapper/start_source_session.cmd`. Five-minute prepared workflow; exit SFC normally. |
| `tools/ue_wrapper/qualify_stream.py EXE SCENE RECEIVER OUTPUT` | Persistent two-slot GPU export/normalization. `--frames 600 --no-readback` records bounded timing only; omit `--no-readback` to compare at most four triplets (first two and last two). `--resize`, `--fault`, cancellation and injected device/allocation failures are opt-in. |
| `tests/source_scene_view_tests.cpp`, `source_scene_channel_tests.cpp` | Exact existing native ABI, read-only Windows views, source PID/session, slot/header publication ordering, separate consumer and actual producer exit. Qualify x86 and x64. |
| `tests/ue_export_channel_tests.cpp`, `ue_output_normalizer_tests.cpp` | Process-boundary lease identity and actual GPU colour/depth/owner values, including low owner IDs and historical odd-width layouts. |

No-readback stream timings exclude SFC contention, final game-pool copying and
native presentation. Diagnostic readback/file-writing runs are pixel evidence,
not production performance measurements. Graceful UE rejection can return zero;
require explicit failure/success receipts, never exit status alone. Detailed
records and exact limitations: [persistent output/source record](runs/2026-11-22-codex-ue-persistent-output.md).
The scene-view native test's `--benchmark` option measures snapshot
copy/checksum/identity costs at 1/6/100/256 rows; it does not measure UE rendering
or introduce a runtime owner limit.

## Asset preparation and review

Normal geometry/image/material preparation and working caches live in
`src/assets`. `tools/asset_diagnostics/asset_capture_review.py` owns explicit
capture snapshot selection, old preview/capture consumers, break-capture analysis,
material streaming experiments and test source/upload comparisons. Existing
developer APIs request those functions lazily; normal installed play does not
import or include the review module. The scene packet reader remains functional
runtime code despite its historical `read_replay` name. See the
[asset boundary and verification](runs/2026-11-10-codex-asset-preparation-separation.md).

## Interrupted recovery ownership

`src/runtime/session_recovery.py` owns application recovery. The legacy
`tools/remix_runtime/recover_broad_session.py <run>` command remains a development
forwarder; installed users use `launcher.exe --restore`. Both retain game-absence,
provenance, hash and protected-file checks. Atomic copying comes directly from
`src/session/graphics_transaction.py`; no broad-capture analyzer is required.
See [actual installed interruption/restore evidence](runs/2026-11-10-codex-runtime-support-separation.md).

## Session mode boundary

Normal untimed native play runs `src/session/coordinator.py`. Optional broad/depth
captures, source/owner tests, image/offscreen readers, historical SDK/offset
experiments, timed instructions and tuning orchestration run
`tools/session_diagnostics/modes.py`. Existing development PowerShell launchers
and `tools/remix_runtime/run_return_game.py` commands keep their public arguments;
the compatibility entry point dispatches the requested mode. It is not shipped.
The installed `Troubleshoot.cmd` still opts into short reports only, not those
development captures.

Both runners use the application's verified launch, graphics transaction and
worker/mapping teardown. Normal source/light timing IPC is functional input, not
an instruction to enable detailed captures. Specialized diagnostic qualification
receipts can still be stale and must be renewed through their existing procedures.
See the [separation record](runs/2026-11-09-codex-session-diagnostic-separation.md)
for current command/preflight, import exclusion, lifecycle and GPU evidence.

## Installed alpha reporting

Default CMD/native-EXE play retains no run history. Required session working files
are deleted after game exit and verified graphics restoration. Interrupted
recovery inputs remain until safely restored. `SFCRemix/Troubleshoot.cmd` opts in
to five small JSON summaries, at most 64KiB each/320KiB total, under
`data/troubleshooting`. No model/texture payloads, screenshots or frame traces.
No upload. Report rotation never stops play; development capture limits remain
separate. See [recording contract](runs/2026-11-08-codex-alpha-recording-options.md).

## Portable-alpha tools — development only

Current findings and limits: [portable alpha record](releases/PORTABLE_ALPHA.md).
These tools never launch SFC and are not normal-play overhead.

| Tool | Purpose / output | Important limit |
| --- | --- | --- |
| `tools/release/prepare_python.py` | Checksum-pinned upstream application-local Python/wheels | No Codex-runtime copy or machine-wide installation |
| `tools/release/inventory_dependencies.py` | PE imports and static Python dependency superset | Includes inactive branches; not normal-play loaded-module proof |
| `tools/release/stage_preflight_fixture.py` | Private fixture; actual WinPS5.1/app-local-Python preflight, Unicode/spaces/move | Incomplete/not distributable; no gameplay or second-machine claim |
| `tools/release/qualify_production_prewarm.py` | Real installed Remix startup, late ticket activation, bootstrap output/receiver comparison or pre-output cancellation, with profiling on/off | Standalone synthetic target/ticket; never launches SFC.45s owned job,128MiB scratch. Bootstrap is not an appearance/gameplay oracle. Not shipped in the alpha |
| `tools/release/run_extent_probe.py --extent W H` | Candidate1.6.1 synthetic ray-traced output/x86 receiver | Current parser bounds; isolated24Present diagnostic toggle, not normal startup |
| `tools/release/shared_layout_probe.cpp` + `run_shared_layout_probe.py --extent W H` | GPU quadrants, independent D3D9/native-D3D11 readbacks |45second owned-job bound;32MiB scratch/2MiB console; teardown currently partial |
| `tools/release/build_zip.py` | Reviewed-commit allowlist ZIP/checksums | Requires license/role review and exact hashes; never uploads. Test ZIPs are synthetic |

Shared-layout probe: x64 `/std:c++20 /EHsc /W4 /WX`, exact candidate1.6.1 SDK
header, user32/d3d11/dxgi. Tools/runs stay in ignored `artifacts/alpha/`.
Correct source/incorrect native pixels at1280×360 identify the interop boundary;
matching cross-process hashes alone do not establish correctness. No game assets
or continuous images. Preserve1080p native guards until generation/size resources
are wired and actually qualified. See the alpha record for build and run evidence.

## Live destruction checkout — November 7

`tools/native_insertion/start_native_break_session.ps1` selects the optional
`-BreakModels -TimedTest` path with standard ExtraFrame and current appearance.
Use the verified F-CA plus a surviving wingman; destroy the enhanced ship while
visible, observe its fragments, switch away/back, then exit at the normal cue.
This is a 90-second tactical/285-second prepared checkout. Normal untimed play
does not enable break hooks. Gameplay acceptance is pending.

Focused implementation checks: `tools/native_insertion/build_break_tests.ps1`.
They exercise real x86 callbacks, retained simulation state and native/Python
current-user mapping/acknowledgement. Use the normal desktop session for mapping
tests. Existing component/cohort and GPU depth/state tests remain applicable.
Only bounded lifecycle/capture counters are added to gameplay, not frame dumps.

The short standalone replay's blocking shader compilation and legacy 24-Present
startup are **diagnostic only**. Do not enable either for live fragments or
create a renderer per piece. Live mode reuses the retained prewarmed host and
receiver. [Contract, verification and remaining limits](runs/2026-11-07-codex-live-break-prepared.md).

## Untimed normal play versus timed diagnostics — Run292

`start_native_multiship_session.ps1` without diagnostics now runs until normal
SFC exit, including unlimited menu/battle-selection time. `-TimedTest` selects
the previous90-second tactical/285-second prepared workflow. Existing
`-CompletionDiagnostics` and `-LightDiagnostics` also retain timed behavior.
Do not combine Python `--play-session` with diagnostic capture/tuning flags.

Play disables native gate record publication/draining, source timing samples and
completion audit arrays. Functional source identity, completion consumption,
GPU synchronization, owner tracking and fallback remain active. Console output
is capped at2MiB and excess discarded; keep only120recentfive-second status
samples and compact exit counters. No screenshots or continuous light dumps.
Fresh geometry/images/material caches are functional inputs, not diagnostics;
their existing20GB aggregate allowance, asset/owner/residency limits remain.
Session limits are removed across capture, lights, passive receiver/startup,
renderer and controller; per-operation failure timeouts remain. Parent death
reclaims owned helper/GPU processes. Normal game exit restores the copied setup.
[Run292 details](runs/2026-11-04-codex-untimed-play-session.md).

Last reviewed: **2026-11-03, Run284**. Start with the newest [handoff](HANDOFF.md) for current problems and permitted test scope. ExtraFrame is the accepted launcher default after stress checkout. Effect lights have passed the visible weapons-fire checkout. Focused damage observation captured all three standard F-CA damage stages; review that evidence before requesting more runs.

## Choose the smallest useful tool

| Question | Start here | Escalate only if needed |
| --- | --- | --- |
| Where did startup time go? | Existing startup profile and output-stage timings | Targeted worker observation, then Windows wait trace |
| Is a completion wait GPU work or something else? | `-CompletionDiagnostics` | Worker stacks for the operation; Windows wait/reply stacks for the blocker |
| Why did replacement fall back or stop? | Native gate/cohort records and terminal reason | Focused fixture for that identity/lifecycle condition |
| Is the cost model preparation or file delivery? | Asset timing records and CPU-only preparation probe | Narrow file-open observation |
| Did the returned ship have the right colour, depth and text ordering? | Standalone native insertion fixture | Focused pixel/depth tests; sponsor observation for actual gameplay |
| What does the engine draw besides ships? | Retained rendering-family/effect captures and offline analysis | Explicit bounded survey run, excluding known bulk ship payloads |
| Which damage image and mapping does a ship use? | [Damage-only observer](../tools/damage_probe/README.md) and Run282 pinned-code evidence | No broad survey; exact native blend arithmetic only if existing evidence is insufficient |
| Is this a graphics-driver/GPU scheduling issue? | Existing timing evidence | NVIDIA Nsight, with a defined target and bounded capture |

Diagnostics should stay opt-in. Do not turn them into normal frame-path work or interpret an observation failure as a reason to disable valid rendering. Packet identity, resource ownership and synchronization are functional requirements, not optional logging.

## Damage-only native observation — Run283

**Completed checkout:** [Run284](runs/2026-11-03-codex-damage-observation-review.md)
contains actual light/medium/heavy pairs and a complete secondary F-CA mapping,
with no drops/read errors and restored hooks. Reuse that evidence; another
unchanged run is unnecessary for those relationships.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Project\SFC Modernization\SFC-Modernize Engine\tools\damage_probe\start_damage_session.ps1"
```

Separate copied-game observer, no Remix replacement. Familiar F-CA battle, hull
damage and brief camera rotation, normal exit at two beeps after90tactical seconds.
Records damage scalar/family, temporary material pair and same-process resource
table, plus up to four original secondary mappings.16MiB metadata/four2MiB maps;
no texture dumps or repeated primary hull export. The four-map limit is diagnostic
capacity, not a functional scene limit. Identity/read/capacity/cleanup gaps remain
explicit partial evidence. `-CheckOnly` starts no game.

[Probe](reconnaissance/probes/DAMAGE-LAYER-001.md),
[implementation/workflow](../tools/damage_probe/README.md),
[decoder](../tools/damage_probe/damage_capture.py).
Native/injected qualification is local under `artifacts/render-survey/damage-probe`.
Damage's pure-black transparency is sponsor-established; do not use this tool to
reopen that question or globally key out ordinary hull black.

## 1. Current gameplay timing and replacement records

**Entry point:** [native multi-ship launcher](../tools/native_insertion/start_native_multiship_session.ps1).

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Project\SFC Modernization\SFC-Modernize Engine\tools\native_insertion\start_native_multiship_session.ps1" -CompletionDiagnostics
```

Use the established Administrator PowerShell workflow and copied game installation. This is a gameplay launcher, not an offline analysis command. Request a sponsor run only when existing evidence cannot answer the question. The separate32-entry hull failure is fixed in Run270; actual large-mission performance still requires gameplay checkout.

- **Without `-CompletionDiagnostics`:** normal performance-mode evidence policy.
- **With it:** adds bounded slow-completion observations in the external renderer. [Recorder source](../tools/d3d9_proof/slow_completion.h) retains up to 64 records per recorder for waits of at least 100 ms or failures; excess detail is counted.
- `SLOW_COMPLETION` separates total time, time in query calls, asset-service work and polling pauses. A “GPU completion” timeout is **not** proof of that much GPU execution: a queued CPU/file operation can prevent the query completing.
- `OUTPUT_STAGE_TIMING` separates draw/present, copy, completion, post-processing and receiver stages. Use its QPC frequency and source identity; do not mix independent clocks or confuse bootstrap output with the first live ship.
- `-LegacyStartupWarmup` explicitly selects the historical extra startup Presents. It is not a tracing flag, a vendor readiness guarantee or a default performance recommendation.

**Offline readers:** [native gate](../tools/remix_runtime/native_gate.py), [native cohort](../tools/remix_runtime/native_cohort.py), [live-owner timing](../tools/remix_runtime/live_owner_timing.py), [startup profile](../tools/d3d9_proof/startup_profile.py), [startup recorder](../tools/d3d9_proof/startup_profile.h).

Typical evidence lives under `artifacts/remix-runtime/runs/<run>/`: `result.json`, gate/cohort evidence, `gpu/job-console.log`, `gpu/job-result.json`, receiver log and accepted configuration snapshots. Read the component's own result: a supervisor failure does not necessarily mean the GPU job failed, and GPU success does not establish a correct overall test.

## 2. Standalone rendering and lifecycle fixtures

Run270 adds [prepared-environment test builder](../tools/d3d9_proof/build_environment_preparation.ps1), [cache/actual IPC tests](../tests/test_environment_resources.py) and expanded [physical-hull GPU tests](../tests/physical_hull_depth_tests.cpp). They check startup identity/cancellation/ownership, exact live adoption and actual owner pixels across the full admitted scene. They do not launch SFC. See [current contract](reconnaissance/prepared-environment-contract.md) and [Run270 results](runs/2026-11-02-codex-prepared-dome-and-hull-capacity.md).

**Runner:** [run_return_fixture.py](../tools/remix_runtime/run_return_fixture.py). It does **not** launch SFC.

Current focused native multi-ship fixture, from the repository directory:

```powershell
& "C:\Users\rober\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -B tools/remix_runtime/run_return_fixture.py --native-insertion-policy Strict --native-all-ships --pipeline-mode performance --completion-diagnostics
```

Use `ExtraFrame` only for a deliberate timing-policy comparison. The prepared fixture supports controlled delayed startup through `--startup-profile --menu-idle-seconds 60`; inspect current help and the handoff before combining other historical switches.

The standard fixture tests returned pixels, native depth/text ordering, graphics-state restoration, owner/resource lifetime and cleanup. [Cohort qualification](../tools/native_insertion/qualify_cohort.py), [startup-ticket qualification](../tools/remix_runtime/qualify_startup_ticket.py), [receiver-startup qualification](../tools/remix_runtime/qualify_receiver_startup.py) and [texture-memory qualification](../tools/remix_runtime/qualify_texture_memory.py) target their specific contracts. Check each script's arguments and build requirements before execution; these are not interchangeable full-system tests.

**Known diagnostic exception:** Run265/266's eight-family replay changes the standard scene. Its final Python check still expects the standard three-owner/shared-asset fixture. Preserve the reported mismatch, inspect native/GPU evidence separately, and never label it a normal qualification pass.

## 3. Worker-stack sampling: identify the operation

**Local tools:** [sampler source](../artifacts/player-replacement/run255/sample_workers.cpp), [builder](../artifacts/player-replacement/run255/build_observer.ps1), [observer example](../artifacts/player-replacement/run256/observe_fixture.py).

These briefly suspend an owned standalone renderer thread, inspect its stack and, when available, the file-opening arguments. They identified delayed geometry/texture opens and the exact dome DDS pathname.

- Existing probe is bounded to 24 sweeps, an eight-second observation window and 3 MiB output. It validates the allowed executable/session.
- Sampling perturbs timing. Record suspension cost and treat results as attribution, not an unperturbed performance benchmark.
- A repeated `NtCreateFile` stack identifies **where** execution is waiting. It does not identify the Windows filter responsible.
- Private NVIDIA symbols are unavailable. A nearby exported symbol is not a trustworthy private function name.
- Recheck allowed executable path, PID, mapping offsets and trigger before reuse. Artifact probes are session/investigation-specific, not permanent plug-and-play tools.

**Reference:** [Run256 findings](runs/2026-11-01-codex-memory-geometry-delivery.md), [Run265 comparison](runs/codex-run265-recent-edit-startup-comparison.md).

## 4. Windows wait tracing: identify what blocked it

**Current successful entry point:** [start_dome_wait_trace.ps1](../artifacts/player-replacement/run266/start_dome_wait_trace.ps1), invoking [activation-edge v2](../artifacts/player-replacement/run266/trace_dome_wait_v2.py).

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Project\SFC Modernization\SFC-Modernize Engine\artifacts\player-replacement\run266\start_dome_wait_trace.ps1"
```

Requires an actual Administrator token for Windows kernel tracing; an ordinary Codex tool escalation does not supply that token here. No SFC actions are required. No new trace is currently needed: Run268 already directly attributes the first-live file-open wait to Defender.

- WPR must report no existing recording; leave other sessions untouched.
- Recording starts synchronously **before the original activation function**, with unchanged activation arguments. It stops seven seconds afterward, with an initial 12-second watchdog.
- Uses a 256 MiB circular buffer, a 128 MiB final trace bound and the existing 20 GB total evidence allowance. Normal fixture deadlines and cleanup remain.
- Outputs `trace-result.json`, `wpr.log`, fixture console and `dome-startup.etl` in a unique `run266/trace-*` folder. Trace collection and rendering outcomes are recorded separately.
- **Superseded:** `trace_dome_wait.py` / `trace_dome_wait-v1.py`. Their readiness-age estimate missed activation. Do not revive that trigger. Passive receiver-log existence is also not a valid activation trigger.

**Analysis toolkit:** installed Windows Performance Toolkit `xperf.exe` (trace coverage/loss statistics) and `wpaexporter.exe` (decoded waits and stacks). Run268 used cached Microsoft symbols at `artifacts/player-replacement/run241/symbols`; no download was needed. Keep future network symbol requests explicit.

**Saved analysis:** [Run268 reader source](../artifacts/player-replacement/run268/read_host_etl.cpp), [WPA profile](../artifacts/player-replacement/run268/host-waits.wpaProfile), [analysis script](../artifacts/player-replacement/run268/analyze_trace.py), [cause receipt](../artifacts/player-replacement/run268/defender-file-open-cause.json). The reader/analyzer contain this run's PID, worker TID and QPC interval: adapt those deliberately for another trace. Do not reuse them unchanged and infer a new result.

For attribution, match the blocked thread's switch-out stack, readying/reply stack and interval against the actual slow output. Check raw event coverage as well as loss counters. Run268 shows `WdFilter → FltSendMessage` waiting until `MsMpEng → FltpFilterReply`, with independent raw timing agreement. This profile does not record FileIO pathnames; earlier worker samples supply the separate dome-filename evidence. Neither method reveals Defender's private scan rule or proves a malware classification.

**Reference:** [Run268 attribution](runs/2026-11-02-codex-dome-defender-wait-attribution.md), [Run267 trigger correction](runs/2026-11-02-codex-dome-trace-trigger-correction.md), [earlier process-creation attribution](runs/2026-10-31-codex-defender-receiver-cause.md). These are distinct protected operations; do not attribute every stall to Defender by association.

## 5. CPU preparation and historical comparisons

- [CPU-only preparation probe](../artifacts/player-replacement/run255/prepare_probe.cpp) and [supervisor](../artifacts/player-replacement/run255/prepare_cpu.py): separate scene parsing, image receipt and copying from Remix/GPU work. Existing paths/input formats are investigation-specific.
- [Eight-family replay](../artifacts/player-replacement/run265/carrier_ab.py) and [resource-access comparison](../artifacts/player-replacement/run266/replay.py): replay captured geometry/images with synthetic identity/camera placement, without parsing game-folder MOD files or launching SFC.
- [Run266 comparison receipt](../artifacts/player-replacement/run266/comparison.json) records the exact historical renderer hash, matching settings and partial outcomes. Its isolated executable is byte-identical to the recorded pre-light renderer; the whole historical game/supervisor environment was not rolled back.
- Fresh-file, early-read and hard-link variants are diagnostic controls, not implemented production solutions. Single successful first frames do not prove a reliable fix.

## 6. NVIDIA GPU tracing

**Nonfatal material retry check (Run274):** [artifact-only denial fixture](../artifacts/player-replacement/run274/delayed_publication_fixture.py) injects PermissionError for seven seconds at master publication in the existing standalone600frame Strict fixture. No game launch or new trace. Same GPU permissions/544MiB reservation/20GB allowance/owned-process teardown as the normal fixture. Saved injection duration/recovery and final retry-status receipt establish survival past the old five-second cutoff. [Run274](runs/2026-11-02-codex-nonfatal-material-retries.md) records recovery and ordinary ExtraFrame comparison; do not enable injection in a gameplay launcher.

**Production material replacement checks (Run273):** [focused tests](../tests/test_material_publication.py) now exercise the actual ReplaceFileW publisher, packaged reader, shared mappings, denied-sharing retry, long paths and injected documented partial failures. Run with the existing Python unittest runner; disposable files only, no game or GPU host. Exact packaged-reader case needs the installed pinned runtime. [Run273](runs/2026-11-02-codex-windows-material-replacement.md) also records both normal-source600frame GPU fixture passes and refreshed launcher qualification. Run271's artifact monkeypatch replay is historical comparison,not needed for normal testing.

**Material publication controls (Run271):** [packaged reader control](../artifacts/player-replacement/run271/arch_open_control.py) loads only the pinned usd_arch.dll and opens disposable files; tests ordinary replacement and DELETE access before/during/after the reader. [Replacement comparison](../artifacts/player-replacement/run271/rename_solution_control.py) contrasts legacy exchange, ReplaceFileW and handle-based POSIX rename, checking old-reader/new-name bytes and mtime. [Standalone replay](../artifacts/player-replacement/run271/replay_solution.py) uses the existing bounded600frame delayed fixture with an artifact-only exact publisher replacement; no SFC or production edits. Requires the existing DLL/GPU execution permissions, not a new elevated trace. No protection settings change. Disposable files are removed; ordinary fixture owns/drains children and retains bounded evidence. [Results/limitations](runs/2026-11-02-codex-material-publication-investigation.md): legacy4/4denied, ReplaceFileW4/4correct, real replay passes; POSIX one readback anomaly remains. These tools are scoped investigations, not production launchers or a historical-handle ownership proof.

**Additional resource/publication diagnostics:** [Run269 replay](../artifacts/player-replacement/run269/replay.py) compares stable dome-file reuse and supported preparation/handle transfer in an isolated host. [Mapping/ownership probe](../artifacts/player-replacement/run269/mapping_probe.py) runs only on the first publication denial: verifies the exact prototype renderer, queries at most8192 memory regions/250ms for the target mapping, then optionally queries Windows Restart Manager owners. It never requests shutdown/restart or accesses SFC. Empty results do not prove absence of locks or filter activity. See [results and partial failures](runs/2026-11-02-codex-dome-resource-preparation-prototype.md). These helpers are not promoted runtime features or general launchers.

**Historical prepared tool:** [Nsight launcher](../artifacts/start_candidate_nsight_trace.ps1) and [trace supervisor](../artifacts/profile_candidate_nsight.py). See the [setup record](runs/2026-10-24-codex-candidate-nsight-trace-prepared.md) and [trace review](runs/2026-10-24-codex-first-nsight-trace-review.md) before reuse.

Nsight Systems provides graphics/API/GPU scheduling evidence. It is not a substitute for Windows filter wait attribution. That experiment had a useful captured report but incomplete profiled teardown; it is not a current clean-startup qualification. Check installed version, candidate/runtime pins, scope, child cleanup and output limits before running it again. Reuse the existing `.nsys-rep`/SQLite evidence where sufficient.

## 7. Engine discovery and visual investigation

**Light-emission integration recorder:** normal native multi-ship launcher `-LightDiagnostics`, off by default. [Worker/parser](../tools/remix_runtime/effect_light_trace.py), [fixed submission store](../tools/d3d9_proof/effect_light_trace.h), [tests](../tests/test_effect_light_trace.py). Records native bank and successfully submitted Remix light values by frame/configuration, bounded4MiB with omission/gap/error counts. No new SFC hook, renderer file IO or allocation. Separate worker drains after renderer stop, before shared mapping release. Existing current-user/session16MiB IPC and gameplay workflow; no new privilege/security policy. Read-only preflight accepts `--light-diagnostics` without `--execute`. [Run278](runs/2026-11-02-codex-effect-light-integration-checkout.md) records native layout/lifecycle and actual GPU checks. A successful API submission is not a final-pixel receipt or weapon-name attribution;join frames with insertion evidence. Recent rapid native events absent from rendered source frames are not guaranteed captured. This supersedes the earlier note that only aggregate effect counters existed.

| Tool family | Purpose | Status / caution |
| --- | --- | --- |
| [Early-model observer](../tools/early_model_probe/start_early_model_session.ps1) | Locate model information before first draw | `-CheckOnly` avoids execution; older discovery workflow, not the normal renderer |
| [Rendering-family survey](../tools/render_survey/start_render_family_survey.ps1) | Classify non-ship effects, resources and call origins | Explicit discovery campaign; inspect current bounds and exclusions before launch |
| [Effect-resource observer](../tools/effect_probe/start_effect_resource_session.ps1) | Connect upstream effects/resources with downstream activity | Historical focused observation; not automatic live weapon-light integration |
| [Mesh/texture analysis](../tools/m1_component/analyze_mesh_export.py), [texture-path analysis](../tools/m1_component/analyze_texture_path.py), [camera analysis](../tools/m1_component/analyze_live_camera.py) | Investigate captured geometry, associations, transforms and mapping | Offline analysis; preserve canonical captures and original images |
| `tools/remix_ingest/`, `tools/remix_api_proof/` | Toolkit preview and separate direct-API experiments | Separate/historical paths; not required by ordinary D3D9 native replacement |

Broad discovery, screenshots, geometry dumps and repeated on/off demonstrations do not belong in normal gameplay runs. The targeted light-emission recorder is implemented but remains opt-in;this reference does not enable it automatically.

## Evidence and maintenance

- **Source/documentation:** `tools/`, `tests/`, `docs/`. **Local generated evidence/builds:** ignored `artifacts/`. A Git clone will not contain the linked local artifacts, binaries, installed profilers, original captures or game assets. The run records preserve their definitions and findings.
- Keep normal performance evidence minimal. Select one tool for one question; justify additional callbacks, sampling or recording. See the [runtime-check audit](reconnaissance/2026-10-31-runtime-checks-audit.md) and [historical pipeline audit](reconnaissance/pipeline-work-and-diagnostics-audit.md).
- Keep detailed diagnostic bounds separate from functional transport capacity. Retain the existing 20 GB aggregate allowance; check reservations before another capture using [evidence-budget code](../tools/remix_runtime/evidence_budget.py).
- Use [session cleanup](../tools/remix_runtime/session_exit.py) and the established owned-process/recovery workflow. Do not kill unrelated processes or restore a copied proxy while the game is still using it.
- Archive useful completed evidence with hashes and a restoration receipt before removing redundant generated files. Keep original traces/captures, configuration snapshots, rollback information and decisive compact findings.
- Every new diagnostic should record: question, tool/source/build identity, exact trigger, required permissions, scope, caps, timing perturbation, cleanup, evidence location, result and limitations. Link the result here and in the newest handoff. Mark obsolete launchers explicitly.

This reference adds no runtime features or default diagnostics. No source or configuration changes accompany it.


## Damage diagnostics register — Run289, November4,2026

Sponsor asks that diagnostic checks remain identifiable and easy to disable.
The following distinguishes observation from functional requirements;do not
leave measurement work in gameplay merely because a checkout used it.

| Item | Classification / normal gameplay | Cost and disable route | Source |
| --- | --- | --- | --- |
| Damage colour snapshots (before,first damage,light,heavy,repaired) | DIAGNOSTIC ONLY;OFF in gameplay | Up to5synchronous GPU readbacks/5BGRA files in standalone fixture;perturbs timing. `SFC_DAMAGE_FIXTURE_SNAPSHOTS=0` disables. Relay explicitly sets0 unless BOTH offline fixture and damage checkout. No gameplay switch enables it. | `tools/d3d9_proof/d3d9_direct_host.cpp`, `tools/remix_runtime/multi_scene_relay.py` |
| Synthetic damage/repair stages and intentionally unavailable observation | TEST ONLY;never installed in SFC | Fixture publisher only;run fixture without `--damage-textures` to disable. Stage advancement waits for returned insertion activity;this is NOT a game refresh cap or wait. | `tools/remix_runtime/source_timing_fixture.h` |
| Native depth/text pixel verification,wrong-ticket injection,deadline overruns | TEST ONLY;no normal gameplay readback | Existing standalone native insertion fixture. Omit fixture campaign;normal launcher never runs these pixel checks. Existing normal transport matching remains required. | `tools/remix_runtime/return_fixture.cpp` |
| Snapshot inspection/comparison PNGs | DIAGNOSTIC ONLY;offline | No rendering-thread work. Do not run conversion/inspection during normal gameplay. Artifacts under `player-replacement/run289`. | Run289 record |
| `DAMAGE_SUMMARY` counters | DIAGNOSTIC COUNTERS;damage-enabled modes | Integer increments per draw/unavailable observation,one shutdown summary;no per-frame disk logging. No separate counter toggle currently;can later gate/remove counters independently of layer behavior. Do not claim a switch already exists. | `tools/d3d9_proof/damage_layer.h` |
| `damageDisagreements` / `damageUnqualified` counters | DIAGNOSTIC COUNTERS | Integer increments;existing worker summary output. Separately removable from the qualification decision. No independent switch yet. | `tools/m1_component/m1_live_scene.h` |
| Compare derived scalar/family with native model arguments | SOURCE-QUALIFICATION CHECK,NOT currently diagnostic-only | Runs on observed models when damage mode enabled;controls damageVerified. Candidate to move to an opt-in validator AFTER live qualification;currently disabling it requires a code change and replacement trust policy. It must not block the base hull. | `m1_live_scene.h::observe` |
| Read pinned accessor identity/tail,finite statistics,coherent duplicate statistics read | FUNCTIONAL source read/consistency in current implementation | Needed to identify/read current state without executing native getter. Only active with damage mode. Double read can be audited for later optimization;do not silently remove coherence. | `tools/scene_bridge/damage_state.h` |
| Owner/revision/session matching,finite UVs,resource bounds,GPU ownership,opaque-state restoration | FUNCTIONAL | Remain in the pipeline;these are not measurement tools. Actual decal blending is required by Remix,not a diagnostic. | Damage state/wire/mapping/layer |

No new gameplay callback,refresh cap,delay,wait loop,continuous image dump or
material-setting change was added in Run289. Existing `-CompletionDiagnostics`
and `-LightDiagnostics` remain opt-in and were not enabled for sponsor checkout.


### Baseline default update — Run291

Normal native multi-ship replacement now enables damage without a flag.
`-NoDamageTextures` disables the FEATURE for a comparison,not just diagnostics.
The explicit `-DamageTextures` alias still works;both flags together are rejected.
Direct Python equivalent:`--no-damage-textures`;default follows native-all-ships.
Other workflows and standalone fixtures retain their separate explicit behavior.
This does NOT enable pixel readbacks,completion/light diagnostics or synthetic
stage injection in SFC. Normal snapshot environment remains0. Individual damage
counter switches are still not implemented;the register above identifies them.

### UE native game-pool qualification (development only)

The qualify_game_pool command runs an actual packaged UE producer, explicit
--game-pool receiver and x86 ue_game_pool_consumer against a private source
mapping. It paces six synthetic native-frame submissions with a precreated
read-completion event and writes at most four diagnostic triplets. Original
captured arrays/images remain unchanged; target dimensions/poses are explicit
fixtures. SFCGamePoolFixture, synthetic state-hash field/event, readback and
pacing never enter normal inspection/gameplay. The native game-output GPU test
separately covers busy slots and size-generation retirement with actual
cross-process GPU reads. See [record](runs/2026-11-23-codex-ue-native-game-pool.md).


### Share frozen development evidence

Use tools/asset_diagnostics/share_evidence.py only on immutable, completed test
images. It is not a runtime tool. Run it with the documented Windows Python:

    python tools/asset_diagnostics/share_evidence.py --scan-before 2026-11-12 --write-manifest artifacts/evidence-review/manifest.json
    python tools/asset_diagnostics/share_evidence.py artifacts/evidence-review/manifest.json
    python tools/asset_diagnostics/share_evidence.py artifacts/evidence-review/manifest.json --apply --ledger artifacts/evidence-review/shared.jsonl

Choose a fresh manifest/ledger path for each review. Inventory does not mutate
payloads; apply revalidates SHA-256 and atomically shares identical bytes through
read-only NTFS hard links. Keep the ledger. Use the desktop execution path if
the app's restricted process denies hard-link creation. Do not use it on live
working sets; in-place writes affect all aliases. Successful older runs are
selected separately from failed/current evidence. This does not change the
conservative evidence budget or add work to normal play.

Focused checks: tests/test_share_evidence.py (six actual-file tests).
[Current evidence and retired trace paths](runs/2026-11-23-codex-evidence-compaction.md).


## Fresh ships stop arriving after a timed capture window

Check functional capture separately from recording. In the November24 UE
mission test, native LiveScene::observe silently returned after90seconds when
playSession=false, while existing retained poses/commits continued. That legacy
functional time cutoff is removed. The controller still bounds timed sessions;
diagnostic detail caps remain after functional state publication. The existing
m1_live_scene_tests now qualifies fresh captures at100000/1800001ms, including
capture_mesh/resource references. build_light_discovery.ps1 rebuilds/runs the
actual component/worker qualification. A clean process result/error=null does
not establish that a later mission rendered. Compare fresh definitions/epochs,
requested versus no-request native records and sponsor observations.

### UE cohort ownership diagnosis - development only

qualify_native_gate.py --cohort [--owners N] [--missing-member] drives
synthetic source/UE/native processes without SFC. Verified N=2and6shared-
model owners;100+ pending. Missing-member puts an unready native wrapper first.

Compile ue_output_receiver.cpp with SFC_OWNER_DIAGNOSTIC into a distinct
ue_owner_probe_receiver.exe and set SFC_UE_OWNER_DIAG to a local histogram
path only for raw stencil diagnosis. At most four images read into histograms;
production receiver compiles this readback out. Final SceneColorAfterTonemapping
utility fixed numeric corruption from later processing at AfterDOF.
See November24 multi-ship run record; do not use probe receiver for gameplay.

### Mixed/newcomer cohort fixture options

Development qualify_native_gate.py --cohort --owners N can alternate original
captured resources with --secondary-scene <saved scene.json>. --late-member
withholds the final transfer until20actual native commits, then reuses an
acknowledged source slot. No production wait/cap. Qualified N=6mixed/100shared
Shipping and128mixed Development on November27. These are synthetic bindings
and shared models, not128unique assets; native timing includes diagnostic
readbacks and must not be called live frame latency. See latest run record.

### Independent cohort source-to-pixel oracle

qualify_native_gate.py --cohort --replacement --oracle (at most6owners) saves
only two completed triplets and exact native source frames through the standalone
fixture's existing readbacks. qualify_cohort_pixels.py reconstructs original
geometry/images at those poses and checks colour/depth/full owner bits, then
rejects old images under the newer frame. About22.3MB for1280x720, two samples.
Development only: no normal gameplay recording or CPU return path. Service
summary diagnostic_images=false does not include this explicit fixture output.
December3 mixed FCA/KFF qualifies; actual target recreation is a separate gap.

### UE native cohort resize/lifecycle and CPU trace (December4)

Standalone qualify_native_gate.py --cohort --replacement --resize recreates
actual native receiver/targets from1280x720 to1600x900 after20full frames.
--cohort-lifetimes requires two mixed replacement members and switches six
immutable bindings through five stages only after12full frames each, checking
exact source members, retirement, shared builds and unchanged output generation.
--oracle may accompany lifecycle to compare two source/current-image samples;
it cannot accompany resize while the oracle extent remains fixed.

Explicit --trace-cpu forwards Epic's cpu,frame,bookmark channels and named events
to the installed Unreal Insights path. Standalone only,64MiB trace ceiling;
normal60/70second fixture bounds and owned-child cleanup remain. Instrumented
runs are diagnostic, not clean timing evidence. Use installed Insights -NoUI
-AutoQuit -OpenTraceFile="path" -ExecOnAnalysisCompleteCmd="@=response.rsp".
Quote values rather than complete options; use forward-slash filenames in RSP
commands (backslashes are token escapes). Check exported files, not only exit0.
References: Epic Unreal Insights5.8 reference, automated CSV-export knowledge
base, and installed TraceInsights ExportCommandsTests.cpp. No new dependency.

December4 qualifier additions are standalone-only: --trace cpu|gpu (old
--trace-cpu alias),64MiB trace bound; --pipeline-timing joins source sequence/
checksum to completed publication, at most3600samples; --passive-ms0..10000
withholds asset publication; --ue-latency no-lag|gpu-complete applies temporary
verified ForceDPCVars only; --compact-viewer changes only preview extent.
--no-main-view requires SFCDiagnostics and uses scoped public viewport rendering
disable/restoration. It passes128additive timing but fails static replacement
bootstrap, so remains experimental and off. No normal logging/limits or appearance
profile is changed. Use existing Epic Insights, not overlapping legacy/modern
GPU totals; physical queue slice is GPU0-Graphics0. See December4 run record.

### December6 UE startup readiness probes

qualify_native_gate.py --readiness-probe requires/forwards SFCDiagnostics and
SFCReadinessProbe. At most128 output reason transitions and128 admission-stage
records per mode lifetime; existing engine.log only. Traces definition load,
asset build/admission, proxy/PSO and output allocation/capacity. Normal launch
does not enable it. Standalone failure-only catalog-failure.json stores slot
guards/identity/checksum status, no geometry or images.

Native cohort now skips its redundant primary 3D world view by default.
--main-view-baseline is the explicit diagnostic comparison; --no-main-view
remains an explicit override for player tests. December4 prohibition is historical:
its proxy bootstrap was fixed December6, while separate catalogue0 starts remain
unattributed. Neither override changes source extent or ExtraFrame.

### UE pre-admission driver-block stack (December6)

Existing installed WinDbg amd64 cdb can non-invasively inspect only an owned
standalone fixture: cdb -pv -p OWNED_PID -y LOCAL_PACKAGED_PDB_DIRECTORY
-c ~*k12;qd (quote the complete command argument in a shell). Explicit local
symbol path, no symbol server or dump. Observe only when catalogue0/admission0
persists after18s; ordinary completed startups do not attach. qd detaches.
Bound debugger lifetime18s and logs32MiB; never target unrelated game/process.
Saved local read-startup-stack-20261206.py and read-unprobed-startup-stack-20261206.py
under artifacts/ue-foundation/native-insertion implement the serialized fixture
observation. They are diagnostic evidence, not app prerequisites.

The retained96KiB stack shows GameThread frame-sync, RenderThread RHI-submit wait,
RHIThread inside NVIDIA driver and eighteen PSO precompile workers contending.
Separate --admission-probe emits at most128 overwritten admission-readiness.txt
breadcrumbs under explicit SFCDiagnostics; it does not enable render-readiness
checks/ABSLOG. Neither probe runs in the gameplay launcher. Pinned UE public
PSO pool maximum now4 after eight local controlled passes; see December6 record
and linked Epic report. Do not disable PSO validation or infer malformed assets
from catalogue0 alone.

### Native live admission gap (December6)

Run20261206-180031-324831-in-game shows UE preview but no game insertion.
IMPORTANT: native requests counts entry to the event wait, not every exported
Acquire dispatch. Disabled output, missing receiver/peer and source mismatch
can return earlier without incrementing it. Do not infer no dispatch from0.

The development start_cohort_additive_session.cmd now enables native admission
metadata plus explicit UE SFCDiagnostics/SFCReadinessProbe. No new screenshots,
trace or helper. Normal app/service modes leave probes off. Native callbacks
only update existing preallocated56reserved bytes, with one nonblocking guard
attempt. Capture reads the guard again; changed snapshots are omitted. Counts
are best-effort, not exact equality under overlap and not matching proofs.

result.native_gate.header.admission_diagnostics contains hooks, qualified
(primary AND secondary invocations), dispatches (Acquire only), receiver_calls
(Acquire/Commit/Cancel), precheck_rejected, peer_rejected, source_rejected,
last_stage, last_frame/owner, detail and reject_mask. Last receiver refusal is
retained against incidental unselected wrappers. Any receiver-level refusal
updates it; its frame identifies when. reject_mask ORs all rejection stage bits.

Stage codes:2unselected,3unqualified,7receiver_invalid,8receiver_no_peer,
9receiver_disabled,10receiver_source_mismatch,11already_attempted.

Detail bits (set means predicate true, except explicit error/stop flags):
- Unqualified:1scope,2depth1,4validated owner,8manager,16manager vtable,32caller,
  64count bound,128primary list,256secondary readable,512flag1,1024count match,
  2048list match,4096current pending frame,8192member identity,16384ticket valid.
  High bit0x80000000 denotes early hook guard instead; lower bits then mean
  requested1,dispatch pointer2,running4. Indexed debris detail not expanded.
- Invalid receiver:1current callback thread matches receiver thread.
- Disabled:1armed,2enabled,4return stop,8ticket valid,16gate stop,32thread match,
  64native frame match. Other stopping/invalid receiver conditions remain checks.
- No peer:1peer handle exists,2pool ready,4game PID matches,8generation matches,
  16pool error,32pool stopped. Present peer can instead indicate occupied noncohort
  slot; explicit cohort checkout distinguishes through mode metadata.
- Source mismatch:1cohort exists,2frame,4sequence,8hash,16member identity,32thread.

UE Shipping omits UE_LOG; ue-source/output-readiness.txt now holds up to128
metadata transitions with submitted/completed export counts. Bounded history
prevents shutdown erasing the startup reason. Native callbacks do not write it;
only the explicitly requested UE probe does. Diagnostic asset-array checks and
file writes make this run unsuitable for a clean timing comparison.

qualify_native_gate.py --native-admission-probe enables the same native counters
in a standalone fixture. It forces disabled output then passive peer: two actual
receiver calls, one rejection each, zero wait requests. --readiness-probe checks
Shipping breadcrumbs. No existing admission guard or deadline is relaxed.

## UE background preparation checks — December 6

Development only: `tools/ue_wrapper/test_preparation.ps1` runs seven parent pool/
source-session/file/publication cases and three actual UE task/file automation
cases with NullRHI. `-SkipBuild` reuses the already-built editor test module;
default builds it first. No game or GPU run. Report freshness and three successful
UE cases are checked, not just editor exit0. Fixed bounded evidence location:
artifacts/ue-foundation/preparation-tests. This module is not loaded by normal play.

Existing cohort diagnostic checkout gains aggregate preparation job counts,
worker duration sum/max and game-thread admission duration sum/max in
ue-source/registry-admission.json. Parent summary gains preparation/definition
worker counts, collected-job count and duration sum/max. Duration sums overlap
when jobs run concurrently; they are not elapsed wall time. These optional UE
file summaries remain gated by SFCDiagnostics. No per-frame new trace/image
capture, callback file I/O or admission rule is added. Existing admission probe
stages are retained; definition-loaded now denotes worker completion.

December6 UE cohort interrupted-run recovery now recognizes exact probe
UE-COHORT-ADDITIVE-001 only with existing full_support_qualification. All hash/
provenance/game-exit/protected-setting checks remain. Unknown/unqualified probes
still reject. This fixes registration, not output reconfiguration. Look for
ue-source/rejected.txt as well as process exit status: explicit UE rejection can
be present even when the observed process return code is0.

## UE tactical viewport lifecycle fixture

`tools/ue_wrapper/build_output_boundary.ps1` builds paired receiver/native fixtures
and runs focused x86/x64 contract tests; it does not launch GPU fixtures or SFC.
`tools/ue_wrapper/qualify_native_gate.py` accepts explicit `--cohort --viewport`
with its existing exe/scene/consumer/fixture/output positional arguments. Add
`--resize` for a real native target change and `--replacement` for mesh suppression.
The five phases cover original, fleet-menu shrink, full-UI-hide expansion, restore
and shifted origin; rapid transitions exercise coalescing. Require viewport_commits
[12,12,12,12,12],10pixel comparisons and appropriate native pool generation/recreation.
These switches and synthetic source changes are diagnostic only. No live hook or
normal-play cadence change. See the December6 dynamic viewport run record.

## Multi-ship replacement launcher qualification

The existing qualify_native_gate.py with `--cohort --replacement --owners 6` and
optional `--secondary-scene` publishes a distinct clean Shipping cohort replacement
receipt. Experimental viewport/resize/oracle/late/disconnect/lifecycle/trace runs
retain their individual evidence without overwriting that normal receipt. New
`run_cohort_replacement_session.py` preflight checks it before allowing the copied-
game checkout; recovery probe is exactly UE-COHORT-REPLACEMENT-001. Bounded native
admission/readiness counters belong to this checkout service, not normal play.
See December6 cohort replacement launcher record for actual tests and limitations.

## Saved UE asset preparation profiling

`tools/ue_wrapper/profile_asset_preparation.py <saved-run> <fresh-artifact-output>`
replays real SourceReader and DefinitionPublisher without SFC/IPC/GPU. `--assets`
selects comma-separated transfer revisions; `--workers 1|2|4` compares bounded
preparation with one publisher. Defaults to saved carrier revision10/four workers.
Records queue, geometry, path, read, image decode/cache wait, collection and
publication times, payload hashes and source hashes in timing.json. Timing wrappers
are development-only; no normal-service counters were added. Input packets are all
available at fixture t0 and OS cache is not reset; report those limitations.
Do not compare generated IPC-labelled files as if they were newly captured live
provenance. Use retained pre-change timings for baseline; do not reintroduce the
large production read request to manufacture another baseline. Current evidence:
[carrier preparation](runs/2026-12-06-codex-ue-carrier-preparation.md).

## Asset-specific failure isolation and inactive secondary fields

`tools/ue_wrapper/qualify_asset_isolation.py <saved-failing-run> <fresh-artifact-output>`
uses actual mapped transfer slots to verify bad/good admission, exact ACK, generation
reuse and shared content. It also prepares saved FBCH using its original primary
images; an explicit borrowed camera/pose is identified as synthetic in its output.
The current regression targets saved Run20261207-045126-291816-in-game assets 5/16.

`qualify_native_gate.py --cohort --replacement --owners 6 --unavailable-member`
adds a seventh valid transfer whose required primary association is absent. It
checks that six good owners continue and the seventh gains no binding. This is
an explicit diagnostic-only mode and does not publish the normal mode receipt.
No new normal-play timing probes or per-frame asset logs. SourceService summaries
report unavailable_assets and per-revision secondary_evidence once at completion.
See the December 7 asset-isolation record for final inputs, fixtures and limitations.

## Normal early game exit versus controlled unload

For a verified normal SFC child exit, controller code8 with
`gate_clean_unloaded=false` records that the process exited before controlled
in-process module removal. If the controller exits, graphics restoration succeeds
and protected files/settings are unchanged, classify cleanup as process-exit
reclamation. Do not require another gameplay run or a native controller rewrite
solely for that outcome. Keep the raw code/flag; abnormal game exit, live-game
rollback, remaining helpers and failed restoration still require investigation.
Current coordinator and real-child exit tests cover this path.
[Reconciled evidence](runs/2026-12-07-codex-ue-multi-ship-closeout.md).

## UE appearance qualification tools

`tools/ue_wrapper/start_appearance_session.cmd` opens the calibration window;
[workflow/profile ownership](UE_APPEARANCE.md). Its current game path remains the
bounded development checkout. User profiles are not disposable captures.

`qualify_native_gate.py ... --appearance-profile <JSON>` tests actual colour/depth/
owner return and never publishes a profiled run as a no-profile baseline receipt.
`--viewport` adds existing resize/UI-layout checks. Dark/graded profiles test that
luminance and colour grading cannot become numeric ownership authority.

`qualify_appearance.py <exe> <saved-scene> <new-output>` is standalone diagnostic
only. It renders controlled material/light/image variants, with a camera-derived
specular highlight and explicit image comparison references; no SFC launch.
`generate_appearance_fields.py --check` verifies the shared/native field table.
The frontend --self-test exercises local profiles and a harmless child fixture;
--screenshot renders its own form only. No new normal-path per-frame probes.

The appearance pixel campaign additionally checks above/below illumination of the
saved above-plane FCA view. Direction-vector metadata alone cannot prove mesh
facing; two-sided unlit rendering hid a winding defect. See the
[light-facing investigation](runs/2026-12-08-codex-ue-light-facing.md). This remains
a standalone test, not extra normal-play work.

Sky Light variants in qualify_appearance render with key/fill disabled, proving
actual surrounding illumination, monotonic Intensity Scale and Light Color tint.
They are standalone diagnostic work; normal play does not load the qualifier.
Native profiled qualification also exercises tinted/graded sky colour against
independent numeric owner/depth output. Old saved profiles require no manual edit.

Generated UE roughness qualification reuses the production worker in the standalone
appearance campaign. Saved-source copies keep original image associations alongside
ue_roughness, then rendered mapped/inverted results are compared against a controlled
specular reference and each other. No diagnostic fixture generation runs during
normal play. The runtime only prepares maps when the frozen profile enables them.
The isolated FCA worker benchmark reports generation/cached reuse separately from
live startup; do not label its timings end-to-end game performance.


## Live appearance qualification

tools/ue_wrapper/qualify_live_appearance.py exercises the actual persistent UE process, pixels, last-good/stale inputs, disconnect and normal exit. Explicit SFCDiagnostics plus SFCLiveAppearanceCheck enables bounded16-image readbacks; neither is enabled by normal play. qualify_native_gate.py --live-appearance-check requires --appearance-profile and checks control acknowledgement during native admission. Use desktop execution for native IPC/WM_CLOSE. See runs/2026-12-08-codex-ue-live-appearance.md.


### UE calibration versus checkout

The appearance window uses run_calibration_session.py: untimed, diagnostic recording off, normal CohortSourceService and recording-off finalized-session cleanup. Direct start_cohort_replacement_session.cmd without --calibration keeps the bounded diagnostic checkout. See runs/2026-12-08-codex-ue-untimed-calibration.md. No renderer provenance/safety checks were relaxed.


### Live comparison qualification

qualify_native_gate.py --comparison-check --appearance-profile <profile> requires replacement cohort. It uses a private live-control mapping and actual synthetic source/native GPU fixture to switch replacement -> camera-left comparison16 -> comparison24 -> replacement across60committed frames. Inspect comparison_draws and suppressed separately; metadata-only checks are insufficient. This is diagnostic-only, not loaded by untimed calibration. Fixture does not draw real SFC hulls; final original-ship visual comparison requires sponsor gameplay. Current receipts comparison-20261208-distance and normal player/cohort receipts are under artifacts/ue-foundation/native-insertion.


### Ray-traced shadow qualification

Development-only tools/ue_wrapper/qualify_ray_shadows.py runs one packaged UE process and six explicit bounded live readbacks: raster, ray, broader source, master shadows off, ray restored, raster restored. Existing diagnostic SFCLiveAppearanceCheck limit16 is unchanged. It checks actual pixel response, asset/image/material build counts and launch file bytes, stops the control channel and closes its owned window. The control-stop handshake is required before close, matching the existing live-appearance qualifier. No probes/readbacks added to normal calibration. Native ray-profile GPU runs remain separate from this colour-only fixture; real gameplay is sponsor checkout.


### Fine shadow geometry and bias tools

qualify_shadow_detail.py uses explicit SFCDiagnostics + SFCShadowBiasProbe only. Whitelisted startup args SFCNormalBias, SFCSelfIntersectionDistance, SFCShadowDenoiser and SFCTwoSidedShadowGeometry set native CVars through IConsoleManager, verify readback and audit actual render/RT buffer aliases. Normal playback does none of this. Each offline process has90s ceiling and one colour/JSON receipt; no game launch. Shipping command-line INI overrides are disabled, so do not treat unverified ExecCmds/INI experiments as applied settings.

qualify_shadow_bias_live.py changes only bias0.01/0.1/0.01 in one renderer. It verifies actual native readbacks, fixed lighting, resource reuse, manually identified bridge ROI in the exact archived FCA camera, restored pixels within measured2LSB dither, unchanged launch file and normal close. ROI is not a generic part detector. The owned-window close helper rechecks HWND ownership and may use the existing Escape exit route after WM_CLOSE; never global input or another process. Current receipts shadow-probe-01 and shadow-bias-live-03.

`qualify_shadow_detail.py --metric-culling` runs three bounded fixed-light cases:
native distance culling, disabled culling, and the converted participation radius.
Explicit dual-flag startup args `SFCRayCulling` and `SFCRayCullingRadius` are
diagnostic-only whitelist entries. Native CVar writes use nine-significant-digit
float round trips, avoiding the pinned float setter's shorter formatting. Early
probe errors now write the requested bounded rejection receipt. Normal gameplay
does not read back CVars or write diagnostic images.

`qualify_metric_scale.py` checks the saved sponsor FCA complete bounds/rigid
transform against the305m reference and actual packaged mesh bounds. Optional
`--gpu-consumer` reuses the actual GPU transfer and independent source pixel/depth
oracle; `--procedural` checks the alternate builder. No source mutation or game
launch. Current evidence is under artifacts/ue-foundation/metric-scale and
native-insertion/metric-final-20261208-*. Physical and normalized depth are
reported separately; a build or metadata match alone does not qualify units.

`qualify_ray_shadows.py --culling-controls` reuses one bounded live process and
nine of the existing16readbacks to verify actual CVar mode/radius/angle, actual
registered CSM distances, distance/angular exclusions, disabled/behind-only
restoration, raster near/far coverage, stable assets and unchanged launch bytes.
Normal playback does not load the tool or capture its diagnostic values/images.
Passing controls do not establish the sponsor's exact zoom cause. The first
owned-window close timed out after pixel checks; the repeat passed normal exit.


`qualify_zoom_shadows.py` derives explicitly synthetic camera-depth fixtures from
the saved FCA, holding source geometry/images fixed. Unique image aliases are
hard-linked into owned input storage, never modified. Each170000/190000/230000cm
pose compares shadows-off/native200000cm fade/extended fade with culling0 and
SourceAngle0. Contrast ignores2LSB dither. Default mode uses dual-flag startup
SFCUnbuiltShadowRadius overrides; `--production` uses ordinary profiles plus
readback-only SFCShadowControlReadback. Each process90s ceiling, no SFC/fallback
or fresh-camera claim. Original source hash verified.

`qualify_ray_shadows.py --fade-radius` makes three live updates at a supplied far
camera, checking native value, cutoff/restored pixels, stable resources, unchanged
launch bytes and normal close. Evidence: appearance/zoom-fade-02,
zoom-fade-production, zoom-fade-live and native-insertion/zoom-shadow-20261209-*.
Normal gameplay loads no diagnostic tool or readback.


## UE original illumination qualification

`tools/ue_wrapper/qualify_illumination.py prepare <packet.bin> <saved-scene.json>
<copied-game-root> <fresh-input-folder>` uses ordinary SourceReader/image decoding
and DefinitionPublisher with an explicitly separate saved camera. It records
packet/camera/original/decoded hashes. `run <packaged-exe> <scene.json> <fresh-output>`
uses actual Shipping pixels and existing live-control diagnostics, dark scene
lights, resource counters, optional missing/bad/inactive/policy cases, and normal
owned-process exit. No SFC launch, source changes or capture. Readbacks/counters/
images belong only to this explicit diagnostic command, not normal calibration.

## UE bloom/native-return probe

`tools/ue_wrapper/build_bloom_probe.ps1 [-OutputPath <exe>]` builds the receiver
with explicit SFC_BLOOM_RETURN_PROBE. Its tools/ue_wrapper/bloom_return_probe.h
uses receiver-owned normalized GPU textures and the unchanged DepthCompositor on
bounded960x5408xMSAAlinearRGBA8/D32targets, then synthetic far/near/text draws.
The macro and its readbacks are absent from the normal worker (byte-identical
rebuild verified). It is NOT a live-game hook, shield replay or native gate test.

`qualify_bloom_return.py <UE-exe> <probe-receiver> <illumination-scene.json>
<accepted-profile-snapshot.json> <fresh-output>` runs four alternating poses with
original FCA maps, isolated Emissive Strength20and native Standard Bloom off/on.
UE bloom requires BOTH -SFCDiagnostics and -SFCBloomProbe; it sets only diagnostic
Bloom Intensity3/Threshold1/Standard and never edits a user profile. Normal
launchers do not request it. A package containing this diagnostic switch is needed.

The actual raw export version is4(centimeter depth); the historical standalone
packet validator's version3constant was corrected with a focused regression.
No runtime layout changed. Positive-luminance exterior halo, native clipping,
unchanged depth/owner, far-background drawing, near blending and text are checked;
ordinary source receipts alone cannot pass the proof. Current ReShade preset was
inspected read-only, not applied in this standalone fixture.

Raw arrays may be losslessly compacted to .png/.npz with manifest SHA256 and
exact reconstruction verification. load_pixels reads the original or compact
representation; all140arrays in bloom-return-01andits disabled controls were
verified. Comparison PNG is an enlarged diagnostic crop. No readback, file dump
or extra image processing is added to normal play.

### Rejected glow candidate probe

`build_bloom_probe.ps1 -Candidate` adds SFC_BLOOM_CANDIDATE_PROBE only to a
separate development receiver. `qualify_glow_candidate.py` takes the same five
positional inputs as qualify_bloom_return.py. It derives a closer camera and
private Offset profile, checks repeated additions and nearer native opaque
foreground, and deliberately qualifies rejection of this shortcut. It is not
production glow support. Normal receiver excludes these draws/readbacks.
The existing load_pixels helper reads lossless PNG/NPZ after raw compaction.
Evidence: [December 9 candidate](runs/2026-12-09-codex-ue-glow-contribution.md).

## UE indirect-lighting capability fixture

`qualify_indirect.py <UE-exe> <original-emission-scene> <saved-profile> <fresh-output>`
observes an original FCA plus explicitly synthetic receiver. `--gi 0|1|2`,
`--reflection 0|1|2`, `--hit 0|1|2`, `--screen 0|1` address pinned native methods;
only proven modes enter normal controls. `--live` verifies GI/restoration and
`--live-reflection` uses a mirror receiver to verify reflection/restoration.
It never launches SFC or edits the input profile. Dual SFCDiagnostics and
SFCIndirectProbe gates isolate fixtures, bounded GPU timestamps/readbacks and
camera-away sampling; no normal-path query, wait or dump. 150 timestamp samples
maximum. The diagnostic 100-transform replay is skipped to preserve fixture pose.

`qualify_bloom_return.py ... --feature indirect|reflection` reuses the existing
GPU receiver/native compositor checks without enabling bloom. A reflection test
needs actual reflective geometry and an observable reflected source; normal-view
-01 did not qualify, closer reflective -02 did. Do not lower pixel thresholds or
claim all camera views must show reflection. Existing bloom invocation is unchanged.
Saved reports, limits and failed fixture history are in the GI run record.

## Stationary Lumen/Sky Light history regression

`qualify_lighting_stability.py <UE-exe> <original-emission-scene> <saved-profile>
<fresh-output> [--baseline <prior-observation-folder>]` runs seven bounded
stationary cases with color-only/depth/owner/both passes and GI/Sky controls.
Each has64warmup frames and16consecutive images, with90second process timeout;
SFCDiagnostics + SFCStillLightingProbe isolate the native observer. Actual output
capture methods are exercised, not simulated. No SFC launch or saved-profile edit.
Original models/images remain unchanged; derived closer camera is explicitly
labeled. Images are lossless pixel-verified PNGs and include checksums.

`--baseline` requires unchanged input hashes, exact prior physical masks, stable
mean lighting and no auxiliary-pass temporal amplification. Never accept a
candidate merely because its own masks agree: the nonpersistent green-01
prototype skipped the ownership blendable, is rejected and must not qualify.
Use corrected green-02 and red-01 evidence in the history run record. Typical
native sampling noise remains; the regression detects the integration-induced
increase. Normal play performs none of these readbacks/files/deadlines.

## Emissive spill versus self-emission

`qualify_emissive_spill.py <UE-exe> <original-emission-scene> <saved-profile>
<fresh-output>` freezes the user profile and runs12bounded stationary cases
through the existing still-lighting observer. It compares GI/map activation,
actual versus private strong emission, and saved reflection mode. Original rig,
models/images and user profile remain unchanged. It excludes direct-glow pixels
and reports a measured receiving-hull residual with noise guard in display RGB;
this is not HDR radiometry or automatic tuning. No SFC launch. Sample BMPs are
losslessly pixel-verified into PNGs; no normal-play imports or logging added.
See [December9 measurement](runs/2026-12-09-codex-ue-emissive-spill.md).

## Emission separation (development only)

qualify_emissive_spill.py --separate performs12bounded stationary captures using
original FCA and saved light rig. Compares native ray multiplier1/20 and saved
reflections while holding visible strength fixed; tests direct camera invariance
and stronger non-emissive receiving-hull response. No normal-play import.
qualify_indirect.py --emission-separation checks live1→20→1 on the synthetic
receiver; explicit diagnostic startup GI1/HitLighting1/screenTraces0 avoids probe
mode overriding the initial profile without a changed live revision.
qualify_illumination.py run includes direct-camera ray-boost invariance.
qualify_bloom_return.py --feature emission compares1/20 through actual GPU return
and native compositor, with unchanged visible strength and exact depth/owners.
The command filename is historical; it does not enable bloom in emission mode.
All probes are bounded development-only captures, not normal-play validators.
See [run](runs/2026-12-09-codex-ue-emission-separation.md) for receipts and rejected
harness initialization attempts. No diagnostic module added to the application.

Strong-emission noise follow-up uses the existing qualify_lighting_stability.py
with private fill-off multiplier20 and100stress profiles. No production observer
added. It isolates color/depth/owner/Sky/GI, reflection None, and stores16lossless
stationary samples after64warmup. See the December9 emissive-noise run; native
Final Gather Quality remains1, quality/cost comparison is a next increment.

## Final Gather quality/noise/cost (development only)

qualify_final_gather.py runs ABBA quality1/2, or --compare-quality8, on retained
FCA with private fill-off/emission20.64warmup/64chronological samples; physical
masks and native quality readback verified. --live checks1→2→1 acknowledgements,
no asset/image/material rebuild and normal detach/exit. No game launch.
SFCStillLightingSamples defaults16, accepts16..64 only; optional
SFCStillLightingTiming activates existing bounded GPU timestamp readback only
inside SFCDiagnostics+SFCStillLightingProbe. At64samples the probe finishes128
warmup/sample captures, below150timestamp capacity; failed readiness still has
an external90second process ceiling. The receipt includes quality and samples.
No timestamp, image readback, forced wait or extra observer is added to normal
play. GPU samples bracket color CaptureScene, not numeric passes or gameplay
presentation; compare native pipeline_timing separately. See
[run](runs/2026-12-09-codex-ue-final-gather-quality.md).

## Actual Lumen history (development only)

qualify_lumen_history.py reads packed GPU history via SFCBridgeDiagnostics,
LoadingPhaseNone. It requires SFCDiagnostics+SFCStillLightingProbe+
SFCStillLightingHistory; normal play neither loads nor invokes the module. The
pinned Renderer-private reader has no callbacks:read after color capture,
render-thread pooled-reference lifetime and synchronous diagnostic completion.
PF_R8 slice0, explicit native history-view crop, shader nibble decode/effective
cap. Up to70observations,64warmup/64samples,128capture-tick exit/90souter timeout.
Control arguments are process-local probe-only:MaxRay0.1..40,History1..32,
Temporal0/1,ReflectionTonemap0..40; not normal settings or asset budgets.

Baseline must establish useful warmed history before testing controls. Native
TemporalOff is the negative control. Cases isolate GI clamp/history, reflections,
ray-emission0reference and response(camera-away/return plus emission steps).
Response data is NOT a stationary noise metric. Readback may use a larger pooled
texture; never reshape or scale a physical mask without the observed view rect.
Packed weights are quantized equivalents, not exact integer frame counts.
Raw or lossless NPZ evidence supported. Probe-disabled unloaded-module/color
comparison is required before activation. See the
[run](runs/2026-12-09-codex-ue-history-controls.md) for results and limits.

## UE weapon-light qualification

`tests/test_source_effect_lights.py` and `tests/source_effect_light_view_tests.cpp`
exercise stable source-bank publication, session/PID/frame, gate/prefix, slot63,
bad-used versus opaque-unused values, stale/stop handling and the actual existing
native capture/publish boundary. Run281 replay through the new reader retains
802 original frame records, including 579 active and 223 inactive frames.

`tools/ue_wrapper/qualify_weapon_lights.py <UE-exe> <original-emission-scene>
<saved-profile> <Run281-jsonl> <new-output>` is a bounded standalone GPU check.
It reuses original type/RGB/range and explicitly derives diagnostic placements
against a separately captured FCA. It does not join those sessions or claim live
weapon ownership. Six cases cover disabled, two positions, on/off, internal
source and overlapping orange/blue contributions. Images and component receipts
are read only under SFCDiagnostics + SFCStillLightingProbe; normal play performs
no fixture file reads, per-frame receipts or pixel readbacks. The diagnostic
Source Radius is UE's finite-source parameter, not a hull offset.

Current evidence: appearance/weapon-lights-02 and weapon-lights-native-01,
plus weapon-source-tests. Native qualifier and GUI self-tests are separate from
sponsor gameplay. Normal copied-game check uses start_appearance_session.cmd:
weapons fire, moving photons, camera changes and ordinary normal exit. No new
recording/timing cap or general discovery campaign is required.

## UE damage/repair checkout

`tools/ue_wrapper/start_damage_session.cmd` uses the current saved calibration,
existing copied-game cohort insertion, ExtraFrame and bounded90-second tactical
checkout. It enables native damage capture and retained diagnostic recording;
normal calibration/play remains untimed/recording-off. The dedicated service
records source damage and source weapon-light changes, each at most2MiB. UE's
explicit SFCDiagnostics + SFCDamageTelemetry branch records applied tier changes
at most2MiB and writes a small final summary. Full detail stops at its byte limit
with omission counters; play does not stop for those limits. Existing native gate
detail stays separately bounded8MiB. No screenshots or native weapon replay.
Geometry/image working files are necessary runtime inputs, not extra telemetry.

`qualify_damage.py` tests original images, all tiers, repair and missing originals
with actual GPU color plus numeric capture passes. Diagnostic projection/camera
are identified explicitly. `qualify_native_gate.py --cohort --replacement --owners 2
--appearance-profile <profile> --damage-check` drives120actual native insertion
commits with two same-model owners and independent damage. The old synthetic
source fixture supplies reversible states; no injected-game cadence is altered.
Current results: appearance/damage-repair-05, damage-native-01 and
 damage-baseline-native-01; damage-source-tests contains CPU/build/preflight logs.

### Lossless archive of closed generated evidence

Damage-checkout preflight required room within the existing20GB allowance. The
compaction audit at damage-source-tests/evidence-compaction.json maps838closed
raw outputs to adjacent.gz archives with raw SHA256/size verification, and BMP
color images to pixel-identical PNG previews. It freed2800884118bytes. Input
folders, current damage/weapon evidence, read-only files, packages/rollback and
settings were preserved. Historical raw-file replay requires explicit restore:
use the documented Windows Python to gzip.decompress the named archive, verify
its raw SHA256 from the audit, and write the original path without overwriting
an existing file. Do not restore all archives automatically during normal play.
No game assets or reference bytes were lost and no game copies were created.

## Fixed-heavy break damage saved-data qualification

`tools/ue_wrapper/qualify_break_damage.py <new-output-folder>` exercises eight saved
pieces through the actual native sender, then four shapes with shared owner
bindings through UE/native insertion. Historical inputs lack mapping bounds:
private fixture packets explicitly annotate bounds10..0/family0, recompute the
checksum and retain original geometry body/UV0/images byte-for-byte. These are
not live source measurements. Native deterministic capture separately checks
original bounds and families0/2. The pixel fixture compares heavy versus clean,
then damage-SI gain0/1/4 and restore with no asset/image/material rebuilds.
Diagnostic telemetry, changed camera/lighting and generated images are fixture-only.
Normal play does not load this module. Use current Windows Python and the actual
Windows IPC/GPU permission path; no game launch occurs. Keep output below the
existing aggregate evidence budget. Live checkout remains start_break_session.cmd,
with existing bounded counters and the sponsor's unchanged saved appearance.

## Large-fleet performance checkout — opt-in, December11

```cmd
cmd.exe /d /c call "C:\Project\SFC Modernization\SFC-Modernize Engine\tools\ue_wrapper\start_performance_session.cmd"
```

Same current calibration and replacement/lights/damage/break support;90s tactical
cue,285s workflow. Use the large carrier battle, fighters, cameras and combat;
exit normally at the cue or earlier. No extra manual timing or other window needed.
The separate performance_monitor.py child samples1Hz from before game launch
through UE teardown. `performance/samples.jsonl` has shared-machine monotonic ns
and UTC ns for correlation; `summary.json` and result.json.performance_monitor
retain mean/median/p95/max, helper cost, sensor errors and stop reason.

Windows: total CPU and physical/commit RAM; exact coordinator/SFC/UE PID lifetime
CPU, working set/private commit, plus observer itself. CPU core_percent100means
one logical core, machine_percent100all cores. Receiver and other helper CPU/RAM
are included in whole-system totals but not separately attributed. GetSystemTimes
on >64logical processors covers the calling processor group (documented limit).
NVIDIA: device UUID/name, total GPU utilization, memory-interface activity, VRAM
used/free/total, powerW and temperatureC. These include other applications; WDDM
VRAM is the driver's device-level report, not per-UE allocation accounting.
Unavailable fields/errors remain absent, not zero. CPU/temperature sensors beyond
these are not installed or inferred. No settings/driver/registry modifications.

Uses installed Windows APIs and driver NVML DLL only, no packages/downloads/network
or repeated nvidia-smi process creation. Byte8MiB and330s limits end only sampling,
never gameplay. Existing32MiB run-log and20GB evidence bounds remain. Typical1Hz
rows add well under1MB for this checkout; summary is small. Stop signals observer,
waits3s, and terminates only that owned helper if unresponsive. Parent death is
checked with an opened process handle; no PID-reuse follow. Native callbacks and
normal calibration do not import the monitor. Existing NATIVE-GATE-001 records
and source readiness diagnostics supply actual insertion/fallback/presentation
intervals; utilization sample quantiles must never be presented as frame timing
or display scanout latency. This is monitored integrated load, not a controlled
SFC-only versus UE overhead comparison.

Read-only preflight: same profile env as break launcher, run
`tools/ue_wrapper/run_performance_session.py` without `--execute`.
[Implementation/evidence](runs/2026-12-11-codex-fleet-performance-monitor.md).

Upstream contracts:
[NVML queries](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html),
[NVML Windows location](https://docs.nvidia.com/deploy/nvml-api/latest/nvml-api-reference.html),
[Windows CPU times](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getsystemtimes),
[process CPU times](https://learn.microsoft.com/windows/win32/api/processthreadsapi/nf-processthreadsapi-getprocesstimes),
[process memory](https://learn.microsoft.com/en-us/windows/win32/psapi/process-memory-usage-information).

## December11 pre-closeout cleanup and historical replay

Removed obsolete compiler PCHs/staged executable packages and two superseded private
alpha ZIPs. Current Shipping/editor, all rollback folders, current release and
source captures retained. New C++ build regenerates PCHs; normal launch does not.
Older closed successful runs have1882duplicate .bgra working textures removed,
each exacthash-matched to a retained qualification input. Before explicitly
replaying such a historical definition, look up its exact relative path in
artifacts/cleanup-20261211/duplicate-texture-plan.json, verify SHA256of
retained_equivalent, copy only that requested file back to its recorded path and
verify again. Never blanket-restore old outputs during normal launch. Source
packets/original assets were not removed. Historical first-proof/shadow staged
executables are retired; use current qualifiers or rebuild an explicitly required
historical executable rather than silently substituting a different binary.
[Audit and verification](runs/2026-12-11-codex-pre-closeout-cleanup.md).

## Surface artwork probe
damage_surface_spike.py and inspect_damage_surface.py are development CPU tools.
qualify_surface_detail.py tests one diagnostic chart through existing UE material
using private atlas-separated copies. It validates actual applied heavy damage.
Normal play uses src/rendering/ue/damage_surface.py and
damage_surface_preparation.py, with no tools imports. qualify_damage_projection.py
live/pieces --modes "Surface stamps" checks launch locking, retained resources
and actual saved-piece pixels. Existing original UVs and source files are checked.
A diagnostic closing window may need a further bounded 30-second resource drain
after normal close was already posted. No termination or game close policy changes.

## Offline adaptive surface coverage
audit_surface_coverage.py takes a profile, original standard heavy damage.bmp,
an output JSON and saved neutral .bin packets. It decodes geometry without
loading ship textures, starts no GPU/game processes and never writes settings.
Use --baseline-definition with a prior prepared definition to compare the exact
archived UV layout, checking its packet SHA-256. Reports distinguish assigned
chart faces from actual pigment, approximate ink area, preparation/cache time
and101samples/shared edge. It currently qualifies the standard256px atlas only.

The surface coverage audit now reports continuous-chart paint masses and
paint-weighted physical-to-UV axis ratios. It remains development-only.
For static still comparisons, use private zero-fade profiles or verify settled
weights [0,0,1]; the tier number alone does not prove full heavy pixels.
The user's ordinary fade must remain in normal/live tests.


## Deferred damage-map qualification
`tools/ue_wrapper/qualify_deferred_surface.py` runs saved FCA/four pieces through
actual SourceService IPC and a packaged UE registry, with a deliberately blocked
map followed by immediate preparation. It never launches SFC. Required arguments
are `--exe`, `--profile`, `--game` (read-only asset root), `--output` (fresh folder);
optional `--mode delayed|immediate|both`, `--prepared` defaults to the retained
density-prepared index. Private fixture profiles force Lit/Surface/zero fade;
saved profiles stay untouched. GPU readbacks and artificial gates are not live
performance timings. Verify base visibility before release, exact material layout
keys, all4fixed-heavy pieces, changed pixels and stable mesh/image build counts.
The first scan may see guard4: both base and patch must be admitted in order.

Surface array verification and detailed UV mismatch text run only under
SFCDiagnostics; UE5.8 may retain additional backing UV channels, so validate the
required values rather than requiring exactly6channels. Existing bounded damage
telemetry includes surface_bound and surface_layout_key. Default untimed
appearance calibration still writes no diagnostic capture.
Evidence: [deferred startup record](runs/2026-12-11-codex-deferred-damage-startup.md).


## Matched model-load comparison
`tools/ue_wrapper/compare_model_load.py --profile <existing profile.json>
--output <fresh artifacts folder> --trials 1|2` compares legacy scheduling/Python
checksums, native checksums alone and native checksums with the current queue.
It loads the SHA-pinned pre-change poll from the retained local backup only in
this diagnostic process. Temporary patches never enter the shipped service.
Uses six shared versus alternating two saved assets, both scheduling orders,
5ms parent polling and3s passive warmup. Parent-observed first commit and
first catalogue share a clock; full-fleet native completion has a different
origin. First UE admission time is unavailable: worker/admission durations must
not be presented as timestamps. Root summary and per-case model-load.json
record actual first snapshots and catalogue order, so unavailable assets are
not silently considered scheduling-ready. Normal launch never imports the tool.
[Evidence](runs/2026-12-11-codex-ue-model-load-cpu.md).

### Artwork-aware coverage audit
`tools/ue_wrapper/audit_surface_coverage.py` accepts `--damage-manifest` to use the
same qualified source footprint as nondefault runtime Surface fitting. Without
that option it audits the conservative fallback, not the production artwork
path. Always pass the actual saved profile (including Y30 here); density/size
are forwarded. CPU samples and paint proxies are not visual acceptance. The
heavy atlas is a diagnostic proxy only; independent nine-map measurements and
actual UE readbacks are scoped in the [correction record](runs/2026-12-11-codex-damage-density-correction.md).

## Offline FCA painting-skin fixture — December12
Development-only sources: tools/ue_wrapper/wrap_proof/, qualify_wrap_skin.py,
wrap_mapping.py, qualify_wrap_mapping.py and inspect_wrap_mapping.py. These are
not loaded by normal gameplay or packaged alpha entry points. Pinned UE5.8.4
GeometryCore and the existing Windows Python/NumPy/Pillow environment are used.

- Prepare with Python -B tools/ue_wrapper/qualify_wrap_skin.py --prepare. This
  stages a tiny isolated editor fixture under artifacts/ue-foundation/wrap-proof-20261212,
  not the main UE project. Build WrapProofEditor using installed Build.bat with
  -MaxParallelActions=1 -NoUBA; do not run the application's build/cook script.
- Run UnrealEditor-Cmd with the fixture project, -run=WrapSkin, -Fixtures=<output>,
  -Cases=overlap+gap+hole+open+fca+fca-split, -NullRHI and unattended options.
  Original-fca rejection and failed whole union cause expected nonzero aggregate
  exit; inspect individual outputs, never reinterpret that as global PASS.
- Targeted cases fca-join+fca-census preserve full-FCA numeric tolerance; --check-join
  qualifies their outputs. Local join passes; censusfails. Actual adjacency is
  authoritative, not the incomplete engine tracked-edge set.
- qualify_wrap_mapping.py requires a valid local skin, checks source-face identity,
  selects a forced diagnostic scar and measures all-nine channel/alpha transfer.
  inspect_wrap_mapping.py rasterizes the unchanged original triangles for views.
  The reference piecewise lookup is not an installed GPU material or wire format.

Keep reports and images; generated Intermediate may be rebuilt and was removed
after qualification. Do not request a game run for the current whole-skin failure.
[Current evidence, timings and limitations](runs/2026-12-12-codex-fca-wrap-proof.md).


## Offline wrapping candidates (December 12, development only)

[Plan/results](runs/2026-12-12-codex-wrap-candidate-plan.md#executed-comparison--same-day-continuation).
Normal play imports none of these tools. Existing `wrap_proof` commandlet supports
an explicit `-Operation=Solidify -Cells=128` or256 for one saved fixture; outputs
use `.solidify-128.proxy.json`, separate from exact union output.
`qualify_alpha_wrap.py` requires the explicit isolated dependency path plus
input/output/absolute native-unit alpha and offset; it is not in the release.
The hash-pinned official wheel is development-only GPL/commercial reference.

Use `benchmark_wrap_candidates.py --log <new.log> --report <new.json> -- <exe> <args>`
for one owned headless process. It enforces the experiment deadline/memory/output
bounds, records root-process rather than job aggregate counters, and refuses log
reuse. Maintain the cumulative experiment output budget across invocations;
standalone per-case limits do not provide a global budget. Windows process
creation itself is synchronous. NullRHI editor needs the documented desktop
context here; sandbox exit0without a baseline marker/output is not success.
Do not run more fine full-ship sweeps automatically: current FCA reference timed
out at60s. No game capture needed. Controls are inspected with:

```text
python -B tools/ue_wrapper/compare_wrap_controls.py --directory artifacts/ue-foundation/wrap-proof-20261212 --suffix solidify-128
python -B tools/ue_wrapper/compare_wrap_controls.py --directory artifacts/ue-foundation/wrap-proof-20261212 --suffix alpha-04
python -B tools/ue_wrapper/compare_wrap_controls.py --directory artifacts/ue-foundation/wrap-proof-20261212 --suffix alpha-05 --cases gap-practical hole open
```

First two deliberately return1because gap/opening controls fail; the finer CGAL
subset passes those practical controls only. That is not full ship, tiny-gap or
paint transfer acceptance. Authoritative coordinates are direct-double proxy JSON;
CGAL-written OFF files are inspection-only because their default precision rounds.
Earlier alpha01-03 records are superseded; retain documented failures rather than
using them for performance claims. Fixture compile scratch was removed after exit;
source and built DLL are retained. No runtime safety/model/cache limits added.
