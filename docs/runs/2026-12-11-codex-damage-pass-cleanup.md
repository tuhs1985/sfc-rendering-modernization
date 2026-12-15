# Damage appearance feedback and cleanup — December 11

Sponsor reports the latest damage appearance looks good and requests about 50%
more density. This is a visual pass for that checkout, not universal model or
fleet qualification. The requested density increase is recorded but not applied;
do not change scar size or other saved tuning to approximate it. Fleet checkout
was deferred for folder cleanup. Latest run: 20261212-033219-292609-in-game (UTC
folder name, December 11 Eastern). Its result has error=null, normal game exit,
renderer exit 0 and unchanged accepted/launcher settings. Controller exit 8 says
the target exited before controlled component removal; no helpers remain.

## Verified deletion
Removed 11,538,680,947 logical file bytes across 444 files:
- 305 obsolete UE package binaries, 10,899,821,720 bytes, from superseded build
  and rollback folders. The candidate, installed package and immediate rollback
  are excluded. Logs, receipts, source backups and profile metadata remain.
- 132 copied helper/graphics rollback binaries, 331,466,576 bytes, from 78 older
  runs with successful results, restored graphics/settings and no pending
  recovery. All run receipts and original geometry/texture captures remain.
- Seven old generated-texture Remix ZIPs, 307,392,651 bytes, last accessed
  November 15. Only obsolete archive-producer references exist; current runtime,
  vendor dependencies and tester alpha package are preserved.

305 UE paths were deduplicated and validated beneath the exact Shipping artifact
root before deletion. No recursive delete against a computed unchecked path.
351 empty directories removed. Installed package (27 files) and five saved
profile hashes verified unchanged. No game copy, original client/asset, source,
current qualification input or immediate rollback was deleted.

Detailed manifests under artifacts/: cleanup-20261211-obsolete-ue-packages.json,
cleanup-20261211-completed-run-helper-copies.json and
cleanup-20261211-obsolete-remix-zips.json. An old raw-triplet pruning plan was
considered but NOT executed; all sampled image/depth/owner captures remain.
Logical file bytes are not a promise of equal physical NTFS space reclaimed.

## Preflight and handoff
Fleet/performance and untimed calibration read-only preflights both pass after
cleanup. Governed core plus non-build UE evidence: 18,820,199,076 bytes against
20,000,000,000, leaving 1,179,800,924 bytes, or 609,375,580 after the existing
544 MiB reservation. The obsolete UE build-package cleanup also reduces disk
use but those Shipping files are excluded from this evidence allowance.

Next use the existing start_loading_checkout.cmd for the fleet run. Current
damage density is unchanged, so that run keeps the last visually accepted
appearance. Implement the requested density increase separately with original
scar sizes and all unrelated settings intact. No commit, push or merge.
