# Native MOD polygons, December 19

Branch `codex/inspector-native-polygons` based on b14cc35. [Reproduction procedure](../../tools/model_inspector/README.md#native-mod-polygons) and [OpenSpec tasks](../../openspec/changes/inspect-sfc-models/tasks.md). No engine build or game launch.

## Diagnosis and scope

The reader checked the entire MOD0 length against 112 bytes per record, advanced by 112 and required a 104-byte payload with exactly three corners. Stock Orion Pirates PlanetTemperate/Ert_brk.mod failed with Unsupported mesh layout while the independent triangle reference passed. The corrected reader checks the declared polygon count, each chunk type, size, count, bounds, finite attributes, vertex bounds and final cursor. It emits ordered triangles without changing the public Geometry shape or the WPF winding reversal and display V flip. UE continues to use original corner attributes and grouped indices.

The stock copy and Blender project's original had the same SHA-256 as the installed source. Independent record inspection found 714 vertices and 1,198 polygons (1,016 triangles and 182 quads). The first quad yields (16,3,4) and (16,4,6). Record 989 retains (685,685,707). All 1,380 triangles and 4,140 ordered corners matched reference_brk.mod exactly. Five active slots had 704, 17, 477, 109 and 73 triangles. The reader resolved ert_1_5.bmp and ert_1_6.bmp locally.

## Verification

The private run used the deployed desktop and MCP copied with the new reader and test driver. Stock versus reference decoded RGB results follow. Both Blender exports also matched the reference exactly at all three fast views.

| Backend | Yaw | Pitch | Zoom | Extent | Changed pixels | Max channel difference |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| Fast | 0 | 10 | 1 | 841 x 635 | 0 | 0 |
| Fast | 135 | 40 | 1 | 841 x 635 | 0 | 0 |
| Fast | 255 | -35 | 1 | 841 x 635 | 0 | 0 |
| UE offline | 135 | 40 | 1 | 1430 x 1080 | 0 | 0 |

Local ignored evidence in artifacts/inspector/native-1219 includes final.log with PNG paths, audit.py, compat.log and installed-stock.json. The regular test library has a different triangle-only planet. The test checks the stock digest before launching. The original game and Blender project were read only.

The standalone installation received only src/assets/sfc_mod_geometry.py. The previous reader is at C:/Project/SFC-Inspector-Rollbacks/20261219-before-polygons. The installed loader read the original path and its two bitmaps. The installed MCP separately opened the existing copied planet and placed Pilot-02 on the FCA. All 60 other installation files matched their pre-update hashes. Viewer and UE sessions closed.

## Correspondence and limits

Ordered geometry with a common source key matched the independent fan. Source-file digests remain distinct. Both exports contain the same multiset of oriented triangles including corner data after cyclic normalization, but their ordered corners differ. Keep exact matching and rebuild source-bound data for exported files. Material counts, stamp face lookup and UE chart indices all use the expanded stream. Hit testing skips zero-area triangles and chart adjacency skips collapsed edges. A synthetic stamp crossed the fan diagonal. No gameplay atlas was asserted for the planet.

The copied FCA, HCA and triangle-only planet produced identical geometry and hashes before and after. The separate SHA-pinned FCA break probe in tools/ue_wrapper/atlas_mesh.py uses 112-byte records and 16-bit indices for its single fixture. It is outside the inspector path. The initial FCA_BRK.MOD failure was subsequently [resolved and verified](2026-12-19-inspector-packed-corners.md). Larger polygons use Max-style fans without concavity repair. A pentagon was checked synthetically.

33 inspector, five geometry and seven damage-library tests passed. The focused OpenSpec change validated strictly. Remaining artist review task 4.6 is independent.
