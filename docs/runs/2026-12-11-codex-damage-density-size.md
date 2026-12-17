# Damage density and size — December 11

Sponsor requested +50% density, +25% scar size, other tuning intact, Sol only.
One gpt-6.1-sol Medium helper implemented mapper/preparation/tests; lead integrated controls, profile and qualification. No Astra used for this increment.

Independent launch controls damage_surface_density and damage_surface_scar_scale default to 1. Only surface-rim-proof-20261211.json adds 1.5 and 1.25. All 118 old values remain identical, including tile100, Y30, lights, roughness, emission, feather and fade; other profiles untouched. Backup: Shipping/density-size-20261211/profile-before.json.

Saved FCA: 23 to35 placements (+52.17%), nominal footprint +25% linearly; largest fitted mark309 to482.8125m² (+56.25%area). Actual painted-area proxy4230.27 to5003.72m² (+18.28%), constrained by preserved fitting. Do not claim uniform scar growth or nominal combined +134.375%paint. Preparation .498 to1.12s in one CPU observation, still deferred from base delivery. Default UV/regions/stats exactly match old mapper. 5704 support-edge checks pass.

168UE Python/24surface tests and frontend5109checks/120fields pass. Full pinned editor/content/Shipping cook passes. First delayed GPU run admitted five maps, zero rejects, but exceeded30s shutdown wait; evidence retained, cause unresolved. Unchanged delayed/immediate repeat passes with normal exit for FCA/four pieces. No timeouts changed. Four installed native baselines and untimed/fleet preflights pass. Installed27filecandidate matches stage; prior path-followup package is rollback. No game or Git actions.

Evidence: Shipping/density-size-20261211; CPU/source backup under Shipping/path-followup-20261211/density-*. New controls in Damage projection are launch-only. Use familiar appearance launcher and current Surface profile. Visual acceptance remains pending.
