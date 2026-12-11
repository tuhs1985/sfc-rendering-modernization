# Two-handle damage feather — December 10, 2026

Sponsor requests one bar with independent transparent start (e.g.0/1/2%) and
opaque stop (e.g.5/6/7%). Preserve current settings and launch-time preparation.
Existing damage_feather_percent remains the stop key; add optional start key
 damage_feather_start_percent=0. No saved-profile rewrite. Shared range control
has two handles, numeric fields and keyboard access, prevents crossing, and
supports coincident endpoints as a hard threshold. Start/stop validated in Python,
C# and UE; both locked during an active run. Source RGB/SI/hull unchanged.

TDD: missing start-field test failed before implementation, then passed. Native
alpha helper extended to clamp below start and smoothstep to stop, retaining old
0→stop behavior. Strict MSVC1030checks pass (one initial test-loop narrowing
warning fixed with explicit bounded casts). C# candidate866checks/103fields and
focused Python37tests pass. Actual candidate Damage screenshot inspected; two
handles/numeric boxes/help fit the row and retained seven-category layout.

The user's appearance window was open and locked the standard EXE. Did not close
or kill it; built SFCUE-Configure-range-candidate.exe for isolated testing. Asked
sponsor to save/close normally via async input; installation pending unlock. Initial
saved calibration25bb76e222dbbb5665d5cb9a9536bc39a37e15691c1e55d89d1ea4db8087c107
is newer user tuning, not the historicald6d8 profile; preserve any subsequent save.
Normal editor/BuildBridge/Shipping build running; no activation/qualification claim
yet. No Git actions, new game copy, GPU transport or source-hook changes.

## Remaining execution

Finish build, actual packaged smoke of new start/stop and locked live endpoints,
required native baselines/preflight; install qualified runtime via delta rollback.
After sponsor closes the UI, replace the standard frontend from candidate and
verify final build. Preserve latest user-saved tuning throughout. Update contracts,
OpenSpec task4.3follow-up and Obsidian; keep live break/full-scale gates pending.

## Completed qualification / activation

Normal editor/BuildBridge/Shipping build passed. Actual packaged tests for both
0→5% and2→7% pass under feather-range-20261210/{baseline,shifted}/qualified.json:
correct baked start/stop receipts, live mutation of BOTH endpoints rejected,
unchanged undamaged ship within2byte SDR dither, damage SI gain/restoration and
no resource rebuild. Comparing initial heavy images shows7pixels beyond dither
changed with the threshold window; do not invent a minimum scar area. The native
1030checks cover the full8-bit ramp and coincident endpoint boundary. Python54
focused checks and candidate GUI866checks/103fields pass. Actual range UI inspected
in appearance-window/feather-range-review/ui-12.png.

Sponsor saved/closed the original settings window. Installed the tested candidate
under the standard SFCUE-Configure.exe name; no forced close or lost tuning. His
new saved profile SHA2561fb26f3a5aeed09c657e4a6e62798b9c73515524fa63a31dd6feebcea4022ae8
was preserved thereafter; do not restore earlier25bb/d6d8 snapshots. Existing stop
key/value retained; absent start defaults0 in memory only. Nine runtime/receipt
files activated with per-file hash checks and delta rollback at
Shipping/indirect-stage/feather-range-activation.json.

Required native player/cohort/additive qualifiers each60commits and damage120
pass, zero invalid/partial/misses. Exact untimed calibration (recording OFF) and
destruction launcher preflights pass. No SFC gameplay was automated, and no editor,
renderer or settings helper remains. No Git actions. Live break checkout and
full-scale sponsor acceptance remain next, not closed by mask-control tests.
