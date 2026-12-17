# Damage texture packs

## Current packs

The December 16 update rebuilds all three Rupture A stages and reduces glare on Photon B and D Light, Rupture B Heavy and Phaser B Heavy. Existing manifests and placement scales still apply. The original sheets remain available at the damage-art-v1.0 tag.

- [Progressive 01](Progressive-01/pack.json) contains 12 identities across three tiers. Rupture, Phaser and Photon occupy rows one through three. Row four stays empty. Keep [relief.json](Progressive-01/relief.json) beside the manifest.
- [Scuffs A 02](Scuffs-A-02/index.json) contains 16 independent, non-emissive surface marks. Use the [placement table](../../openspec/changes/archive/2026-12-16-author-progressive-damage-stamps/design.md#approved-scuffs-a-02-placement-scales) for reference.

Both manifests supply `width_m` for the full cell, including transparent padding. Apply it once at 1×. Progressive tiers share a frame so the visible scar grows inside it. The A widths are approved. B–D use the reviewed trial widths pending further scale tuning. Scuff widths already include their approved multipliers.

Older inspector builds may use a 10 m default for all static marks. Support for reading the scuff widths and persistent gameplay layering is separate from this asset release.

## Authoring and earlier pilots

[Authoring workflow](AUTHORING.md) — Create structural damage in 3D, finish it in 2D and review the exported stamps in UE.

In SFC Model Inspector, open a model and select **Damage → Open artwork**.

- [Pilot 02](Pilot-02/pack.json) has Rupture A, Phaser A and Photon A at three severity levels. Keep [relief.json](Pilot-02/relief.json) beside the manifest. The other 13 cells are reserved.
- [Scuffs A 01](Scuffs-A-01/index.json) has 16 static surface marks with no emission.

All sheets are 1024 × 1024 with registered 256 × 256 cells. Use explicit colour alpha, DirectX tangent-space normals and linear roughness and height. The 16-bit height maps are authoring references. The inspector uses normals for shading. See the [qualification record](../../docs/runs/2026-12-15-pilot-02-qualification.md) for scale and placement limits.

From the repository root, check the packs with the project Python environment.

~~~powershell
python -B tools/model_inspector/check_damage_pilot.py art/damage/Pilot-02 art/damage/Scuffs-A-01
~~~

Only the authored texture maps and their manifests are included. Keep game assets, source references and local review captures outside this directory.

## Rebuilt pilot verification

See the [Q01 qualification](../../docs/runs/2026-12-15-rebuilt-pilot-qualification.md). For a directly baked pilot, append `--bakes path/to/bakes.json` to the fixture check and pass the rebuilt folder as the first argument. Omit this option to retain Pilot 02's height-gradient test.

Use one entry per identity and tier, keyed like `rupture-a/light`. Each entry names `normal` and `surface` files relative to the JSON and a numeric `gain` in height codes per unit of surface red. Both files are 1024-square little-endian float32 RGBA passes for a single 256-square cell. Normal RGB encodes DirectX XYZ in [0,1]. Surface blue identifies projected material. Enable `flip_backfaces` only for passes with uncorrected backfaces. Optional `height_weight` and `normal_weight` files contain one float32 channel at the same resolution, exported from the finishing pass before downsampling. Keep the projection data local.
