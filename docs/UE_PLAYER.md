# SFCUE private player checkout

[Appearance controls](UE_APPEARANCE.md) · [Ship quality presets](UE_APPEARANCE.md#ship-graphics-quality) · [Prepared assets and material mods](contracts/UE_ENHANCEMENTS.md) · [Test results](runs/2026-12-19-enhancement-preparation.md)

The December 22 development candidate adds independent [ship AA](UE_APPEARANCE.md#ship-graphics-quality). It was staged separately. The earlier installed player does not have this control. The [test record](runs/2026-12-22-ship-aa.md#3f--selected-rollout) identifies the candidate and rollback.

## Play on the test copy

Open **SFCUE → SFCUE-Configure.exe** beside the supported, separate copy of
Starfleet Command Orion Pirates. On **Play**, check the game folder, selected
profile and preparation summary. Choose **Launch SFC** and approve the
Windows launch prompt if requested. Leave the window open for live tuning in
**Advanced**. Exit SFC normally. Play is untimed with recording off.

First run can use the defaults. **Launch SFC** takes a temporary snapshot of
the current controls. Use **Save As** to make a profile for preparation or
**Save** to keep an adjustment. A prepared profile is selected when available.
Reopening the launcher does not rebuild the library.

This private stage expects the pinned SFC executable, the tested x86
dgVoodoo 2.86.5 pair and ReShade 6.7.1.2133 DLL. Keep the game and wrapper
dimensions aligned, hardware D3D11 and the qualified 8x insertion profile.
**Check files** verifies the installed package and game requirements.
It does not install a graphics stack. A passing check still needs a live test
on the target GPU.

## Optional preparation

1. Choose a saved profile. For a material override, place a declared
   [data-only mod](contracts/UE_ENHANCEMENTS.md#optional-material-mods)
   under `SFCUE/mods/<id>/`. Select and order mods on **Mods**. A later
   valid entry takes priority per image or roughness map.
2. Open **Enhancements**. Begin with **FCA + Lyran PF** and two layouts.
   Pick Progressive-01 for the new artwork or test the original damage maps.
   Use **Estimate size** before trying the entire roster.
3. Click **Build enhancements**. The builder uses saved settings. Cancellation
   leaves the active generation in place. A successful build selects the new
   generation for the next session. A repeat reuses matching assets.
4. **Restore previous** returns to the last verified selection. **Disable**
   stops using the prepared library and leaves the files available. Neither
   action changes the profile.

When an installed asset changes, a stale override cannot be trusted. The
reader tries the next valid source for that asset, including on-demand
conversion and original damage art. SFC keeps drawing an unsupported ship.
Rebuild after changing a pack or mod to select the new bytes.

## Recovery and updates

Wait for SFC to exit. Use **Restore game graphics** on Play after an
interruption. A second restore is safe. Keep the recovery records until the
restore succeeds. The installed launcher also accepts `--check` and
`--restore`. Both return zero on success. From the game directory in
Windows PowerShell, run the following for a read-only check.

```powershell
$launcher = (Resolve-Path '.\SFCUE\SFCUE-Configure.exe').Path
(Start-Process -FilePath $launcher -ArgumentList '--check' -Wait -PassThru).ExitCode
```

Keep `appearance/`, `data/` and `mods/` when replacing the immutable
package. They hold user profiles, selections, reusable data and recovery
state. Close the launcher, restore graphics first and keep a rollback copy
of the previous package. Verify the replacement before playing. Do not
overlay an obsolete immutable file set. Unexpected files fail verification.

## Build and verify a private stage

From the repository root on the development machine, use a fresh directory
under `artifacts/`. The staging command needs a qualified UE 5.8.4 Windows
Shipping build, the native light component, both single and both cohort
qualification records, the x86 and x64 runtime inputs, the local engine
notices and the pinned CRT recipe. Use the build environment documented
in the [repository guide](../README.md). The build interpreter below runs
only on the development machine.

```powershell
$python = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$stage = 'artifacts/ue-foundation/player-review/SFCUE'
$cache = 'artifacts/ue-foundation/enhancement-check-dec19/portable/build'
$engine = 'C:/Project/Dependencies/UE_5.8'
$game = 'C:/Project/SFC Modernization/SFC-Remix-Return-Test'
& $python -B tools/release/verify_ue_stage.py --stage $stage --build $cache --engine $engine --game $game
```

The [verifier](../tools/release/verify_ue_stage.py) builds in a temporary
game folder with spaces and Unicode characters. It checks missing and
modified inputs, host and controller setup, interrupted graphics restoration,
a second restore and file hashes. Only a clean verified **SFCUE** directory
is promoted. To recheck an unused stage, omit `--build` and `--engine`.
Never run this destructive-fixture check on an installed player. Use
**Check files** there. The [replay harness](../tools/release/replay_ue_stage.py)
is separate development tooling and supplies its own six-ship inputs.

The installed preparation worker can run without the UI. From the game
directory, the following command reads the selection. For a build, use
`prepare` in place of `status`, supply `--profile` under the installed
profiles folder, `--scope pair`, `--variants 2` and the chosen `--pack`.
Repeat `--mod` with each enabled ID in order. The same worker provides
`estimate`, `rollback` and `disable`.

```powershell
& '.\SFCUE\python\python.exe' -I -B -X utf8 '.\SFCUE\code\src\launcher\ue_player.pyc' status
```

## Dependency review

| Input | Source and verification |
| --- | --- |
| Project entry points and renderer | [Stage builder](../tools/release/stage_ue_player.py), [module and asset allowlist](../tools/release/ue_modules.json) and [installed roles](../src/runtime/release_manifest.py). Compile the launcher and native controller at build time. Compile project modules to bytecode with relative filenames. |
| CPython 3.12.14, NumPy 2.3.5 and Pillow 12.3.0 | [Upstream distribution and hashes](../tools/release/python-dependencies.json). Reject a copied development runtime. Keep the local interpreter isolated with `python312._pth`. |
| Shapely 2.1.2 and GEOS | [Pinned Windows wheel](../tools/release/ue-python-dependencies.json). Keep package licenses, including GEOS, with the installed distribution. |
| UE, native dependencies and graphics | Retain the Shipping notices, selected engine and SDK licenses, native component notices and checked CRT inputs. The game and its existing graphics stack come from the test copy. |
| Damage artwork | The allowlisted Progressive-01 pack ships separately from user-generated layouts. Original game textures are read from the supplied game. |

The manifest checks local integrity. It does not establish distribution
rights. Review `Third-Party-Notices.md`, `notices/`, the Python package
licenses and `runtime/ue/NOTICES.txt` before any external distribution.
Public redistribution, independent-machine compatibility and live sponsor
acceptance remain open.
