# Damage texture packs

In SFC Model Inspector, open a model and select **Damage → Open artwork**.

- [Pilot 02](Pilot-02/pack.json) has Rupture A, Phaser A and Photon A at three severity levels. Keep [relief.json](Pilot-02/relief.json) beside the manifest. The other 13 cells are reserved.
- [Scuffs A 01](Scuffs-A-01/index.json) has 16 static surface marks with no emission.

All sheets are 1024 × 1024 with registered 256 × 256 cells. Use explicit colour alpha, DirectX tangent-space normals and linear roughness and height. The 16-bit height maps are authoring references. The inspector uses normals for shading. See the [qualification record](../../docs/runs/2026-12-15-pilot-02-qualification.md) for scale and placement limits.

From the repository root, check the packs with the project Python environment.

~~~powershell
python -B tools/model_inspector/check_damage_pilot.py art/damage/Pilot-02 art/damage/Scuffs-A-01
~~~

Only the authored texture maps and their manifests are included. Keep game assets, source references and local review captures outside this directory.
