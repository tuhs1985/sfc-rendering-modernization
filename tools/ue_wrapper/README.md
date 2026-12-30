# UE wrapper foundation qualification

See [the private player guide](../../docs/UE_PLAYER.md) for the compiled
launcher, shared preparation worker, deployment checks and recovery. The
[measurement tools](../../docs/runs/2026-12-19-enhancement-preparation.md)
run separately from untimed play. Replays check the shared evidence allowance
before each case and retain the summary of completed cases.

Appearance calibration: [configure-and-launch window](../../docs/UE_APPEARANCE.md)
uses the current copied-game cohort launcher and frozen UE-only profiles. No-profile
checks preserve the proven reference path. User visual calibration is a separate
checkout; this is not a UE release or automatic weapon/source-light integration.

The intact-ship multi-ship increment is complete (16/16). See the
[evidence reconciliation and remaining scope](../../docs/runs/2026-12-07-codex-ue-multi-ship-closeout.md).
Existing dated fixture descriptions below do not imply all UE features are ready.

## Source asset capacity (December7 branch)

UE checkout reads `tools/remix_runtime/config/asset-preparation.toml` before launch.
Restart after editing it. The comments describe byte budgets, working-memory
overhead and a larger-texture example. It does not resize images or change appearance.
The source mapping's opt-in AST1 extension chunks larger assets across existing
slots; legacy Remix paths stay unchanged. Actual NCL/FCA and31fighter-owner replacement is live-confirmed.

CPU/native IPC qualification, without SFC or GPU:

```powershell
& tools/ue_wrapper/build_asset_stream.ps1 -Output artifacts/ue-foundation/asset-stream-unique-run
```

Use a fresh output directory. [Contract](../../docs/contracts/UE_SOURCE.md#budgeted-assets-ast1-december7-implementation)
and [qualified results/coverage limits](../../docs/runs/2026-12-07-codex-budgeted-source-assets.md).

Development tooling, not part of the Remix alpha. The application source is
`src/ue_wrapper`; the original `src/ue5_proof` remains the comparison reference.
Use UE **5.8.4 CL 58902052**, the installed MSVC 14.44 toolchain and
Windows SDK 22621. The engine supplies its .NET 10 SDK. Runtime code has no
UnrealEd dependency; editor asset generation lives in `SFCBridgeEditor`.
Build logs record the exact compiler revision; the November 22 GPU checkpoint
uses MSVC 14.44.35230.

Build with `tools/ue_wrapper/build.ps1 -Configuration Development` or
`-Configuration Shipping`. Development tools read the exact `UE_5.8` entry
from `%ProgramData%\Epic\UnrealEngineLauncher\LauncherInstalled.dat` and
check the build above. A newer engine or add-on cannot substitute for it.
Run `tools/ue_wrapper/resolve_engine.ps1` to print the selected root.
`-Engine` can select an identically pinned installation. Inspector builds
and editor previews accept `SFC_INSPECT_ENGINE` pointing to that root.
Include `tools/ue_wrapper/engine_location.py` with standalone inspector tools.
The offline surface probe's explicit `--engine` still takes the inner
`Engine` directory. Packaged gameplay does not require the discovery files.
`-SkipEditor` is for an already-current editor/content build. Full repeated
content generation is supported. A build receipt records exact source hashes,
engine, configuration and local parent; source changes during a build fail
qualification. No game copy or original game file is changed.

Packages are under `artifacts/ue-foundation/<configuration>/package/Windows`.
Pass `-SFCScene=<absolute checked scene.json>` to the packaged executable.
The existing proof inputs remain valid. To prepare another saved packet, run
`prepare.py <replay-directory> <read-only-game-root>
<new-artifacts/ue-foundation/inputs-directory>`. This reuses the independent
inspector and verifies original images once. It writes only source inputs,
not a copy of the game or the previous proof project.

Normal inspection is untimed, with no image/receipt capture. Exit, Escape and
ordinary Windows close are available. Required loading/structural checks run
with assertions disabled. This is not a live-game launch or a UE mod release.

## Explicit qualification

Use the repository's Windows Python with Pillow/NumPy:

```text
python tools/ue_wrapper/qualify.py <package-exe> <scene.json> <new-output-directory>
```

The tool resolves the actual runtime process (including Shipping), bounds each
process to 120 seconds, checks source identity, constructed arrays and original
pixel references, and retains bounded output. `--shared` constructs two explicitly
distinct diagnostic owners sharing one mesh. `--procedural` selects the compact
comparison path. `--frame N` selects a recorded pose. `--reject` expects an
explicit admission rejection and no success receipt. `--close` checks normal
Windows close with diagnostics off. Python callers can additionally request
`world_restart=True` or `close_normally(..., escape=True)` for lifecycle tests.
Test receipt flags describe work actually performed, not assertions compiled out.

The packaged app's `-SFCDiagnostics -SFCOutput=<directory> -SFCExit` enables one
readback/comparison receipt. `-SFCWorldRestart` additionally recreates the world
once and proves the session asset is reused. `-SFCShadowCheck` is a synthetic
512-square paired lit-receiver fixture. It does not claim the captured SFC camera
or light state: its purpose is actual ray-traced-shadow capability. The normal
source camera and source units remain unchanged outside that fixture.

The standalone math fixture is `tests/ue_world_math_tests.cpp`; compile with a
Visual Studio developer environment (`cl /EHsc /std:c++20 /I src/rendering/ue`) for x86 and x64.
It directly tests the production adapter's matrix header without an UE device.

Current UE scene lengths use the sponsor's complete FCA as305m: one native unit
maps to1918.5137730147753cm. Source arrays/identity remain native; the UE adapter
converts lengths and private v4 raw centimeter depth returns to native projection
depth in the receiver. Update both endpoint binaries together. Use
qualify_metric_scale.py for actual packaged reference/depth checks and the
existing appearance CMD for untimed gameplay calibration.

See [qualification record](../../docs/runs/2026-11-18-codex-ue-worldspace-foundation.md)
and the [gated implementation plan](../../openspec/changes/ue-native-insertion/tasks.md).
GPU sharing, live source receipt and in-game insertion remain separate gates.

## Read-only copied-game checkout

After `run_source_session.py` passes read-only preflight, use an Administrator
CMD window:

```cmd
cmd.exe /d /c call "C:\Project\SFC Modernization\SFC-Modernize Engine\tools\ue_wrapper\start_source_session.cmd"
```

This development command uses the existing verified copy and transactional
startup/recovery parent. Enter the usual F-CA skirmish. SFC keeps drawing every
ship; a separate UE window shows original base textures and the recovered camera.
Move, turn, pan/zoom, switch away and return, then exit SFC normally. Exit/Escape
in UE also ends inspection. No UE image is inserted into SFC in this check.
The prepared workflow is bounded to five minutes, with no image/trace recording;
required definitions/images are working files. Existing evidence plus UE evidence
and the 544 MiB reservation must fit 20 GB. No new game copy is created.

Preflight is `python tools/ue_wrapper/run_source_session.py` without `--execute`.
The explicit end-to-end replay is `qualify_source_service.py EXE SCENE OUTPUT`;
passive cancellation/parent death/relaunch are `qualify_source_lifetime.py EXE OUTPUT`.
Both are standalone tools and never launch SFC.

## Additive native checkout — default off

After run_additive_session.py passes preflight without --execute, use the
existing Administrator CMD window:

```cmd
cmd.exe /d /c call "C:\Project\SFC Modernization\SFC-Modernize Engine\tools\ue_wrapper\start_additive_session.cmd"
```

Use the usual unique F-CA skirmish. The original stays visible, and UE inserts
one extra base-textured player with a fixed native-world X offset of
-15.897722721099854. Move/turn, pan/zoom, switch cameras, expose shields and
briefly pause. Exit SFC normally at the two-beep cue after 90 seconds of source
activity. The existing prepared-workflow ceiling is 285 seconds. No new game
copy is made. This is not the public Remix alpha or a replacement checkout.

The parent reuses transactional startup/recovery, exact native target/frame
admission and ExtraFrame synchronization. Gate records are bounded to 8MiB;
no continuous screenshots are recorded. Required asset definitions/images are
working files. Originals remain enabled, and no source image/UV is rewritten.
Known limitations: unique configured player fixture, base materials only,
no UE weapon lights/damage/break feature-parity claim. Intact-ship multi-ship gameplay is qualified; full feature parity remains separate.

Standalone qualification tools: qualify_live_output.py verifies actual fresh
source assets/registry and independently sampled pixels; --native-insertion
also draws native depth-tested effects/text in its explicit GPU fixture.
qualify_native_gate.py exercises the actual native Receiver Acquire/Commit with
packaged UE, while tests/ue_native_gate_fixture.cpp supplies synthetic source
cadence and native targets. Neither launches SFC. The generated qualification
hashes are required by the additive development launcher and never enter normal
shipping gameplay. See the [run record](../../docs/runs/2026-11-23-codex-ue-additive-insertion.md).

## One-player replacement checkout — default off

Read-only preflight: python tools/ue_wrapper/run_replacement_session.py.
Gameplay command from Administrator CMD:

```cmd
cmd.exe /d /c call "C:\Project\SFC Modernization\SFC-Modernize Engine\tools\ue_wrapper\start_replacement_session.cmd"
```

Use the usual unique F-CA. One player stays at its original position; other
ships remain native. Check camera/zoom/movement, shields and pause text, then
exit normally at the cue. Existing 90-second cue, 285-second workflow and
recording/resource limits apply. Originals draw whenever no matching commit
is available. This proof uses base materials and is not the public Remix alpha.
qualify_native_gate.py --replacement adds phased motion/camera checks;
--disconnect intentionally terminates only its standalone owned receiver.
qualify_native_modes.py tests conflicting startup policy/offset rejection.

### Retained player lifetime checkout

Replacement accepts same-owner revisions or a new unique configured player
after positive retirement/recycled-slot evidence. Visibility does not reselect.
Use the existing command above; return to menus/start another short unique
F-CA skirmish within its bounded workflow, then exit normally/relaunch once.

qualify_native_gate.py --replacement --lifetimes provides three source bindings
across two epochs with shared captured geometry/images. It never launches SFC
or replaces real mission verification. Source-backed activation now uses
(owner_epoch<<32)|revision: rebuild UE and receiver together.

## Multi-ship additive checkout - default off

Read-only preflight: python tools/ue_wrapper/run_cohort_additive_session.py.
The new start_cohort_additive_session.cmd reuses the verified copied game,
90-second tactical cue and285-second prepared ceiling. Supported UE ships share
one camera at the existing world-X diagnostic offset; all original meshes and
native effects stay enabled. Current package/cohort receipt checks are required.
Mixed/shared models, camera movement and a late shuttle/fighter need sponsor
observation before zero-offset multi-ship replacement is accepted.

This is development proof with base materials, not the public Remix alpha.
See docs/runs/2026-12-06-codex-ue-first-output-readiness.md for current qualification
and intermittent startup limitation. Do not confuse synthetic full-set loading
with frame output age.

### Live additive admission diagnosis

The December6 first gameplay rendered the UE preview but not SFC copies. The
same cohort additive command now enables bounded native admission counters and
UE Shipping readiness metadata. Use the same two ships, wait briefly after UE
shows both, then exit SFC normally; early exit is supported. This is diagnostic
observation, not a behavioral fix or clean performance run. Normal services and
the public alpha leave these probes off. Read the latest HANDOFF before checkout.

### Background preparation qualification

`test_preparation.ps1` builds/runs the focused parent and actual UE NullRHI
scheduler/file tests; `-SkipBuild` reuses a built editor module. No SFC or GPU.
Normal source services enable background preparation themselves, including the
standalone qualification path. Four bounded transfer jobs plus one definition
writer keep file/decoding work off live polling; UE loads up to four distinct
contents with public Async/TFuture. Object/resource creation stays game-thread
owned. Temporary job memory and pure-Python GIL limits are documented in the
December6 background-preparation run record. Optional diagnostic summaries
separate worker preparation from game-thread admission, not full GPU duration.

## Multi-ship replacement checkout — default off

Read-only preflight: `python tools/ue_wrapper/run_cohort_replacement_session.py`.
Gameplay command:

```cmd
cmd.exe /d /c call "C:\Project\SFC Modernization\SFC-Modernize Engine\tools\ue_wrapper\start_cohort_replacement_session.cmd"
```

Uses zero offset, exact completed cohort membership and commit-qualified original
mesh suppression. Other/unready meshes and effects remain native. Start with two
ships, then six mixed/shared models; exercise camera/menu/UI, shields/pause text
and a late shuttle/fighter. Same90-second tactical cue/285-second total bound.
Early normal exit is supported. Existing player-only and additive launchers remain.
Requires standalone cohort replacement receipt; normal service does not enable
checkout-only admission/readiness diagnostics. This development checkout enables
those bounded counters; no continuous images or normal-play policy changes.

## Development Unreal MCP

Use [the connection procedure](../../docs/UE_MCP.md).
start_development_mcp.cmd enables only the required editor toolsets via launch
arguments and reads the saved calibration. Existing captured-ship PIE and native
automation tools are available over loopback; normal gameplay/packages unchanged.

## UE break-model checkout (December10)

```cmd
cmd.exe /d /c call "C:\Project\SFC Modernization\SFC-Modernize Engine\tools\ue_wrapper\start_break_session.cmd"
```

Use two friendly F-CAs plus an opponent; destroy each F-CA, watch moving pieces,
change camera and expose shields/pause text. Current saved calibration, weapon
lights and damage remain; no original assets changed.90s tactical diagnostic
window, normal early exit, existing285s preparation ceiling. This is not untimed
calibration. The dedicated launcher enables existing native break hooks/decoder;
normal untimed calibration now also enables the accepted source/decoder without
diagnostic recording. Dedicated break lifecycle log2MiB,
no screenshots; unavailable pieces keep native drawing. See
[run/limitations](../../docs/runs/2026-12-10-codex-ue-break-lifecycle.md).

## Large-fleet performance checkout

```cmd
cmd.exe /d /c call "C:\Project\SFC Modernization\SFC-Modernize Engine\tools\ue_wrapper\start_performance_session.cmd"
```

Opt-in90s tactical checkout using current saved calibration and supported ship
replacement, lights, damage and break pieces. Isolated1Hz system/CPU/RAM and
NVIDIA GPU/VRAM/power/temperature sensor helper plus existing native timing and
fallback records; no screenshots. Logs in this run's performance folder, at most
8MiB sensor samples plus small summary; failures/limits stop only the monitor.
Whole-GPU readings include background apps. Normal untimed calibration unchanged.
[Metrics, limits and interpretation](../../docs/DIAGNOSTICS.md#large-fleet-performance-checkout--opt-in-december11).

### Closing out Unreal experiments

The temporal AA audit and vendor upscaler probe automatically clean their shared precompiled headers after the capture command exits. For other standalone experiments, run the cleanup after saving results and closing the experimental editor. From the repository root, run `tools/ue_wrapper/clear_experiment_pch.ps1 -ExperimentProject <path-to-experiment-uproject>` to preview the cleanup. Add `-Apply` to the same invocation in the experiment's teardown step once the evidence and packaged build are retained. The command removes shared precompiled headers from the selected project's build intermediates. Run it only when there are no builds in progress. The next build of that experiment will regenerate the headers.

### Development storage

Run `python -B tools/remix_runtime/evidence_budget.py` from the repo using the documented Windows Python to inspect both limits. Development recording checks the full **50 GiB** artifacts tree and the existing **20 GB** evidence subset. The full-tree inventory includes caches, builds, private data, and unrecognized folders. It counts logical file sizes and skips directory links. The checks run at preflight, never per frame. External archives and separate projects are outside this budget. These are admission checks, not an OS quota.

For a new offline producer call `experiment_storage.preflight(reserve_bytes)` before writing. Use temporary directories for scratch output. Keep required captures through the last consumer. The temporal scorer and the input probe's successful `--verify` now call `experiment_storage.retire` for their known cases. That step compresses frame-64.bin through frame-79.bin into a local frames.zip, verifies every member and removes only redundant raw frames. Repeat analysis reads the archive locally. Failed analysis, incomplete sets, existing archives and other cases never trigger removal. Keep new experiment names out of the retirement allowlist until their last consumer can read archived data. Old external archives are indexed in the [December 29 record](../../docs/runs/2026-12-29-artifact-retirement.md).
