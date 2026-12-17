# SFC Rendering Modernization

An independent rendering-modernization project for **Starfleet Command: Orion Pirates**, developed against the Community Edition **2.5.6.4** executable.

SFC still runs the simulation, missions, campaigns, controls and original tactical UI. Our integration recovers scene data, renders supported ships in a separate renderer, and returns matching colour and depth to the game before its later shields, effects and text are drawn.

**Updated December 11, 2026.** The supported UE ship integration is now merged into `master`. **Active RTX Remix development has been retired; ongoing renderer development is focused on the UE wrapper.** The existing Remix alpha remains available as a historical experimental release and does not include the UE wrapper.

## Start here

| What you want | Where to go |
| --- | --- |
| Try the released Remix alpha | [Download v0.1.0-alpha.1](https://github.com/tuhs1985/sfc-rendering-modernization/releases/tag/v0.1.0-alpha.1) and read the [requirements and instructions](docs/releases/v0.1.0-alpha.1.md) |
| Understand the current UE development build | [UE appearance and launch tool](docs/UE_APPEARANCE.md), [integration record](docs/runs/2026-12-11-codex-integration-merge.md) and [current handoff](docs/HANDOFF.md) |
| Build another renderer consumer | [Interface control document](docs/D3D9_INTERFACE_CONTROL.md) and [neutral source contract](docs/contracts/UE_SOURCE.md) |
| Contribute or resume development | [Contributing](CONTRIBUTING.md), [repository map](docs/REPOSITORY_MAP.md), [status](docs/STATUS.md) and [requirements](docs/requirements/README.md) |

## Retired Remix development and existing alpha

Remix integration work established much of the capture and native-return foundation reused by UE. **Further Remix development is retired.** Its source, documentation, demonstrations and existing release are retained for reference.

**v0.1.0-alpha.1 remains available as a GitHub prerelease ZIP.** It includes supported ship replacement, weapon lights, reversible damage textures and supported break models. ExtraFrame synchronization is standard and normal play is untimed.

1. Make a separate copy of your supported SFC installation. The game is not included.
2. Download `SFCRemix-v0.1.0-alpha.1.zip` from the [release assets](https://github.com/tuhs1985/sfc-rendering-modernization/releases/tag/v0.1.0-alpha.1). GitHub's automatic source archives are not the playable package.
3. Extract beside `StarFleetOP.exe`, then double-click **SFCRemix-Launch.cmd**.
4. Approve elevation when requested and review any proposed reversible graphics-file setup in that copy. Exit SFC normally and let cleanup finish.

The package bundles its application runtimes. Testers do not need to install Python, Toolkit, Unreal Engine or build tools. It adds a launcher and `SFCRemix/` directory; no driver installation or system-wide graphics-setting changes are performed.

| Requirement | Released alpha baseline |
| --- | --- |
| Game | Supported Community Edition 2.5.6.4 executable; other revisions are unsupported |
| OS | 64-bit Windows; Windows 11 is the successfully tested OS |
| GPU / driver | Compatible NVIDIA RTX hardware and **driver 616.92 or newer**, required by the pinned Remix 1.6.1 runtime |
| Graphics path | Qualified hardware D3D11 / 8x multisampling profile, with SFC and Remix on the same GPU; setup checks the game copy |
| Tested machine | RTX 4070 Ti 12 GB, i7-13700KF, 32 GB RAM, driver 621.01 |

**Successful gameplay testing is limited to the author's machine.** The listed machine is the tested configuration, not a requirement for that exact CPU or GPU. Other-PC compatibility and universal model coverage are not established.

Normal alpha play defaults to diagnostic recording off. Optional troubleshooting, settings, working-cache storage, restoration and known limitations are explained in the [release notes](docs/releases/v0.1.0-alpha.1.md). Allow working/cache space in addition to the roughly 1 GB extracted package. Native sizes up to 1920x1080 have qualified coverage; native 1440p/4K and supersampling are not qualified by this release.

## Current development: UE ship integration

The UE wrapper is a working development path using **UE 5.8.4**, not a downloadable UE mod package. It uses the same recovered source data and native insertion foundation, with a separate UE renderer adapter. It does not submit UE geometry through Remix's D3D9 adapter.

Current verified capabilities include:

- **Multi-ship replacement:** fresh supported geometry and original textures, independent owner instances, shared assets, late arrivals and carrier/fighter scenes.
- **Persistent tracking:** simulation-derived transforms continue independently of camera visibility. Camera transitions do not require reconstructing a living ship's geometry.
- **Native scene integration:** matching colour, physical depth and owner coverage return before native shields, effects and pause text. Unready or unsupported owners retain native drawing.
- **Appearance controls:** a Windows configure-and-launch tool with live lighting and material adjustments, calibrated ship scale, ray-traced shadows, roughness-map controls and original illumination maps. Controls identify which changes require relaunch.
- **Game-driven weapon lights:** qualified source positions, colours and activation drive UE lights; artistic radius, intensity and attenuation controls remain separate from original source data.
- **Damage and repair:** original damage layers follow reversible SFC state, with adjustable transparency feathering, transition duration, damage illumination and independent damage roughness.
- [How damage stamps, hull atlases and progression work](docs/DAMAGE_ATLAS.md) covers the UE custom artwork path, stock fallback and future editing workflow.
- **Destruction:** supported original `_brk.mod` pieces retain their own motion and retirement while sharing cached geometry. The simultaneous F-CA checkout verified two parents, eight fragments, four shared piece models and heavy damage on every piece.
- **Normal untimed play:** the appearance launcher enables accepted damage and break pieces, keeps diagnostic recording off and preserves saved settings. Performance and capture launchers are separate opt-in tools.

Cloak has a sponsor functional compatibility pass. That observation does not establish a complete UE cloak-material implementation or identify the exact native-versus-UE contribution.

See the [closeout evidence matrix](docs/runs/2026-12-11-codex-ship-closeout.md), [normal-launch verification](docs/runs/2026-12-11-codex-normal-break-activation.md) and [appearance reference](docs/UE_APPEARANCE.md) for scope and qualification details.

## How it fits together

```text
Original SFC simulation and rendering data
                 |
     x86 in-process capture hooks
                 |
  Renderer-neutral retained scene + shared-memory transport
                 |
         +-------+-------+
         |               |
   D3D9 adapter      UE renderer adapter
         |               |
     RTX Remix       Unreal Engine
         |               |
         +-------+-------+
                 |
  Matching GPU colour / depth / owner-coverage output
                 |
  Game-side receiver and native insertion adapter
                 |
  SFC continues drawing shields, effects and tactical UI
```

The source layer preserves meaningful geometry, original image associations, camera/projection, owner identity, transforms and qualified light/damage/fragment state. It does not depend on exporting ships to OBJ. Renderer-specific coordinate corrections, materials and unit conversions belong in the adapters.

The existing return adapter is a project ReShade add-on working with the wrapped native graphics targets. ReShade is an integration dependency; it is not recreating the simulation or generating the replacement models. Completed-output identity, GPU completion and resource lifetime govern insertion and original-mesh suppression.

**The two intended deliverables** are a reusable DLL interface with its necessary supporting parts for other developers, and the UE wrapper consuming it. The [published source contracts](docs/D3D9_INTERFACE_CONTROL.md) document current attachment points; they are not yet a stable public SDK.

The original game background, weapon visuals, shields and tactical UI still use their native paths. This is supported ship replacement, not full-scene replacement or a recreated SFC engine.

## Latest validation checkpoint

The December 11 integration merge passed **110 focused UE/alpha tests**, actual native-worker qualification and all three UE launcher preflights. Saved settings were preserved. Offline fixtures, GPU checks and sponsor gameplay observations are recorded separately.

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

In an **already prepared and qualified development workspace**, open the current UE appearance/launch window from the repository root:

```cmd
cmd.exe /d /c call "tools\ue_wrapper\start_appearance_session.cmd"
```

Choose the saved profile and use **Save & Launch**. Normal play is untimed with diagnostic recording off. Close SFC normally for owned-process cleanup and copied-file restoration. Do not bypass failed setup checks or copy experimental DLLs into the original installation.

For historical Remix development reference, see the [native insertion launcher](tools/native_insertion/start_native_multiship_session.ps1) and [Remix configuration reference](tools/remix_runtime/config/README.md). Historical additive/offset and late-composition launchers remain diagnostic comparisons, not the current replacement baseline.

## Important limitations

- Testing does not establish every model, mission, weapon class or hardware configuration. Unsupported or unready owners use the established native fallback; occasional admission gaps and timing misses remain recorded.
- Enhanced fighter formation counts, arbitrary deformation, optional LODs and full background/effect/UI replacement are not universally qualified.
- UE bloom return-path work and remaining emissive-lighting noise/flicker refinement are deferred. UE lighting/reflections only know geometry retained in UE, not all native SFC scenery.
- The native source does not supply every possible lifetime or effect attribute. Missing fields, including the independent fragment visual epoch, remain explicit in the interface contract.
- GPU sharing and native presentation still depend on the qualified wrapper/device path. Renderer-neutral input does not make every return adapter interchangeable automatically.
- No UE alpha ZIP, full-scene replacement, stable public SDK or formal completion of all capability milestones is claimed by the ship-integration merge.

## Videos — earlier RTX Remix tests

[![SFC Rendering Modernization — Live RTX Remix Rendering Test](https://img.youtube.com/vi/NCYvT6ypXLY/hqdefault.jpg)](https://youtu.be/NCYvT6ypXLY)

Click the preview to watch on YouTube. The test shows the original FCA alongside its live Remix-rendered copy, with a 360-degree camera pan to demonstrate the lighting response. This is the additive integration proof, not original-ship replacement.

[![SFC Rendering Modernization — Video 2](https://img.youtube.com/vi/O-hdw14ai0E/hqdefault.jpg)](https://youtu.be/O-hdw14ai0E)

**Video 2:** the next SFC rendering modernization demonstration.

[![SFC Rendering Modernization — RTX Remix Weapon Light Test](https://img.youtube.com/vi/0iGcIH7QHTo/hqdefault.jpg)](https://www.youtube.com/watch?v=0iGcIH7QHTo)

**Weapon light test:** SFC's live weapon-light state drives lights in RTX Remix,
illuminating the replacement ships inside the game. This demonstrates functional
weapon lighting; brightness and source size remain adjustable for further tuning.

These videos document the Remix path and its development history; they are not demonstrations of the current UE build.

## Repository map

| Area | Purpose |
| --- | --- |
| [`src/`](src/) | Application source, asset preparation, transport, renderer adapters and UE wrapper/plugin |
| [`tools/`](tools/) | Development launchers, builds, qualification and capture tools |
| [`tests/`](tests/) | Focused native/Python and boundary regression fixtures |
| [`docs/`](docs/) | Requirements, interface contracts, decisions, evidence summaries and current status |
| [`openspec/`](openspec/) | Scoped requirements/planning and remaining implementation tasks |

Game assets, vendor runtimes, compiled binaries, private settings and bulk captures are excluded from Git. OpenSpec owns scoped planning; the [contributor workflow](docs/OPENSPEC.md) describes implementation and verification practices. New work uses scoped `codex/` branches from GitHub `master`.

This is an unofficial, independent project. Project-authored code is [MIT licensed](LICENSE). Game assets, vendor components and contributed research retain their respective owners' terms; MIT does not relicense those materials.
