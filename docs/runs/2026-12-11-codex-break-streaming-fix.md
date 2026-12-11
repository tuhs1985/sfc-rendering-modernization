# Fix negotiated break streaming — December 11, 2026

Sponsor authorizes fix and saved-piece verification until another live checkout
is needed. Actual checkout C:/Project/SFC-Modernize Engine, codex/ue-native-insertion,
HEADc96f892,184existing dirty paths preserved. Existing OpenSpec ship integration
task5.2; no new wire format, model conversion, scene cap, renderer behavior or
appearance change. Daily shared baseline34%, stop19%, reset1797128823, no override.
Inline work, no helper/resource concurrency.

Implementation outline: regression using actual native worker with negotiation
must fail on current guard; prefer a.mesh for captured break pieces even when
budget scratch exists; share existing mesh+texture+piece metadata serialization
between legacy and stream paths; keep original checksums/identity and transfer
acknowledgement/lifetime. Test all eight saved packets from two FCA destructions,
fourshared geometries, actual IPC and parent/index/UV/resource preservation.
Use received packets for downstream UE/native tests, not direct decoder alone.
Keep failure/slow consumer bounds and legacy/intact regression coverage. Rebuild
only affected native component; UE package/materials/settings unchanged. Refresh
required receipts and exact launcher preflight. Keep task5.2 live acceptance open.

Current pre-change fixture build/regression in progress. Current saved profile
and component rollback hashes will be recorded before build/activation. No Git
actions or new discovery capture authorized/needed.

## First verified source boundary

New actual-worker regression failed before fix: legacy delivers two pieces,
negotiated mode delivers neither. After SceneAsset::payload/write selection and
shared JSON serializer, eight break transport tests and four replay tests pass.
Normal capture still uses original visit/budget scratch; semantic payload
selection is downstream in worker, avoiding stale piece metadata on slot reuse.

Native saved stream native-06/qualified.json: all eight original packets from
two parents/four pieces traverse actual native worker + shared mapping + normal
assembler. Geometry bytes exact, full refs JSON exact except hooks_restored=false,
piece/parent/resource metadata exact. Slow consumer holds final ACK; repeated
unacknowledged read stable, sender waits, clean shutdown. Decoder adds child from
header8; fixture now accounts for that explicitly. Original hashes preserved.
Captured pieces fit one v1 stream chunk; generic multi-chunk tests remain separate.
Earlier diagnostic attempts corrected null padding and normalized decoder child
comparison (test harness only); no production schema/data changes.

UE/native break qualifier now negotiates streaming for every break fixture,
regardless of size, matching normal play. This was the missing fixture condition.

## Independent read-only review reservation

STREAM-REVIEW / verification specialist / gpt-6.1-sol medium. Complete bounded
outcome: audit semantic mesh selection, shared serializer, final-ACK ownership,
slot reuse, original identity/resource preservation and missing regression cases.
Actual checkout C:/Project/SFC-Modernize Engine, HEADc96f892,190dirty paths now;
focus current SceneAsset/sendStream diff and new saved-worker tests. Read-only,
exclusive writable paths none; no builds/GPU/game/receipts/recovery/Git or nested
agents. Lead reserves all those resources and owns integration. Existing saved
native-06 and ue-native-01 results may be read. Reason: prior live failure was a
test-path mismatch, so independent check should challenge the new proof boundary.
Shared weekly34%, newdaybaseline34/stop19; no attributable agent usage assumed.

## Verified implementation and active build

Shared SceneAsset::write emits the existing reference+piece JSON in legacy and
AST1; SceneAsset::payload selects fixed indexed mesh for piece metadata, otherwise
uses unchanged budget capture storage. Descriptor owner uses same selection.
Existing ACK state machine/resource release and source callbacks unchanged.
No new wire, GPU/UE package/material change, image readback or normal diagnostic
callback. All image/model/settings inputs remain original.

build_light_discovery.ps1 passed x86/x64 core/observer and actual scene worker
qualification, rebuilt active m1_light_component.dll:
a2148a9f5711e6a04c29f60bc60ab2e2fef5c4f630fb4cd60489477abff70fc0.
Prior DLL8a27b88f... and receipt preserved under component-rollback.
Focused build_break_tests passed hook ABI,29indexed capture checks,8transport and
4replay tests. Extended combined38asset-stream/UE-source/break regressions pass in
supported elevated Windows environment with project TEMP; sandbox-only attempt
could not open native mapping (no production fix/bypass).

ue-native-01/qualified.json uses received/native-06 packets, four geometries/eight
bindings/twoparents, source hashes unchanged. Each shape uses negotiated AST1
even though it fits one chunk,2independent owners sharing geometry,60commits,
zero post-first misses/invalid/partial. First commit1.719–2.094seconds includes
fresh standalone UE/native startup per piece, NOT live destruction admission time.
Four standard player/cohort × additive/replacement baselines also60commits each,
all zero post-first misses/invalid/partial. Canonical required receipts refreshed.

Read-only independent STREAM-REVIEW found no blocking issue. Inspected actual
worker/ASM proof, semantic selection, ordinary capture clears prior piece before
publishing ready, ACK-held buffers and original identity. Elapsed~5min, per-agent
usage unavailable; Fuel attach in helper sandbox timed out, no daemon spawned.
Coverage limits: saved harness starts fresh process/channel per piece (break→
intact slot reuse inspected, not this saved harness); real pieces fit one chunk,
separate generic tests cover multi-chunk/gaps/overbudget/cancellation; GPU poses/
lifetimes synthetic. No claim of final live destruction or future large break
model support. Helper read-only/no remaining work.

Exact break and normal untimed calibration backend preflights PASS. No SFC game
launched by agent. Saved calibration7e71c7676ccbb7462732b399c6eb7e5d6ff22be1bbd2c167bcbed63271163f3a
unchanged before/after. No remaining game/render/helper processes observed.
Runtime ready for sponsor, task5.2 remains open for live checkout.

## Next sponsor checkout
Same start_break_session.cmd, two friendly F-CAs plus opponent. Destroy separately,
observe moving/separating fragments and normal native explosions/shields/HUD,
exit normally. One destruction remains useful; two checks caching and independent
lifetime. No manual timestamps, other-window monitoring or extra discovery capture.
Review bounded source-breaks.jsonl, definitions/owner counters and cleanup before
full fleet. Changes remain unstaged/uncommitted.
