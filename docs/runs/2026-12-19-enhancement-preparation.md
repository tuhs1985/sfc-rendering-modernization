# UE enhancement preparation — December 19

[Contract](../contracts/UE_ENHANCEMENTS.md) · [OpenSpec](../../openspec/changes/automate-library-damage-layouts/tasks.md)

## 5.3c shared identity and selection

Local on `codex/damage-layout-variants` after `1a3c4ec`. No merge.
The first offline pass used the installed FCA, its BRK file, the retained
October 23 asset 4 packet and an isolated wrapper with a temporary rim colour
override. The saved December 19 UE FCA definition and disk compiler also agreed
on geometry including damage coordinates (`ffcaba30…`). The older packet has
no projection bounds. Separate fixtures exercised the qualified projection path.

All 147 colour, emission and roughness bindings matched byte for byte between
the gameplay publisher and inspector. There were 84 distinct images and 58
roughness maps. Three original images serve both roles. A first test inventory
overwrote their diffuse role with illumination and reported three roughness
misses. The two-role regression now checks both. A repeat build reused all 142
image resources, intact mesh, four pieces and two material tables. For the repeat
the test raised on any geometry conversion, MOD inspection, image decode or map
generation. Changing only the rim override added one image and one derived map.
Rollback restored the original pixels through both consumers.

The first focused run passed 193 tests with one optional editor check skipped.
The file-boundary tests cover cancellation, denied atomic replace, locking, moved
folders, damaged objects, an unavailable fragment, changed model bytes, owner
rebinding, wrong checksum, material flags and incompatible fragment ranges.
No saved profile or gameplay selection was switched. This is offline evidence.

## 5.3d shared builder

The headless worker used an isolated wrapper named `Ship test é` in
`artifacts/ue-foundation/enhancement-check-dec19`. The game and
`progressive-01-20261216.json` were read-only. Pair scope included the FCA and
LPFT pseudo fighter, two layouts each, all twelve Progressive-01 stamps and
eight BRK pieces. This exercises both uncapped and capped breakup geometry.

| Trial | Result |
| --- | --- |
| First build | 424.172 s. Estimated 479,515,840 bytes. Referenced 271,097,909 bytes. No warnings. |
| Repeat | 4.11 s. Reused 192 resources, four layouts and four card mappings. Same generation, `503f3b94…`. |
| One pilot override | 3.75 s. Built the colour and derived roughness only. Reused 191 entries. Rollback selected the original generation. |
| Cancel during real build | Exit 2. Previous selection byte-identical and the cancel signal removed. |
| Roster estimate | 98 models, 14,648,047,328 bytes. Estimate only. |

The 192 resources comprise 90 decoded images, 61 roughness maps, 27 original
damage channels, two intact meshes, eight fragments and four material tables.
See local `cold.log`, `warm.log`, `warm-progress.log`, `mod.json`,
`rollback.json` and `cancel.json`. Tests also cover low disk space, missing
assets and stopping in the middle of artwork preparation.

## 5.3e prepared consumption

The Shipping UE 5.8.4 standalone checks used the isolated selection. The
damage comparison set a zero fade and disabled GI and reflections in temporary
test inputs so both frames per tier sampled a stable state. The user's profile
retained its 150 ms fade. All 27 decoded original damage channels matched by
digest and the rendered mean absolute pixel difference was zero. Deliberately
changing one source, a companion hash and a roughness option regenerated only
those three channels. The remaining 24 still hit. With no prepared data all 27
regenerated. Without source artwork the worker admitted none. Small stock maps
took 18.69 ms ordinary, 19.03 ms prepared and 20.74 ms with selective misses.
This check establishes equivalence, with no demonstrated stock map speedup.
See `damage-prepared/qualified.json`.

[Replay driver](../../tools/ue_wrapper/check_enhancement_load.py) on six
owners, with a three-second passive warmup before releasing the scene.
Times below are milliseconds. The catalogue figure is arrival of the last
entry. The UE span runs between the first and last recorded owner events.

| Order | First insertion | Last catalogue | UE span | Asset admission |
| --- | ---: | ---: | ---: | ---: |
| Ordinary | 459.1 | 649.3 | 551.1 | 33.24 |
| Prepared | 347.4 | 450.1 | 531.2 | 94.59 |
| Prepared | 379.7 | 483.0 | 525.4 | 76.09 |
| Ordinary | 487.7 | 603.4 | 524.9 | 32.39 |

All four completed 120 commits with six owners and no invalid or partial
returns. Prepared admission includes eight additional warmed fragments.
Mesh bytes rose from 8,663,072 to 9,468,992. Image bytes stayed at
37,795,840. The small sample supports comparable initial readiness here.
It cannot predict gameplay or a different PC.

Both prepared passes and a late arrival hit six meshes, 90 images, 61
roughness maps and six atlases. Instrumented mesh decode, texture conversion,
roughness generation, ordinary fitting and BRK compilation stayed at zero.
An extra unavailable source triggered only one mesh miss while six valid ships
continued for 120 commits. The negative fixture omits the only row that advances
damage, so it checks absence of fabricated damage. The complete fixture still
requires all tiers. See `fleet-comparison` and `fleet-negative-pass`.

All eight children replayed separately with four fragments preloaded per
family, one GPU cache hit and zero misses in each run. The first applied
custom heavy state took 16.1–63.5 ms from release (zero to two frames).
See `fragment-check.log` and `fragment-rest.log`.

All four native insertion gates passed 60 commits each in
`native-insertion/addon-53c-dec19-*`. Replacement suppressed 360 cohort
and 60 single draws. Both additive checks suppressed zero. After the asset
edits invalidated the native-light receipt, the queue, decoder and standalone
observer passed again. Untimed read-only preflight passed with recording off
for both the selected and calibration profiles. No live game or packaged
checkout was run for this evidence.

## 5.3f launcher checks

The development publisher passed 6,502 checks across 124 fields in 16
sections, including the existing live calibration features. The real CMD and
the compiled executable both opened from the Windows directory and closed
normally. No user window was closed. A deliberately held copy prevented
replacement, preserved the previous executable and succeeded on retry with
an identical rollback file.

The forms checked first run without a selection, the missing-input message,
save before preparation, an unsaved launch snapshot, a read-only profile,
two conflicting mods in both orders, refresh, no mods, cancellation, bad
selection recovery and restoring an earlier generation. Keyboard checks used
Ctrl+1 through Ctrl+4 and focus checks for each eligible tuning control.
Test forms exercised the 850 by 560 layout at 100, 125, 150 and 200 percent.
A separate 125 percent pass forced the high-contrast code path and checked
the system palette for the launcher, heading and help text. These were
in-process scaling and palette tests. Windows display settings stayed intact.

The player and development builds share the form. Only the development build
includes the original curved proof controls and test harness. The player
version started with an empty selection, used the installed file checks and
opened and closed from an unrelated working directory. A package update in a
disposable copy changed the two launcher executables and manifest, preserving
the profile and active selection byte for byte.

## 5.3g portable player

[Private checkout and dependency review](../UE_PLAYER.md) · [Allowlist](../../tools/release/ue_modules.json) · [Clean staging test](../../tools/release/verify_ue_stage.py)

The player has a separate entry point and a UE-only native launch target.
The two x86 path harnesses passed 15 checks apiece, including a non-ASCII
parent and rejection of the other add-on name. The original Remix controller
is built separately. The UE session records the actual light component hash.
It no longer assumes a development-only gate DLL exists.

The package contains 91 project Python modules as bytecode, 22 Shipping
renderer entries and 17 Progressive-01 entries. It uses a distribution
of CPython 3.12.14 verified against the upstream lock, NumPy 2.3.5,
Pillow 12.3.0 and Shapely 2.1.2 with GEOS. The stage omits build tools,
development launch scripts, local installation metadata and private inputs.
The first isolated preparation uncovered a missing live-camera module.
The allowlist was corrected and preparation exercised again. The build
checks its qualification records before staging. Installed startup checks
the manifest and game directly.

Final private manifest SHA-256
`a299cadace6852a4625305c9f3bad8038a95bd88362514b2affffeadc2e5357e`.
The 1,413 listed files total 339,900,531 bytes. Including `package.json`
the clean folder has 1,414 files and 340,136,146 bytes. User data and
prepared assets are outside these counts. No public ZIP or release.

In a fresh `Game Ω é` directory the verifier supplied only seven reference
game and graphics files. It restricted PATH to Windows, pointed Python's
environment at missing locations and launched the compiled app from outside
the game. Read-only verification created no writable state. Both a missing
DLL and a modified DLL failed. A real graphics switch interrupted before
play recovered through the installed launcher. Repeating restore succeeded,
all seven hashes matched and no run evidence remained. The test exercised
the host, receiver and controller configuration up to simulated readiness.
It did not launch SFC or confirm gameplay. See `stage-check-final.log`.

## 5.3 standalone and installed checks

The packaged builder in a separate Unicode path used the two game model
directories, roster inputs and original damage maps. A retry after the
missing-module correction took 419.954 s with 190 new and two reused
resources, then 4.015 s with zero new resources. It produced the same
generation as the development builder. Both prepared models have two
layouts with matching artwork. There are eight fragment meshes and all
12 Progressive-01 stamps. The injected update test left the selection and
profile unchanged.

The [staged replay](../../tools/release/replay_ue_stage.py) supplies saved
fleet data from a separate measurement harness. No captured data ships.
An initial fixture imported a checkout copy of the breakup preloader. Its
measurements were discarded. With manifest-based resolution all 65 observed
player modules loaded inside the stage, along with its Shipping renderer and
receiver. Each case returned six valid owners over 120 commits, with no
invalid or partial returns, six mesh hits, 90 image hits, 61 roughness hits
and six bound atlases.

| Installed case | First insertion after release | Extra preparation |
| --- | ---: | --- |
| Prepared | 2,116.4 ms | None |
| One late arrival | 1,086.6 ms | None |
| Unavailable seventh source | 763.5 ms | Only that mesh attempted |

The installed trials ran under varying concurrent load. They were slower
than the development comparison above. These three observations cannot
establish a packaged speedup or isolate the cause. The standalone runs
preceded the final controller-path and startup metadata fixes. The final
stage passed the isolated boot and recovery tests separately. See
`installed-gpu-locked/summary.json` and `installed-gpu-locked.log`.

After the native launcher and metadata fixes, the separate development
single and cohort gates each passed additive and replacement runs with
60 commits. Each cohort admitted six owners and each single admitted one.
Only replacement suppressed original draws, 360 and 60 respectively. A
concurrent native observer run had failed the owner reuse timing check.
The separate repeat passed without relaxing that assertion. An unrelated
benchmark child-exit race was reproduced and fixed using Windows job
accounting. See `native-insertion/addon-53g-final-dec19-*` under the UE tree.

The verified stage was moved once to the previously absent `SFCUE` folder
of the separate return test copy. The launcher reads an independent copy of
`progressive-01-20261216.json`. Only the prepared pilot data moved with it.
The test mod stayed behind. The installed builder selected
`503f3b94334cd876e74e93efc2ce7fa5e92bec5e972843f550ef3eac8434cd4d`
in 3.515 s, reusing 192 resources, four layouts and four artwork mappings,
with zero warnings or fallback. The visible launcher reported ready, that
profile, two layouts per model, no mods and recording off. The window closed
normally. The executable and command-line status agreed. See
`ready-for-sponsor.log`.

### Evidence storage

A late aggregate inventory found 23.19 GB. Removed only this run's temporary
staging copies, repeated inputs and derived definitions once their results
had been recorded. The list of 50 targets is in `temporary-cleanup.txt`
(5,273 files, 3,567,008,038 bytes). The prepared pilot moved to the test
add-on. Earlier evidence, rollback inputs and active builds stayed intact.
The new development replay check counted 19,355,110,904 bytes across UE
and prior evidence trees. It rechecks the existing 544 MiB allowance before
each case and before clean staging. A simulated full allowance stopped the
check. This estimate is shared across runs and does not lock out another
process. It never gates untimed play with recording off.

### Final verification

The focused suite ran 516 tests in 117.169 s, with 515 passing and one
skipped. See `suite-verified.log` in the local enhancement checkout. The
development replay test blocks a second case at the evidence limit and
checks that the first completed summary is still readable. The installed
player check and both untimed development preflights passed with recording
off. All 46 protected files matched, as did the separate comparison of the
development profiles, active marker, game executable, SFC, dgVoodoo and
ReShade configurations. The installed profile is a copy. The original
selection and all saved profiles stayed in place.

### Sponsor checkout pending

Use the installed launcher with the prepared FCA and Lyran PF pair and a
mixed fleet. Inspect struts, nacelles, progression, repair and breakup. Watch
the first swap as well as repeats. A separate mod replacement and fallback
pass still needs observation. Keep these distinct from the prior 5.2
gameplay acceptance. No complete roster build, new gameplay result,
independent clean PC or public distribution approval is claimed.
