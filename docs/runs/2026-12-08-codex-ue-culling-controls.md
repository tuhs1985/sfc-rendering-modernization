# Live shadow-participation controls

Sponsor reports zoom-dependent shadows and wants control of culling. Do not claim
the exact cause is established: current57555412cm radius already exceeds this
camera distance; angle and raster coverage remain separate candidates.

configure-ue-appearance task14: expose native RT Culling mode0..3/default3,
Radius57555412cm and Angle1degree, plus per-Directional raster Dynamic Shadow
Distance Movable Light76740552cm. Keep defaults, saved profiles and source units.
New optional fields normalize in memory; generated choice defaults must be valid.
Use existing live masks32/1 and supported CVar/component setters; no asset rebuild,
new transport, file polling or saved-settings rewrite. Radius/angle inactive with
mode0; raster coverage inactive for RT. Actual readback remains diagnostic-only.

Verify red/green legacy/default/invalid tests, GUI ranges and enablement, staged
Shipping, real live values/pixels and resource reuse, native output/preflight,
OpenSpec and continuity. Gameplay zoom diagnosis stays open until separately
proven. Branch codex/ue-native-insertion HEAD c96f892; existing dirty work preserved.
No agents, commits, pushes or merge requested for this contained increment.


## Verification and next checkout

Regression first failed because the new defaults were absent; after implementation,
94UE Python tests pass.662GUI checks/78fields verify inactive thresholds for mode0,
active native mode, preserved large numeric radius and raster-distance gating.
Native legacy-profile launch omitting all five fields passed, including optional
choice default3, without changing the user's profile bytes. Shipping build passed.

appearance/culling-live-02/qualified.json verifies nine actual live updates and
native mode/radius/angle/CSM readbacks. Distance cutoff515changed pixels; angular
cutoff515; mode0, behind-only and final restores0differences above2LSB. Raster
near/far coverage1045changed pixels. Builds1/56/1remain constant; launch bytes
unchanged; normal exit. The first equivalent run passed pixels but timed out in
existing owned-window close; harness terminated only its child. Repeat passed
without production cleanup changes. Zoom-specific cause is not established.

Canonical Shipping/package activated after verifying no game/renderer active;
previous metric package/receipt in Shipping/culling-controls-stage/rollback.
Private export remainsv4; receiver/native DLL unchanged. Four actual native output
modes (player/cohort additive/replacement) each60commits,0invalid/partial passed.
Both untimed recording-off calibration and timed launch preflights pass.

Removed137.1MiB of superseded prepared service payloads from four previous metric
baseline runs and duplicate images from failed-close culling-live-01; kept reports,
original saved source fixture, final successful images/inputs and all rollbacks.
Exact cleanup record: Shipping/culling-controls-stage/cleanup.json. No new game
copy or ZIP. Old settings window was left alone to preserve unsaved edits.

Save/close it, reopen the same start_appearance_session.cmd and set Quality native
r.RayTracing.Culling to0 before repeating the zoom. Radius/Angle stay stored but
inactive in that mode. If shadows persist, test mode3 thresholds; if they still
vanish with0, investigate the actual shadow path rather than assuming culling.
Current defaults3/57555412cm/1degree are preserved; all old light/material/map
settings remain. No commit/push/merge requested; task5 visual calibration remains.
