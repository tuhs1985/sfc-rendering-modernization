# Deferred library lookup, December 15

## 5.1 boundary

The source reader preserves the original model filename per revision, even when a different model shares its decoded asset. Offscreen definition requests keep the associated damage family from the observed frame. In Surface stamps mode the service schedules optional intact-ship library reads after publication of the base catalogue entry. A separate two-thread pool handles these reads independently of the existing ordinary surface worker. If both readers stall, further library requests queue while ordinary preparation remains independent. Shutdown drains running reads.

The poller exposes prepared_binding(reader,revision) on DeferredSurface. It rechecks session, process, owner, revision, content, source binding and packet identity. Workers prove a unique ordered geometry match, model hash, family, LOD, artwork, scale and placement settings. Variant zero only. The retained result contains immutable identifiers, not a second copy of atlas pixels. A corrupt custom payload or missing binding uses the verified original atlas. A missing base atlas or stale identity yields no v2 binding. V1 remains readable in place and disabling v2 requires no profile or v1 rewrite.

The current UE material still uses the existing surface patch. No v2 stamps were drawn in game. Phase 5.2 must connect qualified bindings to the material adapter and map qualified fragments, including the same parent stamp choice. Revalidate the payload at consumption. Phase 5.3 must qualify the resulting GPU output and package.

## Verification

- 173 UE, 12 deferred surface, 196 damage and seven curved-layout tests passed. A deliberately stalled lookup did not prevent ordinary surface delivery or another owner's lookup. Retirement and changed packet identity invalidated results. No launch-time generation.
- The saved FCA IPC packet decoded 6,370 faces. The existing selection supplied 35 accepted v1 scars and the isolated Pilot-02 selection supplied 36 v2 charts with all three stamp IDs. A station-family query for the FCA returned no binding. The FCA and LPFT temporary-copy test exercised missing custom atlas, truncated pack, broken base atlas, disable and restoration. Six saved profile hashes and the active enabled.json were unchanged.
- Final UE 5.8 standalone native receipts under artifacts/ue-foundation/native-insertion/deferred51-05 through -08 each reported 60 commits, zero invalid and zero partial. Six-owner replacement had three misses after first commit, single-owner additive and replacement zero, six-owner additive two. These establish baseline gate compatibility only. Normal untimed calibration preflight passed with recording off. SFC was not launched.

Reproduce the optional retained-capture check with the project Python from the repository root. It requires the matching existing v1 selection. Omit --cache verify43 for fresh preparation.

```powershell
& "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe" -B tools/ue_wrapper/check_damage_selection.py --game "C:/Project/SFC-Remix-Return-Test" --profile "artifacts/ue-foundation/appearance/profiles/surface-packing-proof-20261212.json" --cache verify43 --pack "../SFC-Damage-Art-Review/Pilot-02/pack.json" --legacy-fca-scene artifacts/ue-foundation/source-reader/fca-input/scene.json
```
