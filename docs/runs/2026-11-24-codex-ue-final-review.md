# UE checkpoint final review and next proposal — November 24

Repository C:/Project/SFC-Modernize Engine, branch codex/ue-native-insertion,
HEAD/remote backup c9e85ca. Current runtime changes remain unstaged/uncommitted.
No commit, merge, archive, publication, new dependency or game copy.

## Final checkpoint review

One fresh-context, read-only reviewer inspected the working-tree checkpoint
against c9e85ca, including relevant untracked launch/qualification tools.
The review traced the controlling OpenSpec requirements, native capture and
suppression, source retirement/reactivation, separate export/native GPU leases,
source/asset/camera/target identities, launcher recovery, compatibility and the
removed source observation cutoff. It found no actionable Critical, Important
or Minor defects. This is a code-review result, not a new gameplay test or
proof that exceptional conditions can never fail.

Independent local checks confirm both packaged build receipts match current
UE plugin/header source and changed documentation links resolve. The review
did not repeat builds, traces, GPU qualification or successful sponsor gameplay.
The three-mission evidence and prior boundary tests remain the qualification.

Known limits remain: cold first-use readiness exceeds two seconds, separate
immediate live relaunch was not reported, raw UE export occupancy and controlled
hook unload were not measured, and only base-textured one-player replacement
is qualified. Preferred Texture Share is unsupported; its qualified fallback
remains the implemented mechanism. No broader scope is implied by review.

## Proposed next increment

[ue-multi-ship-insertion proposal](../../openspec/changes/ue-multi-ship-insertion/proposal.md),
[design](../../openspec/changes/ue-multi-ship-insertion/design.md),
[behavior](../../openspec/changes/ue-multi-ship-insertion/specs/ue-multi-ship-output/spec.md)
and [tasks](../../openspec/changes/ue-multi-ship-insertion/tasks.md) are prepared
and pass strict OpenSpec validation. All implementation tasks remain unchecked.

The recommended approach reuses one paired cohort capture, two-slot GPU
transfer and existing native cohort manifest/consumer. A compact UE-private,
versioned source-row membership set identifies the actual rendered subset;
the receiver derives full member identities independently from the sealed
source frame/catalogue. An unavailable newcomer stays native without delaying
ready ships. Begin additive, then enable member-qualified zero-offset
suppression after evidence passes. Existing player mode and Remix alpha stay
unchanged. No effects/UI replacement, lighting/material tuning or damage/break
feature parity is proposed.

Inspection basis: PrepareDiagnosticOwner currently narrows the existing retained
registry to one show-only component; export Packet v1 has no subset membership;
native_cohort v2 and the native receiver already support immutable membership
and frame-wide leases. This identifies a bounded missing relationship rather
than a need for per-ship output queues, new source hooks or a renderer rewrite.

Ruling: prepare the next behavior as an unapproved OpenSpec change rather than
silently enabling all-ship UE output. The approved one-player change explicitly
reserves broader coverage for a separate increment, and the proposal workflow
requires a subsequent apply request. The cost is a sponsor approval boundary;
the working runtime remains exactly the successful tested checkpoint.

Next needs sponsor approval to apply the concrete proposal. Do not invoke apply,
edit runtime code, branch/checkpoint or publish based only on this planning
record. Keep the current uncommitted checkpoint available for review.
