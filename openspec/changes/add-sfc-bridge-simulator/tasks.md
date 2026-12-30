## 1. Diagnostic implementation
- [x] 1.1 Validate captured updates, deterministic scheduling and timing metrics with offline tests.
- [x] 1.2 Drive captured poses and synthetic fleets through the standalone native bridge with isolated outputs and unchanged settings.

## 2. Evidence
- [x] 2.1 Run replay and the 1–64 GPU sweep, report bounds and failures and check qualification and profile integrity.
- [x] 2.2 Update diagnostic procedure, run evidence, handoff and status, read back and validate.
- [ ] 2.3 Sync the tracker when the Obsidian desktop CLI is available.

## 3. CPU and GPU cost isolation
- [x] 3.1 Validate clock joins, CPU and GPU accounting, incomplete observations and the matched-area control with offline tests.
- [x] 3.2 Add bounded opt-in observations and verify the actual simulator, receiver and GPU boundaries without changing player behavior.
- [x] 3.3 Measure replay and fleet scaling with uninstrumented, repeated and matched-area controls. Check settings, quality, coverage, qualification and unchanged deadlines.
- [x] 3.3a Check the damage schedule against the observed stalls. Isolate per-event logging, steady damage and simultaneous versus staggered tier changes in the simulator alone.
- [x] 3.4 Document attribution, limitations, next experiment and reproduction steps. Read back the evidence and validate OpenSpec.
- [x] 3.5 Compare an isolated candidate with the installed renderer. Verify build identity, the complete settled damage cycle per owner, dropped records, initial layout bindings, and the distinction between timeouts and other incomplete frames. Keep player qualification separate. See [ship quality 3Z.4h–j](../improve-ue-ship-image-quality/tasks.md). [Evidence](../../../docs/runs/2026-12-29-damage-materials.md)

- [x] 3.6 Replay sequential KCL arrivals and isolate the viewport transition against fixed, projection-only and delayed controls. [Results](../../../docs/runs/2026-12-29-sequential-kcl.md)
- [x] 3.7 Replay the five-ship KCL order, compare retained escorts and staggered packet availability, and distinguish missed membership from receiver decisions. [Investigation](../../../docs/runs/2026-12-29-five-ship-kcl.md)
- [x] 3.8 [Time KCL activation and UE export](../../../docs/runs/2026-12-29-fragment-activation.md) with fixed and moving UI, packet phase and service cadence controls.
- [x] 3.9 [Separate both worker notifications](../../../docs/runs/2026-12-29-fragment-wake.md) and compare timed publication, handoff and ready observations against the same five-ship controls.
- [x] 3.10 Reproduce parent-first KCL arrival with a withheld owner control and verify recovery and first-frame insertions against five-ship replay. [Evidence](../../../docs/runs/2026-12-30-fragment-qualification.md)
