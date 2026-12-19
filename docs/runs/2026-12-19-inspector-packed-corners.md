# FCA break model inspection, December 19

Branch `codex/inspector-native-polygons` based on b14cc35 includes native polygons and packed corners. [Inspector procedure](../../tools/model_inspector/README.md#break-model-corners) and [OpenSpec tasks](../../openspec/changes/inspect-sfc-models/tasks.md).

## Diagnosis

The 32-bit vertex read combined two unsigned 16-bit fields. The FCA break probe in tools/ue_wrapper/atlas_mesh.py reads the low word. The independent Blender reader in addon/io_scene_sfc_mod/mod_format.py reads the vertex at offset 0 and groups break polygons by the word at offset 2. The copied FCA_BRK.MOD matched the probe's pinned digest. Before the fix, it failed with Unsupported corner. A separate binary scan found global vertex indices up to 3496 and four consistent piece IDs. No per-piece vertex rebasing is needed.

| Piece | Global vertices | Triangles |
| --- | --- | ---: |
| 0 | 0 through 1516 | 2923 |
| 1 | 1517 through 2055 | 889 |
| 2 | 2056 through 2594 | 889 |
| 3 | 2595 through 3496 | 1669 |

The shared reader checks bounds on the vertex field and consistent IDs across a polygon. A fan inherits its source piece on each triangle. Nonzero partitions participate in exact correspondence and ordered hashing, including when the caller supplies no source digest. Existing zero-piece and packet-only keys are unchanged. A packet without piece information cannot prove a partitioned match. The viewer consumes ordinary triangle triples and material groups. No bridge or rendering protocol changes.

## Verification

The ignored directory artifacts/inspector/packed-1219 holds probe.py, library.py, the temporary reference, protected hashes and captures indexed by packed.log and planet.log. The reference copies all original bytes except the high corner words, independently cleared before decoding. The FCA has 3497 points, 6370 triangles, 58 resolved diffuse and 31 resolved illumination bindings. All source and reference points, corners, normals, UVs, material rows and triangle offsets matched.

- Fast MCP at yaw/pitch 0/10, 135/40 and 255/-35, zoom 1 and 841 x 635, had zero differing RGB pixels in each pair.
- Standalone UE at 135/40, zoom 1 and 1430 x 1080, also had zero differing RGB pixels.
- All 409 MOD files under the copied Models root decoded, including 136 break files. 224 previously rejected files decoded. The other 185 retained identical geometry and ordered hashes across their variants. This was a geometry scan only.
- The original mixed planet and both Blender exports again matched the fan reference at all three fast angles. 33 inspector, seven geometry and seven damage-library tests passed. Strict OpenSpec validation passed.
- Installed only src/assets/sfc_mod_geometry.py to C:/Project/SFC-Model-Inspector after verifying the rollback copy in C:/Project/SFC-Inspector-Rollbacks/20261219-before-packed. The installed MCP reproduced the 135/40 fast RGB result and showed a manual Pilot-02 stamp. The other 60 installed files matched their hashes. The viewer and UE helpers exited.

This verifies assembled inspection. Separate piece controls, live gameplay and animated breakup are outside this check. If separate piece viewing is requested, carry the retained IDs through the viewer selection interface.
