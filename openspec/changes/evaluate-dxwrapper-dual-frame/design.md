# Design

## Context

[5.1](../evaluate-ue-engine-pairing/design.md#visual-references-for-phase-51) preserves the native frame and investigates retaining draws after dgVoodoo2 translation. Its [range tests](../../../docs/runs/2026-12-31-native-layers.md#reusing-the-ship-interception-point) preserved the original in 144/144 trials. Textured omissions matched 24/24 with two owners and 18/24 with extra hulls. Disabling blending changed all full images. Reuse those controls and the simulator. These figures establish no DxWrapper performance claim.

## Goals / Non-Goals

Determine whether owning the translation boundary improves attribution, fidelity, latency and maintainability. Retain [renderer interface ownership](../../../docs/D3D9_INTERFACE_CONTROL.md), SFC simulation and UE ship rendering. No general-purpose DirectX rewrite, new settings, full-scene effects, vendor AA, replacement UI or removal of existing dependencies. No wholesale adoption of the historical D3D9 shim.

## Decisions

### 1. Isolate and pin

Use a development-only opt-in harness with separate dependency pins, output directories and receipts. Begin with [audited upstream source](https://github.com/elishacloud/dxwrapper/tree/61e8b87bf31d9a906407fe9f7aed31967adafb28) and record actual binary provenance. Compare unmodified with modified builds from the same revision. Separate the stock DxWrapper versus dgVoodoo2 difference from the added cost of dual rendering.

Start with ordinary x86 Dd7to9, emulated and shadow surfaces enabled, D3D9Ex and D3D9On12 off in the isolated configuration. Verify the options against the pinned build. Historical cursor trails, scenario crashes with Ex and teardown hangs are regression cases. Never chain conflicting DLLs by accident. Use only the verified test copy for approved live checks. Preserve normal launcher pins, saved settings and the accepted installation. Verify exit before restoration, including after interruption.

### 2. Prove transport before modifying the translator

Test a standalone x86 producer and actual 64-bit packaged UE consumer with known colour, depth, edge coverage and moving occluders. Record device, adapter, format, transfer function, sample count, depth convention, viewport, orientation and synchronization. Check the [D3D9 sharing restrictions](https://learn.microsoft.com/en-us/windows/win32/api/d3d11/nf-d3d11-id3d11device-opensharedresource). Historical D16 and X8R8G8B8 are test inputs, not assumed shareable resources.

Evaluate GPU conversion to compatible colour and readable depth or independent visibility reconstruction. Reject a resolve that loses thin-edge coverage or changes occlusion. Test D3D9On12 separately only if needed, verify the backend actually selected and never assume it exposes UE resources. Use bounded slots, explicit completion and generation checks. No synchronous readback, unbounded queue, extra wait or CPU pixel transfer in the delivery path. Offline readbacks are diagnostic only. Park if no path meets these conditions.

### 3. Keep the interface independent

Keep owner selection, reference rules and UE shading in the project. Limit upstream edits to small, optional observation and routing calls with a disabled pass-through. A project-owned versioned contract describes capabilities and opaque resource identities. Keep pointers, COM objects, wrapper classes, resource lifetimes and graphics-specific handles inside adapters or their negotiated transport.

| Record | Required meaning |
|---|---|
| Frame | Session, mission, device generation, frame, camera, viewport and original absolute deadline |
| Submission | Monotonic sequence, owner and revision, pass, accepted range, geometry, material, texture version, target and state |
| Surface operation | Clear, blit, lock/write, flip, depth, visibility, ordered foreground or UI operation and destination dependencies |
| Output | Complete native frame, alternate colour and depth, ordered contributions, readiness, completion, retirement and failure reason |

Negotiate features separately for native, alternate, depth and foreground. An unknown version or missing required capability disables enhanced delivery. Test the same contract using recorded 5.1 fixtures and a simulated provider. A later direct D3D12 provider can implement it without changing ship identification or UE materials. No new production API is required to define this proof.

### 4. Preserve the original and classify at submission

The [Device3 entry](https://github.com/elishacloud/dxwrapper/blob/61e8b87bf31d9a906407fe9f7aed31967adafb28/ddraw/Versions/IDirect3DDevice3.cpp#L300-L306) reaches [the indexed draw](https://github.com/elishacloud/dxwrapper/blob/61e8b87bf31d9a906407fe9f7aed31967adafb28/ddraw/IDirect3DDeviceX.cpp#L2964-L3034) with effective state set before submission. Observe both SFC list entries and returns using the existing recorder. A receiver request per ship cannot delimit either list. Track pending triangles and successful post-clip submissions through flushes, partial packets and mixed owners. Confirm the actual translated result and topology. Never match by texture or model alone.

Run every original operation once. Start by mirroring the full stream. Omit only proven selected ranges from the alternate. Keep mixed-packet order, snapshot volatile vertices, indices and texture versions before reuse, and reject unfinished or ambiguous branches. Never ask SFC to flush or wait for UE. Compare immediate mirroring, bounded retained replay and sharing the prefix before divergence. The latter requires independently restorable colour and depth plus complete resource dependencies. Document exclusions where infeasible.

Track all observed draw families, clears and [target/depth changes](https://github.com/elishacloud/dxwrapper/blob/61e8b87bf31d9a906407fe9f7aed31967adafb28/ddraw/IDirectDrawX.cpp#L4732-L4784). Restore viewport, bindings and post-call state. Cover [shadow synchronization](https://github.com/elishacloud/dxwrapper/blob/61e8b87bf31d9a906407fe9f7aed31967adafb28/ddraw/IDirectDrawSurfaceX.cpp#L6779-L6825), writes, blits, rotating surfaces and presentation. Two colour images alone cannot place a translucent shield in front of a later UE hull. Preserve ordered operations and their destination reads or prove equivalent visibility. Unknown dependencies invalidate the alternate. Preserve native output even when the alternate fails.

## Risks / Trade-offs

- Compare confirmed direct UE replacements for ship quality, matched native controls for scenery and UI, and the exact untouched current native frame for fallback. Separate independent repeat variation from corruption. Missing evidence remains open. Keep blending, calibrated colour, 200% Adaptive, 8× Geometry AA and 16× filtering.
- Keep 50 ms during the first second of each qualified mission and 33.33 ms thereafter. Preserve existing arming and reset rules. Count every late, missing, duplicated or stale result. Never extend the budget for presentation. Missing native output is a counted miss.
- Compare matched normal and sustained maximum zoom, fleet load and transitions. Separate CPU and GPU cost, queue age, input delay, unique presented cadence, memory peaks and fallback streaks. Report median, p95, p99 and worst. Set comparative acceptance limits before testing. A faster clock cannot qualify the change.
- Keep a minimal upstream patch inventory, clean rebuild and rebase test, rollback instructions and [component license review](https://github.com/elishacloud/dxwrapper/blob/61e8b87bf31d9a906407fe9f7aed31967adafb28/License.txt). Preserve dgVoodoo2 and ReShade compatibility as separate controls. No experimental files enter normal packaging. Recommend adoption, further research or parking based on evidence and maintenance cost. Leave defaults and 5.1 unchanged.
