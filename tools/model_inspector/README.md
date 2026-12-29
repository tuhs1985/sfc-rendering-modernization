# Tus Staryards model inspector

Double-click SFC-Model-Inspector.cmd, open a local .mod, then choose Damage → Open artwork. Drag one .mod or artwork JSON at a time. An art tool can pass the model and manifest as two quoted paths to the launcher. No SFC process, editor, server or active game profile is required. The development launcher uses .NET 8 Desktop and the project's Python with Pillow. Set SFC_INSPECT_PYTHON to override Python. Build again after editing source, since the launcher builds only a missing executable.

From the repository root or standalone inspector folder with the local pilot fixtures prepared, run

```powershell
cmd.exe /d /c call "SFC-Model-Inspector.cmd" --pilot
```

The local --pilot shortcut opens the copied FCA and Pilot-02. The existing Pilot-01 benchmarks remain pinned for repeatability.

Shift-left-click places a single stamp. Left drag orbits freely through either pole, right drag pans, wheel zooms and F reframes. Rotate turns clockwise in quarter turns. Mirror reflects horizontally before rotation. Space toggles all originals. Clean removes just the stamp while retaining its location for damage and repair. F5 rereads the active page's inputs. Clear pack retains material edits. Restore all clears both. Nothing is saved into either input folder.

## Artwork input contract

The adapter reads the art project's pack.json v1 directly. Use UTF-8 JSON with version 1, alpha "authored", levels in light, medium, heavy order and a stamps array. Each level has a tier and local color filename. Optional illumination and roughness filenames use the same dimensions. Keep files beside the manifest. Every stamp has a unique id, positive width_m and rect [left, top, width, height] in whole pixels from the top left. Rectangles must fit and cannot overlap. The centre is the anchor. No grid size is assumed. The inspector accepts up to 256 stamps, a 4096 pixel sheet edge and 4,194,304 cropped pixels per tier to bound preview memory.

| Map | Single-frame PNG | Interpretation |
|---|---|---|
| color | RGBA8 | Straight alpha, including opaque black. This is the sole coverage mask. |
| illumination | RGB8 | Independent emission colour. Combined adds this to colour with display clipping. |
| roughness | Gray8 | Linear data. White means rough. |
| normal | RGB8 | DirectX tangent space. Orientation changes transform both pixels and tangent components. |
| height | Gray16 | Linear, neutral 32768. Shown at 8-bit precision. |

Optional sibling relief.json declares normal "DirectX tangent space", height "linear 16-bit, 32768 neutral", roughness "linear" and an ordered levels array with tier, height and normal filenames. Referenced files are required. Omitted maps are labeled unavailable. The reader can check dimensions, rectangles and tier registration. It cannot detect an artist moving a feature within a correctly sized image.

The separate Scuffs index.json layout uses progressive false, explicit alpha, DirectX normals, a linear list containing roughness, height and normal-dx, and cells with id and rect. Sibling PNG stems are color, emissive, roughness, normal-dx and height. This static sheet offers Clean and Applied only.

Each static cell can specify `width_m` as a positive, finite number in metres. For example, `{"id":"scrape","width_m":40.0,"rect":[0,256,256,256]}` previews at 40 m at 1× and 20 m at 0.5× in both fast and UE views. Older static cells that omit the field use a 10 m preview width. An explicit invalid value, including null, fails validation. Progressive stamps still require `width_m`.

The size slider multiplies the original cell width. The 1× button restores it. The conversion follows src/rendering/ue/ue_scene_units.h, 305 metres per 15.897722721099854 source units. Image resolution changes detail only. This is a local planar patch clipped against nearby facing triangles. It can distort, cross nearby surfaces or end at steep edges. It does not simulate curved packing or the game's layout.

Materials → Tint hull lights with diffuse colour starts on for Lit preview. It multiplies RGB by the diffuse colour. Illumination only shows the source light map. Damage illumination remains independent. Roughness, normal and height views display data directly. The local view does not simulate UE material lighting, displacement, temporal effects or light spill.

## Verification

Run Python unittest discovery with pattern test*inspector*.py. The launcher's --check MODEL [PACK] runs a self-closing development check with snapshots in artifacts/inspector/checks. Use the FCA and HCA fixtures for the full visual assertions. check_ue_art.py takes a progressive pilot manifest, trusted AtlasProof project folder and UE 5.8 UnrealEditor-Cmd.exe as positional arguments. It copies the local probe binaries and shaders to temporary inspector storage, runs CardLookupOnly on D3D12 and compares samples. Never use a downloaded art folder as an executable probe. This qualification is separate from selecting artwork in the viewer.

## UE 5.8 snapshots

**Start Live UE** switches the viewport to an offscreen UE 5.8 renderer after startup. **Stop Live UE** returns to the fast view. Keep editing directly in the inspector. Camera movement reuses the model. Stamp, material, profile and viewport size changes can take longer because they refresh the scene. Reopen an edited profile to refresh it. F5 reloads the active art or material inputs. The fast view light angle, tint override and channel filters remain local to that view. UE uses the selected profile. Close the inspector to end the session.

Live requires the staged development build below. Run SFC-Model-Inspector.cmd --check-live MODEL PACK with the FCA and Pilot-01 to exercise GPU updates, a rejected profile, restart and the embedded display. Live UE defaults to GPU sharing. The inspector uses the matching Windows adapter and three fenced colour slots. Unsupported imports fall back to the CPU preview with a reason in the status line. Ordinary inspection saves no frame sequence. The fast viewer works without the GPU adapter. Building the native inspector DLL alongside the .NET viewer uses Visual Studio x64 C++ tools. Rebuild the staged UE project and viewer together after changing the channel.

**UE lights** rotates both profile lights around the hull together in Live UE and Render in UE. Zero uses the captured Run206 starting orientation. The bow points toward SFC −X, the bridge toward +Z. Positive offsets increase source azimuth. Reset returns to zero. Elevation, intensity, spacing, uniform sky light and saved profile values stay fixed. A source pointing straight up or down will look unchanged. Fast view light remains independent.

### Measure orbit performance

Run from the inspector repository root in PowerShell. Close other inspector windows first. Each mode opens the same model, profile and art pack. One test saves two local WPF images and a summary under ignored artifacts/inspector/checks. Use the FCA and Pilot-01 for the image checks.

```powershell
$model = 'C:\Project\SFC Modernization\SFC-Remix-Return-Test\Assets\Models\fca\FCA.MOD'
$pack = 'C:\Project\SFC Modernization\Art\SFC-Damage-Art-Review\Pilot-01\pack.json'
$previous = $env:SFC_INSPECT_TRANSPORT
try {
    foreach ($mode in 'cpu','file','gpu') {
        $env:SFC_INSPECT_TRANSPORT = $mode
        & .\SFC-Model-Inspector.cmd --bench-live $model $pack
        if ($LASTEXITCODE) { throw "Orbit check failed in $mode" }
    }
    python tools/model_inspector/compare_orbits.py
} finally { $env:SFC_INSPECT_TRANSPORT = $previous }
```

CPU uses image readback and file camera updates. File uses GPU sharing with the original camera exchange. GPU also sends camera poses through shared memory. The orbit records eight seconds after 1.5 seconds of motion. Pose age ends at WPF frame submission, before monitor scanout. For a forced transition after the first GPU image, set SFC_INSPECT_TRANSPORT to fail for one --check-live run and restore the variable afterward.

Start the launcher above. Click Profile to select a local appearance JSON. The initial selection is calibration.json if found in the sibling development tree, otherwise Lit defaults. Click Render in UE 5.8. A separate still image opens when the renderer finishes. The fast view remains interactive. Render again to update the still after edits. Use **Save PNG…** or **Ctrl+S** in the snapshot window to choose a destination. The default name includes the model and time. Saving writes the original full-resolution PNG without window controls or a second render. Unreal renders offscreen. Only one snapshot runs per inspector. Allow extra time on a cold shader cache.

The renderer takes the current model, camera, isolated group, map overrides and stamp at click time. It rereads source files, so use F5 after editing artwork and reopen the model if geometry changes. Space requests original materials without a stamp. The local angle, tint checkbox and individual channel filters affect the fast view only. The snapshot uses the profile's lighting, base material, tint, shadow, Lumen and reflection choices. Placement comes from the inspector. Known game placement fields are omitted from a temporary validated profile. All other unknown controls are rejected. The selected file is never rewritten.

Art uses the isolated editor project. It unfolds triangles at exact shared edges from the picked point, computing tangents from stamp coordinates. A blank gutter and clamp prevent repeat outside the stamp. A gap or ambiguous boundary ends the chart. Intersecting shells without common edges are separate. This does not run the game's precomputed joint mapping or simulate destruction. The normal map changes shading only. Height remains a reference. Hull diffuse modulation is separated from damage emission in this preview material, so dark art may glow more than in the current game. Use a Lit profile. Missing normal maps use flat normals, missing emission uses black and missing roughness uses about 0.9.

### Rebuild and verify

Use the repository Python with Pillow and NumPy. Run tools/model_inspector/build_preview.py against UE 5.8.4 CL 58902052. SFC_INSPECT_ENGINE can select the engine directory. This stages an isolated copy of the wrapper and shader extensions in artifacts/inspector/u. The build requires the UE C++ toolchain. Rebuild after wrapper or material edits. Clean hulls may use the existing sibling Shipping package or the direct Win64 executable in SFC_INSPECT_UE. No package or editor is needed for fast viewing.

Run SFC-Model-Inspector.cmd --check-ue MODEL PACK to exercise the result window, invalid-profile handling and cleanup. Run tools/model_inspector/check_ue_preview.py with FCA.MOD, Pilot-01/pack.json and calibration.json to compare lighting, stage changes and companion maps. The probe assumes the reviewed FCA pose and Pilot filenames. Output stays under ignored artifacts/inspector/checks. Do not supply private art or generated UE files to Git.

### Intact preview with breakup profiles

Profiles with optional `emissive_break_enabled` (boolean), `emissive_break_peak` (1–3), `emissive_break_rate` (1–12) and `emissive_break_duration` (0.5–10 s) can be selected normally. These controls affect powered lights on detached pieces only. The intact inspector validates them and omits them in memory for stills and live UE. It preserves the original JSON and rejects unsupported controls.

## Prepared gameplay atlas

Open a copied MOD such as `C:/Project/SFC Modernization/SFC-Remix-Return-Test/Assets/Models/fca/FCA.MOD`. Choose **Damage → Load atlas + live UE**. With multiple prepared layouts, **Next layout** keeps the same stage. MCP accepts `load_atlas(layout=2)` for the second layout. The default is 1. The returned selection uses zero-based variant and reports the requested count as variants. Choose **Pristine**, **Light**, **Medium** or **Heavy** directly. The highlighted button shows the requested stage. Return to manual artwork restores the manual controls and placement. F5 rechecks the current selection and starts at pristine. When live UE is off the fast viewport still shows manual artwork. Use Render in UE for an atlas still.

The workstation adapter reads the trusted development checkout at `C:/Project/SFC Modernization/SFC-Modernize Engine`, including its selection reader, selected profile and v2-library under artifacts/ue-foundation/data/curved-layouts. It requires the matching copied model, LOD 0, family 0, a prepared variant and a custom progressive binding with relief, first-hit schedule and packed sheets. Recheck the gameplay selection and prepare missing data separately if loading fails. No original-art substitution. Reload after changing the selection.

Check the running inspector's `load_atlas` schema for `layout` before requesting a second layout. Older installations expose only the first. The [editor preview](../../docs/UE_MCP.md#damage-inspection-and-orbit) uses original SFC artwork. Its tiers correspond to inspector stages by severity alone.

Live UE uploads the prepared lookup and three artwork tiers when the scene loads. A stage change updates a material parameter and reuses the same mesh and GPU textures. A scar that first appears at Medium uses its light artwork there. The shader samples within the current chart and rotates the relief normal using the packed orientation. Height darkens recessed diffuse detail. Colour and independent emission use sRGB sampling. Alpha, relief and roughness stay linear. Camera and lighting remain independent. Startup, reloading a selection and full-resolution UE stills still require separate preparation. The [earlier filtering comparison](../../docs/runs/2026-12-16-inspector-filtering.md) covers the CPU reference, not the new GPU sampler.

### Matched MCP screenshots

Reconnect existing clients for the two new tools. Send these tool arguments in order. Keep the window size and camera fixed during the three renders.

```text
load_model {"path":"fca/FCA.MOD"}
orbit_camera {"reset":true,"yaw":15,"pitch":35,"zoom":1}
set_lighting {"degrees":0}
load_atlas {}
get_state {}
atlas_control {"action":"seek","stage":1}
capture_render {"backend":"ue","save":true}
atlas_control {"action":"seek","stage":2}
capture_render {"backend":"ue","save":true}
atlas_control {"action":"seek","stage":3}
capture_render {"backend":"ue","save":true}
atlas_control {"action":"manual"}
```

Each capture waits for a fresh UE still with matching session, source hash and resolution. The response includes the PNG, state and generated path under `artifacts/inspector/captures`. No caller-supplied output path. State includes selection identity, scar IDs, zero-based first-hit tiers and stage.

For fast switching, call `set_live {"enabled":true}` after `load_atlas`, then `atlas_control {"action":"seek","stage":2}` and `atlas_control {"action":"wait"}`. Stage is an integer from 0 (Pristine) to 3 (Heavy). The wait checks the displayed generation and request sequence. Actions `previous` and `next` step by one. Playback and time-based seeks have been removed. Reconnect MCP clients to refresh the schema. Stop live UE before a fast manual capture.

Run `python -B tools/model_inspector/check_mcp.py --atlas` from the prepared installation with FCA, Pilot-02 and Progressive-01 selected. This exercises manual placement, the three UE stills, all four live stages in one generation and manual restoration.

## Local MCP for the art project

The Damage Stamp Art worktree has a local .codex/config.toml entry for sfc-inspector. Reopen the trusted project if the tools are missing. Check with `codex mcp get sfc-inspector` there. Keep machine paths local. To reproduce, set [mcp_servers.sfc-inspector] with command pointing to the Python executable above, args containing -B and the absolute path of inspector_mcp.py, and tool_timeout_sec = 180.

From the inspector repository rebuild the dedicated viewer after C# changes, then run the desktop check with the same Python as the inspector.

```powershell
dotnet build tools/model_inspector/Inspector.csproj --artifacts-path artifacts/inspector/art-agent-v2 -c Release -p:RestoreSources="$PWD/tools/model_inspector"
python -B tools/model_inspector/check_mcp.py
```

Discovery and get_state are idle. load_model opens a dedicated visible window per connection. Use fca/FCA.MOD relative to the copied Models directory. load_material_pack accepts Pilot-02/pack.json relative to SFC-Damage-Art-Review or a pack.json or index.json in the art checkout by absolute path. Reload after artwork edits. Only damage artwork is supported here. Use returned stamp IDs with place_damage. Coordinates run from zero to one from the top left of the viewport. Tier zero repairs. pan_camera takes relative dx and dy fractions of the viewport at the focus plane. Positive values drag the hull right and down. For example, dx=-0.1 and dy=0 move it left by about 10% of the view width. orbit_camera(reset=true) recentres the view. orbit_camera takes absolute angles, set_lighting rotates the UE rig, and set_live enables the embedded preview.

capture_render returns PNG image content and settings. Use backend ue for a fresh still or fast with live preview off. Capture slots A and B stay in memory for compare_variants. Send close_inspector to release the viewer and both slots. Disconnecting also ends the viewer. The ordinary viewer and saved gameplay profiles are independent. Only explicit save requests write PNGs to the inspector capture folder.


## 8× Geometry AA and SMAA

Selecting **200%**, **8× Geometry AA On** and **SMAA Adaptive** enables depth blending at internal creases in the development GPU viewer, CPU preview and PNG export. MCP uses those same quality selections. The 1920 × 1080 preview cap still applies, so pixel positions can differ from gameplay. Rebuild the private UE project and GPU adapter together. The private scene flag `inspector_depth_blend` requests this behaviour and bit 1 of the coverage flags carries it to the GPU preview. Missing flags retain the previous behaviour.

**8× Geometry AA** smooths the outline in live UE and PNG captures. The **On** choice uses the existing `Triangle coverage` value in profiles and MCP `set_ship_aa`. **Off** remains `Off`.

**SMAA** and `set_interior_aa` independently choose `Off`, `Adaptive` or `Bends only`. Adaptive smooths lines across the hull. Bends only protects flat markings. Start with 150%, 8× Geometry AA on and SMAA set to Adaptive. The inspector reports `quality_interior_aa`, `effective_interior_aa` and `snapshot_effective_interior_aa`. Check the effective mode after the new live frame or PNG arrives.

**UE quality** offers Performance, Balanced, High and Ultra presets, plus custom **Render Scale** and **Texture Filtering**. MCP `set_ship_quality` takes `quality_scale` (100%, 125%, 150% or 200%) and `quality_sampling` (Original, Trilinear or Anisotropic 4x, 8x or 16x). Presets preserve both AA selections. These are preview-only changes, independent of the original profile. Profiles without AA default to Off. The inspector's original 2x display scale applies if scale is absent. Both Live UE and saved renders fit within 1920 by 1080. The fast view is unchanged.

Live GPU coverage imports colour and numeric depth on one fence, using the current generation's geometry, camera and shared player shader. For triangle coverage, PNG snapshots and CPU fallback use the software reference with the same sample pattern and depth rule. The optional interior pass uses the same D3D11 shaders as the player even for those readback paths. If it cannot run, the effective interior setting stays Off. The viewer has one model and a known black clear. Black pixels can still be hull pixels. A missing donor retains the original sample. Missing or incompatible inputs bypass the optional pass. The CPU path also bypasses a near-plane crossing and costs an additional readback. Check `effective_aa` and `snapshot_effective_aa` in MCP state.

Rebuild both the private project with `build_preview.py` and the desktop viewer after a channel change. A standalone inspector update also needs the shared shader header or a prebuilt viewer. [Verification and known limits](../../docs/runs/2026-12-22-ship-aa.md#inspector).
