# Rebuilt pilot qualification — 2026-12-15

Pilot-Q01 remains a local review candidate. Pilot 02 and all production layouts are unchanged. Evidence under C:/Project/SFC-Damage-Art-Review/QA04 includes the pack, raw-pass manifest, receipts, boards and replay scripts. No live gameplay was tested.

## Offline results

Both 17-file ZIPs matched their unpacked files. The candidate retains Pilot-Phaser-L01's two manifests, identical to Pilot 02. The only cleanup was neutralizing 13 nonflat normals beneath zero alpha in Light Photon. The original candidate failed that check. All nine corrected cells matched the Cycles projections within 0.0041 per decoded normal component and 0.55 height codes. The checker replays the saved finishing weights for Medium and Heavy Photon. All eight orientations per cell passed axis and slope checks. Deliberately inverted X and Y failed independently. The original height-derived pilot, 16 static scuffs and 65 damage tests passed.

Scale-Pale.png and Scale-Dark.png show the premultiplied reader at 256, 64 and 32 pixels. Bounds use alpha above 5% in chart metres. The last column counts pixels above half alpha at 32 pixels in tier order.

| Family | Frame | Light | Medium | Heavy | 32 px |
|---|---:|---:|---:|---:|---:|
| Rupture A | 36.32 | 10.78 × 9.65 | 18.59 × 13.48 | 30.64 × 24.83 | 34 / 96 / 328 |
| Phaser A | 43.64 | 26.08 × 11.42 | 34.43 × 16.88 | 36.14 × 19.60 | 6 / 58 / 101 |
| Photon A | 29.60 | 7.98 × 7.98 | 10.87 × 10.18 | 24.51 × 24.74 | 11 / 50 / 177 |

Keep the Light footprints for review. Thin Phaser loses relief first. Medium Photon contracts from 18.50 × 15.26 m in Pilot 02. Confirm the larger jump to Heavy before scaling other variants. Reader mip storage was 25,165,728 bytes and diagnostic upload 9,437,328 bytes for either pack. Warm median reads were 60.4 ms for Pilot 02 and 62.3 ms rebuilt under concurrent rendering.

## Standalone GPU and placement

The UE atlas diagnostic passed 12 fixed jobs and six refits including tier reversal, coverage, emission and roughness checks. The diagnostic samples alpha, red colour, red emission and roughness. It does not test the full material. The original offsets at FCA 52 produced 15.86% peak repeat for Phaser and only 89.56% minimum retention for Photon. The original FCA 152 Rupture missed a crossing. The nominal-width search tested eight angles and up to 25 offsets per family and chart.

| Crossing | Family | Degrees | Offset in frame units | Minimum kept | Peak repeat |
|---|---|---:|---|---:|---:|
| 52 | Rupture | 225 | 0, −0.24 | 93.78% | 4.70% |
| 52 | Phaser | 45 | 0, 0.16 | 98.33% | 3.68% |
| 52 | Photon | 270 | −0.16, −0.16 | 93.58% | 4.90% |
| 152 | Rupture | 225 | 0, 0.08 | 96.68% | 28.86% |
| 152 | Phaser | 225 | −0.16, 0 | 94.46% | 12.85% |
| 152 | Photon | 225 | 0, 0.16 | 96.54% | 15.02% |

Only 52 clears both 90% retention and 8% preferred repeat. Hold 152 for pylon-root fold inspection. Chart repeat includes hidden faces and is not a visible screen-space percentage. No offsets were published.

## Standalone Inspector

UE 5.8.4 rendered 80 offscreen FCA frames including controls and repeats. Rebuilt.png compares all stages cold and heated. Compare.png pairs the cooled sets. Heavy.png uses opposing 10° and 190° rig offsets. Wide.png compares Light at 4.8 times the camera distance. The 70-frame batch used Pilot-Phaser-L01. Four Q01 Light Photon rerenders differed by at most 2/255 and six reduced-tier repeats differed by at most 1/255. Clean bookends matched exactly. Independent frames do not establish live repair behaviour.

Wide pixels differing from clean by more than three channel levels increased from 207 to 631 to 2,035 for Rupture, 211 to 1,024 to 1,353 for Phaser and 121 to 272 to 1,535 for Photon. The rotated and mirrored Heavy Rupture versus a flat normal control differed at 20,150 pixels. The viewer and UE processes exited.

The placement diagnostics read existing chart data. Their lookup outputs are confined to QA04/Probe/Saved/Atlas/Cards and QA04/Refit/Probe/Saved/Atlas/Cards. No changes to atlas source, chart geometry, active placement or the original pilot.
