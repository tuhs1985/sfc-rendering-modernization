# Repository map

[Exclusive tactical rendering](runs/2027-01-02-exclusive-split.md) lives in `tools/ue_wrapper/exclusive/`. The private observer uses `contact_origins.py`, `contact_native.h`, `contact_world.h`, `world_presence.h`, `world_commands.py` and `review_contact.py`. The independent replay uses `world_split.py` for submission boundaries, `world_costs.py` and `world_zoom.py` for [matched GPU checks](runs/2027-01-02-exclusive-delivery.md), `world_delivery.py` for the camera and original paint interval, and `world_repair.py` for the [fixed Hydran control](runs/2027-01-02-exclusive-delivery.md#recorded-repair-with-a-controlled-camera). Local proofs stay in `artifacts/ue-exclusive/`. No player or inspector dependency.

[Gameplay MCP](../tools/ue_wrapper/gameplay_mcp/README.md) owns the separate development replay client, supervised observation adapter and isolated tests in `tools/ue_wrapper/gameplay_mcp/`. Its private outputs live under `artifacts/ue-gameplay-mcp/`. It is excluded from player staging and independent of the art inspector and Unreal Editor tools. The [candidate checker](../tools/ue_wrapper/gameplay_mcp/review_work_source.py) runs only after an independent native review and never registers a source.

Development Unreal MCP launch/client live only in tools/ue_wrapper/development_mcp.py
and start_development_mcp.cmd. No normal-play import or permanent plugin enable;
[procedure](UE_MCP.md). Local capture/connection receipts stay under artifacts.


UE appearance controls: application metadata/profile validation live in
`src/rendering/ue/appearance-controls.json` and `appearance_profile.py`; native
material/light/capture application lives in the UE plugin's SFCAppearance.*.
The shared launcher form and preparation commands live under `tools/ue_wrapper/`.
The player uses the compiled form, `src/launcher/ue_player.py` and
`src/session/ue_play.py`. The [player allowlist](../tools/release/ue_modules.json)
selects preparation dependencies. Staging and qualification stay on the
development machine. Preserve saved profiles during cleanup.
[Launch/settings guide](UE_APPEARANCE.md) · [Private player](UE_PLAYER.md).

Budgeted source preparation: `src/assets/asset_budget.py` owns immutable settings
and Python decoder scratch reservations; `src/transport/asset_stream.py` owns
chunk assembly; `tools/scene_bridge/asset_stream.h` defines the negotiated native
descriptor capability. Startup native storage is `m1_budget_mesh.h`; the existing
source service/UE adapter receive those budgets. Development qualification lives
in `tools/ue_wrapper/build_asset_stream.ps1` and `qualify_asset_stream.py`, not the
shipped Remix coordinator. The profile remains in the existing settings directory.

Start with [contributing](../CONTRIBUTING.md). This map describes current
locations; the [migration roadmap](REPOSITORY_MIGRATION.md) proposes later work.
Classification is not permission to move or delete files.

[The connected OP observer](runs/2027-01-02-exclusive-contact-recovery.md) and its closed replay live in `tools/ue_wrapper/exclusive/`. Private builds, fixtures and receipts use `artifacts/ue-exclusive/operations/source/contact-002/` for v73. The original v72 files stay in `contact/` for replay. A requested native observation uses the normal test-copy evidence directory. No fixture, client or run data belongs in Git.

[Exclusive UE world replay](runs/2027-01-02-exclusive-world.md) uses the same development directory, `tests/ue_exclusive_world.cpp` and private stage `artifacts/ue-exclusive/world/`. The current combined observer and receipts live under `artifacts/ue-exclusive/operations/source/contact-003/`. Keep source records, raw command samples, generated definitions, settings and images local.

## Git baseline — November 9, 2026

The foundation branch is `codex/organize-repository-foundation`, created on the
sponsor's instruction from `fe17b8dc49c9682ede22e2f3b25b36a010f4502e`. At creation,
a live `git ls-remote --symref origin HEAD refs/heads/master` check confirmed
GitHub's default branch was `master` at that same commit. This is a dated remote
observation, not a promise about future remote state.

| Reference | Observed state / treatment |
| --- | --- |
| `origin/master` | Existing integration line; live remote verified at `fe17b8d` |
| `codex/organize-repository-foundation` | Current short-lived work branch at that baseline; no upstream configured yet |
| `codex/github-sanitized` | Previous local work branch at the same checkpoint, tracking `origin/master` |
| Local `master` | Older divergent history at `f0751b5`; do not merge, reset, delete or publish automatically |
| Index at branch creation | Empty; no staged changes |
| Other working files | Untracked `.codex-attachments/` and `windows-memory-audit.md`; unrelated and excluded from the reviewed commits |

The source history was already sanitized for publication. Preserve that lineage;
an old branch or folder is not automatically a valid merge source. Remote changes,
commits and release publication require their own authorization.

## Project workspace outside this repository

The sponsor clarified that organization must account for the SFC-related folders
our work also created under `C:\Project`, not just tracked files in this repository.
The Git checkout is only one part of the development workspace. These are separate
directories; switching Git branches does not switch or roll them back.

Observed November 9, 2026; purposes are corroborated by current context, directory
markers and historical records. This is a role inventory, not a full content,
size, redundancy or deletion audit.

| Location under `C:\Project` | Role / current evidence | Organization treatment |
| --- | --- | --- |
| `SFC-Modernize Engine` | Active source Git repository and ignored local artifacts; `git worktree list` reports this sole worktree | Authoritative development checkout; current branch is documented above |
| `SFC-Alpha-Checkout` | Retired November 15 after the merged candidate superseded it | Saves, settings and unique retained files are in `artifacts/workspace-cleanup-20261115/retired-alpha-checkout`. The current packaged checkout is `artifacts/alpha/candidate/game` |
| `SFC-Remix-Return-Test` | Separate development game copy selected by `runtime_context.development`; no `.git` marker | Keep distinct from both accepted installation and alpha checkout; paths and transactional graphics recovery depend on its role |
| `SFC-Modernize-Publish` | Retired November 15 after verifying its only ref, `74dece9`, is in current history and its worktree was clean | Use the main project repository for publication |
| `SFC-Modernize Engine Backups` | Offline bundles/ZIPs, including pre-sanitization history and the independent `20261026-appearance-r3.zip` settings backup | Local recovery/privacy boundary. Preserve known useful rollback/settings evidence; never publish or merge the old history merely because it is a backup |
| `RemixJobs` | Historical captured-geometry/texture ingestion and preview jobs referenced by old run records and Toolkit tools | Preserve provenance and accepted comparison inputs. Contains local asset-derived material, not alpha or Git payload; older jobs are not automatically obsolete |
| `RTXRemix-Standalone` | Legacy Toolkit vendor download and `rollback-20261024-115425` records | Separate vendor/archive area, not the pinned game-renderer dependency directory. Old full portable rollback ZIP was explicitly deleted in the recorded cleanup; remaining manifests alone are not a restorable installation |

The retired `C:\Project\RTXRemix` extracted Toolkit root is absent on this check.
The managed Toolkit and per-user NVIDIA preferences are separate from this
parent-folder inventory; they are not cleanup targets here. Other unrelated
projects under `C:\Project` are outside SFC scope.

Before consolidating these directories, identify active consumers/hardcoded paths,
unique source or settings, pending recovery and retained provenance. Classify each
as active source, test deployment, archive, vendor input or verified redundant
output. A separate clone needs its own Git/content review. A game copy needs
normal-exit/recovery verification. A backup needs a proven replacement before
removal. Do not treat the parent folder as a single repository, copy it into a
release ZIP, or delete outside directories as part of ordinary branch cleanup.

Sources: [runtime context](../tools/remix_runtime/runtime_context.py),
[private alpha contract](releases/PORTABLE_ALPHA.md),
[publication decision](decisions/2026-10-18-private-github-publication.md),
[Toolkit installation comparison](reconnaissance/2026-10-24-remix-install-comparison.md)
and the dated cleanup entries retained in [the handoff](HANDOFF.md).

Reviewed checkpoints already pushed before this phase:

- `49373fd`: portable-alpha baseline and production-cleanup audit.
- `35fda1b`: explicit production dependencies and profiling-independent startup;
  [CPU/GPU evidence and sponsor confirmation](runs/2026-11-09-codex-production-module-separation.md).
- `fe17b8d`: OpenSpec setup and the scoped foundation proposal/design/tasks.

This foundation's documentation is the next separate commit boundary when
requested. Shared handoff/status edits need focused review; unrelated local
notes and attachments must not be swept in by a blanket staging command.

## Tracked-tree inventory

At `fe17b8d`, `git ls-files` reports **1,623 tracked files**, including hidden
workflow files. Counts exclude ignored artifacts, installed packages and
untracked working files; they are not the alpha's dependency counts or disk size.

| Tracked root | Files | Responsibility |
| --- | ---: | --- |
| `.agents/` | 7 | Six generated OpenSpec skills and tool-selection metadata; development only |
| `.gitattributes` | 1 | Git file/line-ending policy |
| `.gitignore` | 1 | Local/generated/proprietary exclusion rules |
| `AGENTS.md` | 1 | Standing agent/contributor instructions |
| `LICENSE` | 1 | MIT for project-authored material; separate third-party terms remain |
| `README.md` | 1 | Public project introduction and navigation |
| `artifacts/` | 1 | Only its policy README is tracked; generated contents are ignored |
| `docs/` | 821 | Current guidance, requirements, decisions and dated evidence |
| `openspec/` | 8 | Project workflow configuration, initial change and placeholders |
| `src/` | 1 at foundation | Now owns the first migrated component: portable launcher; see the relocation note below |
| `tests/` | 209 | Python/native tests, test documentation and legally trackable fixtures |
| `tools/` | 571 | Mixed production sources, shared interfaces, diagnostics and build tools |

Intentional new files in this phase are `CONTRIBUTING.md`, this map and
`REPOSITORY_MIGRATION.md`. They are current guidance, not product inputs. Updated
guidance/task files remain in their existing categories. New files outside these
rules need explicit classification; do not silently classify them as disposable.

## Classification rules — apply in order

1. **Shipping status comes from manifests.** The
   [production Python allowlist](../tools/release/runtime_modules.json) selects
   62 modules. Native role mappings and required default
   profiles come from [release staging](../tools/release/stage_preflight_fixture.py)
   and the installed immutable manifest. Staging is a private fixture, not an
   approved release builder. Vendor closure remains separately qualified.
2. **Build inputs are not all shipped files.** Runtime `.cpp`, `.h` and `.def`
   files remain production/shared source even when only their compiled output
   ships. Classify them through their component's build and include graph.
3. **Tests and diagnostic entry points are development work.** `tests/`,
   standalone fixtures, probe/analysis/qualification runners and build scripts
   are not runtime dependencies merely because they sit beside runtime modules.
   A listed allowlist member overrides a filename such as `analyze_*`.
4. **Mixed helpers remain mixed.** A retained module with inactive diagnostic
   methods is not fully production-minimal. Follow its consumers before proposing
   removal or relocation; folder-level classifications do not settle this.
5. **Guidance/planning and evidence have different jobs.** Use the contributor
   [ownership table](../CONTRIBUTING.md#documentation-responsibilities).
   `docs/runs/`, `docs/reconnaissance/`, milestone records and decisions preserve
   dated evidence. A decision can still govern a current interface; its age does
   not revoke it. Check its scoped authority and the latest handoff.
6. **Generated or proprietary inputs stay local.** The
   [ignore policy](../.gitignore) and [artifact policy](../artifacts/README.md)
   cover game assets, runtime downloads, compiled products, captures and caches.
   Curated versioned text/JSON evidence already under `docs/` is an intentional
   exception to bulk-capture exclusion. Audit its content before publication;
   extension or location alone does not establish redistribution rights.

## Production islands inside `tools/`

The first physical migration on November 9 moved the five portable-launcher
inputs to `src/launcher`. Build tools stay in `tools/release`. New packages use
`code/src/launcher`; existing packages retain their paired old launcher/layout.
Historical run records still name their original paths. The root counts above
are the foundation inventory, not a fresh count after this move. See the
[separation record](runs/2026-11-09-codex-release-tooling-separation.md).

The following session migration moves `run_return_game.py`, `session_exit.py`
and `run_report.py` implementations to `src/session/coordinator.py`,
`exit_monitor.py` and `reports.py`. Old tool paths retain development-only
forwarders; installed bootstrap imports the new modules directly. The subsequent
diagnostic separation moves optional modes and analysis into
`tools/session_diagnostics/modes.py`. Normal play no longer selects those branches
or imports the broad-capture analyzer. Shared launch, graphics restoration and
mapping lifetime remain in the application, inherited by development modes.
See the [original session record](runs/2026-11-09-codex-session-coordinator-separation.md)
and [diagnostic boundary](runs/2026-11-09-codex-session-diagnostic-separation.md).

Shared path context, manifest validation, process checks, runtime file helpers,
protected preferences and interrupted recovery now live in `src/runtime`.
Application entry points use them directly; old tool imports/restore CLI retain
unshipped forwarders. See the
[runtime support record](runs/2026-11-10-codex-runtime-support-separation.md).

Asset task graph, geometry/image/material preparation and associated caches now
have application ownership under `src/assets`. Capture review, old preview/capture
consumption and test comparisons stay in `tools/asset_diagnostics`; compatibility
entry files remain unshipped. The neutral mesh decoder is separate from transport.
See [the asset record](runs/2026-11-10-codex-asset-preparation-separation.md).

Scene receipt, shared channels, catalog acknowledgements, texture-buffer leases,
startup tickets and the worker lifecycle now live in `src/transport`. Asset
content identity belongs to `src/assets`. Renderer startup, process orchestration
and backend pin selection live in `src/rendering`. Historical calibration,
detailed renderer reports and runtime acquisition stay in development tools.
Legacy developer import paths forward to the application implementations.
See the [transport and renderer record](runs/2026-11-10-codex-transport-renderer-separation.md).

These Python counts come directly from the current allowlist, not a new manifest:

| Area | Listed Python modules | Production responsibility / important exception |
| --- | ---: | --- |
| `tools/remix_runtime/` | 19 | Appearance controls, native gate and other qualified application helpers alongside unshipped development tools |
| `tools/d3d9_proof/` | 2 | Live light binding and Remix coordinate conversion |
| `tools/remix_ingest/` | 1 | Shared camera conversion |
| `tools/scene_bridge/` | 0 | Legacy asset-preparation forwarders plus neutral protocol/tests; no files from this area ship |
| `src/launcher/` | 2 | `bootstrap.py` and `session_recording.py`; native entry source and CMD wrappers share this application boundary |
| `src/session/` | 5 | Normal coordinator, verified game-exit monitor, bounded report state, graphics transaction and component qualification; shared application lifetime is inherited by diagnostics |
| `src/runtime/` | 6 | Path context, package manifest validation, process inventory, runtime file helpers, protected preferences and interrupted graphics recovery |
| `src/assets/` | 11 | Neutral mesh decoding, content identity, geometry/image/material preparation, task/working caches, damage/break decoding and material publication |
| `src/transport/` | 10 | Scene receipt, shared channels and catalog, buffer leases, startup tickets, owner rebind, light transfer and worker shutdown |
| `src/rendering/` | 5 | Renderer startup, backend verification, process lifecycle and prepared-scene submission |
| `tools/asset_diagnostics/` | 0 | Capture/preview review, streaming experiments and explicit test comparisons; never normal-play imports |
| `tools/session_diagnostics/` | 0 | Optional capture/test/tuning orchestration and analysis; developer CLI dispatch only, not installed |
| `tools/renderer_diagnostics/` | 0 | Detailed renderer evidence and audit parsing |
| `tools/release/` | 0 | Build/packaging tools, allowlist, qualification and release-document inputs only |
| `tools/m1_component/` | 1 | `analyze_live_camera.py` is retained despite its analysis name; this area also owns native observation sources |

Native components have distinct lifetimes. Current source/build anchors:

| Component / role | Source and build anchor |
| --- | --- |
| Player-facing Windows launcher | [launcher.cpp](../src/launcher/launcher.cpp), [build_launcher.py](../tools/release/build_launcher.py) |
| Verified game launch, legacy observation host, return add-on | [return_launcher.cpp](../tools/remix_runtime/return_launcher.cpp), [return_host.cpp](../tools/remix_runtime/return_host.cpp), [return_addon.cpp](../tools/remix_runtime/return_addon.cpp); [build_return_probe.ps1](../tools/remix_runtime/build_return_probe.ps1) also builds fixtures/tests |
| Native startup gate and semantic observer | [m1_component.cpp](../tools/m1_component/m1_component.cpp); [build_m1_component.ps1](../tools/m1_component/build_m1_component.ps1) and [build_light_discovery.ps1](../tools/m1_component/build_light_discovery.ps1) use different defines/exports |
| Observation controller | [m1_controller.cpp](../tools/m1_component/m1_controller.cpp), [build_m1_controller.ps1](../tools/m1_component/build_m1_controller.ps1) |
| D3D9/Remix renderer | [d3d9_direct_host.cpp](../tools/d3d9_proof/d3d9_direct_host.cpp), [build_candidate_runtime.ps1](../tools/d3d9_proof/build_candidate_runtime.ps1) |
| GPU output receiver | [output_receiver.cpp](../tools/d3d9_proof/output_receiver.cpp), [build_receiver.ps1](../tools/d3d9_proof/build_receiver.ps1) |
| Owned-process lifetime guard | [bounded_job.cpp](../tools/remix_ingest/bounded_job.cpp), [build_remix_job.ps1](../tools/remix_ingest/build_remix_job.ps1) |
| Native geometry checksum helper | [mesh_checksum.cpp](../tools/d3d9_proof/mesh_checksum.cpp), [build_mesh_checksum.ps1](../tools/d3d9_proof/build_mesh_checksum.ps1) |

`tools/native_insertion/` owns shared gate/cohort contracts and tests used by
native components; it is not an extra interchangeable renderer. Header ownership
and conditional compilation remain mixed and need a component-specific review
before moves. Qualified artifacts and their hashes, not a similarly named build
script, determine which binary is accepted. Some scripts still use workstation
paths or legacy runtime locations; this map is not a clean-machine build recipe.

## Development areas and historical context

- `tools/break_probe`, `damage_probe`, `early_model_probe`, `effect_probe`,
  `m0_probe` and `render_survey`: isolated discovery/capture and their fixtures.
- `tools/recon`: inspection/publication-audit helpers, some reused by build-time
  inventory; retain dependencies before classifying individual helpers as unused.
- `tools/remix_api_proof`: separate API experiment; not the current ordinary-D3D9
  geometry path.
- `tools/native_foreground`: parked shield/effect replay investigations. Current
  native insertion lets later native effects draw normally; do not restart replay
  just because its code remains.
- Mixed runtime areas above also contain builds, fixtures, former exporters and
  investigations. Consult [diagnostics](DIAGNOSTICS.md),
  [packaged-tools audit](releases/PACKAGED_TOOLS_AUDIT.md) and
  [payload audit](releases/PROJECT_PAYLOAD_AUDIT.md) for their dated findings.

The eight release documents, ten decisions, 48 M1 records, seven M0 records,
340 reconnaissance files and 401 run files are dated inventories at this
checkpoint. The governing requirements have two tracked files. Current top-level
docs are HANDOFF, STATUS, DIAGNOSTICS, OBSIDIAN and OPENSPEC; this phase adds the
map and roadmap. Counts do not establish obsolete content or deletion scope.

## Local-only material and open classification limits

`Game Assets/`, `References/`, bulk `artifacts/`, SDK/runtime downloads, compiled
binaries, captures, game-saved preferences and private settings are not source
publication inputs. The public ZIP uses its reviewed recipe and notices, not a
recursive copy of this workspace. Repository ignore rules and package inclusion
rules are separate controls; neither replaces a content/licensing review.

The existing untracked attachments and memory audit remain untouched. Their
presence does not authorize adding them, deleting them or silently changing
ignore rules. Classification of every inactive method/shared native include,
full clean-machine vendor closure and each future destination directory remains
open. They are follow-up work, not claims made by this map.

## UE adapter addition — November 18

`src/ue_wrapper` owns the experimental UE application and its SFCBridge
runtime/editor modules. `src/ue5_proof` stays as the earlier comparator.
`src/rendering/ue` owns the neutral-reader facade, one-time UE definition
publisher, explicit read-only source service and backend-specific GPU
export/normalization. The read-only native
scene view/channel live in `src/transport` and reuse the existing writer's
canonical capacity header; they are not a standalone stable SDK.
`tools/ue_wrapper` owns development-only preparation, builds, qualification and
the read-only copied-game observation entry point;
none of it enters the Remix alpha. Generated content, build caches, source
images and packages remain ignored local files. See the
[foundation qualification](runs/2026-11-18-codex-ue-worldspace-foundation.md)
and [renderer interface control document](D3D9_INTERFACE_CONTROL.md).

### UE native return increment — November 23

Read-only native target receipt belongs to src/transport/source_target_view.h.
UE source identity and native-pool admission/writer belong to src/rendering/ue.
The private SFCGameOutput component and owner capture helper belong to the UE
runtime plugin. They are compiled but not yet connected to live inspection.
Standalone game-pool, native consumer and additive recorder fixtures remain in
tests and tools/ue_wrapper; their readback, completion-event pacing and synthetic
source fields are diagnostic only. See the current handoff for qualification.


### Frozen evidence maintenance

tools/asset_diagnostics/share_evidence.py owns explicit offline inventory and
sharing of immutable completed-test images. Its reviewed manifests and ledgers
stay in ignored artifacts. tests/test_share_evidence.py exercises actual file
boundaries. Neither tool nor test belongs to the alpha runtime or normal session
imports. Maintenance planning is separate from the UE insertion change.

## UE additive preparation — November 23

The opt-in retained-scene/output service belongs to src/rendering/ue and the
runtime plugin. Source/target wire readers remain in src/transport. Existing
native insertion/compositor components keep their current ownership; the new
native pixel-layout version is described in docs/contracts/UE_OUTPUT.md.
Development launch/orchestration, qualification hashes and GPU fixtures remain
in tools/ue_wrapper and tests. None is added to the public Remix alpha package.
See docs/runs/2026-11-23-codex-ue-additive-insertion.md for the verified boundary.

## Engineering role briefs

[AGENT_WORKFLOW](AGENT_WORKFLOW.md) owns the coordination procedure and
assignment/result format. The three project-owned briefs under .agents/roles/
are separate from generated OpenSpec skills and excluded from the alpha.
They are dispatch instructions, not runtime modules or permanent processes.

UE material derivatives are prepared by src/rendering/ue/roughness_preparation.py
using the shared src/assets/roughness_maps.py pixel function. Definitions/material
binding stay backend-owned; neutral source identity excludes these generated files.


## UE live appearance ownership

Application wire: src/rendering/ue/ue_appearance_live.h; UE consumer: SFCAppearanceLive.cpp. Development WinForms producer: tools/ue_wrapper/appearance_live.cs. Standalone qualification: qualify_live_appearance.py and tests/ue_appearance_live_tests.cpp. Contract: docs/contracts/UE_APPEARANCE_LIVE.md.

Development-only tools/ue_wrapper/run_calibration_session.py owns untimed calibration policy; shared application source/runtime/rendering remains unchanged. tests/test_ue_calibration_session.py covers its controller/CMD/cleanup boundaries.

Development-only tools/ue_wrapper/qualify_ray_shadows.py owns bounded live shadow pixel checks; native appearance runtime keeps the real per-light/capture controls. No new shipped coordinator or renderer-neutral interface module.

Development tools qualify_shadow_detail.py and qualify_shadow_bias_live.py own explicit bias/geometry diagnostics. The runtime field/application remain in existing appearance code; probe code in SFCInspectionMode is dual-flag gated, with no normal-path data collection.

UE metric convention: src/rendering/ue/ue_scene_units.h owns the fixed FCA
conversion used by UE geometry/transforms and its output receiver. Original source
records stay native. tools/ue_wrapper/qualify_metric_scale.py owns offline actual
metric mesh/pixel/depth qualification; --metric-culling on the existing shadow
tool checks the mapped ray-participation window. None is a shipped diagnostic.


Development tools/ue_wrapper/qualify_zoom_shadows.py owns bounded saved-camera
fade reproduction and production-profile comparison. Existing appearance runtime
owns the native field/setter; qualify_ray_shadows.py --fade-radius owns live pixel
roundtrip. No shipped diagnostic or neutral source module added.


- `tools/ue_wrapper/qualify_illumination.py`: development-only retained original-map
  emission preparation/pixel/live/optional-resource qualification. Runtime owns
  the publisher, material bindings and appearance controls in application source.

- `tools/ue_wrapper/{build_bloom_probe.ps1,bloom_return_probe.h,qualify_bloom_return.py}`:
  development-only GPU/native-composition diagnosis. Compile-time worker probe
  excluded from normal receiver; no new runtime or public return interface.

- `tools/ue_wrapper/{glow_candidate_probe.h,qualify_glow_candidate.py}`: development-only rejected glow semantics fixture; no normal-play imports. `build_bloom_probe.ps1 -Candidate` builds its isolated receiver.

- `tools/ue_wrapper/qualify_indirect.py`: development-only native GI/reflection and live restoration qualification; not imported by normal play. Shared catalog/profile owns the optional production controls; UE capture interprets them.

- `tools/ue_wrapper/qualify_lighting_stability.py` and private `SFCLightingStabilityCheck.cpp`: opt-in stationary GPU/history regression, not normal capture instrumentation. Production numeric-view ownership is in `SFCWorldSubsystem`.

- `tools/ue_wrapper/qualify_emissive_spill.py`: development-only frozen-profile mapped-light/receiving-hull analysis; excluded from normal play.

`tools/ue_wrapper/qualify_final_gather.py` is development-only: stationary native
quality/noise/GPU comparison and live control/restore qualification; not shipped
or imported by normal gameplay. Application fields/validation live under
src/rendering/ue and UE runtime application source.

`SFCBridgeDiagnostics` under the UE plugin is development instrumentation,
LoadingPhaseNone:private pinned Renderer history readback behind its public
probe interface. Normal runtime includes only the interface; no automatic load.
`tools/ue_wrapper/qualify_lumen_history.py` and focused decoder tests own offline
analysis/isolated trials, never imported by normal play.

### Original transient-light consumers

`src/transport/effect_light_source.py` and `source_effect_light_view.h` are neutral
application transport readers; `light_transport.initialize_native` bootstraps
source-only banks. UE component ownership lives in SFCWeaponLights.cpp, with
optional controls in appearance-controls.json. `tools/ue_wrapper/qualify_weapon_lights.py`
and tests/test_source_effect_lights.py + source_effect_light_view_tests.cpp are
explicit development qualification, not shipped per-frame observation workers.

### Damage/repair ownership

Neutral source: src/transport/source_damage.py and source_damage_view.h; original
resource inventory/manifest: src/assets/damage_resources.py. SourceReader and the
existing definition publisher carry optional damage state/UVs. UE owns public
image decoding, cached texture admission, per-owner MIDs and opaque surface
layering in SFCDamagePreparation, SFCSessionDamage and SFCWorldDamage.
Development-only: tools/ue_wrapper/run_damage_session.py/start_damage_session.cmd,
qualify_damage.py, --damage-check in the existing native qualifier, and focused
source/UE tests. No test orchestration is imported by normal source services.

Optional editor inspection plugin: src/ue_wrapper/Plugins/SFCEditorTools contains
Epic MCP damage-level and temporary orbit controls. Disabled-default/EditorOnly;
no normal application import or SDK payload. See docs/UE_MCP.md.

### Development fleet performance observation

`tools/ue_wrapper/run_performance_session.py`, start_performance_session.cmd and
performance_monitor.py are optional development orchestration/sensor consumers.
They reuse existing source/native frame diagnostics. No normal application import,
shipped alpha dependency, graphics callback or wire change. Tests live in
tests/test_ue_performance_monitor.py; actual sensor/lifetime evidence stays generated
under artifacts/ue-foundation/performance-monitor-20261211.
