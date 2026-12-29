# SFC Rendering Modernization

![Same game. New light. The Enterprise-A spans original SFC gameplay and a UE5 render with ray tracing, PBR, Lumen GI and progressive damage.](docs/images/sfc-rendering-modernization.png)

*Enterprise-A model by WZ · Original SFC gameplay on the left, UE5 Model Inspector render with enhanced contrast on the right.*

**Starfleet Command: Orion Pirates runs the game. Unreal Engine 5.8.4 renders the ships.**

SFC still handles combat, movement, campaigns, controls and the tactical interface. A custom bridge lets Unreal draw supported ships inside the original game. Shields can pass in front of the hull, and the original pause text stays visible over it.

The project targets the **Community Edition 2.5.6.4** executable on Windows. The UE wrapper is a development build. There is no downloadable UE game package yet.

## UE5 demonstrations

| [Hull Damage Projection V1](https://youtu.be/QwPGPaOsknE) | [Live Ship Replacement & Ray-Traced Shadows](https://youtu.be/gKbfzEtwNSs) |
| :---: | :---: |
| [![UE5 Hull Damage Projection V1](https://img.youtube.com/vi/QwPGPaOsknE/hqdefault.jpg)](https://youtu.be/QwPGPaOsknE) | [![Live UE5 Ship Replacement & Ray-Traced Shadows](https://img.youtube.com/vi/gKbfzEtwNSs/hqdefault.jpg)](https://youtu.be/gKbfzEtwNSs) |

## Two project goals

1. **A reusable rendering interface.** An in-process DLL and supporting components recover the scene before it becomes renderer-specific drawing commands. Developers can inspect the [interface control document](docs/D3D9_INTERFACE_CONTROL.md) and [source data contract](docs/contracts/UE_SOURCE.md). The interface is still evolving.
2. **An Unreal Engine wrapper.** A separate UE process consumes that scene and returns rendered ships to SFC. Start with the [appearance and launch guide](docs/UE_APPEARANCE.md) or the [UE development tools](tools/ue_wrapper/README.md).

## How a ship gets back into SFC

1. The bridge captures geometry, texture associations, camera projection, ship identity, movement and available lighting and damage data. Multiple ships can share one model while keeping their own positions and damage states.
2. The UE adapter converts coordinates and materials, then renders the ships. The GPU shares the image, depth and the identity of the ship covering each pixel.
3. A ReShade add-on checks that the output matches the current scene and is ready to use. It inserts accepted ships before SFC draws later effects and text. If an individual replacement is unavailable, SFC draws its original model.

SFC continues to draw the background, shields, weapon visuals and tactical UI. Another engine could consume the same scene data, but would need its own renderer adapter and a compatible way to return the result.

## Tus Staryards model inspector

Open a local `.mod` file with [SFC-Model-Inspector.cmd](SFC-Model-Inspector.cmd) to inspect geometry, materials and textures without starting a battle. The fast viewer works without Unreal. With the UE preview built, artists can place a damage stamp, rotate the lights and compare renders of the same spot on the hull.

The optional local MCP interface lets an art tool or coding agent control a dedicated inspector window. It supports orbit, zoom, pan, stamp placement, live preview and paired captures. See the [inspector setup and controls](tools/model_inspector/README.md) and [GPU preview tests](docs/runs/2026-12-15-inspector-gpu.md).

The inspector can preview pristine, light, medium and heavy stages from a prepared hull atlas. See [how damage placement and repair work](docs/DAMAGE_ATLAS.md) and the [appearance controls](docs/UE_APPEARANCE.md).

## What works in game

- **Multi-ship replacement:** fresh supported geometry and original textures, independent owner instances, shared assets, late arrivals and carrier/fighter scenes.
- **Persistent tracking:** simulation-derived transforms continue independently of camera visibility. Camera transitions do not require reconstructing a living ship's geometry.
- **Native scene integration:** matching colour, physical depth and owner coverage return before native shields, effects and pause text. Unready or unsupported owners retain native drawing.
- **Appearance controls:** a Windows configure-and-launch tool with live lighting and material adjustments, calibrated ship scale, ray-traced shadows, roughness-map controls and original illumination maps. Controls identify which changes require relaunch.
- **Game-driven weapon lights:** qualified source positions, colours and activation drive UE lights; artistic radius, intensity and attenuation controls remain separate from original source data.
- **Damage and repair** follow reversible SFC state. Optional prepared layouts wrap progressive scars over supported hulls. Original artwork remains available. Qualified fragments inherit damage and can flicker their hull lights independently of breach heat.
- **Destruction:** supported original `_brk.mod` pieces retain their own motion and retirement while sharing cached geometry. The simultaneous F-CA checkout verified two parents, eight fragments, four shared piece models and heavy damage on every piece.
- **Normal untimed play:** the appearance launcher enables accepted damage and break pieces, keeps diagnostic recording off and preserves saved settings. Performance and capture launchers are separate opt-in tools.

Cloak has a sponsor functional compatibility pass. That observation does not establish a complete UE cloak-material implementation or identify the exact native-versus-UE contribution.

See the [closeout evidence matrix](docs/runs/2026-12-11-codex-ship-closeout.md), [normal-launch verification](docs/runs/2026-12-11-codex-normal-break-activation.md) and [appearance reference](docs/UE_APPEARANCE.md) for scope and qualification details.

## Fleet test on the development PC

The [December 11 integration merge](docs/runs/2026-12-11-codex-integration-merge.md) passed **110 focused UE/alpha tests**, actual native-worker qualification and all three UE launcher preflights. Saved settings were preserved. Offline fixtures, GPU checks and sponsor gameplay observations are recorded separately.

One larger fleet run processed **34 owner bindings and 16 shared assets**. Across its approximately 98-second active section:

| Measurement | Result |
| --- | ---: |
| Average presentation rate | 58.7 FPS |
| Median / 95th-percentile frame interval | 16.59 / 20.80 ms |
| Whole-system CPU / whole-GPU utilization, average | 21.7% / 69.2% |
| Whole-system RAM / GPU VRAM, peak | 21.87 / 4.81 GiB |
| Requested replacement misses | 5 of 5,771; longest consecutive sequence 2 |

System and GPU totals include background applications. These figures are one measured workload on the development PC, not minimum hardware requirements, a native-only overhead comparison or a performance guarantee. Timing uses game Present callbacks, not physical display scanout. See the [full performance breakdown](docs/runs/2026-12-11-codex-fleet-performance-results.md), including spikes and the separately reported terminal gap.

## Development setup

A Git clone contains source and documentation, not a prepared game or complete runtime installation. Development requires a supported game copy, qualified local graphics dependencies, the project's Windows Python environment and native build tools. UE work additionally uses the pinned UE 5.8.4 installation and prepared package. Existing developer launchers still contain workstation-specific paths; a fresh clone is not a one-command setup.

Start with [CONTRIBUTING.md](CONTRIBUTING.md), the [UE tools and qualification guide](tools/ue_wrapper/README.md) and [diagnostic procedures](docs/DIAGNOSTICS.md). The [handoff](docs/HANDOFF.md) is the authoritative current checkpoint; dated experiments below it may describe superseded behavior.

After changing launcher code or its control schema, run `./tools/ue_wrapper/publish_appearance_window.ps1` from PowerShell at the repository root. This tests and installs the compiled development launcher. [Build and rollback details](docs/runs/2026-12-17-enhancement-readiness.md#developer-build-and-evidence).

In an **already prepared and qualified development workspace**, open the current UE appearance/launch window from the repository root:

```cmd
cmd.exe /d /c call "tools\ue_wrapper\start_appearance_session.cmd"
```

You can also open `artifacts/ue-foundation/appearance-window/SFCUE-Configure.exe` directly. Neither entry point recompiles it. Choose a profile and click **Launch SFC**. Use **Save** or **Save As** to retain edits. [Preparing enhancements and selecting mods](docs/UE_APPEARANCE.md#prepared-damage-library) is optional. Normal play is untimed with diagnostic recording off. Close SFC normally for owned-process cleanup and copied-file restoration. Do not bypass failed setup checks or copy experimental DLLs into the original installation.

## Important limitations

- Testing does not establish every model, mission, weapon class or hardware configuration. Unsupported or unready owners use the established native fallback; occasional admission gaps and timing misses remain recorded.
- Enhanced fighter formation counts, arbitrary deformation, optional LODs and full background/effect/UI replacement are not universally qualified.
- UE bloom return-path work and remaining emissive-lighting noise/flicker refinement are deferred. UE lighting/reflections only know geometry retained in UE, not all native SFC scenery.
- The native source does not supply every possible lifetime or effect attribute. Missing fields, including the independent fragment visual epoch, remain explicit in the interface contract.
- GPU sharing and native presentation still depend on the qualified wrapper/device path. Renderer-neutral input does not make every return adapter interchangeable automatically.
- No UE alpha ZIP, full-scene replacement, stable public SDK or formal completion of all capability milestones is claimed by the ship-integration merge.

## Repository map

See the [repository guide](docs/REPOSITORY_MAP.md), [project status](docs/STATUS.md) and [requirements](docs/requirements/README.md) for ownership and current scope.

| Area | Purpose |
| --- | --- |
| [`src/`](src/) | Application source, asset preparation, transport, renderer adapters and UE wrapper/plugin |
| [`tools/`](tools/) | Development launchers, builds, qualification and capture tools |
| [`tests/`](tests/) | Focused native/Python and boundary regression fixtures |
| [`docs/`](docs/) | Requirements, interface contracts, decisions, evidence summaries and current status |
| [`openspec/`](openspec/) | Scoped requirements/planning and remaining implementation tasks |

Game assets, vendor runtimes, compiled binaries, private settings and bulk captures are excluded from Git. OpenSpec owns scoped planning; the [contributor workflow](docs/OPENSPEC.md) describes implementation and verification practices. New work uses scoped `codex/` branches from GitHub `master`.

This is an unofficial, independent project. Project-authored code is [MIT licensed](LICENSE). Game assets, vendor components and contributed research retain their respective owners' terms; MIT does not relicense those materials.

## Earlier RTX Remix release

Active Remix development has ended. The [Remix archive](docs/REMIX.md) contains the **v0.1.0-alpha.1** download, hardware and driver requirements, installation instructions and demonstration videos. That release uses the earlier Remix renderer and does not include the UE wrapper or model inspector.
