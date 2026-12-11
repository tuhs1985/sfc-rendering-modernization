# Local investigation artifacts

Place generated captures, extracted intermediates, dumps, disassembler projects,
and tool output here. The contents are ignored by Git; only this policy file is
tracked. Do not copy proprietary game assets or archival originals into the
controlled source tree.


## User-owned UE appearance profiles

`ue-foundation/appearance/profiles/` contains user-saved tuning profiles. Preserve
these during evidence cleanup; they are settings, not disposable capture output.
The profile control schema/defaults live in application source. Per-run immutable
snapshots are evidence; retaining them does not replace the user's saved profiles.
