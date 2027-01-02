# Where the ship and interface commands separate

2 January 2027 · [CONTACT-003](2027-01-02-exclusive-encounter.md), offline rehearsal of OpenSpec 3.2b.1. [Delivery timing](2027-01-02-exclusive-delivery.md).

**Keep the source-side classification.** The recording does not justify intercepting the entire world traversal, moving to another translation provider or treating the last ship as the start of the interface. Within this recording, the hardware submissions kept the categories below apart. Some effects appeared between ships, some after them. SFC still needs the original traversal and state changes. A late drain can belong to a previous producer.

## What the recording establishes

[The rehearsal](../../tools/ue_wrapper/exclusive/world_split.py) checks each source interval against the closed native, scene and translated records. It uses the recorded list bit, scene and original submission ordinal to distinguish a model list from an immediate primitive even if both have the same number. It checks the producer preceded the accepted range, the element offset and count at the actual device call, topology and effective binding. It then compares the same element stream at the independently fitted translated packet boundaries. Only the 4,875 tactical intervals enter this comparison.

| Recorded group | Accepted ranges | Native calls | Fitted translated draws | Scenes |
|---|---:|---:|---:|---:|
| Primary, linked | 720,191 | 720,191 | 487,032 | 4,629 |
| Primary, missing the native link | 100,169 | 100,169 | 63,236 | 643 |
| Alternate projection | 11,800 | 11,800 | 11,804 | 4,875 |
| Other model lists | 10,426 | 10,426 | 10,499 | 1,454 |
| Grid | 250,673 | 250,673 | 4,999 | 4,875 |
| Shields | 20,242 | 3,353 | 1,598 | 1,170 |
| Drone effect | 901 | 901 | 901 | 901 |
| Pause | 197 | 197 | 197 | 197 |
| Other point submissions | 14,623 | 14,623 | 10,224 | 4,875 |
| Other lines | 720 | 720 | 60 | 60 |
| Other quads | 45,798 | 26,148 | 24,121 | 4,875 |

Of 1,139,201 native tactical requests and 614,671 matched translated draws, none mixed these **groups**. This does not mean each draw belongs to one owner. The groups can hide more than one object, purpose or material. The reader rejects incomplete spans, missing producers, changed topology or applied state, and work shifted into an adjacent scene. A control with a Pause command surrounded by two ranges of the same class detects the mixed draw.

The complete recording separately has 4,878 unmatched leading draws, 116 preparations, 11,274 conversion draws and seven draws outside the matched route. Preserve them. Keep the full CPU path, including the 166,078 guarded surface events, cursor-free frames and shutdown. Nothing in this experiment changes any draw, proves actual GPU execution or grants permission to suppress work.

## Where a simple split fails

All 14,623 unidentified point ranges were before the first primary. The 720 lines were between the first and last primary ranges in 60 frames. There was one earlier unidentified quad range in every scene (handle 44 in this run) and 40,923 later quad ranges. Those later ranges used six observed handles including zero. Fog, weapons, interface marks and other producers can share shapes and handles. A number from this recording is not a portable role.

Of the 20,242 shield ranges, 8,949 were between primary ranges and 11,293 afterwards. Every drone effect followed the last primary range, as did all Pause draws. Unconditionally retaining the tail would therefore retain world effects. Replacing the tail would discard Pause. The earlier [placement review](2027-01-02-exclusive-encounter.md#local-placement-and-missing-letters) accounts for the observed sky, mines, missiles and waypoint models and explains the missing links. It cannot supply a missing native attachment.

## What needs different evidence

The private source recorder reduced unrecognized immediate origins to zero and did not preserve their projected vertices. That loses the distinction between callers, even though type, order and texture changes survived. A further pass through this exact file cannot recover those coordinates or prove a material. The smallest useful next observation should stay on the existing call sites. Collect local origin labels separately from accepted roles, actual direct vertices on a bounded selection of verified tactical views, and the current ship cue when an earlier object prevents a link. Keep the native issues and do not send projected UI or identifiers to MCP. Never silently treat missed contributions as empty.

Run `& $py -I -B tools/ue_wrapper/exclusive/world_split.py` on the original local archive. No executable launch or active profile is required. The source and order checks apply to this recording only. [Experimental status](../../openspec/changes/evaluate-exclusive-ue-tactical-rendering/tasks.md) remains partial for A and inconclusive for B.

## One combined effect check

The [new opt-in mode](../../tools/ue_wrapper/exclusive/observe_contact.py) uses the same copied OP client, original rendering and observation sites. The launcher defaults are unchanged. No new game run has yet used this option.

Run from Command Prompt, including from System32.

```bat
"C:\Project\SFC Modernization\SFC-Modernize Engine\tools\ue_wrapper\exclusive\check_contact.cmd" --effects --execute
```

Play one short local skirmish. Exchange phaser and heavy weapon fire. If convenient, launch a drone or drop a mine and let a ship break apart. Exit normally. There is no need to repeat the earlier camera, second battle or panel checks. This is still the native SFC display. The observer also supplies the offline MCP reader, with no live input or registration.

The [new source journal](../../tools/ue_wrapper/exclusive/contact_trace.py) is v75, CONTACT-004. It checks 67 candidate primitive call instructions against the pinned client when building. The [origin table](../../tools/ue_wrapper/exclusive/contact_origins.py) distinguishes three reviewed entries from 64 atlas leads. It preserves four existing tags. All other recognized callers receive small separate labels. An unknown caller stays zero in the origin record and appears under label 200 in sampled geometry. A unit such as `tFx_Phaser` is a lead. Confirm the actual draws and state before assigning a material.

The [collector](../../tools/ue_wrapper/exclusive/contact_world.h) keeps projected positions and diffuse colour for points and lines. Indexed triangles also retain index order, reciprocal W and UV. The [reader](../../tools/ue_wrapper/exclusive/world_commands.py) distinguishes ranges, device requests, return results and completed samples. If the effective binding does not agree with the current serial, handle and tracked slot, its identity remains unavailable. A null texture is distinct from an unknown one. Birth and attempted upload do not certify image bytes. Mixed origins never receive one guessed label. The checked local cue can admit ink and effects after a mine or waypoint interrupted a native link. It cannot create an owner, clear an issue or authorize omission.

**Bounds.** The existing 4,875 tactical scenes peak at 3,047 direct vertices or indexed elements, 80 direct device requests and 153 glyph records per scene. The 96 largest combined views would add at most 297,887 sample records if all included every direct contribution, pen and one start, before separate local cues. This is a replay estimate. The actual sampling schedule cannot be inferred from missing caller labels. The x86 fixture fills all 80 routine, eight first-effect and eight follow-up slots, reaches 4,096 vertices and 1,024 pens in one view, checks the next two operations stop with one overflow marker per stream, and rejects mixed and invalid inputs. Existing archive limits still apply.

**Offline proof.** Receipt `a0172aa1a0e6351afde122e2cc982776b4932a054ee9d05d7373efe97ae4e6f7` under `artifacts/ue-exclusive/operations/source/contact-004/receipts/`. The x86 callback exercised grid, shield, a candidate phaser call and an unmatched caller, 20 vertices, 12 sampled letters and six destination rejections. The old world control retained its two original draws and eight vertices. The hidden hardware control matched 18,432 pixel checks. The closed CONTACT-003 replay again passed both independent joins, with all 4,875 MCP views, 78 samples and 6,125 letters. No old recording was relabelled as v75. The API results do not prove visible pixels.

**After exit.** Run `& $py -B tools/ue_wrapper/exclusive/review_contact.py <closed-run-name>`. Check the qualified receipt, restoration, losses, native issues, per-caller ranges and device outcomes, binding gaps, local cues, mixed batches, translated fit and the closed MCP report. Use the new record's own poses and asset lifetimes for the next UE replay. Keep unknown work intact. No sampling data, glyph keys or UI contents enter the MCP catalog.

The 295 exclusive rendering tests and 85 MCP tests passed. Read-only preflight succeeded from System32 for `--effects`, `--world`, `--text`, default two missions and the ordinary untimed calibration launcher with recording off. No desktop interaction or gameplay occurred during this verification. [Separate Hydran damage replay](2027-01-02-exclusive-delivery.md#recorded-repair-with-a-controlled-camera).
