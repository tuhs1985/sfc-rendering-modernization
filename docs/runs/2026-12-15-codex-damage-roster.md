# Damage roster preparation, December 15

## Offline results

The copied game contained 409 MOD files. The two catalogs selected 98 distinct paths with one geometry level each. Exclusions were 136 break files, 14 fighter-only paths and 161 other files outside the eligible roster. HBS and IBS share a layout identity, giving 97 unique layout jobs. The independent offline reader checked every eligible path against its disk geometry, source digest, saved appearance, scale and artwork.

| Family | Eligible | Pilot-02 | Prepared original artwork | Ordinary fallback |
| --- | ---: | ---: | ---: | ---: |
| Ship | 77 | 75 | 0 | 2 |
| Pseudo-fighter | 3 | 3 | 0 | 0 |
| Station | 18 | 0 | 17 | 1 |

All 78 custom mappings used the three-stamp pack. Stations use their original family artwork. MDD and MDM (Orion Beast Raiders) and HSB (Hydran station) produced valid placements but could not fit an atlas at the half-rate floor. The reader returned no prepared entry for each. The game still uses its existing workflow. Live fallback and appearance await Phase 5.

## Cost and scope

Eight parallel offline workers populated an empty isolated cache in 609.52 seconds. The first full selection finished at 795.969 seconds including that preparation and retries. The launcher itself runs serially, so this is an audit timing. The warm selection took 17.563 seconds, reused all 98 layout references and all 78 card mappings, recognized the three cached overflows and did zero layout or atlas builds. Both selected the identical index and artwork. The diagnostic directory used 2,527,679,140 bytes excluding report.json. Largest reported individual layout worker peak was 625,737,728 bytes. No per-frame or game startup costs were measured.

The initial workers exposed seven atlas overflows. The bounded retry used for stations was extended during the cold pass to both original and custom ship atlases. Previously successful atlas data was retained. FBB fit at 1.7 samples/m and KBB, KCV and MLC at 1.9 instead of 2.0. Retry only adjusts atlas resolution. The fallback token combines layout hash and fit policy so a different layout or revised policy retries. Bump the policy when changing the packing rules. The warm pass also checked the corrected custom progress total of 78 rather than counting original-art stations.

196 damage tests, four roster census tests and seven curved layout tests passed. The synthetic test verified all 600 lookups, a 168,491-byte flat representation and pages bounded to 65,536 bytes. The separate FCA and LPFT card replay passed. Six profile hashes and enabled.json matched before and after. No live switch, window replacement, gameplay or GPU proof. The pending FSB visual review remains separate.

## Reproduction

Run from the repository root with the documented Python environment. Use a fresh label for a new run, or append --audit-only to verify the retained roster44 data without building again.

```powershell
& "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe" -B tools/ue_wrapper/check_damage_roster.py --game "C:/Project/SFC-Remix-Return-Test" --profile "artifacts/ue-foundation/appearance/profiles/surface-packing-proof-20261212.json" --pack "../SFC-Damage-Art-Review/Pilot-02/pack.json" --label roster44 --workers 8
```

Local evidence under artifacts/ue-foundation/data/curved-layouts/v2-roster44 includes inventory.json, workers.jsonl, cold and warm events and markers, and report.json. Keep model data local. The audit takes a new directory and does not switch the launcher's library selection.
