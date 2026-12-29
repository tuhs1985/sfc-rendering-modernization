# UE appearance window and calibration

## Start with Play

UE draws ships directly into the shared output for SFC. There is no separate
UE gameplay window by default. The appearance controls and standalone inspector
remain visible. For the optional [diagnostic window](DIAGNOSTICS.md#ue-gameplay-window),
use the development timing checkout.

The development launcher lives in the repository. The internal player build
uses `SFCUE/SFCUE-Configure.exe` beside a separate supported game copy. See
the [private staging and recovery guide](UE_PLAYER.md) for what was verified.

Use Ctrl+1 through Ctrl+4 to switch between **Play**, **Enhancements**,
**Mods** and **Advanced**. Play shows the installed copy, profile, active
selection and pending mod changes. Advanced retains the calibration controls.
**Launch SFC** uses current edits for that session. Only **Save** and **Save
As** write a profile. First run can use defaults without building anything.

## Illumination → Breakup

Enable **Power failure on breakup** to surge and flicker existing hull lights on UE fragments. Default off. Peak brightness multiplies calibrated ship emission (default 2.5×). Flicker rate sets irregular changes per second (6). Blackout deadline sets the latest shutdown (2.5 s). Different maps can go dark earlier. Damage heat stays independent. Master emission still controls both. The clock follows debris movement, so a stationary piece alone can hold its phase. Use the separate Progressive-01 breakup profile for checkout. Save explicitly to retain live changes.


## Prepared damage library

1. In **Advanced**, select **Surface stamps** for damage projection.
   Choose a saved profile or use **Save As** for a new one. A build uses
   saved settings. Unsaved edits remain available for this session.
2. Optionally select material mods in **Mods**. Put higher priority entries
   last. Review conflicts or choose **No mods**. Changes take effect on build.
3. Open **Enhancements**. Choose the artwork, ships and one to four layouts.
   The checked pilot used **Progressive 01 (12 stamps)**, **FCA + Lyran PF**
   and two layouts. **Estimate size** runs without a profile.
4. Choose **Build enhancements**. Follow model results and phase totals.
   Cancel leaves the previous selection active. **Restore previous** verifies
   and reselects the previous generation. **Disable** keeps the cache.
5. Check the selection on **Play**. Start a new session for a changed library.
   Repeating the build reuses valid assets. [Matching and fallback rules](contracts/UE_ENHANCEMENTS.md)
   apply to ships, material tables, textures, surface layouts and fragments.

At startup the launcher selects the profile associated with the prepared
library when it still exists. The v1 curved proof controls in the development
build remain separate. The pilot leaves the original artwork available.

**Original SFC** uses the original images. **Browse pack** accepts a custom pack.json. The UE sheet path supports up to 16 declared 256 x 256 cells with three tiers. Other sizes require conversion before UE delivery. With a registered relief.json, preparation includes DirectX normals, recessed shading from height and progressive scar ages. Each new location starts light. Scuffs remain separate. **Cancel** leaves the prior selection intact. **Disable** clears the v2 selection and retains the cache. Restart a session to switch selections.

**Entire roster** can take substantial time and several GB. The [offline roster check](runs/2026-12-15-codex-damage-roster.md) prepared 95 of 98 models with earlier artwork. Stations retain original artwork. Unsupported ships and ships awaiting a qualified layout can use ordinary damage. See the [release check](runs/2026-12-16-codex-progressive-release.md) for tested coverage.

## Optional curved damage

In the development launcher, open **Advanced → Damage → Damage projection**. Choose
**Surface stamps** with the saved `surface-packing-proof-20261212.json`
layout settings, then click **Prepare & enable**. The window shows progress
and stays responsive. Wait for completion before **Launch SFC**. Use
**Disable** to return to ordinary stamps. Both actions apply to the next
session and leave your saved profile alone. The selection is shared across
profiles. Only matching geometry, layout settings and artwork use it.

The buttons run [curved_damage.cmd](../tools/ue_wrapper/curved_damage.cmd)
in the background. The command still accepts `prepare`, `disable` or `status`.
Launch SFC never invokes preparation. Disabling keeps the files.

This development proof uses retained FCA and FBCH packets, the verified cuts
and the original damage atlas. It cannot generate arbitrary mod layouts yet.
The FCA layout continues scars across 14 painted contacts, including both
nacelle shells, fairings and pylons. Two independent pylon marks merge into
the nacelle scars. This layout is specific to the saved FCA packing proof.
Output and temporary files stay within
`artifacts/ue-foundation/data/curved-layouts` in development. The portable
path is `data/curved-layouts` within the wrapper package. Never put generated
data beside StarFleetOP.exe, in game assets or in saves.

## Open the window

```cmd
cmd.exe /d /c call "C:\Project\SFC Modernization\SFC-Modernize Engine\tools\ue_wrapper\start_appearance_session.cmd"
```

The CMD opens the published Windows Forms launcher. Developers rebuild it with
`tools/ue_wrapper/publish_appearance_window.ps1` after a source change. No Unreal Editor, browser UI or new GUI package is needed to use it.
The current development backend/Python and qualified UE package remain prerequisites.

Choose a profile or edit the starting values. Sliders have practical spans and
numeric entries accept the full supported range; typed values are not silently
clamped to the slider window. Irrelevant shape/position fields are disabled for
the selected light type. Descriptions and native units accompany the controls.

Save creates or updates a named profile. Launch SFC freezes a unique validated copy,
requests UAC only if the launch needs elevation, then starts the familiar fleet
replacement checkout. The selected profile is passed explicitly across elevation.
Invalid settings fail before SFC starts. Cancelled elevation/failed launch removes
only its owned snapshot, never the saved profile. Close SFC normally when done;
wait for its launch session to finish before closing the settings window.

**Controls apply live while the session runs.** Sliders/dropdowns/checkboxes publish
validated updates automatically, coalescing rapid edits over about100ms. **Save**
is separate: only use it when you want to keep the tuning in your named profile.
The startup snapshot stays unchanged. Last accepted values stay visible if control
input is invalid or disconnected; the game is not stopped for a tuning error.

Shading (Reference/Lit) and all generated-map inputs are locked during the run.
The Roughness scalar is also locked when baked into an enabled generated map.
With maps off, Roughness is live. Filtering, lights/types, Specular/Metallic/tint
and image adjustments are live. Reset during play preserves fixed launch fields.
The profile dropdown is locked until the session ends to avoid changing those
launch assumptions; Save/Save As still work. Late ships inherit current live values.

The settings window now launches **untimed calibration with recording off**.
There is no tactical cue or session deadline. Exit SFC normally when finished.
No frame traces, screenshots or admission diagnostics are collected. Required
asset/control/rollback working files remain during play and are removed after
verified exit/restoration; interrupted recovery is kept until safely restored.
Existing timed diagnostic commands remain separately available.
[Live control contract](contracts/UE_APPEARANCE_LIVE.md).

## What works in this first pass

| Tab | Controls |
| --- | --- |
| Profile | Lit / Reference, named profiles, Save, Save As, reset this tab, restore defaults |
| Key light / Fill light | Enabled, Directional/Point/Spot/Rect, intensity, RGB Light Color, bearing/elevation, local position, applicable source shape/cone/attenuation fields, Cast Shadows, Specular Scale, Diffuse Scale |
| Sky Light | Enabled, Intensity Scale, Light Color RGB; neutral surrounding fill |
| Materials | Roughness, Specular, Metallic, Base Color RGB tint and adapter multiplier |
| Roughness map | Generate Roughness Map, Map Strength, Black Level, White Level, Invert Map, Map Gamma |
| Image | Fixed manual exposure with Exposure Compensation; Saturation, Contrast, Gamma, Gain, Offset |
| Quality | Render Scale, 8× Geometry AA, SMAA, Texture Filtering and shadow settings |

Directional intensity uses lux; Point/Spot/Rect use lumens. Positions and bearings
use SFC world coordinates; geometry/light basis conversion is UE=(-SFC.Z,SFC.X,SFC.Y).
Azimuth0 puts the source on SFC+X and+90 on SFC+Y. Positive elevation raises the
source above SFC world-Z/grid plane. Light rays travel away from that source.
Positions are world positions, not ship focus offsets or weapon hardpoints.
The current geometry mapping has no additional metric scale; available local-light
radius/position values need visual calibration rather than assumed real-world metres.

These are manual calibration lights. They do not yet follow native SFC scene-light
updates or weapon events. Both global lights are independently enabled; this
initial two-light rig does not limit the future weapon-light population.

Source Angle affects directional highlight size; raster shadow softness is
method-dependent. Source/Attenuation Radius are spatial controls, not lifetimes.
Metallic changes diffuse/specular response, not just shininess. Roughness width
and Specular reflection strength are separate. No roughness map is generated.

Lit uses a parameterized Default Lit material, sRGB diffuse sampling, manual
exposure/colour grading and SDR final-colour encoding before the UNORM return copy.
Artistic Gamma is the UE colour-grading control; output encoding is not that slider.
Reference restores the proven unlit linear/nearest original-colour proof, and
lighting/material/image/filter rows are disabled because they do not apply there.
Launch without a profile also preserves that original path.

Ambient occlusion, depth of field, lens flares, fringe, grain and vignette are
explicitly disabled for calibration rather than inherited from UE defaults.
Bloom, custom environment images, temporal AA and sharpening remain outside this path.
See the later lighting sections and ship quality controls for current options. Ray-traced shadows and
original-map illumination were added after the first pass; see their sections.
This is not proof of UE feature parity with Remix. Secondary activity requires
captured flag0x20 and a resolved original image association; the explicit UE
emission policy preserves the source's original role evidence.
Source images, geometry, UVs and normals remain unchanged; interpretation stays
inside the UE adapter. Appearance controls never grade physical depth or numeric
owner IDs, change output matching, or alter native fallback/timing policy.

## Settings and restoration

User profiles: `artifacts/ue-foundation/appearance/profiles/*.json`.
These are user-owned settings; preserve them during evidence cleanup. GUI launch
snapshots in `appearance/launch-snapshots` are working files deleted when that child
session ends; the normal backend also freezes its own per-run copy for provenance.

Application defaults/field metadata: `src/rendering/ue/appearance-controls.json`.
UE parser field table: `SFCAppearanceFields.inl`, regenerated with
`python tools/ue_wrapper/generate_appearance_fields.py`; `--check` verifies it.
The metadata, strict Python validator and native parser agree on all68fields.
Profiles use version1 known keys, strict booleans/enums and finite/ranged numbers.
Sky Light and roughness-map optional fields may be absent in older profiles; compatible defaults
are supplied in memory, with no file rewrite until you explicitly save. All other
fields remain required and unknown keys remain rejected;
Spot inner cone cannot exceed outer cone. Files are UTF8 and at most64KiB.
Writes are atomic. Startup settings are read before launch/once at renderer activation. Live values
arrive through a separate session-owned memory channel and are applied on the UE
game thread; no files are polled per frame or read from SFC capture callbacks. Remix lights.toml/rendering.toml are independent.

Reset this tab changes that group; Restore all defaults restores the initial Lit
profile. To restore the previous byte-fidelity rendering, select Reference or use
the existing launcher without a selected appearance profile.

## Calibration checkout

Start with a familiar F-CA skirmish, let replacement settle, then pause in game
and orbit the camera. Check a light bearing/elevation and material highlight from
a useful angle; roughness/specular changes are most visible near a highlight.
Adjust live controls while playing; save separately to keep the result. Relaunch only when changing map generation or Shading.
Confirm source texture orientation, solid dark markings, shields/pause text and
camera/menu alignment along with appearance. Existing colours are the reference;
we have not yet established numerical conversion from SFC/Remix to UE light units.

[Implementation and current evidence](runs/2026-12-08-codex-ue-appearance-window.md).

## December8 light-facing correction

An initial checkout exposed a UE triangle-facing error: two-sided lighting flipped
outside normals, making negative elevation look like above-plane illumination.
The adapter now reverses submitted triangle winding to account for its handedness
conversion; source data and angle definitions stay unchanged. Positive elevation
means the source is above the plane. Existing negative settings are preserved:
change their sign yourself if you had used them to compensate for that defect.
[Investigation and qualification](runs/2026-12-08-codex-ue-light-facing.md).

## Sky Light surrounding fill

Open the **Sky Light** tab, enable it and adjust **Intensity Scale** and **Light
Color**. A low Intensity Scale such as0.1 is a useful first experiment; UE1 and
Remix0.12 do not have an established conversion. Default is disabled so your saved
look is preserved. The numeric range is0..100 with a practical0..5 slider.

The native movable Sky Light uses a uniform white specified cubemap for fill from
all directions. It does not draw a sky or capture the SFC background. Real Time
Capture and sky occlusion/shadows remain off; this is surrounding fill, not new
Lumen bounce lighting. Existing key/fill lights stay independent. Sky Light controls apply live while running. Close the existing settings window before reopening the same
CMD so its executable can rebuild; unsaved edits are not discarded by this update.
[Implementation and actual rendering checks](runs/2026-12-08-codex-ue-sky-light.md).

## Generated roughness maps

In **Roughness map**, enable **Generate Roughness Map** and launch. It reuses
the existing Remix-side worker function, not a new algorithm. Source diffuse images
remain untouched; their encoded Rec709 luminance produces a separate linear data
texture. UE applies its existing row/UV correction to that map too.

- **Map Strength:** blend between the Materials Roughness scalar (0) and the
  generated map (1). Default0.5 gives a moderate mixture.
- **Black Level / White Level:** remap encoded source luminance to0..1. Black must
  be below White when enabled. Defaults0/1 preserve the full range.
- **Map Gamma:** exponent1/gamma. Above1 raises map midtones (rougher, before inversion);
  below1 lowers them. Default1 is unchanged.
- **Invert Map:** flips the levels/gamma result; useful when brighter markings
  should be smoother rather than rougher. Default off.

Generation defaults off in old and new profiles, preserving existing scalar values.
Only explicit Save changes a saved file. Map-generation settings remain launch-time; independent controls are live. The worker
caches one derivative per unique decoded texture/settings combination; instances
share resources. It runs during asset definition preparation, not each frame.
Enabled generation adds preparation work for that asset before its definition is
published; it is not an independently progressive material-update feature.
There is no new global wait for other models, texture resizing or imported old
Remix DDS/cache cap. Scalar Specular and Metallic remain separate.

Per-race profiles are recorded for later in the Obsidian Parking Lot; this window
still configures the shared profile. [Evidence](runs/2026-12-08-codex-ue-roughness-maps.md).


## Side-by-side lighting reference

In **Comparison**, enable **Side-by-side comparison** to keep SFC originals and show UE copies to camera-left. Adjust **Separation** live; default16 uses native SFC units, not a fixed pixel distance. Disable the checkbox to return to full replacement. Both controls work without restarting, including Reference shading. They change placement/presentation only; source data and saved material/light settings stay intact.

The offset follows current camera orientation instead of orbiting behind the source ship along a fixed map axis. Perspective/highlights can differ between the two locations. Point/spot lights can illuminate offset surfaces differently; directional lighting gives a cleaner comparison. Weapon/shield effects remain around SFC originals in this calibration view. The mode applies to the currently supported cohort, not only the player.


## Ray-traced shadows

Key light and Fill light each expose **Cast Ray Traced Shadows**, live. **Cast Shadows** must also be on. The capture enables hardware ray tracing when an enabled shadow-casting light requests it. Turning the option off uses existing shadow maps; it does not turn the light off. Old saved profiles gain disabled defaults in memory, preserving the previous look.

Directional **Source Angle** controls ray-shadow softness; Point/Spot **Source Radius** and Rect source dimensions describe the emitting area. Adjust these after selecting the shadow method. Sky Light remains the unshadowed specified-cubemap fill. This does not enable Lumen GI, reflections or temporal AA. Hardware/driver ray-tracing support remains an engine prerequisite; this is not recovered SFC shadow data.

Save/close the old settings window and reopen the same CMD so it loads the new controls. [Implementation and evidence](runs/2026-12-08-codex-ue-ray-shadows.md).


## Fine ray-shadow detail and scene units

**Quality → r.RayTracing.NormalBias** controls the maximum normal offset used to start shadow rays. The calibrated default is now **0.01**, replacing the previously unexposed engine default0.1. The smaller offset recovered bridge-region contact shadows with saved lighting fixed. It does not change lights, geometry, source scale, GI or material maps. Adjust it live; use0.1 to compare the old behavior. Slider0.01..0.1, numeric0.01..1. UE's shader imposes a0.01minimum; excessive reduction can reveal self-shadow artifacts, while larger values can erase small shadows.

This was qualified before metric conversion. [Verified geometry/bias diagnosis](runs/2026-12-08-codex-ue-shadow-detail.md). The value remains separately tunable; metric conversion does not rewrite saved bias or other settings.

## FCA reference scale

The sponsor's full FCA is the Enterprise-A reference:305m long. Its measured
longitudinal15.897722721099854 source units map to30500UEcentimeters. One fixed
conversion applies to every ship, instance, camera and distance-based projection;
there is no per-class resizing or change to captured data. Native returned depth
is converted back before SFC insertion, preserving shields/text relationships.

Position, source radius, attenuation, Rect dimensions and comparison separation
remain in existing SFC units in the saved profile and window. The adapter converts
them to centimeters. Directional lux, angles and Sky intensity are unchanged.
Local light calibration intensity is converted by the distance factor squared
to native UE lumens, preserving existing tuning under inverse-square falloff.
The help text states this conversion rather than mislabeling stored local values
as literal physical lumens. No settings file is rewritten during the conversion.

This establishes a documented renderer calibration, not proof that SFC distances
or every modded ship have physically accurate dimensions. [Evidence](runs/2026-12-08-codex-ue-metric-scale.md).

The adapter also converts the prior ray-tracing participation radius and movable
directional cascade coverage into centimeters. Otherwise UE's pinned300m RT
distance cull drops this ship from ray tracing at its1.55km captured camera
distance. Culling mode and angular rules remain enabled; this is not an asset
count limit or a global Windows setting. Bias is a tolerance in centimeters and
is deliberately not multiplied by the ship-scale factor.

## Live shadow participation controls

Quality exposes the native controls, applied live:

| Control | Meaning |
| --- | --- |
| `r.RayTracing.Culling` | `0` disables distance/angular RT instance culling; `1` uses distance AND angle behind the camera; `2` uses AND in front and behind; `3` uses OR in front and behind. Current default remains3. |
| `r.RayTracing.Culling.Radius` | UE centimeters;100000cm=1km. Current mapped default57555412cm. Numeric entry supports values beyond the practical slider. |
| `r.RayTracing.Culling.Angle` | Projected angular-size threshold in degrees, default1. Lower keeps smaller-looking objects in RT. Separate from light source angle. |

Radius/Angle are inactive with mode0. Disabling culling may increase GPU work;
it does not replace object lifetime/eligibility or make unsupported geometry exist.
Key/Fill **Dynamic Shadow Distance Movable Light (cm)** separately controls
Directional raster-shadow coverage, default76740552cm. It is inactive with RT
shadows or a non-Directional light. Zero disables its cascaded shadow range.

Save/close the old window and reopen the same appearance CMD. To test reported
zoom-dependent shadows, select culling0 and repeat the zoom with lights fixed.
If shadows still change, RT distance/angular instance culling is ruled out for
that observation; investigate the actual active shadow path next. The controls
are qualified, but the specific zoom symptom is not yet diagnosed or declared fixed.
Existing profiles gain defaults in memory without rewriting saved tuning.
[Evidence](runs/2026-12-08-codex-ue-culling-controls.md).


## Final directional-shadow distance fade

Quality exposes **r.Shadow.UnbuiltWholeSceneDynamicShadowRadius (cm)** live.
Despite its name, pinned UE5.8.4 uses it for hardware RT directional shadows.
Native200000cm fades toward fully lit near1.8–2km, independently of instance
culling and per-light raster distance. Tests with culling0 reproduce complete
loss at2.3km; changing only this radius restores333shadow pixels.

Corrected optional default383702752cm converts the prior200000source-unit window
through our FCA scale. Explicit saved values remain; old profiles gain the new
limit in memory without rewriting lighting/materials/maps or saved files. This
corrects a previously unconverted range; it does not scale geometry again.

The control stays active with culling0. Numeric range1..1e10cm, practical slider
10000..1000000cm;100000cm=1km. Larger moves the fade farther;200000 reproduces the
old2km behavior. Save/close old window and reopen the same appearance CMD. Check
full zoom and native shields/text in gameplay; sponsor acceptance is separate
from standalone proof. [Evidence](runs/2026-12-09-codex-ue-zoom-shadows.md).


## Illumination tab — original SFC maps

Original active secondary RGB supplies UE **Emissive Color**: windows, nacelles
and illuminated panels remain visible without scene lighting. This is self-lit
surface color; it does not illuminate nearby geometry. No Lumen/GI or bloom is
enabled by this connection. See [Epic Emissive Material Input](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-the-emissive-material-input-in-unreal-engine).

All controls in this tab apply live. Emissive Strength scales emission, RGB tints
change only that emission, Desaturation reduces its color, Gamma shapes midtones,
and Black/White Levels set input contrast. Gamma above1 lifts midtones; pure black
stays black. These are parameters in our UE material, not invented native CVars.
Native Emissive Color and Desaturation names are retained.

**Multiply by original diffuse** is optional and off by default. It reproduces
the general textured-light idea used by the Remix adapter without editing Base
Color. Original diffuse and illumination are sampled at their shared UV, even if
the image sizes differ. Ordinary diffuse tint/strength does not affect emission.
Missing optional maps keep the base ship visible. Existing profiles gain identity
emission defaults in memory; saved files are not rewritten until Save.

## Calibration acceptance and bloom boundary (December9)

Sponsor accepts the current calibration as sufficiently complete. Saved tuning
is preserved; additional artistic tweaking is optional. Appearance change
configure-ue-appearance is complete, not archived automatically.

Bloom remains unavailable in the normal settings window: native UE bloom works
in isolation, but its exterior halo is discarded by the current physical-surface
return. A diagnostic-only switch proves the boundary without enabling it in
normal play. Ship-completion task2.2owns the separate glow contribution and later
controls/gameplay checkout. GI/reflections remain separate unqualified methods.

## Native GI and reflections

The existing window adds three live controls; existing saved values are preserved
and both methods default to **None**:

| Native control | Supported choices and meaning |
| --- | --- |
| Dynamic Global Illumination Method | None; Lumen. Lumen hardware Hit Lighting allows original emissive ship surfaces and direct illumination to contribute indirect light between UE-retained surfaces. |
| Reflection Method | None; Lumen. Reflects geometry and lighting retained in UE, not untouched SFC scenery. |
| Ray Lighting Mode | Hit Lighting; Hit Lighting for Reflections. The latter requires GI None. Full Hit Lighting is required for GI on runtime-built ships without cooked surface-cache cards. |

The qualified hardware path disables screen traces. Surface-cache-only lighting,
SSGI and SSR are not offered as camera-independent supported modes. Native Lumen
uses temporal history internally even with temporal AA off, so settling/noise and
cold GPU spikes must not be confused with a newly imposed frame cap or loading
queue. Secondary-bounce coverage remains limited without cooked cache data.
These methods cost additional GPU time; current evidence is a 512x512 diagnostic
and actual native GPU composition, with sponsor gameplay/fleet cost pending.
Current lights, Sky Light, emission, roughness and image calibration stay intact.
Turning methods back to None restores the qualified baseline; bloom stays off.
See [qualification](runs/2026-12-09-codex-ue-gi-reflections.md).

## Separate visible glow and hull illumination

The Illumination tab adds **Ray-Traced Emission Multiplier**, default **1**.
**Emissive Strength** retains its existing meaning and saved value. The new
multiplier scales that same shaped/tinted/gated emission only for native
ray-traced material evaluation. With Lumen GI enabled, increase it for more light
on nearby hull surfaces without increasing the primary-camera map glow.
It also changes emissive sources seen in Lumen reflections: this is not GI-only.
Zero removes the ray contribution; it does not switch off visible maps. All map
levels/gamma/color/diffuse modulation still apply before the split. Both scalars
update live on retained materials without regenerating maps or rebuilding ships.
Legacy profiles read the missing field as1 in memory; no automatic file rewrite.
No new helper light, bloom, exposure, or changed default is involved.

## Final Gather Quality

Under **Indirect lighting and reflections**, native **Final Gather Quality**
scales Lumen GI sampling. Default **1** preserves the prior calibration. Adjust
live with GI set to Lumen; it is inactive when GI is None. The slider uses Epic's
0.25–2 range; numeric entry supports0.25–8 for explicit higher-cost experiments.
Existing profiles acquire1 in memory without automatic rewriting. More samples
can reduce noise from tiny/bright emission, at increased GPU cost; it changes
neither emission strength nor reflection quality. It does not guarantee noiseless
lighting or add AA. Start at2; higher values have diminishing returns and cost.
See [measured tradeoff](runs/2026-12-09-codex-ue-final-gather-quality.md).

## Weapon lights

The untimed calibration launcher now enables the existing SFC transient-light
producer for the UE output path. **Weapon lights** controls update live:

| Control | Initial value | Meaning |
| --- | --- | --- |
| Enabled | On | Follow source activation; never makes transient lights always on. |
| Intensity | 1 | Nits per source RGB unit; an adapter scale, not recovered physical units. |
| Source Radius | 2 | SFC units, converted with ship scale; native UE finite-source parameter. |
| Attenuation Radius | 100 | SFC units; UE influence cutoff independent of native range/falloff. |
| Cast Shadows | Off | Optional native ray-traced weapon-light shadows; greater GPU cost. |

SFC supplies position, color, movement and on/off state. These lights are shared
across the retained UE scene, rather than duplicated per ship. Key/fill/Sky and
saved calibration values remain unchanged. Missing optional controls acquire
these defaults in memory; the saved profile is only rewritten by explicit Save.
Reference shading stays unlit. GI is not required for direct weapon lighting.

Source Radius does not move a hardpoint or guarantee illumination of every
external face when a light starts inside the hull. The bounded internal-source
fixture does illuminate this FCA with shadows off; this is not universal
hardpoint coverage. Native shapes/physical strength remain unknown. The saved
photon motion is established, but the new UE live combat checkout remains open.

## Damage controls and organized UI (December10)

The source reorganizes controls into seven categories with sub-tabs: Setup,
Lighting, Materials, Illumination, Damage, Image, Rendering. Existing saved values
and setting names are retained; reset targets only the selected sub-tab.

Damage adds Feather (%) default5 (launch-time), Transition Duration default0.15s
(live) and Damage Emissive Strength default1x (live). Damage strength scales masked damage emission independently of hull levels,
gamma, desaturation, tint and diffuse modulation. Set it to zero to remove
damage glow alone. The Illumination enable switch and Emissive Strength still
control both sources. Ray-Traced Emission Multiplier scales their combined
ray contribution. These controls do not enable bloom.
New fields load into old profiles without rewriting them. Post-stream CPU/GUI/native automation and actual packaged live-control/GPU checks
pass; the qualified package is active. The normal untimed appearance session now
enables accepted damage textures with recording OFF. Choose the existing saved
profile in the dropdown; no saved values are migrated or reset automatically.
[Evidence and remaining live checkout](runs/2026-12-10-codex-damage-tuning-ui.md).

### Feather start and stop

Damage Feather now has two handles on one bar, plus Start/Stop (%) boxes. Start
controls where the layer is still fully transparent; Stop controls where it is
fully opaque, with a smooth fade between. Defaults0→5%;2→7% is a valid example.
Handles cannot cross; equal values give a hard cutoff. Space selects a handle and
arrow keys adjust it; numeric entry gives exact percentages. Both require relaunch.
The old stop setting is retained and older profiles gain start0 without being
rewritten. [Qualification](runs/2026-12-10-codex-feather-range.md).

### Damage roughness and preview

Under **Damage → Damage roughness**, five launch-time sliders control dark/scorched,
bright/neutral, red/orange, green and blue regions. Values0..1 mean polished→matte.
Defaults .9/.35/.95/.85/.8 are artistic colour heuristics: torn bright rims may
be shinier; dark scorch, hot orange and organic green start matte. The controls
do not change metallic, diffuse colour, original images or illumination.

Known damage images are decoded and derived in the existing launch worker (nine
256px maps, shared across ships); no map is made at a damage event. Both diffuse
and roughness use the existing damage mask, tier fade and repair weights. Intact
hull roughness remains independent. A missing optional map uses matte .9 damage.

Scroll below the sliders for original (left) and generated linear roughness
(right). White means rough; black smooth. Background outside damage is still
masked in game even though the roughness preview displays a value there.
Choose another original BMP to inspect other severities/families. Preview responds
to slider edits immediately; game maps require relaunch. No source file is written.
[Qualification](runs/2026-12-10-codex-damage-roughness.md).

## December11 closeout status

Calibrated appearance, weapon-light functional behavior, damage/repair and supported
FCA break appearance have sponsor passes. Cloak has a functional compatibility
pass; exact renderer contribution is not qualified. Bloom/noise work remains parked.
Normal untimed appearance launch now enables both accepted damage and break
capture/decoding. It retains the normal service, recording OFF and no timer;
dedicated test services are not imported. Saved calibration remains unchanged.
Actual normal shared-memory/native decoding and the existing live destruction
checkout qualify this activation. [Verification](runs/2026-12-11-codex-normal-break-activation.md). [Final review](runs/2026-12-11-codex-ship-closeout.md).

## Optional damage projection comparison

**Damage → Damage projection** offers a launch-time choice:

- **SFC-derived** remains the default and preserves the existing projection.
- **Hard-axis** selects one geometric plane, fixes dominant-axis ties and uses
  a physical tile length.
- **Triplanar** blends three ship-local planes, reducing abrupt direction seams
  at additional sampling cost. It can soften or duplicate marks near blends.
- **Volumetric** grows connected scorched regions in ship space. Original damage
  colour, illumination and roughness supply detail within those regions. The
  feather handles also control the scorch edge. Dark roughness sets the char
  between marks. Start with the separate volumetric comparison profile.
  This does not locate actual impacts or cut holes through the ship.

In the optional modes, tile length (metres), XYZ rotation (degrees), XYZ offset
(metres) and owner variation (metres) apply live. Blend sharpness applies only to
Triplanar. These change the full image's mapping, not source severity or a literal
single-scar size. Owner variation is stable during the session; qualified pieces
inherit the parent's seed and rest mapping. Unqualified pieces use SFC-derived
mapping. Relaunch to change mapping mode; scalar adjustments do not rebuild assets.

Colour, derived transparency weight, original damage SI and damage roughness use
the same field. Axis blends are alpha-premultiplied before the existing opaque
layer/tier/repair treatment, avoiding black-border colour bleed. Default mapping
uses nine damage sample nodes; Hard-axis nine; Triplanar and Volumetric twenty-seven each. These are
graph counts, not a multiplier for total frame cost. Extra optional vertex UV
data is 32 bytes per source corner before engine overhead (FCA: 611,520 bytes).

Older profiles gain defaults in memory only. Launch SFC freezes the current
values in a temporary copy. Choose Save As to keep a separate calibration. This is an
opt-in prototype awaiting visual acceptance, not a new default or universal BRK
correspondence claim. [Implementation record](runs/2026-12-11-codex-damage-projection-implementation.md).

## Surface stamps
Select surface-rim-proof-20261211.json for the next checkout. It copies the
existing tuning, selects Surface stamps and uses a separate 30-degree Y layout
rotation that places original artwork across the saved FCA rim. The plain
surface-test-20261211.json retains the prior zero-rotation layout.
No original profile is migrated. Surface stamps prepares tile, XYZ rotation,
offset and variation at launch. Shading and damage fade remain live.
Source artwork determines colour and alpha; empty texels leave the hull alone.
Placements are deterministic per geometry. Curved patches need some distortion.
Unqualified patches are skipped; if no layout qualifies, existing SFC damage
mapping remains for that owner. Tile extremes can yield no qualified placements.

Adaptive fitting retains your saved tile setting as the nominal size. A mark
that cannot fit a narrow surface is retried smaller, through1/16 nominal size.
This may make marks on pylons or fighters smaller than those on a broad saucer.
The whole source scar is resized; chart boundaries do not crop visible paint.
Fitting remains launch-time. Shading controls retain their previous behavior.

The current Surface stamps comparison balances estimated paint area and spacing
before size retries. The 100m tile remains nominal and profiles are not migrated.
Different motifs start at comparable visual mass, so their physical image-sheet
scales can differ. The current density trial holds the prior FCA heavy total
roughly fixed. Compact-burst repetition and lightly marked distant surfaces
remain known limitations.


## Deferred Surface preparation
Surface stamps prepares optional artwork layout concurrently with base publication.
The first ship does not wait for that fit. Until a qualified map arrives it uses
the existing SFC-derived damage mapping; then materials receive the map on the
same retained mesh. Layout controls remain launch-time and shading remains live.
No saved profile values change. Parent geometry repeats are deduplicated for
fragment qualification; missing/ambiguous ancestry keeps native-style mapping.
Cooked/live readiness and limitations belong to the linked handoff/run record.

## Independent Surface coverage and size — December 11
Launch-only damage_surface_density and damage_surface_scar_scale default1 preserve
old layouts. Density1.5 targets roughly50% more visibly damaged hull area, not50%
more marks. Scar scale1.25 first grows existing scars25% linearly. Larger scars
may already exceed the coverage target; fitting limits can retain original size.
The exact saved Y30 profile independently estimates FCA+53% and HCA+51% painted
coverage with25% larger scars. Visual checkout remains open.

Conservative footprints use original alpha across all nine damage maps, wrapped
filtering and atlas partitions. Hashes/feather identify the launch-time cache.
This work occurs only on the optional surface worker after base admission;
unsupported sources preserve the base ship. Shading remains live as before.
[Correction, scope and measurements](runs/2026-12-11-codex-damage-density-correction.md).

### Alternate-position packing — December12
When grown scars and ordinary additions leave requested coverage unmet, Surface
stamps can compact reservations using alternate in-face centers and rotations,
then add complete scars at the same physical mass. Existing marks keep their
size and motif. The bounded optional pass restores the prior layout if it adds
nothing. No new controls, altered density meaning or saved-profile migration.
Current density1.5/size1.25 remains exactly unchanged; separate
surface-packing-proof-20261212.json selects density2 only for visual comparison.
[Measured coverage, cost and limits](runs/2026-12-12-codex-damage-packing.md).

## Ship graphics quality

**8× Geometry AA** smooths the ship’s outline against the background. Choose **On** to sample geometry at eight positions per pixel along the outline. Older builds call this **Triangle coverage**. Existing profiles keep their selection and profiles without the setting default to **Off**. Smoothing may take a few frames to appear while the mesh uploads. SFC effects, text and UI keep their original rendering.

**SMAA** smooths detail inside the outline, including nacelles crossing the saucer. It defaults to **Off**. Try **Adaptive** for general smoothing or **Bends only** to keep lettering on flat hull panels sharper. Both AA controls work live in the development build. Keep the window open, change one setting at a time and wait for the applied message before comparing. Presets preserve both choices. See the [comparison and tests](runs/2026-12-22-internal-smaa.md).

At **200% Render Scale** with **8× Geometry AA On** and **SMAA Adaptive**, the development renderer also smooths sharp folds such as the saucer bevel. It checks the depth on both sides of a fold and blends the original ship colours where the crossing is clear. This is automatic in replacement and side-by-side views. Changing either AA control live leaves this combination. There is no extra setting or ship preparation.

To match the [offline comparison](runs/2026-12-22-ship-detail.md), open **Advanced → Rendering → Quality**. Choose **High**, then set **Texture Filtering** to **Anisotropic 16x** and **8× Geometry AA** to **On**. The preset changes to **Custom** and the scale stays at **150%**. Choose **Launch SFC** without saving. This uses a temporary snapshot and requires no ship preparation. For a direct comparison, switch only **8× Geometry AA** to **Off**.

In Advanced → Rendering → Quality choose a preset before launch. Performance retains 100% and Original. Balanced uses 125% and 4× anisotropic, High uses 150% and 8×, Ultra uses 200% and 16×. Adjust either control for a custom combination, including trilinear. Presets leave all lighting, damage and shadow calibration values alone. Existing profiles default to Performance. Use Save As to keep a separate profile.

Render scale applies to replacement ships, with spatial edge smoothing above 100%. It increases both axes. Ultra can quadruple the pixels across the capture and return chain. Hull filtering uses texture mip levels for lit ship colour, illumination and roughness. Original uses the existing texture filter. Numeric damage lookups never use filtered mip levels. Scale and filtering changes apply at the next launch and do not require ship preparation.
