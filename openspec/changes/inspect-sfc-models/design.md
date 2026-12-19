## Context

Start at 30e40c0. The December 10 orbit preview uses SFCEditorTools and a staged scene. SourceReader consumes captured packets. Those paths do not prove disk MOD material associations. The other worktrees own active damage fitting and artwork respectively.

## Goals / Non-Goals

Provide a read-only, offline viewer artists can start independently. Preserve texture orientation and a consistent camera across comparisons. Keep authoring, runtime replacement, game installation and renderer settings outside this tool.

## Decisions

1. Separate disk decoding from presentation. Verify the geometry subset in tools/ue_wrapper/damage_identity.py on the damage branch against the Blender reader before bringing reusable code and tests into this branch. Verify material names, texture paths, corner order, normals, UV seams, winding and scale against a retained reference. Never guess illumination from a second slot. Report unresolved associations.
2. Use a double-clickable development entry point with an optional model path. Support Open and drag/drop. Frame model bounds, provide orbit, pan, wheel zoom and reset. Evaluate the existing UE 5.8 preview first for material fidelity. Keep an inexpensive inspection mode distinct if editor startup would impede iteration. No SFC or MCP session required for routine inspection.
3. Allow explicit model and optional artwork manifest inputs from another tool using ordinary local files. Resolve assets relative to the designated roots, validate paths and dimensions, never execute content. Preserve original bindings in memory. Reload only changed resources on request, keep the last usable view on failure and discard overrides on close.
4. Coordinate with author-progressive-damage-stamps via a versioned manifest and test fixture. Its proposed three 1024-square sheets with sixteen cells are examples. Do not hardcode that grid. Preview aligned albedo/alpha, illumination, roughness, tangent normals and height separately. Show unsupported shading explicitly. Verify rotation, mirrored basis, alpha edges and repair before claiming lit parity. Use original artwork without a custom pack. Do not depend on another worktree at runtime.

## Risks / Trade-offs

Missing materials, flipped UVs, stale previews and inaccurate shading can mislead artists. Compare asymmetric images on multiple hulls and distinguish channel display from UE shading. Bound temporary resource lifetime to the viewer and keep scratch output under ignored inspector storage. Verify cleanup after normal exit and interrupted reload. No routine tracking, captures in Git, writes to game or profile folders, or shipped dependencies.

## Migration Plan

Develop independently. Exercise with local fixtures, then invite a visual review. Removal consists of removing inspector-owned output only. Keep active damage selection and the art project untouched.

## Open Questions

Which disk material records are authoritative across mod variants? Measure UE cold startup and texture reload before choosing a permanent presentation host.

### Inspector presentation
Use the Tus Staryards LCARS palette and signage around the existing viewport. Preserve the preview lighting, material controls, keyboard commands and source artwork.

### Art integration decision, December 14

Read the local progressive manifest and optional relief sidecar from author-progressive-damage-stamps directly. A separate static adapter handles the Scuffs review index without fabricating intermediate stages. Follow the [inspector contract](../../../tools/model_inspector/README.md). Use authored widths and the calibrated FCA conversion independent of resolution. Keep hull tint selectable and independent of damage emission. Provide local projected placement for inspection only. Verify source channels against standalone UE sampling separately from the WPF viewer.

### Standalone UE review

Render a snapshot from an explicit model, camera and read-only profile using an inspector-owned scratch definition and the local UE 5.8 wrapper. Keep the interactive view available. Avoid active game channels and persistent profile changes. Use material and geometric tests to identify gaps before claiming equivalence. Verify the base path before adding damage. Distinguish tangent shading, relief and curved mapping from approximate preview channels. Surface unavailable features and keep an existing view on failure.

The [inspector guide](../../../tools/model_inspector/README.md) defines the implementation boundary. The existing packaged adapter has no damage normal input. For artwork build an isolated development project with stamp UV tangents, a linear normal map, selected tier and emission independent of hull diffuse tint. Generate a local connected chart using exact shared edges, leaving unmatched shells separate. Height remains a reference. Each request returns a still bound to its session and model identity. The original interactive preview is preserved.

## Mainline reintegration checklist

Transfer owner is `automate-library-damage-layouts` on `codex/damage-texture-followup`. Before archiving the inspector, carry each open item into that change or record its disposition with evidence. These follow-ups do not block inspector review 4.6. The [UE snapshot evidence](../../../docs/runs/2026-12-14-model-inspector.md) establishes preview behavior only. Tasks 3B.1 and 3B.2 already cover the initial card and metre-based placement proof.

- [ ] **Separate illumination.** Compare the inspector material in `tools/model_inspector/build_preview.py` with gameplay's `BuildBridgeCommandlet.cpp`, which combines emission before hull tint. Apply hull colour modulation to hull light alone, then add masked authored damage emission. Preserve independent damage strength and shared output controls. Verify blue FCA nacelles and orange ruptures together with tint on and off, heat at zero and after repair. Compare original SFC maps against the accepted baseline.
- [ ] **Revisit the inspector when the add-on loader lands.** Verify [model-to-pack lookup](#inspector-material-pack-lookup) against the same packs used in gameplay.
- [ ] **Plan hull map storage.** Carry the [UE add-on storage convention](#ue-add-on-material-storage) into the mod loader and inspector before persistent map preparation ships.
- [ ] **Transfer the material contract.** Check [pack.json and optional relief.json](../../../tools/model_inspector/README.md) against the production atlas. Keep straight alpha, opaque black and aligned tier channels. Apply coverage once. Compare authored linear roughness against a flat control and retain generated roughness where absent. Preserve intact hull shading. Keep the inspector's scuff index private to the tool.
- [ ] **Check normal orientation.** Use DirectX normals in the stamp's tangent frame. Check handedness, rotation and mirroring under grazing light, including a flat or missing map. A changed pixel count proves response only. Keep height as an authoring reference without displacement.
- [ ] **Check size and wrapping.** Preserve physical width in metres across 256 and 1024 pixel versions, rectangular stamps and rotations using the shared UE scale. Compare the inspector's shared-edge charts with the existing curved packer at the FCA rim, pylons and overlapping nacelles. Retain the packer and its gap protection. Check thin hulls, coverage, stretch and preparation cost.
- [ ] **Protect startup and fallback (4.3, 5.1-5.2).** Keep preparation opt-in under wrapper storage. Publish the base ship before lookup. Exercise disabled, missing, invalid and delayed data without stalling other ships. Verify ordinary damage fallback, stable layouts across cameras, repair, fragments and mission changes. Compare first-ship and fleet timings.
- [ ] **Qualify before merge (5.3-5.5).** Record standalone GPU comparisons, clean-package inspection and copied-game results separately. Exclude WPF, preview builders, local art paths, captures, private profiles and game assets from the runtime. Verify unchanged preferences and protected files. Keep any persistent live inspector connection a separate development feature.

## Persistent inspector preview

One inspector-owned worker retains one offscreen UE process. Send the latest camera without rebuilding assets. Stage changed model, profile or artwork in isolated generations, acknowledge after render readiness and retire old files. Closing the viewer or worker ends only this preview. Keep snapshots available.

The CPU fallback displays BGRA pixels from a single session-local shared slot over the hit-testable fast viewport. The camera includes a rotating up vector to support continuous pitch. Model changes swap definitions in the same process. CPU readback is confined to this development tool.

## GPU preview

Reuse the SFC D3D12 shared BGRA allocation, RHI copy and ready fence. Send colour alone. Import on the matching D3D11 adapter and expose an opaque D3D9Ex surface through WPF D3DImage. Never overwrite an in-flight slot. Keep the existing readback path selectable for fallback and measurement. Measure camera freshness separately from repeated frames. Keep the entire adapter inside the inspector project.

Three export slots use a per-process texture epoch and a shared D3D12 ready fence. The importer picks the latest completed frame. It releases skipped completed slots immediately and holds the selected one until the D3D11 event query succeeds. A pair of local surfaces and D3D9 completion queries protects the final opaque WPF copy. A slot shortage drops a frame. A failed import requests the CPU fallback in the same session.

The current scene definition and profile still require a generation acknowledgement. Only camera-only changes bypass disk. The worker overwrites one pending pose with a monotonically increasing sequence for the acknowledged generation. UE ignores wrong generations and obsolete poses. The benchmark samples the accepted pose at WPF delivery and compares actual initial image pixels across transports.

## UE add-on material storage

December 15 planning decision. Keep UE material additions inside the removable UE add-on. Leave SFC model and texture folders untouched. The paths below are proposed relative to that root. No runtime loader change is implied by this note.

- `Mods/<pack>/Materials/<model>/` holds deliberately supplied maps, including generated maps an artist explicitly adopts. A pack manifest associates a model-relative path, material slot and expected source identity with each channel. Never resolve a generic texture filename globally. Keep these files read-only during play and cache cleanup.
- `Data/Cache/Materials/Roughness/` holds disposable generated hull maps. Reuse by decoded source hash, dimensions, effective generator settings and algorithm version. A changed source or recipe invalidates that derivative. Cache deletion must be safe. Exclude local caches from mod ZIPs.
- Resolve each enabled channel independently. Prefer a compatible authored hull roughness map, then an enabled generated derivative, then the profile scalar. If a compatible map is unavailable, allow the ship to render while preparing it. Respect explicit user disables. A missing or mismatched map affects only its own material.
- The inspector and game should share resolution logic. Preserve damage-card roughness as an independent masked layer. Hull roughness is linear data and remains distinct from specular strength. Verify two hulls with identically named source files, source replacement, mod removal and cache clearing.

### Inspector material pack lookup

Deferred until the UE add-on convention is implemented. Open or drop a normal SFC model such as `Assets/Models/fca/FCA.MOD`. Derive the model path relative to the game’s Models directory and look for matching manifests in the associated UE add-on’s `Mods/` directory. For a loose model or a separate development tree, allow the artist to locate the add-on root explicitly. Use the gameplay resolver to check model identity, material slots and source textures. Never guess from a filename alone.

One proposed control is a **Material pack** dropdown beside the model selection with **Original SFC** and compatible packs. Reuse the active gameplay selection when available. Otherwise offer the sole match automatically or let the artist choose among multiple matches. If none match, keep the original ship usable. Show the source of each map and explain rejected matches. Switching packs or models clears prior pack bindings and refreshes both live and still previews without writing preferences, game assets or pack files.

Check duplicate model filenames, moved installations, partial packs, multiple matches, switching back to originals and agreement with gameplay on each resolved channel.

## Local artist automation

Use a stdio MCP adapter and one visible WPF subprocess per client, launched on explicit request. Exchange typed commands on inherited pipes only. Limit file inputs to the copied model library and local review and art roots. Keep two labelled captures in process memory. Return images and state to the caller. No network listener, preferences writes or access to a pre-existing window.

## Native polygon decoding

Walk the declared MOD0 record count and validate each POLY length before decoding its corners. Expand a first-corner fan once in the shared reader so all consumers see the same ordered triangle stream. Retain repeated indices for correspondence. Preserve raw file identity separately from triangle equality. No changes to the game bridge or Blender export.

## Packed corners

Read the unsigned vertex and piece halfwords separately. Use the global vertex array and require a consistent piece within each polygon. Retain the piece per emitted triangle, using an empty tuple for unpartitioned geometry. Preserve existing zero-piece hashes and distinguish different partitions during exact correspondence. Static previews draw all pieces in source coordinates. No breakup simulation or runtime protocol change.
