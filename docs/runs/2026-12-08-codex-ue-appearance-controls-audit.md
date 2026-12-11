# UE appearance controls — pre-implementation audit

Historical pre-implementation inventory at c96f892. The first implemented subset
and actual availability are now tracked in [UE appearance](../UE_APPEARANCE.md)
and [implementation evidence](2026-12-08-codex-ue-appearance-window.md).

December 8, 2026. Sponsor requests a settings window with sliders, dropdowns,
checkboxes and Launch, preceded by identifying useful controls. This is an audit
and candidate inventory, not an implemented window or approved rendering change.
Baseline is committed/pushed `c96f892`, `codex/ue-native-insertion`, unmerged.
No engine/game/appearance/settings files changed or gameplay launched for this audit.

## Actual baseline, rather than assumed UE defaults

- `BuildBridgeCommandlet.cpp:21` cooks SourceColour as `MSM_Unlit`, TwoSided true;
  SourceTexture connects directly to EmissiveColor. No lit BaseColor, Roughness,
  Specular, Metallic or independent illumination inputs are wired.
- `SFCSessionSubsystem.cpp:135` creates original-image textures with SRGB false,
  TF_Nearest, wrap addressing, NeverStream true and one uploaded mip. Only the
  SourceTexture parameter is assigned to the live ship material instances.
- `SFCWorldSubsystem.cpp:26..34` sets black clear colour, TargetGamma1, BGRA8
  force-linear render target, SCS_SceneColorHDR, AA false, atmosphere/fog false,
  PostProcessing false. Geometry/camera/depth/owner identity is the proven path.
- `DefaultEngine.ini` disables auto exposure, motion blur, AA, dynamic GI,
  reflection method, virtual shadow maps and static lighting. Hardware ray
  tracing is compiled/enabled in project settings, but the live capture does not
  enable its use flag. Installed UE5.8.4 SceneCaptureComponent.cpp initializes
  bUseRayTracingIfEnabled to false; only the explicit shadow fixture sets true.
- FixtureLit and the directional light at45degrees/intensity1 belong to the
  shadow test fixture, not live fleet lighting. No live SFC light-to-UE scene
  wiring is present in SourceReader/SourceService/scene_definition.
- Owner-index capture temporarily enables its dedicated numeric post-process
  material, then restores the colour capture. Colour post-processing being off
  must not be confused with the separate owner pass.

Thus ships are not currently calibrated lit UE surfaces. This was a deliberate
original-colour fidelity/transport proof, and visible texture brightness is not
evidence of a scene light. Adding a roughness slider alone would do nothing.

## Candidate window controls and prerequisites

All entries below are proposed, not settings already available in our launcher.
Use Epic property names where native; label adapter multipliers or custom image
adjustments explicitly. Show native units and numeric entry alongside sliders;
slider travel need not become an arbitrary hard resource/intensity cap.

| Group | Useful controls / widget | Meaning and actual dependency |
| --- | --- | --- |
| Profile and launch | Profile dropdown; Save, Save As, Reset group, Restore baseline, Launch buttons | Persist a versioned UE appearance profile; leave source assets and Remix profiles independent. Preserve the currently proven unlit profile for comparison/rollback. |
| Shading | Unlit reference / Default Lit calibration dropdown | Requires separately cooked material variants; selects a real rendering path. Default Lit is needed for the remaining surface/light controls. |
| Scene lights | Per-light enabled checkbox, light/source dropdown, Intensity slider + numeric units, Light Color picker, Use Temperature checkbox + Temperature | Directional, Point, Spot and Rect are native UE types; Sky Light is a distinct environment light. First establish scene lighting before weapon events. Support adding lights without an arbitrary small count cap. |
| Direction and position | Follow SFC / manual source selection; azimuth/elevation numeric sliders; optional position/focus offsets | These are adapter controls, not UE property names. Preserve original light state separately. Define azimuth around SFC world-up and positive elevation raising the light source; verify angle signs and scale. Live follow mode requires source-light transport wiring. |
| Light shape and falloff | Source Angle for directional; Source Radius, Soft Source Radius, Source Length for point/spot; Attenuation Radius; Inner/Outer Cone Angle for spot; Source Width/Height for rect | Show only applicable fields. Attenuation is spatial falloff, not lifetime. Source shapes affect highlights/shadow softness in method-dependent ways and require qualification in our capture. |
| Shadows and per-light contribution | Cast Shadows; advanced Cast Ray Traced Shadows choice; Specular Scale and Diffuse Scale | Lit material and supported shadow/capture backend required. Hardware capability/project flags alone do not prove that rays are used. Global method choices may need restart/cook. |
| Ambient/fill | Additional fill light controls; Sky Light intensity/source and indirect contribution when supported | Sky Light needs a captured environment or cubemap; a black/ships-only capture is not a ready-made dome. GI is a rendering method, not another light actor. A manual fill light is simpler for initial matching without new assets. |
| Surface material | Roughness, Specular, Metallic sliders0..1; Base Color tint; optional explicitly custom base-colour multiplier | Requires a lit parameterized material. Roughness changes lobe width; Specular changes dielectric reflection; Metallic changes diffuse/specular response, not just shininess. Preserve original diffuse pixels. |
| Illumination | Emissive Color tint, intensity multiplier; optional explicitly custom saturation/contrast/gamma of the illumination input | Wire original illumination image separately from diffuse. Intensity is a material multiplier, not a universally named UE emissive-strength property. Current loader/material uses base images only; secondary source evidence is not proof of applied illumination. Do not assume every secondary binding is illumination. |
| Image | Manual Metering Mode, Exposure Compensation; colour-grading Saturation, Contrast, Gamma, Gain/Offset, white-balance Temperature/Tint | Native post-process fields exist in installed Scene.h but the current colour capture bypasses them. Exposure and linear/sRGB/tonemap conversion must be qualified as one consistent colour path. Keep auto exposure off for calibration. Brightness, if provided, must identify its exact operation rather than duplicate exposure under another name. |
| Bloom | Enable, Intensity, Threshold and supported quality/method | Requires colour post-processing and explicit halo compositing qualification. Bloom is driven by bright image values, not tagged as illumination-only. Existing exact geometry coverage can clip its halo; numeric owner/depth passes must remain unmodified. |
| Filtering and AA | Nearest/bilinear/trilinear/anisotropic choices, supported mip generation, None/FXAA/temporal options, sharpen and separate supersampling scale | Current source upload has one mip and nearest sampling. Trilinear/anisotropic quality needs a suitable mip chain and backend qualification. Temporal history needs correct camera/velocity/lifetime handling; do not promise a dropdown is sufficient. Supersampling changes output extent/resource cost and is separate from texture filtering. |
| Advanced GI/reflections | Supported methods Off/Lumen/etc. and quality, qualified shadow method | Available engine facilities, not current wrapper capabilities. Need captured-scene support and budget/performance checks; native SFC background/effects are not present in the UE scene for GI/reflections. Keep outside first calibration defaults. |

An sRGB interpretation option is advanced input metadata, not an artistic brightness
slider. Current pixels are deliberately sampled as linear and returned via UNORM.
Switching to physically lit materials needs a verified input-linear/output-display
conversion, avoiding double gamma or accidental HDR clamping in the current BGRA8
output. Do not change this casually under a cosmetic checkbox.

## Recommended first calibration set

A small launch window with Profiles, Lighting, Materials, Image and Quality areas:
manual fixed exposure; one key and one fill light; intensity/colour/source-angle
and correct bearing; Roughness/Specular/Metallic; separate diffuse and illumination
parameters when their source association is qualified; basic filtering. Keep
advanced expensive/incompatible choices disabled with an explanation until tested.

Labels should say whether a setting applies at launch, needs renderer restart,
or is supported live. Initial sponsor request is configure then Launch; live editing
is a separate capability to decide during the design, not silently promised here.
Save atomically, preserve user profiles, and keep an immutable Restore baseline.
Apply appearance only to colour rendering; preserve source transforms/identity,
physical depth and numeric owner-index capture. No settings parsing or GUI work in
SFC render callbacks. Future weapon events should reuse the same lit scene and
light controls after baseline calibration.

## Documentation backing and scope

Checked installed UE5.8.4 headers Scene.h, EngineTypes.h, LightComponent.h,
DirectionalLightComponent.h, PointLightComponent.h and SceneCaptureComponent.h
plus constructor defaults in SceneCaptureComponent.cpp. Online Epic pages now
mostly default to5.9; version-pinned5.8 URLs were inaccessible through the browser.
Use the installed pinned source as the implementation authority and web pages for
general concepts only:

- [Epic shading models](https://dev.epicgames.com/documentation/en-us/unreal-engine/shading-models-in-unreal-engine)
- [Epic material inputs](https://dev.epicgames.com/documentation/en-us/unreal-engine/material-inputs-in-unreal-engine)
- [Epic light types](https://dev.epicgames.com/documentation/unreal-engine/light-types-and-their-mobility-in-unreal-engine?lang=en-US)
- [Epic light properties](https://dev.epicgames.com/documentation/unreal-engine/light-properties-in-unreal-engine?lang=en-US)
- [Epic post-processing](https://dev.epicgames.com/documentation/unreal-engine/post-process-effects-in-unreal-engine)
- [Epic exposure](https://dev.epicgames.com/documentation/unreal-engine/auto-exposure-in-unreal-engine?lang=en-US)

Read-only source/documentation audit only. No pixel test of new controls, new
settings schema, GUI, shader, light actor or post-process implementation is claimed.
Next choose the first configuration-window/lighting scope and prepare its OpenSpec
change before implementing it. Completed16/16intact-ship increment is unchanged.
