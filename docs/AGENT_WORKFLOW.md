# Engineering agent workflow

[AGENTS](../AGENTS.md) applies to every agent; [OpenSpec](OPENSPEC.md) owns
approved scope and task status. These are development instructions, not custom
native agent types, new executables or a background service. The lead reads
and includes a role brief when dispatching through existing sub-agent tools.
There is no automatic routing, filesystem isolation or resource-lock service.

## Hierarchy

~~~text
Sponsor - priorities, scope and gameplay acceptance
  Lead engineer/integrator - accountable for the whole increment
    Interface specialist - source/transport/identity
    UE specialist - engine/scene/output
    Independent verifier/reviewer - tests and evidence
~~~

The lead does most implementation. Start inline; normally add at most one
helper when an independent outcome earns the overhead. Additional helpers
require genuinely separate outcomes and resources; maximum four active agents
including the lead is a ceiling, not a target. Do not create an implementer/reviewer pair per checkbox or delegate
what the lead is already doing. No nested delegation without explicit lead
permission and available capacity.

| Role | Brief | Focus |
| --- | --- | --- |
| Lead | This procedure and AGENTS | Scope, implementation/integration, scheduling, evidence, documentation and communication |
| Interface | [interface](../.agents/roles/interface-specialist.md) | Capture, identity/lifecycle, transport, ownership and native contracts |
| UE | [UE](../.agents/roles/ue-specialist.md) | Retained scene, material/capture and output adapter |
| Independent verifier | [verification](../.agents/roles/verification-specialist.md) | Focused tests and independent integrated review |

Domains describe expertise, not authority over entire directories. Only the
assignment's writable paths authorize edits. Specialists recommend changes;
the lead reconciles them against sponsor approval. A helper's PASS is not
release/milestone acceptance. No role independently commits, pushes, merges,
archives, publishes or messages others.

## Model and reasoning selection

Sponsor ceiling (November27): GPT6.1Sol. Astra models and every6.2model are
prohibited. The project dispatch allowlist is deliberately narrower: use only
gpt-6.1-sol for delegated agents, with explicit reasoning selection.

| Role/assignment | Model | Reasoning |
| --- | --- | --- |
| Lead/integrator, user reports Sol Medium in the app | gpt-6.1-sol | medium |
| Interface specialist, default | gpt-6.1-sol | medium |
| UE specialist, default | gpt-6.1-sol | medium |
| Independent substantive final review of risky integration | gpt-6.1-sol | high |
| Routine inventory, focused documentation or simple bounded verification | gpt-6.1-sol | medium |

Medium is the normal helper setting. Select high only for an identified
difficult synchronization/identity/native-hook/GPU-ownership problem or a
substantive final integration review, and record that reason. A specialist
title alone does not justify high. Routine inspection/verification stays
medium. xhigh is not part of normal dispatch; use it only with a separate
explicit sponsor approval. No automatic escalation, max/ultra or model-family
substitution. Model choice does not establish correctness.

At dispatch explicitly set model=gpt-6.1-sol and reasoning_effort=medium or
the recorded alternative. Use fork_turns=none with the bounded context packet;
do not inherit an unverified parent model via full-history forks. Include
model/reasoning in the assignment ledger and result. If that model is
unavailable, report the delegation blocker instead of silently upgrading.

These fields configure spawned helpers through existing tools. Markdown does
not change or verify the active lead chat's app-selected model/thinking level;
the lead entry above reflects the user's app selection, not a runtime switch.
The ordinary budget rules still apply to the whole team.

## Delegation must earn its cost

Before dispatch, identify one complete useful outcome the helper can produce
independently while the lead makes other progress. Do not delegate a tiny
checkbox, duplicate the lead's work, or split two tightly coupled ends of one
protocol between simultaneous writers. If coordination costs more than the
work, do it inline. Do not start a helper to prove that agents exist.

Send the smallest adequate context: focused files/evidence and the approved
task, not the whole handoff/history or every project contract. Helpers still
read applicable standing instructions; avoid duplicate broad discovery.
Agents waiting for a shared GPU/build are not parallel progress.

For the first representative delegated outcome, record elapsed time, available
usage figures and integration/rework effort. Compare with a similar inline
outcome if one exists, naming differences and uncertainty. Mark unavailable
usage as unavailable; aggregate Fuel Guard deltas are not precise per-agent
cost. Do not invent savings or run a synthetic agent benchmark just for this
policy. Keep delegation only where evidence supports its value.

## Assignment before dispatch

The lead records assignment ID, agent/role, model/reasoning, OpenSpec task, writable paths or
read-only scope, reserved resources and state in the current dated run record.
Update the same entry on completion/interruption; do not create another
requirements tracker. HEAD alone is not a baseline when the tree is dirty.

Fill this format with actual values, not the entire chat history:

~~~text
Assignment ID / role / explicit model and reasoning:
Outcome and controlling OpenSpec task:
Why delegate instead of inline / independent useful outcome:
Exact checkout / branch / HEAD and relevant uncommitted baseline:
Read first: AGENTS, role brief, approved artifacts, focused source/evidence:
Exclusive writable paths, or read-only:
Dependencies and files owned by others:
Acceptance checks and requested result:
Reserved GPU / game copy / build tree / outputs, or no resource use:
Budget / stop conditions / prohibited side effects:
Start/end and available usage / planned efficiency comparison:
~~~

A child confirms checkout and dirty state before editing. Unexpected
overlapping changes stop edits to that path and go to the lead; never reset,
overwrite or repair another agent's work. Report scope gaps/missing evidence
rather than inventing a relationship. Apply the explicit model/reasoning policy above; never inherit an unverified
parent selection.

## Ownership and shared resources

- One writer per file. Shared headers/contracts, packaging and integration
  entry points stay lead-owned unless explicitly handed off after the previous
  writer finishes and its diff is inspected.
- A shared workspace provides visibility, not isolation. Use a worktree for
  genuinely conflicting branches when useful/authorized, not by default.
  Never create automatic per-agent game copies or dependency trees.
- The lead reserves shared GPU/game/build/cook/package/receipt/recovery
  resources. A child without a reservation must not use them. Serialize work
  that shares them; disjoint read-only work can continue.
- Freeze every hashed build input from build start through dependent
  qualification. Source changes can invalidate another task's package receipt.
  Rebuild/requalify deliberately; never waive a stale receipt.
- Cleanup uses established run ownership/recovery. Do not restore game files
  or kill helpers belonging to another run.
- These are supervision rules, not OS-enforced locks. Explicit assignment,
  reservations and lead oversight provide coordination.

## Result and integration

Return:

~~~text
Assignment ID / model / reasoning / outcome: verified, partial or blocked
Changed files and reason, or no edits:
Checks: exact command, exit/result, evidence path; explicitly unrun checks:
Findings: severity, location, evidence, implication and recommendation:
Elapsed time / available usage or unavailable / integration and rework:
Resources / processes / cleanup state:
Assumptions, gaps and next action:
~~~

The lead reads the focused diff and evidence before integrating or closing an
OpenSpec task. Reuse valid evidence; test changed boundaries rather than repeat
unrelated campaigns. Distinguish inspection, offline, standalone GPU, packaged
and live results.

Use one fresh-context independent review of a substantial integrated increment,
not every checkbox. Its reviewer must not author that implementation and stays
read-only. The lead resolves findings or records evidence-backed disagreement.
Runtime failures use systematic debugging, not voting. The lead updates owning
contracts/ICD, run record, handoff, status and Obsidian; no permanent
documentation agent is needed.

## Budget and stopping

The lead owns combined allowance and reads Fuel Guard for the actual current
chat. Helpers inherit assignment stop conditions; never guess a session, start
a daemon, grant credits or continue after a stop. Avoid idle teams/busy polling.

Retain the sponsor's five-hour operating rule, with the latest ordinary
stopping margin of 5% remaining unless changed. A credit exception must name its
task, appear in that task/run record and close at completion. November27's
structure-setup exception does not authorize extra UE runtime implementation.

At a threshold/blocker/user stop, issue no new assignments; interrupt/drain
helpers, record partial patches and owned resources/processes, and create the
usual handoff. Do not abruptly unload hooks or abandon recovery. Resume
already-authorized work only under the sponsor's current continuation request.

## Current application

For UE multi-ship, an interface specialist can examine cohort lifecycle while
the lead owns final-output provenance. Delegate UE edits only with distinct
files and stable build inputs; use an independent integrated review later.
This example does not start an assignment or resume paused rendering work.
