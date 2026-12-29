# SFC Modernize agent instructions

These instructions apply to the entire repository.

## Workspace placement

- Keep new SFC Modernization projects, experiments, test copies and backups under `C:\Project\SFC Modernization`. Use the repository's ignored `artifacts` area for routine outputs and the workspace's Testing, Art, Archive, References and Legacy folders for separate local material. Do not scatter new sibling folders under `C:\Project`.
- Leave other projects, including SFC2 decomp, its WSL and work directories, the Blender plugin and shared Blender MCP installation in their own locations. Discover installed applications in place. Keep private reference material outside the public repository.
- Resolve development paths from the workspace where possible. Preserve strict copied-game checks and keep user settings independent of path migrations.

## Start here

- Use [CONTRIBUTING.md](CONTRIBUTING.md) for Git/documentation conventions, [the repository map](docs/REPOSITORY_MAP.md) for current file ownership, and [the migration roadmap](docs/REPOSITORY_MIGRATION.md) for separately scoped future moves. Classification does not authorize relocation or deletion.
- Read the newest checkpoint in [docs/HANDOFF.md](docs/HANDOFF.md) when resuming integration work or investigating a prior run. Use [docs/STATUS.md](docs/STATUS.md) for open and parked items and [docs/DIAGNOSTICS.md](docs/DIAGNOSTICS.md) for capture and troubleshooting procedures.
- Check `git status --short` before editing. Preserve existing user changes and keep the patch focused on the request. Stage, commit, or push only when the user requests it.
- Once GitHub confirms a PR was merged, verify local state and retire its obsolete local worktree and branch using the [post-merge procedure](CONTRIBUTING.md#post-merge-local-cleanup).
- Put changing run results, limitations, and next steps in the handoff or a linked run record. Keep standing project rules here.
- Update the [renderer interface control document](docs/D3D9_INTERFACE_CONTROL.md) in the same change whenever a renderer connection point, payload, or lifecycle rule changes. Identify which behavior is live, diagnostic-only, or proposed.

## Planning, debugging and review

- Use the [OpenSpec and Superpowers workflow](docs/OPENSPEC.md#using-it) for scoped changes. The capability requirements govern milestones, and the relevant OpenSpec specs, design and tasks govern the approved change. A routine fix, documentation edit or log review can use a short working outline.
- For failures in rendering, transport, startup or teardown, use systematic debugging. Start with the last good run, current logs and saved fixtures. Reproduce the specific failure offline when practical, add a focused regression when existing tests would miss it, then verify the fix at the affected boundary. Request gameplay only for a specific question the retained evidence and standalone checks cannot answer.
- Before merging a risky interface change, review resource ownership, frame and session identity, failure behavior, and cleanup with the focused diff and verification results. Distinguish observed results from behavior still needing qualification.
- Run live integration checks serially when they share the copied game, launcher state, GPU or evidence outputs. Use a separate Git worktree when source isolation is useful and verify runtime paths independently. Parallel read-only reviews can use the same source snapshot when delegation is authorized.

## Agent coordination

- Follow the [engineering agent workflow](docs/AGENT_WORKFLOW.md): one
  accountable lead with temporary interface, UE and independent verification
  specialists. Delegate bounded independent work when useful; normally one or
  two active agents, maximum four including the lead.
- The lead does most implementation. Default helpers to gpt-6.1-sol medium.
  High needs a concrete difficult/risky issue or substantive final review;
  role titles alone do not justify it. No Astra/6.2, silent inheritance or
  automatic escalation. xhigh requires separate sponsor approval.
- Delegate a complete independent outcome only when it earns context and
  coordination overhead. Normally at most one helper; compare representative
  elapsed time, available usage and rework against inline work without
  inventing savings or treating aggregate usage as exact per-agent cost.
- Before dispatch record task, exact checkout/dirty baseline, exclusive writable
  paths and resource reservations in the current run record. Read/include the
  selected role brief linked from the workflow. No overlapping writers or
  unapproved nested teams.
- Lead owns OpenSpec decisions, integration, scheduling, task completion,
  documentation and communication. Specialists return evidence/gaps, not
  competing plans or independent commits/pushes/merges.
- Serialize shared GPU/game/build/cook/receipt/recovery work; freeze hashed
  inputs during build/qualification. Permissions are not resource locks.
- Apply latest user budget to the whole team; task-only credit exceptions
  do not carry to unrelated work. Drain helpers and preserve handoff at stop.

## Obsidian project continuity

- At the start of a new SFC engineering session, read the existing Status Tracker and latest Project Parking Note, if present, through the official Obsidian CLI. Reconcile them with Git status and the repository handoff before engineering work.
- Update the existing Status Tracker after meaningful verified changes. Record user-deferred ideas in the existing Parking Lot. When the user parks or ends a session, write the Project Parking Note with exactly two substantive Restart Brief paragraphs followed by a compact Session Summary.
- Use the installed Obsidian CLI and Markdown skills and the exact vault and note paths in [the Obsidian workflow](docs/OBSIDIAN.md). Limit writes to the existing SFC project folder. Git and the repository handoff govern implementation and evidence. Obsidian holds project context and restart information.

## Documentation completion checks

Complete these checks before reporting a meaningful implementation increment,
investigation, dependency qualification, or requested commit/merge as finished.
For a small edit, update only the records affected by that edit.

- Reconcile the actual checkout, branch, local edits and verification results with the current plan. Mark only verified tasks complete and keep human checkout and unresolved failures explicit.
- Update the owning interface or procedure when its behavior changes. Record evidence, limitations and the next executable action in the handoff or a linked run record. Keep each record's responsibility as assigned in CONTRIBUTING.md.
- Update the repository status and add a dated entry at the top of Obsidian's Recent updates after meaningful verified progress. Refresh the checkpoint properties as well. Read the updated entry back through the CLI.
- Refresh an existing restart brief whenever its next action becomes stale. When parking or ending a session, verify exactly two substantive Restart Brief paragraphs and a compact Session Summary. Preserve user annotations and earlier status history.
- Check documentation links, Git diff and applicable OpenSpec validation. Read the changed checkpoint and task entries back, ensuring they describe the actual working tree and distinguish local, committed and merged work.
- If a documentation destination is unavailable, record the pending update in the repository handoff and disclose it in the final response. Complete other authorized work while that destination is unavailable.

## Game installations and runtime

- For Unreal Editor work, follow the [development connection check](docs/UE_MCP.md#start-and-connect) before native calls and after reconnecting. Use only `sfc-unreal-dev` for SFC. Stop on a target mismatch. Keep editor automation out of normal play.
- For ship rendering work in the editor, [retrieve the SFC guide](docs/UE_MCP.md#discover-sfc-guidance) from the verified registry. Ask before taking control of the desktop.

- Treat the accepted SFC installation and original game assets as read-only. Use the verified test copy and the repository launchers for live integration work. Consult the [README](README.md) for setup and launch commands.
- Preserve client, proxy, dependency, and graphics configuration checks. Investigate failed preflights through the documented preparation or recovery path. Keep game-saved player names in the test copy. Compare other protected settings against the independently verified baseline.
- Preserve user appearance settings and saved preferences. Normal play uses the untimed launcher with bounded recording. Use timed tests or additional capture flags for a specific diagnostic question.
- Restore the test copy through the verified recovery workflow after interrupted runs. Confirm SFC has exited before restoring its files. Limit process cleanup to helpers owned by the run.
- Close each SFC Inspector session you start as soon as the requested inspection or captures are complete, including on failure. Use close_inspector before disconnecting MCP and verify the viewer and its live UE helpers have exited. Leave a session open only on explicit request. Preserve unrelated sessions.

## Renderer and inspector parity

- When changing the gameplay renderer, update the standalone model inspector in the same change so it shows the same result for the same inputs. Reuse shared rendering code, assets and defaults wherever possible. Keep manual stamp placement available and expose new preview controls through both the UI and MCP.
- Verify affected behavior with matching model, camera, lighting and material or damage settings. Record the comparison and any unverified differences in the handoff. If a change only applies to live gameplay, explain why it has no inspector equivalent.

## Verification and evidence

- Use the Windows Python environment documented in the README. Run checks appropriate to the change. For launcher or renderer work, verify the normal entry point and the relevant qualification records. Use read-only preflight before a live run.
- Exercise the actual process or file boundary when a fix depends on it. Record offline, standalone GPU, and live gameplay results separately. State what remains unverified.
- Keep raw captures, useful comparison images, current qualification inputs, dependency pins, rollback files, and recent run evidence. During requested cleanup, remove only verified obsolete generated files and record what was removed.
- Keep proprietary game assets, runtime binaries, private settings, and local captures out of Git. Check the staged file list before any requested commit.
