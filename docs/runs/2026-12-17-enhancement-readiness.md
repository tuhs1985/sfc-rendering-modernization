# Enhancement readiness and launcher review — December 17

[5.3 checklist](../../openspec/changes/automate-library-damage-layouts/tasks.md) · [Design](../../openspec/changes/automate-library-damage-layouts/design.md)

## What should happen before play

The player chooses Build enhancements once for the installed game copy. This must also work without a mod. Resolve the selected artwork and model overrides first. Write only to the add-on's own directory. Rebuild only affected outputs on subsequent updates. Publish a complete generation after validation and keep the previous one usable on cancellation or failure. Share the resolver with the inspector.

| Existing work | What to store ahead of play | What gameplay keeps |
| --- | --- | --- |
| src/rendering/ue/source_reader.py, _prepare_worker_transfer and _prepare_decoded | Decoded geometry, group associations, projected coordinates and image bindings | Validate live source identity and revision, associate the owner and acknowledge transfers |
| scene_definition.py and roughness_preparation.py | Decoded texture payloads, generated roughness, material descriptors and packed resources | Bind the selected generation, reuse resources, update live scalars |
| source_service.py, src/assets/damage_resources.py and UE damage preparation | Prepared stock damage pairs and selected card channels, with matching masks and color space | Select level, fade, repair and vary illumination |
| deferred_library.py, deferred_surface.py and damage_surface_preparation.py | Verified atlas variants, surface placement and dependency fingerprints | Select a stable owner layout. Skip projection and fitting on hits |
| break_preload.py | Reusable fragment geometry, cap handling, material and texture bindings, damage associations | Publish session identities, warm GPU resources asynchronously, swap owners and animate breakup |
| SFCSessionSubsystem.cpp | Reusable mesh and material inputs where supported | UE device resource creation and upload, scene changes, camera, lighting and rendering |

This is a source audit. A session cache does not demonstrate reuse across launches. Check for a usable prepared resource **before** doing expensive work. Match source content and revision, add-on and pack versions, relevant baked settings and format. A missing, changed or invalid asset is a miss for that asset only. Keep working ships visible. Keep the existing SFC-derived path for missing enhancements and native drawing when safe replacement is unavailable. Never block first ship display on optional damage or breakup work.

### Evidence required for the runtime change

1. Start a fresh process with valid prepared inputs. Count actual calls to mesh conversion, image decode, roughness generation, layout fitting and BRK conversion. Require zero for matching resources, including late arrivals, a second mission and destruction. Measure lookup, reads, GPU upload and first visible replacement separately.
2. Change one texture, remove one fragment and corrupt one atlas independently. Check the affected dependency set, reason for fallback, unaffected cache hits and preservation of the prior valid build. Repeat with no installed library.
3. Compare cold and repeat fleet runs with the same models and camera. Record time to first ship, last ship, first enhanced fragment and visible fallback frames, plus memory and disk use. Include the capped stock break model and the separated FCA. Do not alter recording defaults.

## Desktop UX review

Review from three perspectives — a first-time player, a returning player and a mod author. The first screen formerly devoted most of the page to shading. The library builder shared a nested damage page with a separate legacy action. Reset and launch were adjacent. The first pass brings the existing damage builder to Setup, labels its inputs, separates the launch action and confirms restoring all defaults.

| Current area | Remaining action and acceptance |
| --- | --- |
| Setup and comparison | Play shows game copy, profile and readiness. Keep comparison under Advanced. Returning players can launch without rebuilding. |
| Lighting | Group key, fill and sky, show direction consistently with the inspector and label controls that take effect immediately. |
| Materials | Separate live scalars from baked roughness. Explain exactly which inputs require an update. |
| Illumination | Keep hull, damage heat and breakup distinct. Display prerequisites next to dependent controls. |
| Damage | Enhancements shows count, disk estimate, progress, cancellation, results and affected models. Keep advanced placement and legacy controls available separately. |
| Image | Preserve tuning and unsaved changes across navigation. Show the scope of resets and the effect of saving. |
| Rendering | Explain unavailable options in player language, with a correction. Keep calibration and diagnostic choices out of the normal play sequence. |

Mods should show the effective override order, conflicts and a usable no-mod selection. Validate every section with keyboard-only navigation, high contrast, 100/125/150/200% scaling, a small usable window, long names and missing or read-only inputs. Test a cancelled update, a locked executable and a relaunch. Preserve every profile key. The current Build & enable damage action prepares only the damage library.

## Developer build and evidence

Run `tools/ue_wrapper/publish_appearance_window.ps1` from PowerShell in the project after launcher changes. It stages a candidate, tests it against isolated inputs, verifies the executable hash and records launcher-build.json. The previous binary stays beside it as SFCUE-Configure.previous.exe. Close an open launcher before publishing. If rollback is needed, close the window and restore the previous executable with its matching control schema.

A staged candidate failed the library interaction test after navigation changed. Publication stopped before replacement. After correcting the test navigation the installed candidate passed 5,173 checks across 124 fields and 16 sections. Direct EXE launch from outside the repository and the normal CMD entry both opened the appearance window and closed normally. Executable timestamp and hash and all eight saved profile hashes stayed unchanged. No game or GPU session ran for this check.

The compiled development window still reads the repository schema. The library worker uses a development Python location, damage_selection.py selects a sibling test installation, and session launch relies on developer scripts and qualification records. The Remix ZIP builder is separate. Portable player staging and a clean-machine test remain open.
