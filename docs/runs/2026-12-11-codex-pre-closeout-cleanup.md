# December11 — pre-closeout storage cleanup

## Scope and authorization

Sponsor requests project-folder cleanup before ship integration closeout. Actual
checkout C:/Project/SFC-Modernize Engine,codex/ue-native-insertion,HEADc96f892,
204existing dirty/untracked paths preserved. No source relocation, Git actions,
new game copies or runtime changes. No agents. Shared baseline34/latest33/stop19,
nooverride. SFC/UE/editor/build processes absent before deletion; unrelated
C:/Project repositories and Dependencies were not cleanup targets.

## Audit and removal

Initial repository logical size60526949121bytes (60.53GB). Deleted2030obsolete
files totalling14623879334bytes (14.62GB);162empty staging directories removed.
First pass148files/13856764470bytes:
-10.646GB generated .pch compiler caches in src/ue_wrapper/Intermediate.
-0.783GB superseded/redundant UE staging packages; current active package
 byte-identical comparison done where appropriate.
-0.395GB duplicate Saved/StagedBuilds.
-1.012GB obsolete first offline proof executable package (including PDB),
 preserving source project, captured inputs, comparison pixels and receipts.
-1.022GB two superseded private alpha candidate ZIPs; current public
 release and existing convenience ZIP retained. These were different historical
 candidates, not byte-identical ZIPs; no false duplicate-content claim.

Second pass1882files/767114864bytes: decoded .bgra texture duplicates in25closed,
normal-exit/restored/no-error pre-December11runs. Each matches a retained canonical
qualification input by fullSHA256and size. Raw source packets/references, original
game images, recent/current tests, source geometry/owner metadata and failure
captures were excluded. Old derived scene replay may need explicit copy of the
retained equivalent; original source captures can rebuild working outputs.

Per-file absolute paths, reasons, sizes, hashes and retained equivalents:
artifacts/cleanup-20261211/deletion-plan.json and duplicate-texture-plan.json.
Actual results: deletion-result.json,duplicate-texture-result.json and final-summary.json;
empty-directories.json lists only empty directories removed without recursive
file deletion. Full-tree scratch inventory was removed after classification so
cleanup does not leave a20.6MBpath dump; selected-file audit/hashes remain.

All final resolved target paths stay inside this repository, ordinary untracked
files only, no reparse traversal. Actual native PowerShell Remove-Item -LiteralPath,
file-only; empty-directory removal separately guarded. Initial sandbox CIM access
failed before any deletion; actual Windows process check succeeded. All hashes
rechecked before deletion; canonical equivalents and43protected package/profile/
component/receipt/rollback/release files verified. Current game copies, all rollback
directories, editor binaries, vendor dependency pins/archives, settings, original
assets/saves and current closeout evidence untouched.

## Verification and consequences

Exact performance,break and normal calibration read-only preflights PASS after
cleanup,including current package/source/component/native receipts and20GBstorage
reservation. Saved profile still7e71c7676ccbb7462732b399c6eb7e5d6ff22be1bbd2c167bcbed63271163f3a.
Current Shipping package hashes match pre-cleanup, no build/GPU/game launch needed
for unchanged runtime binaries. git diff --check PASS, existing CRLF notices only.
Next C++ build must regenerate removed PCH caches; existing editor/packaged game
launch does not need them. Do not rebuild just to refill disposable caches.
Historical first-proof/shadow staged executables are intentionally retired, not
current runtime prerequisites. Current receipts and diagnostic outputs retained.

Repository now about45.90GB logical size. Budgeted evidence18869964772bytes under
20000000000cap; existing570425344byte reservation leaves559609884bytes headroom
beyond reservation. The20GBcap covers recorded evidence, not vendor runtimes,
UE binaries, game assets or compiler caches. No cap change or hidden exemption.
Current public alpha remains artifacts/alpha/public/v0.1.0-alpha.1 ZIP.

Next: resume ship closeout, including remaining second same-class live destruction
and evidence reconciliation; previous fleet performance findings unchanged. No
requested commit/push or new feature work performed during cleanup.
