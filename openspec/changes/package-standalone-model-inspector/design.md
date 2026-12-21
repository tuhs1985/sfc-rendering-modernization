# Design

## Context

The separate installation is a workstation deployment. The launcher can build a missing WPF viewer and defaults to Codex Python. Model.cs and Live.cs start scripts through environment variables. inspector_mcp.py assumes sibling libraries and a second viewer output. prepared_atlas.py imports selection code from a fixed checkout. UE.cs locates a development calibration profile. ue_preview.py can use a shipping wrapper for some stills, but live_preview.py and artwork rendering rely on the staged editor project. The small staged DLLs and assets alone cannot replace the editor.

Keep the [project deliverables](../../../docs/requirements/README.md), [private inspection protocol](../../../docs/D3D9_INTERFACE_CONTROL.md#standalone-inspector-only) and [existing viewer behavior](../../../tools/model_inspector/README.md) as boundaries. The inspector is a separate application outside the game alpha.

## Goals / Non-Goals

**Goals**

A user extracts a folder, opens SFCInspector.exe and drops a MOD onto it. A client can use the same installation for automated review. The full configuration runs the inspector's own cooked UE preview offline.

**Non-Goals**

No single-file requirement, privileged installer, background service, game discovery scan, automatic update, game launch, engine integration change or new editing features.

## Decisions

### 1. Build one application with a separable renderer

Publish the existing WPF application self-contained for win-x64, untrimmed initially. Keep the viewer and a small console entry point for MCP beside a private runtime directory and a manifest. Use one viewer build for direct use and the current art-session mode. Resolve executables from the installed location. Avoid first-run compilation, global environment overrides and extracting executable code on every start.

Bundle a pinned private Python runtime, Pillow, NumPy, required native libraries and an explicit list of application modules. Use isolated module loading with no user site, working-directory imports or package installation. Keep the original Python readers to preserve the verified decoder and stamp behavior. Rewriting these helpers in C# would need separate parity evidence. Verify the chosen supported runtime versions and redistribution terms at build time. Do not copy the Codex environment into the product.

Build Lite from an allowlist of shared viewer and MCP files. Build Full from those same files plus the matching renderer in a versioned subdirectory. Present Full as the default download and Lite as the smaller alternative. Each ZIP works independently. Verify the app, workers, GPU DLL, private protocol, cooked material and renderer versions together in Full.

### 2. Measure both editions

Planning estimates in MiB (2²⁰ bytes), December 19. The compressed column sums per-file zlib level 6 results. It approximates a ZIP and excludes installer overhead.

| Local comparison input | Compressed | On disk |
| --- | ---: | ---: |
| .NET 8.0.14 core and Windows Desktop shared runtimes | 66.4 | 159.6 |
| Python 3.12 runtime and standard library subset | 14.1 | 38.2 |
| Pillow, NumPy and NumPy native libraries | 17.5 | 48.9 |
| Existing UE Windows shipping package excluding PDBs | 145.9 | 225.9 |

These are proxy inputs. The shared .NET directories differ from a self-contained publish. The UE package is a game-wrapper build, without qualification as the inspector renderer. Its 151 MiB symbol file stays in private build storage. Budget roughly **100–115 MiB download / 250–280 MiB installed** for the base and **245–300 MiB / 475–550 MiB** for the combined app. Measure actual archive, installed footprint, first-run shader cache and update peak separately. User models, prepared atlas data and captures are additional. No size is a release guarantee.

### 3. Make paths explicit and keep inputs immutable

Use a versioned per-user settings file under LocalAppData, with atomic replacement and a last-good copy. Store independent paths for approved model and art libraries, appearance profiles, prepared damage data and output. Start with a built-in neutral profile and no inferred workstation roots. A desktop file selection permits that open only. It never grants MCP access. Resolve texture names beside the model under existing containment rules. Keep caches, session directories and logs outside both the installation and assets. Save PNGs only on request. A moved library prompts for repair and leaves other settings intact.

Expose a console MCP executable that speaks the existing stdio protocol, with logs on stderr. Keep all 13 tools, camera conventions and per-client state. Report capability availability through additive state fields. Validate canonical paths including drive, traversal, links and nested references. Refuse capture targets supplied by the client. Keep discovery idle and close only the client's worker tree. Provide a sample client configuration. Leave the active art client untouched until explicit migration.

### 4. Prove the cooked UE path early

First build a private feasibility candidate using the existing inspector staging process and a cooked Win64 target. Verify the inspection mode, generated SourceLit graph, GPU export and live control code survive cooking without editor-only modules. Test a textured MOD, a manual stamp and a resident atlas through the packaged executable. A stock shipping still is insufficient evidence. If a shared target, material or protocol change is needed, document the concrete dependency and coordinate with the engine owner before changing it. Exclude Unreal Editor, development tools and build intermediates.

Reuse the sequenced scene and pose transport, matching session and source checks, GPU sharing and existing CPU transfer fallback. CPU transfer still requires a working renderer. If the renderer itself fails, return to the fast viewport with the requested state preserved and a clear diagnostic. Reject stale captures. Bind each worker to its owner and session, bound shutdown waits and recover only owned temporary files. Measure cold start, memory, orbit responsiveness and warm stage latency against the [development baseline](../../../docs/runs/2026-12-16-inspector-gpu-stages.md) on the same hardware.

### 5. Consume prepared data without a checkout

Package only the trusted selection and validation dependencies. Parameterize the model root, selection library, profile and companion data. Read the existing manifest and planes as data, never import executable helpers from a selected directory. Retain relative model identity, LOD, family, variant, scale, geometry, source digest, layout, profile and sheet checks. Recheck selection identity before display. Missing or mismatched data must leave manual mode usable. If current formats require a producer-side export, agree the format with the engine owner first. No regeneration or writes to the selected library.

### 6. Use one inspection state for the UI and MCP

Start each session in Textured with imported normals. Preserve manual and atlas state separately from display choices. Model changes refresh ID availability. Reuse the existing light angle and camera. Never rewrite appearance profiles. Keep legend text in the UI and capture metadata, outside clean PNGs.

Add one MCP tool, `set_inspection`, bringing discovery to 14 tools. Accept a nonempty partial update. Validate the entire request before applying it. Omitted fields retain their values. Proposed example:

```json
{"mode":"clay_wireframe","shading":"faceted","clay_colour":"#B8B8B8","roughness":0.65,"light_degrees":45,"show_damage":true}
```

| Field | Contract |
| --- | --- |
| mode | textured, clay, clay_wireframe, normals, material_id, break_pieces |
| shading | imported or faceted for clay and normal views |
| clay_colour | sRGB #RRGGBB, initially #B8B8B8 |
| roughness | finite 0 to 1, matte 0.95 or satin 0.65 |
| light_degrees | integer −180 to 180, shared with set_lighting |
| show_damage | boolean, initially false on clay, independent of normal Textured behavior |
| lighting | studio by default or profile |
| studio_angle, sky_strength, preset, softness | independent environment rotation, skylight intensity, matte or satin material and spotlight softness |
| sky_contrast, shadow_depth | 0 to 1, initially 0 for uniform sky and 0.8 for local occlusion |
| spotlight, spot_angle, spot_elevation, spot_strength, ground_shadow | optional UE studio spotlight, azimuth, elevation, intensity and independent receiver below the hull |
| ambient_occlusion, contact_shadows | independent booleans, initially off, UE clay only when supported |

Return the effective inspection state, supported controls by backend, ID legend and revision via get_state and the update result. Include the applied state in capture_render metadata and freeze it per compare_variants slot. Use existing atlas_control for stages and place_damage for manual changes. Track the applied revision with session, generation and sequence through fast, live and still paths. Wait for the requested revision or fail on supersession, error or timeout. Preserve existing clients and path restrictions. Coordinate any shared renderer or channel changes before implementation and update the interface control document with the actual change.

### 7. Render the same geometry in both editions

Carry the reader's per-triangle piece IDs through the material adapter and viewer packet before regrouping triangles. Preserve source slot and face order for picking. Treat empty piece metadata as unpartitioned. Derive stable ID colours from original numeric IDs, resolve collisions deterministically and show IDs in a legend. Keep ID and normal colours independent of lighting and damage. Avoid inferring pieces from materials or connected components.

Use original corner normals for imported shading and a normalized source-space cross product per triangle for faceted shading before backend winding conversion. Preserve seams and positions. Map model-space unit XYZ to RGB via (n + 1) / 2, with a distinct invalid-normal indicator. Keep zero-area triangles in correspondence but skip unsafe normal calculation and edge drawing. Draw depth-tested triangle edges including fan diagonals, excluding hidden lines. Cache derived geometry on demand and release it on model replacement.

Use a neutral clay base and suppress hull maps before applying optional damage. Implement a documented specular approximation for fast roughness. Full uses the real UE material and lighting, with separate AO and contact shadow capability checks. Reuse manual stamps, atlas sampling and damage channels. Avoid scene reloads for material-only switches. Compare equivalent inputs across desktop, MCP and UE and record differences from gameplay where applicable. Inspector diagnostics do not change gameplay shading.

### 8. Branch and review plan

Track the standalone plan and packaging work on `codex/standalone-model-inspector`. Keep clay, its MCP support, tests and documentation together on a separate `codex/inspector-clay` branch from the reviewed baseline containing the required interfaces. Use a draft PR for each branch when publication is authorized. If stacked, target the dependency first and retarget to master after it merges. Record base and head revisions, dependency order, PR links, review outcomes and merge commits. Recheck the combined tree before release. Keep unrelated engine and artwork edits out of both branches.

## Risks / Trade-offs

- Shipping a private runtime increases disk use and requires dependency servicing. Record versions, licenses and hashes. Verify supported prerequisites, including native dependencies, on a clean offline PC.
- UE cooking and distribution eligibility are unproven. Keep builds private until the renderer works without the editor and distribution and notices have been reviewed.
- Version skew can produce incorrect frames. Disable only the incompatible capability and show expected and detected versions.
- Existing artwork sessions must stay usable. Extract candidates side by side, verify the manifest and settings migration on a copy, then test rollback by launching the prior version. Never overwrite the known-good deployment during qualification.

## Open Questions

Confirm the supported Windows and GPU matrix, release audience and signing method. Decide whether to offer an installer only after the portable candidate is measured.
