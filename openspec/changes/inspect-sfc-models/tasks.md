## 1. Establish read-only model support

- [x] 1.1 Inventory reusable MOD and preview code against the branch base. Verify geometry, LOD and material associations on the FCA and a dissimilar hull using original files and retained reference packets.
- [x] 1.2 Add independent model loading with synthetic tests for malformed data, missing textures, duplicate names, unused material slots, non-ASCII paths and asymmetric UVs.

## 2. Deliver a usable model viewer

- [x] 2.1 Prove the textured model in a standalone view. Measure startup and reload and select the presentation host with documented evidence.
- [x] 2.2 Add the double-click launcher, Open, drag/drop, automatic framing, orbit, pan, zoom, reset and material inspection.
- [x] 2.3 Verify temporary per-material replacement, reload and original comparison at a fixed angle. Check recovery, exit, restart and unchanged source and profile hashes.
- [x] 2.4 Obtain artist review of texture orientation, camera controls and material selection on two hulls.

## 3. Connect the art workflow

- [x] 3.1 Document and test a local versioned artwork manifest with the art project. Reject misaligned inputs and preserve original artwork fallback.
- [x] 3.2 Preview progression and repair, colour, transparency, illumination, roughness, normals and height. Distinguish isolated channel inspection from supported shading.
- [x] 3.3 Verify against UE 5.8 standalone output, including rotated and mirrored patches. Record unsupported features. Confirm no SFC dependency or alpha package changes.
- [x] 3.4 Update applicable contracts, run evidence, handoff, repository status and dated Obsidian tracker. Verify read-back and list remaining human checks.

## 4. UE material inspection

- [x] 4.1 Verify the standalone 5.8 backend and disk-model camera conversion on two hulls.
- [x] 4.2 Connect inspector rendering, editable material inputs and read-only appearance profile selection. Test failure, restart and cleanup.
- [x] 4.3 Verify actual shadow, emissive, roughness, GI and reflection response in UE. Report unsupported paths.
- [x] 4.4 Use actual damage channels with curved placement. Verify normal orientation, boundaries, gaps, rotation, reflection and repair.
- [x] 4.5 Document results and request artist review of the UE comparison.

- [ ] 4.6 Record artist feedback on the UE snapshots, including placement, colour and rotated relief.

Before archive, reconcile the [mainline reintegration checklist](design.md#mainline-reintegration-checklist) with the receiving damage plan.

## 5. Persistent UE preview

- [x] 5.1 Connect inspector camera and scene edits to a retained development UE process.
- [x] 5.2 Verify camera reuse, artwork refresh, failure, shutdown and restart with the actual viewer and GPU.

## 6. Live GPU sharing

- [x] 6.1 Measure the existing embedded CPU path with a repeatable FCA orbit.
- [x] 6.2 Reuse UE shared texture and completion fencing for an in-window GPU consumer. Keep a CPU fallback and bound outstanding work.
- [x] 6.3 Compare the same motion before and after. Verify image content, camera updates, resizing, recovery, stop and restart.

## 7. Lighting inspection

- [x] 7.1 Restore the captured reference heading and verify the model-up and bow directions without moving the framed ship.
- [x] 7.2 Rotate key and fill together live and in snapshots. Check a quarter turn and reset with no profile writes or live mesh reload.

- [x] 7.3 Save the full-resolution UE still to a user-selected PNG and verify pixel identity after window resizing.

## 8. Local art-agent interface

- [x] 8.1 Provide an opt-in MCP session with visible inspector control, bounded model and artwork inputs, and no arbitrary filesystem or shell operations.
- [x] 8.2 Check camera, placement, light rotation, fresh UE captures, A/B return, errors and cleanup through stdio.
- [x] 8.3 Document art-project connection and limitations.
- [x] 8.4 Expose viewport-relative panning and verify framing and scar anchoring through the desktop client.

## 9. Native MOD polygons
- [x] 9.1 Reproduce the stock rejection and cover mixed fans, repeated indices, attributes and malformed records with synthetic tests.
- [x] 9.2 Decode once for both views and check material, identity and placement consumers.
- [x] 9.3 Compare stock and independent planet fixtures at three MCP poses, check UE and document outcomes.

## 10. Packed corner references
- [x] 10.1 Reproduce the FCA failure and verify the field layout and fragment counts.
- [x] 10.2 Split the fields and test bounds, fan propagation, identity and zero-piece compatibility.
- [x] 10.3 Compare FCA MCP fast and UE captures with an independently unpacked fixture and recheck native polygons.
