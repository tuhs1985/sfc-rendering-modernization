# SFC gameplay MCP

Development only. The default server reads reviewed recordings through its own standard input and output. It opens no network service and starts no game, Unreal process or viewer. It needs neither a plugin installation nor a global configuration change. The [separate plan](../../../openspec/changes/add-sfc-gameplay-mcp/tasks.md) lists the checks for each later mode.

## Read a recorded trial

From the engine repository in PowerShell, use the documented Windows interpreter.

```powershell
$py = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$gp = 'tools/ue_wrapper/gameplay_mcp'
& $py -I -B "$gp/client.py"
& $py -I -B "$gp/client.py" paired-c
```

The first command with the client prints the reviewed IDs and local presence. The second starts a fresh peer, opens one trial, prints its report and closes the peer. The MCP executable for a development client is that interpreter with `-I -B` and the absolute path to [server.py](server.py). The server uses the inspector's newline-delimited JSON-RPC conventions. Negotiate a supported version, send `notifications/initialized`, then use `tools/list` and `tools/call`. A request is limited to 32 KiB including newline. Replies are limited to 1 MiB. No client path, PID, command line or window handle is accepted.

| Recording ID | What can be measured |
| --- | --- |
| `work-001` | Native operation replay. Try frame 550 for the wide view and 4,534 for five pieces. [Retirement review](../../../docs/runs/2027-01-01-gameplay-mcp.md#13-first-native-work-replay) records two final buffer releases and a failed strict graphics verdict. |
| `native-b` | Native ships and display. Unique returns, sampled focus and two mission intervals. |
| `paired-c` | Native ships displayed by UE. Repeats and waiting panels are counted separately. The last transition remains partial. |
| `missions-005` | Native submissions from two battles with a witnessed roster retirement. Frame 2,288 precedes the new offer at 2,292. |
| `fleet-005` | Primary placements, including repeated formation members and matched fragment pairs. Try frame 5,793. |
| `enhanced-a` | One enhanced mission with gate outcomes and budgets. Try frame 544. No evidence for a second startup reset. |
| `enhanced-two` | Direct UE replacement on December 31. Check frames 32, 66, 1,928 and 1,965 for both startup and steady budgets. The earlier first pose at 17 has no admission record. |
| `packaged-first` | An isolated packaged UE fixture. Eight historical click patches and the next marked responses, with no SFC session. |

The local capture folders are private. [The catalog](catalog.py) binds each reviewed ID to exact named inputs and their combined SHA-256. An entry in the listing does not guarantee the files are present. Opening performs the full check before parsing. A missing file, file alias, altered stream or mixed run fails closed. A new capture requires a separate review. Never add the captures themselves to Git.

## Reading a result

1. Use `list_sources` and `open_recording` with a `source` ID. Use `get_session` to recover the returned `session` while the peer is connected. Each valid open attempt retires the previous selection. Closing the pipes ends the session.
2. Send that session ID to `get_trial_report` for source, disposition, boundaries, mission counts, missing channels and performance. `get_performance` accepts an optional exact ship `frame`. It separates the gate decision, if recorded, from a nearby hardware sample with a signed offset. The display and offer clocks differ. The primary timer uses Windows performance counter ticks at `frequency_hz`. A sampled focus change does not prove a click.
3. Use `get_camera` or `get_visible_ships` with `session` and `frame`. Matrices are the recorded row-major view, projection and model values. Viewports are x, y, width, height. Use `next_offset` for pages of 32 items. A submitted placement or prepared owner can be occluded. Unknown visibility, missing revisions and unmeasured damage stay null. A fragment carries its own child ID, parent ID and piece index. A repeated primary owner may have multiple transforms.
4. Ask `get_game_frame` with the separate `image` ordinal. A counters-only recording returns unavailable with its timing metadata when present. No nearest frame, desktop pixel, menu label or fabricated damage level substitutes for missing evidence. No enhanced reset can be inferred from B, C or 005. A returned image count is separate from a presentation attempt, repeated output or monitor scanout.
5. For a reviewed native graphics recording, use [the interval and camera checks](#native-operation-replay) to compare translated attempts with the submitted models.

Results are in `structuredContent` and the matching text item. An unavailable channel returns a reason. A bad source or stale session is a tool error. Unknown operations and malformed parameters are protocol errors. A local replay never offers input, arming or launch tools.

For `missions-005` and `fleet-005`, `native_interval` identifies the recorded source interval containing the primary scene. Its one-based ordinal, bounding ticks, resolve tick and draw count do not identify which pixels were visible. A missing pose offer does not erase a measured draw. For B and C, `get_performance` returns `adjacent_returns` with the last output at or before the offer and the first after it, signed offsets and the number of offers between them. `matched=false` is deliberate. Multiple offers can share one pair. See [clock checks](../../../docs/runs/2027-01-01-gameplay-mcp.md#11-what-the-clocks-prove).

## Native operation replay

For a planned gameplay test, identify what the last recording can already answer. Combine only compatible observations in the same run. Record a reviewed ID or the precise gap after exit. Keep the original launcher, controls and recording limits. Do not instrument a live session to add an MCP capability.

Read [the completed WORK-001 test](../../../docs/runs/2027-01-01-exclusive-operations.md#first-native-work-recording) with `& $py -I -B "$gp/client.py" work-001`. This ID is approved only for observation. For a new work recording, after a normal exit and verified restoration, use a developer terminal in the engine root with the variables above.

```powershell
# Use the exact name printed at exit. Never select the newest folder automatically.
& $py -B tools/ue_wrapper/exclusive/review_work.py $run
if ($LASTEXITCODE -eq 0) { & $py -I -B "$gp/review_work_source.py" $run }
```

The first reviewer preserves the primary graphics analysis. The [second command](review_work_source.py) checks the same run against that review, verifies input identity before and after, and prints a candidate only. A developer reviews the results and adds a fixed ID and digest to [the catalog](catalog.py) before using a fresh client. Compare the new report with the independent interval, range and conversion counts. Until then the ID is unavailable. The server cannot enroll captures.

The [separate buffer audit](../../../docs/runs/2027-01-01-gameplay-mcp.md#13-first-native-work-replay) is explicit and terminal-only. It preserves the strict rejection for this recording. A client cannot enable it, waive the catalog hash, or convert a diagnostic into a renderer approval.

- `get_trial_report.graphics` counts translated attempts and gives the source clock limits. `camera.views` lists up to 32 viewport observations at changes and restarts. `view_turn` measures maximum viewing direction change from the first valid camera axis, in degrees. It excludes roll.
- `get_visible_ships` reports `distance` and signed forward `depth` in SFC units at the submitted model origin on the native scene journals. `graphics.camera.ranges` summarizes at most 32 owner and revision pairs, ordered by samples. Multiple placements of the same owner, missing revisions and unreadable transforms cannot establish a unique track. A near span stays within 1% of the minimum observed distance with consecutive ship frames and native intervals, an unchanged viewport and positive clock steps up to 250 ms. A moving ship can change this distance too.
- Ask `get_graphics_work` with the session and **either** the exact ship `frame` (including zero) **or** the one-based native `interval`. Follow `next_offset` in pages of 32. Draws retain their original offsets, signed base vertex and known viewport, including state carried across pages. An interval without a matching ship observation has null frame and mission. Graphics attempts cannot establish which ship owns the resulting pixels. Older recordings without this stream report it unavailable.

### Orion Pirates test controls

The installed OP `Readme.txt` §07 and matching `Assets/Specs/bindings.ini` in the accepted and test copies are the reference for the user's unchanged bindings. Use these as human test instructions only. No key events are in this trace.

| Action | Expected control |
| --- | --- |
| Zoom in, hold the close view, then pull back | `-` in, `+` out. Release the key for the two-second hold. |
| Orbit or tilt | `Home` / `End` counterclockwise / clockwise, `Page Up` / `Page Down` up / down |
| Camera and lock | `F1` overhead, `F2` chase, `F3` follow (default), `F4` target, `F5` toggle target lock |
| Hide or restore the interface bar | `D`. The `F9`–`F11` keys change HUD information detail. |
| Pause or resume in single player, fire | `Pause`, `Z` |
| Fleet panel | Open and close it using the game interface. No dedicated default found in either file. |

A viewport change alone does not identify the panel. Keep observations separate from reported actions.

## Standalone observation

These modes are separate local processes. No registration or installation in the player or editor. The build needs the documented x64 MSVC environment. Image tests use Pillow in the documented interpreter.

```powershell
& $py -I -B "$gp/feed.py" --check-c
& "$gp/build_fixture.ps1" -Target Graphics
& $py -I -B "$gp/benchmark.py" --synthetic
& $py -I -B "$gp/benchmark.py" --synthetic --1080p
```

The first line is a read-only C preflight. The build writes just the development fixture and its pins under `artifacts/ue-gameplay-mcp/bin`. The two benchmarks use generated graphics on a local hardware device. They write timestamped, image-free JSON under `artifacts/ue-gameplay-mcp/bench`. A nonzero result or `complete=false` includes missing samples as well as failed image or timing checks. The report is for this producer and consumer only.

| Optional development peer | Single trial ID | Capabilities |
| --- | --- | --- |
| `feed.py --fixture` | `synthetic-counters` | Five seconds of generated source counters and poses. |
| `gpu_server.py --gpu-fixture` | `synthetic-gpu` | Up to 30 seconds. Generated counters plus on-demand PNG from the marked 640×360 surface. |
| `feed.py --authorize-c-observation` | `authorized-local-c` | **Supervised only.** A subsequent start invokes the existing C coordinator on the verified test copy. Paired counters and offered poses only. Real game use still needs a separate supervised test. |

Run exactly one peer with `-I -B` and the arguments above. An operator chooses the peer before MCP connects. An authorized launch can change desktop focus. Keep ordinary play closed. Never configure the authorized peer as a default server.

Use `start_trial` with the listed `trial` once on that connection. Keep its `session` ID. Use `wait_for_observation` with `session`, `after` set to the last serial or 0 and `timeout_ms` from 1 to 3,000. `get_trial_report` returns the current counter snapshot. Its `pixels=false` describes the counter stream. `reader_skipped` counts publications missed by the reader. Serial gaps at the client may also include samples consumed while encoding. `dropped` counts unsuccessful publications. Offer time, observation time and last displayed image remain distinct. A recent counter sample can represent an older display image.

Only the GPU fixture offers `get_game_frame`. Pass the session ID for a new request. The result includes the top-left PNG, frame and view IDs, mission, content rectangle, viewport, exact generated pose, level and age. The first four pixels store the little-endian frame number in their gray values. The two resource limits are eight requests and 32 MiB of uncompressed data. One outstanding image, at least 250 ms between requests, maximum age 250 ms. No desktop capture. No substitution from a previous frame. A pause or panel has no inferred pose. The synthetic damage channel does not imply that the C coordinator has it.

Use `stop_trial` with the session to detach. Cancellation or disconnect retires the observer. For C, the independent session supervisor still owns game exit and verified recovery. Exit SFC normally. A disconnected client cannot resume a retired trial. No paired input is exposed.

The counter report separates the age of the newest publication (`sampled_age_ms`) from the time the observer has already seen the same displayed image (`source_age_min_ms`). The latter is a lower bound. A value below 250 ms cannot guarantee the pixels are recent. A missing image has no known age. Focus changes, automatic releases, menu transitions and route changes advance the view even when the source number stays fixed. `input_route_ready` belongs to the player. It never grants MCP access.

## Inspect the saved window and deadline checks

```powershell
& $py -I -B "$gp/client.py" packaged-first
& $py -I -B "$gp/client.py" enhanced-two
```

Use `get_game_frame` with an exact `image` of 19, 35, 50, 65, 94, 97, 100 or 103 for the packaged case. Only a 192×192 PNG was recorded at each click. Use `origin` to place it on the 1920×1080 source. Other image numbers have timing where available. The fixture measured a release marker. It says nothing about which menu a real game selected.

In `enhanced-two`, `get_performance` on frames 43, 48 and 50 can return an actual admission result even though `get_camera` correctly returns unavailable. A camera from a neighbouring frame would be misleading. Compare `boundary.enhanced_reset` only within the same rendering path. B, C and 005 never ran the measured enhanced gate.

## Exercise an isolated controller

Only the dedicated controller and synthetic peer below accept actions. All windows belong to the fixture, are invisible and use a private Windows desktop. The receiver simulates focus and publishes its own test state. It never looks for SFC, takes focus or sends input to the system.

```powershell
& "$gp/build_fixture.ps1" -Target Route
& $py -I -B "$gp/rehearsal.py" --synthetic
```

[The rehearsal](rehearsal.py) starts a new peer twice. The complete case covers simulated menu entry, pause, resume, orbit, target, maximum zoom before and after scripted damage, pullback and Forfeit, then requires a second mission and new grant. The second case cancels a submitted action. Results land under `artifacts/ue-gameplay-mcp/rehearsals`. These private receipts cannot authorize a real trial.

For protocol tests, choose [control_server.py](control_server.py) with `--isolated-control` explicitly. Use a fresh client connection, then follow this sequence.

1. Select `start_trial` with `trial=synthetic-pair`. Keep the session identity. Only one trial can start per connection.
2. Use `wait_for_observation` with the session, last frame or 0 as `after` and `timeout_ms` between 1 and 1,200. Inspect the stage, player priority, view and source frame.
3. Send `arm_control` with those exact `session`, `mission`, `view` and `frame` values. Use the **new frame returned by arming** and the grant in `arm`. A source can advance during the check.
4. Include the four current values, the grant, a unique `request` of 1–48 letters, digits, hyphens or underscores, and the expected effect in each action. Use top-left image pixels. Only the 640×360 content beginning at (0, 20) in the 640×400 test image is eligible. The test presenter handles its own second transform.
5. Wait after the submitted frame with the request ID. Only a later publication can confirm the effect. Inspect `get_trial_report` if the response is uncertain. An identical request can recover the entry in that session. A conflicting reuse is refused. Never send a new ID to repeat an uncertain action.
6. Use `release_control` to observe without acting or `stop_trial` to release and close. A new mission, focus change, user takeover, expired view, cancellation or resize requires a new observation and explicit grant. A broken receiver connection cannot resume.

| Operation | Arguments besides the common fields | Expected effects |
| --- | --- | --- |
| `click_ui` | `x`, `y` | `battle`, `menu` or `target` as permitted by stage |
| `send_game_key` | `key` of `pause` or `target` | `paused`, `running` or `target` |
| `drag` | `x`, `y`, `end_x`, `end_y`, at most half a content span along either axis | `orbited` |
| `zoom` | `x`, `y`, `steps` of −2, −1, 1 or 2 | `farther` or `closer` |

One outstanding action. At most 32 per 60-second session with 100 ms between submissions. Require a view at most 250 ms old and an effect observed within 850 ms. The receiver can release held controls on its own. No free-form keys, commands, paths, process IDs or window selectors. The packaged host and all real game modes remain observation-only. No new player dependency.

[Checks, known totals and remaining gates](../../../docs/runs/2027-01-01-gameplay-mcp.md)
