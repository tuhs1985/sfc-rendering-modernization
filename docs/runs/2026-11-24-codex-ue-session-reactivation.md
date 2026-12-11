# UE insertion — retained source reactivation, November 24

Branch codex/ue-native-insertion, pushed backup c9e85ca. This increment and
the preceding one-player replacement work remain unstaged/uncommitted.
No merge, public-alpha update, source asset edit or appearance change.

## Finding and implementation

Integrated qualification 6.1 exposed three first-binding assumptions: Python
player selection, UE output producer and native-pool writer retained the first
owner/revision. Python also observed retirement only after a new coherent
frame. Selecting the next scheduling anchor can depend on that retirement,
creating a circular dependency.

The parent now observes guarded native owner states before selecting an anchor,
even with no new frame. Explicit state=2 retires an owner. Recycling a previously
observed slot retires its previous epoch under the pinned producer contract.
Absence/offscreen visibility does not. Retirement receipts remain queued until
a usable source frame. An older sealed frame anchored on a retired owner is
discarded, rather than reported as an empty current scene.

Replacement may advance a revision for the same living owner, or select a new
unique configured F-CA after the old owner retires. It does not select an enemy
or rebind on a camera switch. The additive selector remains fixed as before.

Source-backed UE game output now derives its existing opaque activation tag
as (uint64(owner)<<32)|revision. The receiver independently derives it from
native selection/catalogue and qualifies the exact sealed frame, camera,
content, device and target. Rebuild paired UE/receiver endpoints: an earlier
receiver expecting activation=1 rejects new source output. No neutral source
layout or Remix protocol change.

Asset activation is separate from target resource generation. UE changes its
activation after both raw export slots drain. The sole receiver worker rebinds
pool asset identity only when both native slots are idle, after native GPU
read leases complete. Busy skips publication without waiting on SFC. Same-target
surfaces/imports, device/target generations and monotonic output/fence/slot
epochs remain alive. Physical resize uses the existing retirement/recreation.
No queue, deadline or refresh cap added; native fallback/capture are preserved.

## Qualification

Both pinned UE 5.8.4 CL58902052 Shipping and Development rebuild successfully.
Build receipts pin source headers/plugin contents.

| Check | Result |
| --- | --- |
| Python UE suite | 23 tests pass |
| Native gate/recovery service/native insertion Python suites | 9 + 2 + 6 pass |
| x86/x64 source output admission | Pass |
| Legacy game-output wire/mapping | 649 checks pass |
| Actual x64 writer -> x86 GPU consumer | 6,051 pixel checks; changed owner/content rejected with occupied leases, accepted after drain, old activation rejected, handles retained |
| Shipping/Development retained activation | Each: 60 commits/synthetic suppression receipts, 6 occlusion/coverage checks, 3 bindings, 2 epochs, 1 geometry asset/84 original images |
| Ordinary Shipping replacement | 60 commits/receipts, 6 pixel checks, zero post-start misses |
| Additive regression | 60 commits, 2 pixel checks, no suppression/post-start misses |
| Receiver disconnect | No new commit/suppression after receiver termination |
| Passive cancellation/parent death/relaunch | Five actual packaged process cases pass |
| Conflicting modes/offset | Four cases reject before assets |
| Retained registry/world replay | 14 stages pass, including world recreation, offscreen poses, sharing, stale/cross-session rejection and original fragment geometry |
| Odd-size packaged GPU provenance | Six exports, alternating distinct poses/current pixels, opaque black, margins/depth and x86 read-lease release |
| Replacement read-only preflight | Pass; no SFC or renderer launch |

Both lifetime fixtures had two isolated post-start native frames (longest
gap=1), while all 60 actual requests committed with zero requested timeout,
invalid or partial result. Synthetic lifetime evidence does not establish live
mission acceptance. Suppression receipts in these fixtures are synthetic;
the preceding live run and actual recorder tests establish installed hooking.

Final local receipts:
artifacts/ue-foundation/native-insertion/reactivation-final-{lifetimes,replacement,additive}/qualified.json.
Also lifetimes-development-01, reactivation-disconnect-01,
reactivation-passive-01, reactivation-mode-rejections-01,
reactivation-pixel-provenance-01 and reactivation-registry-02.

Initial lifetime attempts are retained: -01 used a bytearray unsupported by
ctypes writes; -02 used the wrong synthetic descriptor stride. Both tool errors
were corrected to bytes and the existing 64-byte descriptor layout. The first
registry attempt fed multiple source frames into a synthetic binding fixture
that rewrote only frame zero. The tool now explicitly takes its intended first
pose; all 14 stages pass. No runtime check was weakened to pass. Four focused
Python boundary cases were observed failing before their fixes.

## Retained gameplay timing comparison

Raw runs unchanged; derived local report:
artifacts/ue-foundation/native-insertion/retained-live-timing-comparison.json.
Additive 20261124-043925-000700-in-game and replacement
20261124-051041-437719-in-game predate this change and were manually performed.
This is descriptive comparison, not an identical performance experiment.

| Callback measurement | Additive | Replacement |
| --- | ---: | ---: |
| First commit after first native record | 3.569s | 3.753s |
| Source -> native Present median/p95/p99/max (ms) | 15.392 / 16.462 / 16.970 / 21.037 | 15.360 / 16.441 / 16.874 / 27.169 |
| Gate wait median/p95/p99/max (ms) | 4.866 / 6.058 / 8.994 / 15.941 | 4.765 / 5.807 / 6.428 / 23.276 |
| Active Present period median/p95/p99/max (ms) | 16.663 / 17.693 / 18.168 / 21.895 | 16.656 / 17.613 / 18.022 / 18.580 |
| Requested timeout / longest requested fallback | 0 / 0 | 0 / 0 |
| Interior no-request records / longest streak | 218 / 140 | 0 / 0 |
| Stale discards | 221 | 2 |
| Maximum native output slot occupancy | 2 | 2 |
| Maximum pending gate requests | 1 | 1 |
| Pool busy cumulative maximum | 0 | 0 |

Five-second active bins retain source-age medians around 15.3–15.6ms, without
observed growing age/native queue. Pending-source-slots=4 is the unused legacy
live-owner input ring; UE consumes sealed cohort frames. It is not UE backlog.
Historical UE export-slot occupancy is unavailable. Callback timestamps are
not display scanout/input latency. Roughly ten-second terminal callback gaps
are retained separately from the first-to-last-commit active interval.

Startup still exceeds the historical sub-two-second objective. These records
do not separate every asset/load/GPU stage; UE has base textures only, so no
enhanced-material timing exists. Earlier cold fixture readiness remains an
unresolved historical result.

## Required live checkout and restart

OpenSpec remains 26/30. Integrated 6.1 and post-change live timing/final records
6.2–6.3 remain open. Automated reactivation/world recreation pass; actual SFC
mission boundaries still require sponsor input.

Use the same existing Administrator CMD command and verified test copy:

~~~cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_replacement_session.cmd"
~~~

Use one unique F-CA, move/change cameras, return to menus without quitting SFC,
and start another short F-CA skirmish if possible. Check replacement in both,
exit normally and immediately relaunch once/exit early normally. The existing
90-second cue and 285-second workflow remain. A mission that exits the process
is a separate session, not in-process reactivation evidence. No manual timing,
extra images, new capture or new game copy.

Review real owner/revision changes, commits/suppression, continuity, requested
versus no-request gaps, timing, cleanup and unchanged protected files. Do not
expand to all-owner UE or lighting/damage/destruction parity.


## Live mission follow-up — hidden capture cutoff corrected

Sponsor ran 20261124-211422-293328-in-game: first F-CA replacement loaded,
forfeited without closing SFC, second mission showed no replacement and no CMD
error. This fails actual repeated-mission acceptance; OpenSpec 6.1 stays open.

The first mission produced 6,731 successful commits/primary suppressions and
1,910 secondary suppressions, zero requested misses/invalid/partial results.
First commit was 0.683s after first native record (not launch time). Last commit
was frame6971 at 112.843s; the remaining1,980 native records contain zero
insertion requests. Source service retained only two definitions/owners and
selected owner2/revision2. No second-mission fresh assets reached the service.
SFC/UE exited normally, controller exited8 with no helper left, proxy/settings/
protected files restored. error=null reports clean process operation, not
successful mission coverage.

Native LiveScene::observe had an early return when !playSession and elapsed
exceeded90000ms (1800000ms in light tuning). This launcher deliberately uses
playSession=false for its bounded controller. Therefore cached persistent
geometry kept updating beyond90seconds while fresh observations, later ships
and new missions were silently discarded before identity/resource capture.
The cutoff alone is sufficient to block this late second mission; retirement
behavior after its removal still needs live verification.

A native regression using real capture_mesh/resource association first failed
for a fresh owner at100000ms. With the cutoff removed it captures that owner
and a second at1800001ms, then passes existing capture/worker teardown tests.
Capture now follows enabled controller/session lifetime and qualified primary
caller, while existing controller285seconds, optional recording caps, memory/
asset budgets and cleanup remain unchanged. The optional2700-record JSONL
limit was inspected: it occurs AFTER functional latest-state publication and
was correctly left alone. No UE rebuild, renderer/timing/appearance changes.

Rebuilt m1_light_component.dll and actual scene observer via
tools/m1_component/build_light_discovery.ps1; native light/worker qualification
passes. Replacement/additive each again commit60 with no post-start misses,
and launcher read-only preflight plus23 Python UE tests pass. Current receipts:
artifacts/ue-foundation/native-insertion/late-capture-{replacement,additive}-01.
Detailed local analysis: late-capture-analysis.json; red/green native evidence:
late-observer-red-02 and late-observer-green. The initial native regression
compile caught a shadowed test variable; corrected before execution.

Repeat the same launcher and two-mission sequence; no additional trace or
manual timestamps. Current test-copy component has the change. Public Remix
alpha ZIP is unchanged. Changes remain unstaged/uncommitted; no merge.


## Three live missions passed — November 24

Sponsor reports success in three missions in the same SFC process, varying
the wait between missions; repeated ships appeared much faster. Run
20261124-212521-650876-in-game ends error=null after 212.89s. The previously
failed second-mission gate is now passed for this unique F-CA fixture.

| Player epoch / revision | Native commits | First capture -> first commit | Interior no-request frames |
| --- | ---: | ---: | ---: |
| 2 / 2 | 5,347 | 3,232.922ms | 0 |
| 5 / 5 | 738 | 137.725ms | 0 |
| 6 / 6 | 230 | 153.885ms | 0 |

These intervals join the original mesh capture's native frame to the first
committed replacement frame; they are not menu clicks, process launch or
measured scanout. The first commit is 3.253s after the first native record.
Later captures have native elapsed times 106,422ms and 182,625ms, explicitly
past the removed 90-second cutoff.

All 6,315 requested transactions committed, with 6,315 primary suppressions,
zero unmatched suppression, requested misses, invalid, partial or lost records.
Secondary submissions were absent in this run; the preceding failed-mission
run nevertheless verified 1,910 secondary suppressions during its working
first mission. No-request frames between mission epochs are recorded as menu/
transition intervals, not hidden among in-mission timing or called timeouts.
Sponsor's account establishes the three mission boundaries.

The source publishes six definitions but retains only three distinct content
assets and 98 original images. FCA epochs 5 and 6 share epoch2's exact content:
their definitions are 1,338/1,332-byte asset_reference records pointing to the
first 2,196,727-byte definition. UE's content-keyed registry reuses that asset's
mesh/material/image resources and gives the new epoch its own binding/pose.
Fresh native observations/identity still occur; this is retained reuse within
one running process, not an on-disk cross-launch cache claim. Sponsor's Remix
comparison is observational; no controlled cross-backend benchmark was run.

| Current callback timing | Median | p95 | p99 | Maximum |
| --- | ---: | ---: | ---: | ---: |
| Source -> native Present | 15.333ms | 16.429ms | 16.927ms | 33.213ms |
| Gate wait | 4.618ms | 5.723ms | 6.508ms | 29.333ms |

Against the retained additive baseline (15.392ms median/16.970ms p99/
21.037ms maximum source age), median/tail typical age stays similar; the
current maximum is higher. Runs differ in gameplay, duration and mission
boundaries, so do not call that a causal performance regression/improvement.
Per-mission source-age medians are 15.321/15.435/15.315ms; no progressive age
growth is observed. Maximum native pool occupancy=2, pending gate requests=1,
one stale discard, zero requested fallback streak. UE raw export occupancy is
not recorded by this live diagnostic; unused legacy input-ring occupancy=4
still must not be interpreted as UE backlog.

SFC/UE exit normally, controller exit8 means the target exited before controlled
removal, and no controller remains. Proxy restoration, original critical files
and launcher settings pass. Hook cleanup is normal process-exit reclamation,
not a claimed controlled live unload. Local sponsor-checkout.json annotates
the sponsor report without changing raw result.json. Derived evidence:
artifacts/ue-foundation/native-insertion/three-mission-review.json.

Integrated tasks6.1/6.2 pass for this increment alongside existing packaged
early-cancel/relaunch and deterministic world-recreation qualification.
A separate immediate live relaunch was not reported in this feedback and is
not claimed; its process-boundary behavior is covered by the existing fixtures.
Task 6.3 is complete after final contract/status/Obsidian readbacks. OpenSpec
is 29/30: the only unchecked item is the unsupported preferred Texture Share
route, with its explicitly qualified fallback selected.
Preferred Texture Share remains unsupported (2.1); qualified Windows/RHI
fallback2.2 is the implemented path. Broader UE ships, feature parity and public
ABI/alpha work remain separate. No automatic commit, merge or archive.
