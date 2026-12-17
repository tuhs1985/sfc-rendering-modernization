# 4.3 — Three-stamp damage library selection, December 15

The launcher prepares a separate offline selection with original SFC artwork or a local pack. Only declared rectangles participate. The current packs declare rupture-a, phaser-a and photon-a. Each chart keeps its assigned stamp across light, medium and heavy damage. Physical dimensions and alpha affect mapping. Colour, roughness and illumination can refresh independently. The reader uses cached crops, so editing or moving a source pack requires an explicit preparation to update the selection.

The original verified atlas remains the fallback for unavailable custom data and for stations. A stale model identity rejects the lookup. Invalid input or cancellation before publication leaves the previous marker intact. Disable removes only selected.json. The WinForms self-test drove prepare, cancel and disable with a disposable process fixture. The real Python worker and reader were exercised separately against the copied game and saved surface-packing-proof-20261212.json. The active v1 marker and six profile files were preserved.

## Offline observations

Cold layout work took approximately 81 seconds on FCA and 7.5 seconds on LPFT, excluding atlas assembly. This work runs only on explicit preparation. The table reports mean sampled alpha in percent across 100,000 deterministic area-weighted triangle points per model including hidden geometry. It does not measure screen coverage.

| Art | Model | Chart tags | Light | Medium | Heavy |
| --- | --- | ---: | ---: | ---: | ---: |
| Pilot-02 | FCA | 36 | 1.773 | 6.907 | 18.862 |
| Pilot-02 | LPFT | 25 | 1.850 | 7.264 | 20.414 |
| Pilot-Photon-R4.1 | FCA | 36 | 1.755 | 6.919 | 18.254 |
| Pilot-Photon-R4.1 | LPFT | 25 | 1.832 | 7.259 | 19.658 |

Every stamp produced nonzero samples at every tier on each hull. Changing roughness reused both bindings. Changing width remapped them. Truncating the cached artwork selected original art. Missing and invalid source packs, stale identity, cancellation and disable were checked separately.

## Repeat

Use the project's Windows Python with -B and tools/ue_wrapper/check_damage_selection.py. Supply --game pointing at the verified copy, --profile pointing at the saved JSON and --pack pointing at the desired three-stamp pack.json. Omit --cache for a fresh preparation or use --cache verify43 to reuse local original charts. Tests copy artwork before perturbing it. Use the appearance build script and run the resulting executable with --self-test --root followed by the repository path.

194 damage tests and seven curved layout tests passed. The normal untimed calibration preflight passed after refreshing the shared geometry reader qualification with tools/remix_runtime/light_discovery.py. No game or renderer launch. This proof reuses chart positions and rotations and maps the new stamps within existing chart boundaries. It does not optimize the placements again for new silhouettes. Full-roster qualification, visual review of fit, normal/height shading and live consumption remain separate.

The separate check_library_process.py regression passed disk pressure, cancel/resume, interrupted selection, malformed input, junction refusal and independent regeneration of corrupt layouts and atlases. Windows required an out-of-sandbox rerun to create the temporary test junction.
