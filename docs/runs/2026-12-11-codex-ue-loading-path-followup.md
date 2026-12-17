# UE loading-path follow-up — December 11

Sponsor approved the Astra High review's fixes with Astra Medium implementation,
unchanged settings and work through the next necessary live checkout. Active
checkout: C:/Project/SFC-Modernize Engine, codex/damage-texture-followup above
30e40c0; extensive earlier damage work is preserved and uncommitted.

## Evidence correction
The earlier 24 loading comparisons exercised first base-ship delivery, not valid
FCA surface damage. Saved FCA input lacks qualified native damage bounds, so its
base has zero damage UVs and optional updates produce 108 rejections across all
comparison modes. Mixed KFF owners bind; FCA owners do not. Separate qualified
delayed/immediate FCA-plus-four-piece GPU tests pass with zero rejects. Historical
relative base-delivery timings remain useful; do not claim full-feature timing.

## Assignments and baseline
- Lead: pre-admission observation retention, OpenSpec, integration, documentation,
  serial build/GPU/native qualification and shared ledger.
- astra_medium_ue_admission: gpt-6.3-astra Medium; exclusive runtime C++ asset
  preparation, scene loader, session subsystem and registry mode plus focused
  existing tests. Base-first scheduling and immutable retained texture hints.
- astra_medium_loading_fixture: gpt-6.3-astra Medium; exclusive comparison/native
  qualifier development tools and focused fixture tests. Valid FCA damage input,
  actual late streaming release and honest stage timing.
- No nested delegation, helper builds/GPU/game/profile/Git changes. Lead owns
  resource reservations. Existing source backups are under
  Shipping/surface-deferred-20261211/path-fix-backup. Preserve five saved profiles.
- Existing scoped spending authorization through 23:11 ET applies. Shared daily
  baseline and overrides remain; actual per-agent cost unavailable.

## Implementation
The input reader retains one preparation observation per living unprepared
owner. Completed decoding can release it to the existing definition queue without
a new source frame. The old observation never becomes a fresh render pose.
Session/source associations and retirement are revalidated. Unqualified poses
on still-unprepared members are skipped without poisoning other ships; existing
admitted-member and camera checks remain. Close/retirement removes observations.

UE prioritizes base requests, permits independent cached-content metadata loads
within the existing four workers, and keeps uncached content single-flight.
At most one optional map worker runs, only after its exact owner/revision binds.
Immutable retained descriptor snapshots include original/decoded identities,
dimensions and source-versus-linear role. Canonical filenames and existing file
extent checks remain. Workers omit pixels only on an exact admitted match.
The game thread rechecks the retained resource before use; a missing reuse target
gets one full-read retry. No worker touches UObjects; no second pixel cache.

Diagnostic registry counters add actual image reads/reuses/reused bytes and
aggregate JSON/image stage durations. These are overlapping worker totals, not a
wall-clock waterfall. Normal play still writes no diagnostic records by default.
No shaders, material settings, wire format, GPU return or refresh cap changed.

## Verification
- 168 focused UE Python tests pass, including pre-admission/offscreen completion,
  unchanged output sequence, retirement, source/session mismatch and malformed
  unprepared pose. Four fixture tests cover real streaming slot ownership,
  delayed release, in-memory bounds and per-owner applied map checks.
- Seven compiled SFC.Preparation automation tests pass, including first guard 4,
  cached bases passing blocked optional work, uncached single-flight, actual
  image-file reuse, role/extent/original mismatch and forced pixel loading.
- Full pinned editor/content/Shipping cook passes. Installed 27-file package
  matches the candidate; eight files changed. Existing byte-identical rollback
  package is reused, with the former installed receipt retained separately.
- Actual delayed/immediate FCA plus four-piece GPU checks pass, normal exit and
  zero registry rejects. All five base assets and late inherited maps bind.
  Both modes report 145 actual image reads and 202 reused descriptors, avoiding
  70,600,704 bytes of pixel loading. This is verified application read avoidance,
  not measured physical disk traffic or an equal-sized wall-time claim.
- Controlled mixed late arrival passes all six base/surface bindings, zero
  invalid/partial output and normal exit. The actual first chunk for owner 8,
  revision 9 is withheld until 20 prior owner insertions; source frame 200121.
- Installed native player additive/replacement and six-owner additive/replacement
  each pass 60 complete commits, zero invalid/partial output and normal exit.
  Player fixtures have no post-first misses; cohort fixtures have 4/2 isolated
  one-frame misses respectively, longest 1. These use the existing faster 1 ms
  synthetic cadence, not normal calibration's 5 ms polling.
- Passive cancellation, supervisor death, cancellation before source PID and
  immediate fresh-session relaunch pass. Four read-only launcher preflights pass:
  loading/performance, untimed calibration, destruction and cohort replacement.
- All five saved profile hashes remain identical. No SFC gameplay, original
  assets, user settings, Git staging, commit, push or merge.

## Matched timing and initial shutdown observations
Corrected mapped shared-FCA comparisons use the same current Python source,
profile, six owners and normal 5 ms polling. Old and new UE packages run in
reverse order. Unlike the historical comparison, all six surface maps must bind.

| Package/case | First owner insertion observed, parent ms | First catalogue, parent ms | UE exit |
| --- | ---: | ---: | ---: |
| Previous, old-1 | 2280 | 1113 | 0 |
| Candidate, new-1 | 3168 | 1469 | 1, forced after existing 10 s wait |
| Candidate, new-2 | 3197 | 1795 | 1, forced after existing 10 s wait |
| Previous, old-2 | 2026 | 1126 | 0 |
| Candidate repeat, new-3 | 2029 | 1112 | 0 |

Do not discard the two slower initial candidate results or claim a consistent
first-ship speedup. They reached world shutdown promptly but exceeded the parent
wait; no crash evidence or surviving processes were found. A diagnostic-only
45 s observation limit then measured actual normal exit in 1.23 s, and subsequent
exact benchmark, late-member, saved-piece, passive lifetime and four native runs
all exited normally. The production timeout was never extended. The initial
shutdown delay's cause remains unresolved; no Defender/PSO attribution is proven.
If it recurs, capture the actual waiting thread/resource rather than raising the
timeout. Early two reports predate the added nonzero-exit assertion and must not
be treated as full qualification passes.

New-3 initial worker: maximum 674 ms, aggregate JSON 243 ms and image stage 567 ms
over all 12 jobs. Game-thread admission maximum 31 ms. These overlapping totals
include metadata/sidecars and cannot be summed into first-frame latency. Mixed
late fixture first observed insertion is 651 ms (smaller KFF); it does not mean
the FCA or full fleet was ready then. Separate native fixture clock includes
startup/passive time. Actual first screen pixel timing remains unavailable.

## Handoff and next checkout
Use tools/ue_wrapper/start_loading_checkout.cmd for one bounded 90-second large
fleet checkout, current Surface profile, lights/damage/pieces and existing 1 Hz
performance sampling. Include late arrivals, fast camera changes, damage/repair
and a destruction if practical; exit normally. Existing normal appearance
launcher stays untimed/recording OFF. Neither launcher edits the saved profile.
Live timing, artistic density and the first-use shutdown uncertainty remain open.
No artistic acceptance, default adoption or commit/merge is implied.

Evidence: Shipping/path-followup-20261211 contains comparison directories,
shutdown-probe, deferred-gpu, lifetime, native, logs, installation manifest and
build receipt. Normal qualification receipts were generated by actual installed
package tests, not patched fingerprints. Previous package stays available under
Shipping/surface-deferred-20261211/package/Windows.
