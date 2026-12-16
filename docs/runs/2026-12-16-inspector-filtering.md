# FCA prepared atlas filtering and intact profiles, December 16

The installed inspector now decodes sRGB colour and heat before bilinear sampling and encodes them after linear blending. Alpha, roughness, tangent normals and both height bytes stay linear. There was no brightness adjustment. A black/white midpoint formerly returned 128 and now returns 188. The profile reader checks the four optional breakup-only values before removing them from its in-memory copy. The two real profiles produce the same validated intact settings. No fragment effect is simulated.

## Evidence

Local evidence is under `artifacts/inspector/parity-20261216-v2` in the tools checkout. The original lead-checkout record is `docs/runs/2026-12-16-inspector-parity.md` with inputs under `artifacts/ue-foundation/inspector-parity-dec16`. Preserve both. The previous installed Python files are retained in the new evidence folder under `previous`.

- Replayed the copied FCA with the retained SourceReader packet using audit.py. Both profiles matched corner UVs, all 32 ordered sites (10, 13, 9 first hits), 1024 × 2455 lookup a69d7475d393 and packed planes f86a1832f84e byte for byte. Selection identity 87c7237b9b61.
- Ran the retained comparison against the previous reader and original stills, then against the deployed reader and fresh stills. Removed the old in-memory trial and added local absolute-error statistics. See before.log and compare.log. The calculated reference interpolates lookup UVs within chart tags before sampling the material sheets. The inspector resolves material texels first and filters that texture again. These differences survive the transfer-function fix.
- Used a byte-identical camera.json, fresh outputs and both profiles for GPU runs. The adapted gpu.py rejects existing files. The packaged clean UE control in basegpu.py gave 0.5274 mean absolute error out of 255 on the visible union, compared with 0.528 previously. No pixels exceeded 10. The direct inspector stills ue-0 through ue-3 and break-0 through break-3 are 1280 × 960. Maximum channel differences between profiles were 2, 2, 1 and 1 respectively. Compared with the previous inspector, 0, 18, 245 and 925 pixels changed by more than 10.
- The retained camera matrix in the lead checkout's UE evidence matched only the baseline clean wrapper scene and receipt. No matched damaged gameplay GPU series was identified. Damage signal comparisons below use calculated gameplay samples. The UE screenshots show inspector output. No live game or breakup qualification.

## Camera-weighted material results

Each pair gives the previous and corrected result in percent. Totals use alpha-weighted linear signal relative to the calculated reference. Local error is the sum of absolute channel differences divided by total reference signal. Opposite errors can cancel in totals.

| Stage | Emission total | Colour total | Local emission error | Local colour error |
| --- | ---: | ---: | ---: | ---: |
| Light | 95.91 → 100.59 | 95.65 → 99.15 | 11.06 → 11.17 | 15.85 → 15.90 |
| Medium | 94.78 → 99.73 | 94.33 → 98.99 | 13.79 → 13.67 | 18.13 → 18.02 |
| Heavy | 95.20 → 99.95 | 94.98 → 98.84 | 12.80 → 12.54 | 16.08 → 15.90 |

On the union of painted pixels, 99th percentile absolute emission errors rose from 0.00584, 0.01840, 0.04320 to 0.00714, 0.02095, 0.04328. Maximum errors fell from 0.221, 0.402, 0.632 to 0.179, 0.328, 0.548. The light-stage local error increased slightly. Further improvement would require evaluating chart-aware filtering in the inspector, a separate renderer decision.

| Stage | Visible sites detected | Half-alpha IoU | Integrated alpha ratio | Roughness ratio | Normal median / p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Light | 5/5 | 97.70% | 100.20% | 99.89% | 1.98° / 10.08° |
| Medium | 16/16 | 98.07% | 99.99% | 99.76% | 2.30° / 11.64° |
| Heavy | 25/25 | 98.08% | 99.94% | 99.79% | 2.03° / 11.58° |

These measures were unchanged. Visible sites require more than five projected pixels over half alpha and a visible change over 10 channel units. Normals use a common tangent frame above half coverage.

## Standalone check

29 inspector tests and strict preview-prepared-atlas validation passed. The two changed Python readers were deployed to C:/Project/SFC-Model-Inspector. The MCP harness mcpcheck.py used the installed Inspector client and its dedicated viewer. The profile picker selected progressive-01-20261216.json and progressive-01-break-flicker-20261216.json in turn. Captures mcp-ue-0…3 and mcp-break-0…3 have adjacent state JSON. Same camera pose as the fixture, distance 32, rig 0°, native MCP resolution 1430 × 1080. Maximum channel differences between profiles were 1, 2, 1 and 2. Pilot-02 manual placement, rotation, reflection, 0.8× scale and anchor survived the round trip. The restored fast capture matched byte for byte. The viewer and UE helpers exited.

Protected before/after hashes matched for 54 files including appearance profiles, selection, installed controls, sheets, art, FCA and art configuration. The original 155 baseline files matched. Retain the original evidence and the separate working directory. No game files, settings or artwork were edited.
