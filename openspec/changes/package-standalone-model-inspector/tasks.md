# Tasks

## 1. Establish private qualification inputs

- [ ] 1.1 Inventory the desktop, MCP, Python, native and UE dependency paths. Produce an allowlist with versions, build-only dependencies and notices. Check it against a fresh launch trace.
- [ ] 1.2 Freeze a private test matrix with an empty machine, synthetic MODs, FCA, HCA, Ert_brk, FCA_BRK, manual artwork and a prepared atlas. Record hashes, poses and expected outputs. Verify private fixtures are ignored and excluded from staging.
- [ ] 1.3 Record the candidate Windows and GPU configurations, baseline sizes and existing inspector timings. Verify the baseline can be reproduced without touching the art client's configuration.

## 2. Prove the renderer can ship independently

- [ ] 2.1 Stage an isolated inspector target and cook the material and inspection mode. Record dependencies and confirm a private Win64 build launches offline without Unreal Editor. Flag any required shared engine changes for coordination before editing them.
- [ ] 2.2 Exercise a textured still, rotated stamp, live camera and resident atlas through the cooked process using the private harness. Compare images and sequence receipts. Document any editor-only dependencies and keep the renderer unqualified until they are removed.

## 3. Package the fast viewer

- [ ] 3.1 Publish the self-contained WPF viewer and private helper runtime to a fresh directory. Test direct launch and helper startup with no developer environment, hostile working-directory names and no network.
- [ ] 3.2 Implement per-user preferences, root selection, output paths and isolated scratch storage. Test relocation, read-only installation, missing libraries, corrupted preferences and cancellation. Verify protected inputs by hash.
- [ ] 3.3 Run the existing model, material and stamp suites in the package. Compare the triangle, native fan and packed FCA reference views at all three recorded poses. Check camera, pan, repair, manual placement and missing textures.
- [ ] 3.4 Write quick-start and troubleshooting instructions. Follow them in a fresh standard-user account with a Unicode path and no game installed.

- [x] 3.5 Implement six inspection modes in the shared viewer. Verify the Ert_brk fan diagonal, hidden edges, seams, invalid normals, stable material colours and four FCA_BRK piece IDs after regrouping. Document the legend and mode selector.
- [x] 3.6 Implement clay colour, roughness, imported and faceted normals, studio rotation and damage visibility. Check manual placement, repair and restoration of framing and texture edits. Document fast shading limits.

- [x] 3.7 Add reversible independent studio and profile lighting, optional UE spotlight and soft ground shadow. Check individual and combined controls, MCP and restoration.

- [x] 3.8 Supersede the initial studio lights with matte and satin clay, rotatable sky and Lumen GI. Verify spotlight, ground, restoration, MCP, live and stills.

## 4. Package artist automation

- [ ] 4.1 Provide a console stdio entry point, capability reporting and a sample client configuration. Reconnect a real client and verify idle discovery, all 13 original tools and a fast A/B capture without system Python.
- [ ] 4.2 Test configured roots, path traversal, nested artwork references, links, invalid inputs, generated save names and an absent renderer. Verify no unauthorized access or misleading capture.
- [ ] 4.3 Run two clients alongside a manual window. Close one normally and disconnect the other abruptly. Verify owned processes exit, the manual window survives and the existing art MCP configuration remains unchanged. Document migration and rollback.

- [x] 4.4 Add set_inspection and settings readback. Test 14-tool discovery, all existing calls, desktop and MCP agreement, invalid updates, Lite capability errors, rapid switches and matching A/B metadata. Publish tested examples in the local guide.

Development evidence for 3.5–3.8 and 4.4 is in docs/runs/2026-12-21-inspector-clay.md on the separate local clay branch from 4d61101. The no-renderer check used an isolated fast-only staging folder. Repeat in distributed builds. Task 5.5 remains open for packaged Full and channel-specific checks.

## 5. Integrate and qualify full preview

- [ ] 5.1 Bind the packaged renderer and GPU adapter by manifest. Test missing, mismatched and damaged components, worker crash and restart, unsupported sharing and CPU transfer. Confirm fast inspection remains available. Document diagnostics.
- [ ] 5.2 Resolve profiles and prepared damage from configured data roots with trusted packaged readers. Reject wrong hull, variant, digest, missing planes and mid-load changes. Verify no development imports, regeneration or game writes.
- [ ] 5.3 Run serialized standalone GPU checks on the packaged application. Compare planet and break-model stills, inspect roughness, relief, independent emission and lighting, then verify four FCA stages, manual restoration and matched full-resolution MCP PNGs.
- [ ] 5.4 Measure cold start, memory, orbit responsiveness and twelve warm stage switches on matched hardware. Verify unchanged scene generation, current displayed sequence and clean teardown. Record differences from the development baseline and update the inspector protocol notes if applicable.

- [ ] 5.5 Verify Full live and still inspection modes, independent AO and contact shadows, rotated manual relief and four damage stages on clay. Compare fixed-camera captures against the desktop and MCP, record unsupported effects and confirm repair removes all damage channels.
- [ ] 5.6 Track packaging and clay on separate codex branches and draft PRs when authorized. Record bases, dependencies, PR links and review evidence. Validate the combined tree and verify each approved merge before retiring obsolete local branches.

## 6. Validate delivery and rollback

- [ ] 6.1 Generate Full and Lite ZIPs from the same versioned inputs. Verify Full is the default download and only Full contains UE. Check shared file hashes, notices, dependencies and exclusions. Record actual download, installed, cache and peak upgrade sizes for each edition.
- [ ] 6.2 Extract each candidate on a clean offline PC without SDKs, Codex, Python, separately installed .NET, UE or checkout. Run the published commands from unrelated working directories. Record machine and GPU details, successful modes and explicit failures.
- [ ] 6.3 Test side-by-side update, interrupted replacement, rollback and removal with copied settings. Verify previous versions still work, saved preferences and captures survive, and no session or game installation changed.
- [ ] 6.4 Obtain artist review of first launch, library setup, the six inspection modes, damage on clay and the full preview. Record human findings separately from automation. No gameplay test is required for this offline tool.
- [ ] 6.5 Complete the delivery guide, owning interface notes, linked run evidence, handoff and repository status. Update the existing Obsidian tracker and any stale restart instructions, verify read-back, check links and Git diff, and run strict OpenSpec validation. Keep publication and active installation changes separately authorized.
