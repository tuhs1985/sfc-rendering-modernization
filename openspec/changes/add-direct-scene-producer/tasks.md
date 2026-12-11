# Tasks

Planning recorded December8; no implementation started. Prerequisite: finish the
current appearance checkout and receive an instruction to begin this change.

## 1. Admission contract

- [ ] 1.1 Update ICD with capture/direct producer, shared scene, backend and optional presentation boundaries; verify a direct-SFC input checklist separates meaning from capture-only provenance and AST1 transport capabilities.
- [ ] 1.2 Specify minimal C-compatible records/statuses, sizes/version, calling convention, copy-before-return ownership, ordered producer thread and shutdown; verify C/C++ x86/x64 header fixtures without engine/runtime objects crossing the ABI. Label experimental, not stable SDK.

## 2. Shared entrance and capture adapter

- [ ] 2.1 Implement minimal decoded asset/instance/camera snapshot admission with explicit retire/reset and asynchronous resource readiness; verify empty/camera-only frames, pending assets and rejection without partial commit or retained caller pointers.
- [ ] 2.2 Adapt the existing capture decoder to the same entrance while keeping pinned-address qualification and provenance on the capture side; compare original arrays/images/poses to existing saved packets and run the focused capture/transport tests. Update owning contract as this boundary lands.

## 3. Independent direct producer

- [ ] 3.1 Build a small synthetic C/C++ producer and offline consumer using owned original texture/geometry buffers, without game-root resolution, fake pointers, hook packets, trace hashes or an SFC process; verify actual admission and immediate caller-buffer reuse.
- [ ] 3.2 Compare capture and direct inputs representing identical saved content; verify shared assets with independent instances, offscreen updates, retire/recycled IDs, mission versus session reset, empty scenes and delayed resources. Record identities and array/image associations separately from renderer output.
- [ ] 3.3 Exercise slow/disconnected consumers and explicit backpressure/resynchronization; verify final lifecycle converges without stale resurrection, unbounded memory, renderer waits or silent loss of required state. Document the supported recovery behavior.

## 4. UE proof and compatibility

- [ ] 4.1 Feed the same admitted direct scene to UE without native insertion, compare visibly distinct poses/cameras and original texture associations against the capture path; record offline versus standalone GPU results and establish frame provenance from changing pixels, not metadata alone.
- [ ] 4.2 Measure admission, copying, queue and preparation costs against the existing path; verify assets are not recopied/rehashed each frame and optional diagnostics are absent from normal play. Record producer versus consumer capabilities without claiming unsupported effects.
- [ ] 4.3 Run focused existing scene/transport/asset/native-output regressions and normal launcher preflight; preserve settings, alpha and insertion timing. Prepare sponsor gameplay only if changed capture integration needs it; record live results separately and keep unperformed checkout open.

## 5. Documentation and closeout

- [ ] 5.1 Reconcile ICD, source/output contracts, synthetic example instructions, evidence, handoff, repository status and Obsidian; verify links/read-back and strict OpenSpec validation. Report remaining effects families, real rebuilt-SFC integration and stable SDK publication as follow-on work.

## Workflow follow-up

- Commit/push/merge only on request. Publishing a stable DLL header/example requires
  evidence from both producers and explicit ownership/versioning review; this
  experimental proof does not by itself qualify a public SDK.
