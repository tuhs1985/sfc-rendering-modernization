# Blind damage surface rebuild, December 13

Phase 2.2 and 2.3 evidence only. No publication or settings changes. The general worker uses the independent MOD decoder and existing roster surface, packing and rotation code. No FCA branch, bounded-index exceptions, preselected seed list, saved contact table or Blender import. First LOD and layout zero. After module initialization a Python audit hook restricts normal file opens during generation to source, profile, a fresh manifest, original art and code imports. This is a regression check on Python data access, not OS isolation. The child runs with -I -B in temporary wrapper storage and returns a receipt to the parent. No layout is installed.

Use the Python from the [damage benchmark](2026-12-13-codex-damage-benchmark.md), from the repository root.

~~~powershell
$game = 'C:\Project\SFC-Remix-Return-Test'
$model = Join-Path $game 'Assets\Models\fca\fca.mod'
& $py tools/ue_wrapper/damage_blind.py --game $game --source $model --profile artifacts/ue-foundation/appearance/profiles/surface-packing-proof-20261212.json
$report = (Get-ChildItem artifacts/ue-foundation/damage-benchmark/blind/tiers-28516*.json).FullName
& $py tools/ue_wrapper/check_blind_contacts.py $model $report
~~~

Only the second command evaluating the result imports historical joint identifiers. Original masks, colour and SI are sampled along paired chart edges. The chain metric counts connected shells joined by matching alpha over 5% on both sides of each link for one mark and one mask. Face-level connectivity does not prove pixel-level continuity inside a triangle.

| Hull | Joined edges | Marks | Marks spanning shells, light / medium / heavy | Heavy coverage | Peak edge difference | Generation + verification |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| FCA | 1411 | 36 | 7 / 11 / 12 | 19.18% | .068 | 68.5 + 11.9 s |
| KCL | 18 | 73 | 0 / 0 / 0 | 16.58% | 0 | 9.9 + 4.0 s |
| ZCL | 58 | 39 | 2 / 2 / 2 | 15.97% | .044 | 9.4 + 2.0 s |

Two independent 24-view sweeps, pilot sizing. Timings include concurrent work. The earlier LPFT and HCA smoke runs generated 25 and 37 marks respectively but had zero exposed crossing links. These are not held-out acceptance runs.

Ten of eleven historical component pairs exist directly. Five received sampled crossings. The remaining historical link 0–12 has no direct exposed edge. Mark 28 spans 0–11–12 on heavy ship art and six other masks. Mark 31 traverses 26–18–43–2 on heavy ship art. Do not force historical adjacency through buried faces. No residual fit warnings on these three controls. No evidence of every shell being painted, nor proof of all open boundaries, eligibility for live use or full fallback.

Next use an independent, automatically selected crossing challenge for unpainted joints, including both pylons. Verify distortion, physical gaps, unpaired boundaries and ordinary fallback by region before closing 2.2–2.3. Retain untouched asymmetric, PF and station cases for 2.4. Pilot target and tile are still benchmark values. General density calibration belongs to phase 3. 127 damage tests passed.
