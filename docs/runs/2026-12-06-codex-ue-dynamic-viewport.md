# Dynamic tactical viewport â€” December6

Sponsor confirms fleet menu reduces the render viewport by about200pixels at
the bottom; hiding UI expands it. Implement adaptation in existing UE/native
return path, preserving exact frame/pose/coverage, GPU leases and current settings.
Actual failure: run20261207-015524-579683-in-game, "Output target generation did
not advance". No further discovery capture is needed for this concrete UI case.

## Plan and ownership

1. RED native contract tests for independent UE export epoch and unchanged native
   target epoch; deterministic shrink, expand, restore and native resize fixtures.
2. Decouple existing private export resource_epoch from identity.target. Use a
   monotonic capture-layout epoch, retain native target identity in native packets.
   Retire raw exports through existing handshake. Preserve native pool on a
   viewport-only change; still drain/recreate on real native extent/device change.
3. Coalesce rapid layout changes while old raw resources retire, without stale
   pixels, arbitrary waits, increased queue depth or skipped identity checks.
4. Build and qualify actual GPU insertion with colour/depth/owner checks at each
   layout, real resize and current player/shared/lifecycle regressions; prepare
   copied-game fleet-menu/UI-hide checkout. No staging/commit/push/merge.

Lead is sole writer. Read-only UE safety helper (existing ue_async_prep_review,
gpt-6.1-sol/medium) may inspect proposed existing-field/lifetime separation; no
writable paths, tests/build/GPU/game/process/Git/nested-agent authority. Review
role .agents/roles/ue-specialist.md. All builds/GPU/receipts/recovery serialized;
freeze source inputs during builds. Compare workload honestly; no CPU/GPU speedup
claim follows from this correctness fix alone.

## Implemented and verified

The sponsor identifies the triggering action: the fleet menu reduces the tactical
viewport, and hiding UI expands it. The old code equated native target generation
with raw UE capture layout. A viewport-only change therefore requested new raw
resources but failed the native-generation advance guard. This reproduces the
saved rejection without another discovery trace.

UE-private transport is now version3 (packet320/state1280 unchanged). Its
resource_epoch advances monotonically for capture layout changes; identity.target
retains the independent native target generation. The game-output packet uses
identity.target. Exact source/camera/owner/viewport checks are retained.

Raw exports retire through their existing GPU handshake. The writer preserves
native READY/READING resources only after independently validating that the current
native target equals the snapshot taken when that pool was allocated. A torn
notice retries; stop/error and real native changes drain normally. Rapid layout
changes coalesce to the latest description. Render-thread allocation captures an
immutable description; retirement cannot race an unfinished allocation. No source
or native wire change, added queue depth, sleep or altered timing policy.

Independent read-only review identified the immutable-allocation and allocated-
target snapshot requirements; both are implemented. Helper finished; token/cost
usage unavailable. No helper-owned resources or edits.

## Qualification (standalone, not SFC gameplay)

Both Shipping and Development packages rebuilt successfully. Focused native CPU
boundary suites pass x86/x64, including independent epochs, stale native rejection,
zero raw epoch rejection, mixed v1/v2 endpoint rejection and immutable prior layout.
The updated membership test was separately rebuilt/run on both architectures.
Actual x64-to-x86 GPU/native-pool tests pass6051 checks including preservation while
an independent GPU consumer owns reads. Python:34 UE checks and10 native-gate checks.

Evidence folders below are relative to artifacts/ue-foundation/native-insertion/.
Each completes60 insertion commits; invalid0 and partial0 throughout.

| Fixture | Folder | Post-first misses / longest | Native generation / recreations |
| --- | --- | --- | --- |
| Shipping menu/UI/origin/rapid changes | viewport-20261206-ui | 0 / 0 | 1 / 0 |
| Development same five phases | viewport-20261206-development | 0 / 0 | 1 / 0 |
| Shipping same phases plus real resize, replacement | viewport-20261206-combined | 1 / 1 | 2 / 1 |
| Shipping player additive | viewport-20261206-player | 0 / 0 | 1 / 0 |
| Shipping six mixed/shared ships | viewport-20261206-cohort | 0 / 0 | 1 / 0 |
| Shipping player replacement | viewport-20261206-replacement | 0 / 0 | 1 / 0 |

Viewport fixtures commit12 frames per phase and independently compare colour,
depth, ownership and native text/effects pixels twice per phase. UI-only changes
preserve native pool identity; the real resize drains/recreates it. Combined test
includes one isolated miss; this is not a zero-gap resizing guarantee. No live
performance improvement or complete gameplay acceptance is claimed.

To keep the existing20GB evidence allowance and544MiB checkout reservation,
removed23 SHA256-identical obsolete one-shot preview readbacks (159,676,800bytes).
Every retained equivalent and hash is recorded in
artifacts/ue-foundation/viewport-cleanup-previews.json. Unique images, persistent
boundary frames, current qualification inputs, reports and live captures remain.
No allowance increase and no game copies/ZIPs created.

## Next sponsor checkout

Use the existing cohort additive launcher. Once UE copies appear in SFC, open and
close the fleet menu, hide/show UI, and repeat with camera movement. Copies should
remain aligned and UE should stay running. Originals remain visible at the same
left offset.90second tactical window, ExtraFrame and appearance are unchanged.
Live menu/HUD acceptance remains required; no SFC game launched by agent.
All changes remain unstaged/uncommitted on codex/ue-native-insertion.

Final checks: current read-only cohort launcher preflight PASS (no game/renderer
started), strict OpenSpec validation PASS, git diff --check PASS. Existing Obsidian
tracker and two-paragraph restart brief updated through official CLI and read back.
No owned SFC/UE/receiver process remains. Live checkout is the next required input.

## Live menu/UI checkout — run20261207-040339-514324-in-game

UTC-named run occurred December6 locally. Sponsor reports opening/closing the fleet
menu and hiding/showing UI while moving the camera. Raw gate records and final
receipts show no recurrence of the generation rejection; no rejected.txt exists.
Parent error=null, normal game exit=true, UE exit0, gate error0, terminal recovery0.
This is live operational evidence for adaptation under the reported actions;
exact viewport tuples/action timestamps were not persisted, so do not invent
per-transition counts, latency or visual alignment acceptance.

- 2,018 raw records:198 native-only startup frames10..207,1,819 consecutive inserted
  frames208..2026, one native-only shutdown frame2027. No intervening missing frame.
- Requested misses0, invalid0, partial0, dropped0. Header3,638 per-member commits
  corresponds to1,819 frame commits with two ship members; originals remain visible.
- Two instance definitions reuse one geometry/material set;84 images/36,222,976bytes,
  asset payload6,079,424bytes. Asset admissions2, rejected0.
- First insertion3.3179352s after first recorded Present, not launch click or scenario
  start. Previous run0.495s uses different startup conditions/workload; this run
  confirms continuity, not a startup performance improvement.
- Active interval between first/last committed Present31.1232331s, average58.41295FPS;
  inter-Present median16.67405ms,p9523.9302ms,max30.8638ms.
- Source-to-Present median15.3575ms,p9522.1607ms,max37.3387ms. Gate wait median5.0532ms;
  pool readiness median4.512ms; continuation median9.6529ms. These overlap and must
  not be added. No scanout/input latency measurement.
- Final10.0313864s record spacing is shutdown, excluded from active FPS. Reference
  schedule drift is not an accumulating render queue; slot occupancy stays<=2,
  pending gate requests<=1 and source-to-Present age returns near15ms late in play.
- Parent preparation two overlapping jobs sum5.235s/max2.660s; definition publication
  sum87.10ms/max86.16ms. UE loading sum545.681ms/max535.042ms off-thread, game-thread
  admission sum19.983ms/max19.980ms. Aggregate job time is not startup wall time.
- Saved admission rejections90 end at frame207 before first insertion. Stale count3
  is not3missing inserted frames. No disabled guard or renderer alteration performed.

Cleanup: launcher CHILD_EXIT code0, broad proxy restored; all accepted and copied
critical before/after hashes match exactly, launcher settings unchanged. Controller
exit8 means game exit preceded controlled DLL removal; no in-process unload claim.
No game/UE/receiver helpers remain. Original result.json is preserved unchanged.
Sponsor visual alignment/no-stretch confirmation pending; no whole task4.1/4.2
acceptance or endurance claim. No renderer edits, game launch, stage/commit/push.

Sponsor visual confirmation: ships stayed aligned and visible throughout fleet-menu
and UI changes. This closes the focused live viewport checkout. It does not by
itself close late-newcomer or multi-ship zero-offset replacement gameplay coverage.
Next increment: review retained additive shared/newcomer acceptance, then prepare
a dedicated cohort replacement launcher; existing replacement launcher is player-only.
