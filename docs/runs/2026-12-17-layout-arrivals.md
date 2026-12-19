# Delayed FCA admission and combined checkout, December 17

Local work on codex/damage-layout-variants. The sponsor confirmed camera motion during the accepted damage tests. [Previous two-layout verification](2026-12-16-layout-variants.md).

## Standalone evidence

The initial delayed transfer after 20 successful native insertions preceded the first custom binding. That replay alone cannot demonstrate retention of an already applied layout. The stronger fixture waits for the UE applied event matching the first owner, revision and custom surface key before admitting the second transfer. Run tools/ue_wrapper/check_progressive_gpu.py with a fresh output directory, --late, --label variants-dec16 and --profile artifacts/ue-foundation/appearance/profiles/progressive-01-break-flicker-20261216.json. The local trials used the equivalent active library via the gate API.

In artifacts/ue-foundation/native-insertion/variants-late-strict-dec17 and variants-late-trace-dec17, the second FCA was released after 149 and 147 single-owner commits respectively. Each then completed 120 two-owner commits, zero invalid or partial. In the instrumented trial owner 3 first appeared at frame 200007, chose layout 1 and retained UE key 035ba161ca04 through arrival, damage and repair. Transfer release was frame 200208. Owner 4 appeared at 200212 and chose the only unused layout, 2, with UE key 19faf22efd4d. The new log recorded 1458 bytes with no drops. The second ship stayed pristine. This proves the distinct binding, not a second live ship taking damage.

Existing matched two-FCA replay timing from qualified.json, milliseconds for the native insertion check after first commit, excluding fixture cadence. Enabled trials variants-dec16 and variants-dec16-on2 had median/p95 of 6.27/48.83 and 6.43/47.88. Disabled trials variants-dec16-off and variants-dec16-off2 had 6.27/48.64 and 6.06/47.54. These include diagnostic checks and do not measure gameplay FPS. Base preparation was 254–264 ms. No general performance claim.

## Checkout and retention

Run tools/ue_wrapper/start_layout_session.cmd with --preflight first. Without the flag it runs the copied game with progressive-01-break-flicker-20261216.json. Play two short skirmishes without closing SFC in between. Repeat the FCA in the second mission. A PF launch is optional. Exit normally by the two beeps. The cue is 210 seconds from the first tactical snapshot or 40 seconds before the existing 285-second overall deadline, whichever comes first. Menus count. Normal calibration remains untimed with recording off.

Review ue-source/layout-events.jsonl in the latest retained in-game run with applied-damage.jsonl, source-breaks.jsonl, definitions, native timing and performance summaries. A gap is only a hint. Confirm the mission change with the player and correlate retirement, fresh owner epochs, unused choices and actual UE keys. The reservation log is buffered up to 1 MiB, written on shutdown. An interrupted run may lack it. Existing performance, light, break and damage limits still apply. The 36 focused checks covered choice reuse, cap behavior and the shutdown file. The command preflight passed. Live mission restart and timing remain open.

## First live checkout, one mission

Run 20261217-053826-916556-in-game. The two FCAs received 1 and 2. Four LPFTs appeared on frames 4026–4029. Choices were 1, 2, 1, 2. The third and fourth had no unused slot. UE applied the two distinct lookups per model, no observed reversion on the six intact ships. All six reservations released. No dropped layout records. The LDD had no prepared variant in the pair library.

The destroyed FCA passed all four parent lookup and UE applied-key checks. All 16 LPFT fragments instead reported fixed heavy damage with surface_bound false. The alignment check requires each fragment to retain the complete unique parent position set. All failed the count check. Investigate subset matching offline without weakening ambiguity rejection. This run cannot establish mission restart.

11,831 commits out of 11,893 recorded frames, zero invalid or partial, longest requested fallback two frames. Frame interval median 16.59 ms, p95 19.64 ms, p99 21.87 ms, maximum 10.04 seconds of unknown cause. SFC exited with code zero before controlled removal. Controller exited 8 and did not remain running. UE exited zero, proxy restored and protected settings unchanged.

## Two missions in one process

Run 20261217-054308-365193-in-game. The player confirmed a mission transition. FCA owner 2 released layout 1 at frame 4476. After the 14.52 s snapshot gap, new owner 3 appeared at frame 4958. Both choices were unused and the tie-break chose 1 again. Both ships began at scalar zero and progressed clean, light, medium, heavy. Second owner released at 9423. No recorded reversal after custom binding on either intact ship. This verifies reuse after destruction and a mission change, not the teardown of a surviving damaged FCA.

The player's flash matches applied-damage.jsonl. Each of eight fragments first reported fixed heavy with no surface key, then retained heavy with the correct parent lookup. Time between those UE events was 351–451 ms in mission one and 78–293 ms in mission two. These are event intervals, not exact displayed durations. Investigate first fragment material binding separately from the LPFT geometry mismatch.

Median frame interval 16.62 ms, p95 19.31 ms, p99 21.66 ms. No dropped layout events, invalid or partial insertions. Normal game exit preceded controller removal. Original critical files and launcher settings unchanged.

## Authorized cleanup

Removed 15,494,546,469 bytes across 10,132 files. Of these, 8,913,295,928 bytes were hash-verified duplicate payloads with retained counterparts, 3,690,304,173 were superseded proof caches, 2,574,530,368 were earlier atlas benchmark intermediates and 316,416,000 were two obsolete debug symbol files. Local records under artifacts/ue-foundation are cleanup-dec17.json (candidate and duplicate references), removed-dec17.txt (actual removals) and obsolete-symbols-dec17.txt. Older proofs may require regenerating caches or restoring duplicate payloads from the listed counterpart. Current builds, rollback folders, active selection, screenshots, profiles and source captures preserved. The storage guard remains 20 GB.

## Prepared breakup

Prepared the two-layout pair in v2-variants-dec16. Identical selection SHA-256 74aa150167d264896d52a78ed2c574cbfd012e4c85a4f9dcc3f7996249205264 allowed copying only two .break files (109,485 bytes) into v2-library. No changes to profiles, layouts or game files.

FCA matches by piece were 2923/2923, 889/889, 889/889 and 1669/1669. LPFT matches were 190/210, 36/58, 48/58 and 48/60. Leave the other 64 faces unpainted. Both layouts matched all 12 FCA and 16 LPFT saved definitions across the two gameplay logs. check_damage_variants.py verified eight captured FCA first definitions against prior full correspondence, including neutral references, rejected ambiguous parents and incorrect ranges.

Standalone UE 5.8 replay used qualify_breaks.prepare and qualify_native_gate.run with one staged FCA parent supplied to the publisher because the fragment-only fixture has no intact ship. All four two-owner runs reported surface_bound from the first applied event through the last. This isolates UE admission from live parent availability. LPFT has offline checks only. If destruction precedes staging, fallback remains possible. No live timing claim.

46 focused tests passed. Standalone additive and six-owner replacement each recorded 60 commits, zero invalid or partial. Both launcher preflights passed. To restore preflight headroom removed four byte-identical obsolete .pack and .planes copies from v2-cards54 and v2-cards54c, retaining v2-library counterparts (226,498,598 bytes, removed-dec17.txt). Next confirm first applied keys and visual continuity in gameplay.

## Live fragment startup

20261217-061800-316920-in-game. Player observed a brief return to default FCA damage. Initial definitions for four FCA and four LPFT pieces carried the correct parent lookups. All eight first applied events were heavy with matching custom surface keys. No later key reversal recorded.

Relative to FCA release frame 8924, first UE applied frames by piece were 1 at 8933 (+205 ms), 2 at 8938 (+294 ms), 3 at 8941 (+382 ms) and 0 at 8946 (+469 ms). Times use corresponding native presentation timestamps. Primary suppression count fell to zero at 8925, stayed at one through 8932 and climbed to five at 8947 (+501 ms). Counts are aggregate, not per-pixel proof. Consistent with native pieces remaining visible pending UE readiness. No invalid or partial commits. Normal game exit, UE exit zero, controller exit 8 without clean unload flag. Protected settings unchanged.

Keep 5.2 open. Measure the path from first fragment availability through definition, UE mesh/material creation and admission. Prefer preloading reusable breakup resources after intact readiness while retaining live identity checks and native drawing until ready.

## Background BRK preload

UE 5.8.4 Shipping rebuilt with prior executable and receipt under Shipping/prior-break-dec17. Two optional geometry files (3,192,400 bytes total) installed alongside the existing FCA and LPFT mappings. Active profile and selection unchanged. All eight generated geometry identities, content hashes, positions, indices, corner arrays, damage UVs and groups matched the saved run 20261217-061800-316920-in-game. LPFT material ordering differs between intact and BRK files.

check_break_preload.py replayed that run using variants-dec16 and the progressive-01-break-flicker-20261216 profile. The intact parent and one delayed child were displayed together. Release followed the parent's custom binding and, for warm trials, completion of all four mesh builds. Alternated order by piece. Times from feed polling to first observed applied event include polling overhead. The fixture's full-cohort first commit includes the deliberate hold and is unsuitable for intact timing.

| Piece (packet) | Off ms | On ms | Off/on frames | Intact off/on ms |
|---|---:|---:|---:|---:|
| FCA 0 (13) | 214.4 | 70.4 | 7/3 | 1667.9/1709.3 |
| FCA 1 (11) | 94.6 | 32.2 | 3/1 | 1752.8/1723.7 |
| FCA 3 (12) | 143.0 | 46.0 | 5/2 | 1763.9/1683.2 |
| FCA 2 (14) | 83.4 | 37.6 | 2/1 | 1703.2/1761.3 |
| LPFT 0 (7) | 35.1 | 22.1 | 1/1 | 1491.9/1501.7 |

Initial LPFT fixture failed the pixel check at one pixel for the parent and zero for the child. Reframed the diagnostic camera at 20 units and repeated both conditions. Ten accepted runs each recorded 120 commits with zero invalid or partial, first heavy custom binding and expected cache hit/miss. FCA intact medians 1728.0/1716.5 ms, no systematic slowdown apparent in this small sample. Live simultaneous arrival, immediate destruction before cache readiness and fleet timing remain unverified. Check ue-source/break-preload.txt and correlate applied keys with native counts.

Standalone additive and six-owner replacement each passed 60 commits. Rebuilt stale native test binary after three transport failures. 96 focused tests and both launcher preflights passed. Recovered 312,012,800 bytes of identical generated .surfacebin and .sfcimg copies from superseded standalone proofs, retained counterparts listed in removed-dec17.txt. No game launch.

## Live preload check

20261217-180236-072290-in-game contains both tests. First mission assigned different layouts to two FCAs. Second mission used a fresh FCA and both LPFT layouts. Eight builds, 12 hits, zero misses. All 12 initial applied events carried the correct child key and heavy tier, each definition used the parent's lookup. No unavailable assets or surface errors. Sponsor observed a nearly imperceptible swap.

FCA release 2242, first observed piece frames 2244/2246/2249/2249 and first applied 2246/2248/2250/2250. Last applied at +171 ms versus +469 ms before. Aggregate suppression reached five at 2251 (+190 ms versus +501 ms). This proxy does not measure visible flash duration. First observed source to applied took 0–2 frames across all 12. LPFT owner 7 retired at 6507, first seen pieces 6572–6604, applied 6572–6605. That longer gap precedes source observation. Timing cannot establish what was visible. Owner 6 retired at 8110 and all four applied by 8117.

12,105 measured frames, median 16.59 ms, p95 19.64 ms, no invalid or partial commits. Longest requested fallback two frames. 10.04 s interval at mission transition. Game and UE exited normally. Controller exit 8 after target exited before controlled removal, protected settings unchanged. No claim of a clean controlled unload.
