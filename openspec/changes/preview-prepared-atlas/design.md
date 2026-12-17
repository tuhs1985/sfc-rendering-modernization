## Context
The inspector supports a single projected stamp. The prepared library supplies triangle UVs, chart tags, stage offsets and packed surface channels.

## Goals / Non-Goals
Reuse the verified UE preview and camera. Exclude gameplay changes and authoring.

## Decisions
Read the selected binding through the trusted local development adapter. Reject original fallback and changed identity. Upload the packed lookup and three registered sheets once per live scene. Select pristine, light, medium or heavy with a sequenced material parameter. Preserve manual stamp UVs and the original camera channel. Fresh UE snapshots validate the session and extent. Restrict MCP saves to generated names in inspector storage.

## Risks / Trade-offs
A resident atlas trades GPU memory for faster switches. Check the displayed sequence and unchanged scene generation. Compare the three stages under locked camera and lights. Preserve prior binaries for rollback.
