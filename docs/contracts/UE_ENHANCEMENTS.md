# Prepared UE enhancements

[OpenSpec](../../openspec/changes/automate-library-damage-layouts/tasks.md) · [Source and lifetime](UE_SOURCE.md) · [Damage atlas](../DAMAGE_ATLAS.md)

## What matches

The caller supplies the trusted wrapper folder. Development uses `artifacts/ue-foundation`.
The [private player](../UE_PLAYER.md) uses `SFCUE` next to the test executable.
The inspector and gameplay share the same reader. The builder treats game
assets as read-only. Temporary graphics switching belongs to the session
and recovery code.
A session pins a generation. A later successful build applies to a new session.
Neither opening the inspector nor starting a game runs a build.

A logical address contains the resource kind, normalized game-relative path,
detail level, fragment or channel and optional mod ID. A recipe also pins the
producer version, original file SHA-256, relevant companion digests and baked
settings. Objects are immutable bytes with a checked byte count and SHA-256.
Paths, timestamps and native object handles alone cannot demonstrate a match.

| Resource | Dependencies | What remains live |
| --- | --- | --- |
| Mesh | MOD file, ordered vertices, polygon normals, groups, corner indices, normals, UVs and projection scale | Fresh owner, packet, revision, camera, pose and visibility |
| Materials | MOD and per-level binding table with sibling image names and roles | Current resource IDs, texture hashes and active secondary flags |
| Piece | BRK file, LOD, piece index, range, total faces and exact ordered geometry | Current parent and child, partition proof and actual damage state |
| Image | Original file and any matching override | Per-session memory budgets and GPU upload |
| Roughness | Effective colour pixels, dimensions, roughness level, strength, black, white, inversion and gamma | Light angles and intensity never invalidate geometry |
| Damage | Original artwork, feather, family, scale, placement, variant and card dependencies under the v2 atlas contract | Owner choice, progression, repair and fade |

The neutral decoder still validates packet bounds, checksum, frame and resource
associations. The prepared adapter compares all rendered words with a unique
disk level before supplying arrays. Omitted fields are native pointers,
padding and unused corner labels. Indexed pieces still require the native
partition proof. Only the existing scene service may acknowledge a transfer or
associate a definition with an owner. A miss uses the existing conversion for
that resource. If a required base resource is unsafe the ship stays native.

## Optional material mods

Put data under `mods/<id>/` inside the wrapper. Use a short ASCII ID containing
letters, numbers, dots, underscores or dashes. The first character must be a
letter or number. `mod.json` declares the allowed files. The following example
uses placeholders for the two lowercase, 64-character SHA-256 values.

```json
{
  "schema": "sfc.ue.material-mod.v1",
  "version": "1",
  "overrides": [
    {
      "kind": "image",
      "target": "assets/models/fca/rimaft.bmp",
      "source": "<original image sha256>",
      "file": "rim.png",
      "sha256": "<rim.png sha256>"
    }
  ]
}
```

An image can be a hull or illumination texture. Use `roughness` as the kind
for an authored roughness map targeting its diffuse image. Supply an opaque
grayscale image at the effective diffuse dimensions. The profile must enable
lit roughness maps. Manual inspector edits take priority. The last valid mod
in the player's ordered list wins for each target and kind. Disabled, missing,
wrong-source, changed or incompatible overrides fall through to the next valid
layer and then generated data. Unrelated assets retain their own recipe keys.
A new version needs a build. External executable code and arbitrary replacement
geometry are outside this material contract. Installed MOD changes require
matching live SFC geometry.

## Storage and recovery

`data/enhancements/objects` holds verified bytes. `recipes` contains resumable
per-input records. `generations` contains immutable `sfc.ue.enhancements.v1`
manifests. Only an explicit single writer publishes. It stages each new file in
its destination, flushes and replaces it, reads the contents back and finally
switches one selection. The operating system releases the writer lock on exit.
An interrupted build may leave reusable objects but cannot expose a partial
selection. Rollback verifies the prior generation before switching. No automatic
cleanup deletes old files. Reject absolute, network, parent, alternate stream,
reserved device and redirected paths. Treat the local wrapper as trusted storage.
The hashes detect corruption and stale inputs. They do not authenticate a publisher.

## Compact player storage

Explicit preparation may replace duplicate floating-point artwork with an SFCCARD1 index bound to the shared sheet planes. Readers retain legacy pack support. Opaque grayscale roughness can use R8 on disk and expands losslessly to BGRA before submission. Upgrade the reader before preparing compact libraries. Retain the old generation for rollback.
