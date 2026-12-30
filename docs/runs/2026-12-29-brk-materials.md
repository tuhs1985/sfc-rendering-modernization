# December 29 â€” prepared fracture art

## Cause and change

The KCL parent supplies four image pairs. The breakup has a fifth (kcl_1_5.bmp and kcl_1_5i.bmp). The enhancement builder already collected them. Speculative publication only consulted the parent material groups, so one missing pair aborted warming the entire ship. This was independent of spatial damage transfer.

Full preparation reuses the existing selected materials. Damage-only preparation now uses the same builder for extra pairs and pins a small .brktex index alongside the layouts. Blobs stay in the wrapper enhancement store. The existing deferred worker checks source hashes, reuses active illumination and enabled roughness, and publishes a single combined pack for the hull's warm definitions. This copies parent pack bytes once for the additional pack in the session folder. It never modifies the original pack. Loose images shared with a later ship require an exact byte match. Live identity still controls use of a warm definition. Missing, changed or ambiguous art prevents warming dependent pieces. Other pieces remain eligible. The ordinary live loader retains its own rules for missing required images.

No new work on the intact publication path to prepare BRK materials. No change to settings, damage UVs, cut-face treatment, UE shaders, rendering quality or deadlines. This is gameplay-specific preparation. The inspector uses the shared material store and has no live destruction queue.

## Inventory and offline verification

Run tools/ue_wrapper/audit_break_materials.py with the project Python. It reads the existing eligible roster and compares active material roles across all LODs, independently of geometry admission. Fighters remain excluded and pseudo fighters included.

- 98 eligible models, 96 BRK files. MDD and MDM lack a BRK. FBS and FSB material tables were readable independently of their unsupported fragment ranges.
- 55 models with additional art. Verified all 57 diffuse, 56 illumination and 57 derived roughness resources offline. GDN adds only diffuse. LSB and MAM each add two pairs. LCA uses an existing diffuse map without the parent's illumination. POLX references missing wrpouti. No original assets were modified.
- KCL first. Replayed captured revisions 5 and 36â€“40 from 20261229-133759-389577-in-game. Both variants yielded the exact five expected warm identities. KCL group associations, image descriptors and resolved packed or loose byte hashes matched the ordinary definitions for diffuse, emission and roughness.
- On the same 15 eligible fleet models all 76 warm definitions were produced for each of damage-only packed, damage-only loose and full prepared material lookup with packed images. This checks publication. Only KCL had captured destruction packets here.
- Five independent KCL Shipping replays with deliberate readiness waits built all five fragments and each observed a hit and no misses. All five had surface damage at heavy tier on first application. Four results for pieces 4, 2, 0 and 3 were 24.8, 21.1, 23.3 and 28.1 ms, respectively. Piece 1 took 24.3 ms. The disabled control on piece 4 missed and took 43.3 ms. A further replay using the 15-ship trial selection hit but took 51.6 ms (two frames). These are single samples, not a guaranteed speedup or proof against flicker.
- 136 tests, four Shipping gates, normal, timed and dedicated BRK preflights passed. No SFC gameplay run. Local evidence under artifacts/bridge-simulator/transfer52 includes inventory.json, material-stats.json, warm-check.log, kcl-gpu.jsonl, trial-gpu.log and fracture-qualification.

## Gameplay gate

Run artifacts/bridge-simulator/transfer52/check.cmd --execute from the checkout. This pins fleet-warm.json (30 layouts, Progressive-01) for the trial and uses the existing rim28/flash.json. It does not replace the active FCA/LPFT selection (SHA-256 prefix 74aa150167d2). Keep KCL in view, allow the intact replacement to settle, destroy it and watch the transition and exposed interiors. Exit normally at the two-beep cue. Review the new source definitions, preload counters, applied damage and timing alongside the visual report.

## Gameplay result

Accepted 5Q.B6 on the sponsor's visual report and run 20261229-145354-541889-in-game. KCL revision 2 named all five child hashes in its warm list. Revisions 4–8 referenced the matching .warm files, inherited the parent lookup ff9f54601c54 and reported a bound heavy surface on their first applied event. Ten resources built across the mission, five hits, zero misses or preload errors. No visible issue reported. The log verifies bindings, not every visible pixel.

The separate native gate counted one unavailable event each on revisions 4 and 5. Eight mission timeouts ended at frame 1125, before destruction at 1845. The session ended normally with settings unchanged. Acceptance covers prepared art, not gapless membership.

## First fragment admission

The receiver in tools/remix_runtime/d3d9_game_receiver.h counts an absent member on the first acquired ticket. Later tickets using the retained slot can fall back uncounted. Frame success for other ships does not prove fragment membership. A surface application event does not prove delivery either.

KCL revisions 4 and 5 (pieces 3 and 0) first requested frames 1845 and 1846 respectively. Each has one unavailable count. Revision 4 was first requester only on 1845. Revision 5 requested first on 225 frames, so its precise miss frame is unproven. Both first applied events occurred on 1846.

Individual offline Shipping replays reproduced a late join on both warm hits. The catalogue was observed about 2.8 and 3.0 ms after decoded child observation, then UE admission about 16.8 and 16.2 ms later. These are poll timings. In separate bounded slot traces, the first newly observed output after catalogue publication held only the incumbent. The next included the child (200195 to 200196 and 200194 to 200195). Observation does not timestamp capture start.

SFCRegistryMode collects completed jobs before dispatching new work. SFCAssetPreparation schedules metadata even on a warm hit. SFCWorldSubsystem requires a live eligible revision and ready render proxy. SFCGameOutput submits once per source sequence. A capture can therefore precede binding. Consider pre-staging immutable fragment metadata with a small validated owner binding after measuring simultaneous arrivals.

The timed trial samples returned slots for 500 ms after a new fragment, up to 128 samples and 64 fragments. Join break-membership.json at the run root with native gate frame, sequence and hash. Missing samples are inconclusive. No player policy or deadline change.

Local evidence in transfer52 includes membership-offline.log, admission-offline.log, member-4.json, member-5.json and trial-observer.log. 137 offline tests and dedicated preflight passed. Archived the obsolete 196,555,093-byte December 16 damage52/prior.zip to D:/Project/SFC Modernization/SFC-Modernize Engine/Archive/BreakAdmission-20261229/damage52. Verified 28 internal hashes and both archive copies. The local checksum list remains.

## First-frame fragment binding

Gameplay 20261229-151146-365925-in-game showed all five sequential KCL fragments one return late (30.51–34.74 ms), despite warm resources. The 23 correlated outputs matched sequence, frame and hash. Counting only two native unavailability events understated the visible delay. The bridge still had to publish the new owner and UE could submit the intact cohort before completing that binding.

5Q.B8 primes the extra textures and reusable UV data in background preparation. Pending fragment work polls at 0.5 ms instead of 5 ms. A bounded shared-memory copy of the same definition lets UE bind a validated warm cache hit directly. The normal file and asynchronous route remain available. Submission may yield to the registry using a shared 12 ms window measured from the original offer, within the existing deadline. No profile, AA, shader or resolution changes.

Offline Shipping evidence under artifacts/bridge-simulator/arrival, join03.log. The test-only receiver offers a new child with its first pose. Each test used an intact ship and one fragment separately, with heavy damage. All warm first returns contained both identities and both native insertions. Output times include polling.

| KCL piece | First source and insertion frame | Output ms | Later misses |
|---|---:|---:|---:|
| 3 | 200261 | 21.92 | 2 |
| 4 | 200197 | 23.96 | 0 |
| 1 | 200192 | 16.40 | 0 |
| 0 | 200192 | 14.20 | 0 |
| 2 | 200185 | 15.56 | 0 |

With preload disabled, piece 3 arrived at 200188 and joined at 200189. The intact ship was inserted on the first frame. The two later misses above remain separate from first admission. Tests also covered 107 regressions, 30 spatial layouts across 15 models, single and six-owner additive/replacement, disconnect and viewport checks. Staging verified 28 files and 96 protected hashes. Shipping SHA-256 bbdcad354ed80111b453186f80ec7aa543542690b05c6d64570abe6f5236d659.

[Live and sequential results](2026-12-29-sequential-kcl.md) show 3/5 first UE returns and 2/5 first native insertions live. The resize stall reproduced offline.
