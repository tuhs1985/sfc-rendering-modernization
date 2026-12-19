# Two damage layouts per ship model, December 16

Local branch `codex/damage-layout-variants` from b14cc35. The active single-layout library, installed art inspector and saved profiles were left in place.

## December 17 active selection

At the reported duplicate-scar test the selected index still held one layout per model, two entries total. The requested count alone did not activate the new layouts. The launcher now displays the active count per model and asks before launching with a different pending count. The window self-test passed. Prepared and enabled both verified layouts for FCA and LPFT using the normal selection command with cached inputs. Four custom entries, none unsupported. Saved break-flicker profile hash unchanged. Rechecked eight pieces and both inspector data sets offline. Standalone UE with the actual active directory and break-flicker profile produced distinct FCA keys 19faf22efd4d and 035ba161ca04, 120 commits, zero partial or invalid and a complete damage/repair cycle in native-insertion/variants-active-dec17. Untimed preflight passed. The sponsor subsequently confirmed visually distinct damage at breakup in game. Recording was off and no live owner log remained. A repeat offline check matched both FCA lookup hashes to the standalone UE owners and verified all four fragment pairs with distinct coordinates. This does not identify the live owners or qualify mission restart.

## December 17 calibration preflight

The two-owner profiled replay cannot publish the normal six-owner qualification. After the launcher rejected the stale receipt, restored 11 source files to the exact LF bytes in the Shipping receipt. Repeated standard additive and six-owner replacement checks in native-insertion/calibration-dec17-False and calibration-dec17-True. Both had 60 commits and zero partial or invalid results. The native light source inventory also gained sfc_mod_materials.py. Reran tools/remix_runtime/light_discovery.py successfully. Untimed run_calibration_session.py preflight passed with progressive-01-20261216.json, recording off. No game launched. Verify this entry point after branch switches because Git can convert line endings. The active library still had one layout per model.

## How to use

In the appearance launcher choose Damage projection, a saved Surface stamps profile, Progressive 01, FCA + Lyran PF, and **Layouts per ship model** set to 2. **Prepare & enable library** explicitly replaces the local selection after verification. Preparation runs offline and can take several minutes. Selecting 1 and preparing again restores single-layout behavior. Disable library for ordinary damage. Stations retain one layout. Existing selections without a count behave as before. The development range is 1–4 to limit multiplication of preparation time and disk use. Only two layouts per model have been exercised with the release art.

Each model path has its own set of active ship owners. The first qualified lookup reserves a least-used available layout under a short lock. Order can depend on which worker finishes first. Camera and damage level do not participate. Missing layout on a later LOD permits ordinary fallback without changing the reservation. A broken custom binding can still use verified original artwork. Retirement frees the choice while retaining staged data by exact parent revision for late fragments. Lookup starts after base publication. No new game wire fields.

## Reproduction and results

Use the documented Windows Python in the repo root and the following scripts in tools/ue_wrapper. Proof label variants-dec16 occupies 200,277,189 bytes in the local curved-layouts folder. Use fresh GPU output directories.

- Run `damage_selection.py prepare --label variants-dec16 --variants 2 --scope pair --profile artifacts/ue-foundation/appearance/profiles/progressive-01-20261216.json --pack art/damage/Progressive-01/pack.json`. All four custom mappings built.
- Run `check_damage_variants.py --label variants-dec16 --capture artifacts/ue-foundation/break-damage-20261211/qualification-02/stream/received`. The two captured FCA bindings agreed with the inspector on stamp IDs, UVs, lookup bytes and material sheet bytes. All eight saved pieces matched their retired parent with distinct UVs per equivalent fragment. LPFT inspected offline. Percentages below are exposed surface estimates from the packer, independent of viewing angle.

| Model and layout | Scars | Light | Medium | Heavy |
|---|---:|---:|---:|---:|
| FCA 1 | 32 | 0.74% | 3.33% | 9.07% |
| FCA 2 | 34 | 0.70% | 3.36% | 8.84% |
| LPFT 1 | 29 | 0.75% | 3.50% | 9.19% |
| LPFT 2 | 32 | 0.78% | 3.50% | 9.05% |

- Run `check_progressive_gpu.py artifacts/ue-foundation/native-insertion/variants-dec16 --label variants-dec16 --profile artifacts/ue-foundation/appearance/profiles/progressive-01-20261216.json`. Repeat the same gate with an empty temporary directory supplied by directory_for_session to disable prepared layouts. The two enabled trials verified distinct lookup hashes a69d7475d393 and 661ac9dfc120, bound keys 19faf22efd4d and 035ba161ca04, one full damage and repair cycle and one clean sibling.

| Standalone run in native-insertion | First commit ms | Longest base preparation ms | Misses after first |
|---|---:|---:|---:|
| variants-dec16 | 2469 | 259 | 5 |
| variants-dec16-off | 1875 | 254 | 8 |
| variants-dec16-off2 | 1937 | 264 | 6 |
| variants-dec16-on2 | 2000 | 257 | 6 |

Each run had 120 commits, zero partial or invalid, and at most one consecutive miss. The initial delay was smaller on repeat. This does not establish equal frame timing or live performance. The appearance self-test passed with two layouts and cancellation. Inspector compiled and data parity passed. Interactive switching, MCP end-to-end, matched rendered frames, live camera and mission transitions and portable checkout remain open. Next test two identical FCAs through repair and destruction, then enter a second mission.
