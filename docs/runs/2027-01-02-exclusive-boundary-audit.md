# Where SFC and UE should divide the frame

January 2, 2027 UTC · Engineering assessment for [exclusive rendering, 3.1d.3e](../../openspec/changes/evaluate-exclusive-ue-tactical-rendering/tasks.md) · [Previous observer results](2027-01-02-exclusive-source-observer.md)

**Recommendation for review. Keep the exclusive UE experiment. Use the game’s view interface to explain the work, and decide whether a draw can be omitted only where every part of that draw and its side effects are accounted for.** There is no single safe switch between the world and the interface. A ship can trigger a texture conversion, share a later draw with another producer, or contribute pixels that native text will read.

The practical split is one traversal in SFC, one current scene in UE and a preserved SFC interface. Keep selection, simulation, resource preparation and native interface work running once. For now, keep *all* native drawing too. The atlas materially improves our **observation** strategy. It does not qualify a replacement renderer or change the plan. No code, settings, OpenSpec tasks, game files or research sources were changed in this review.

## Three findings that change the next test

| Finding | Evidence | Engineering consequence |
| --- | --- | --- |
| A stable device can outlive the image under it. | The [native observer](../../tools/ue_wrapper/exclusive/native_observation.h) calls its framework pointer `surface`. Pinned class layout, back-buffer access and recovery code place the front and back wrappers elsewhere. The Phase 2 dependency map agrees. | Keep the coarse device epoch. Give the image, its attachment and each physical mapping their own identities. Prior stability results still apply to the framework. They cannot establish image continuity. This finding alone does not diagnose a past flicker. |
| An owner can appear in several places within one scene. | Two saved fleets produced **741,496** extra eligible primary calls for an already seen owner, role and revision. Every repeat had a different transform. Up to four placements shared that key. | Carry the existing scene and submission ordinal through clipping and batching. Test whether the existing ordered list boundaries recover every placement before adding fields. Four is an observation, never a cap. |
| We already know the tactical camera early. | Across six runs, scene entry matched the first primary draw in **38,709 of 38,709** eligible intervals. The last in-scene camera request matched in only **8,963**. All 29,746 differences were projection-only. | Prepare camera-dependent work at scene entry. Validate effective view, projection and viewport again at consumption. A camera setter combines proposed view with the then-current projection and viewport. These differences do not show a bad installed camera. |

## What to keep, narrow or defer

| Option | Strength | Limitation and disposition |
| --- | --- | --- |
| Existing model and scene recorder | Knows identities, placements, damage, fragment lifetimes, modes and camera before batching. | Keep it. Entry alone cannot distinguish a skipped, clipped, rejected or delayed submission. |
| **View, accepted geometry and device results together** | Links the caller’s intent to post-clip work, pending ranges, state and individual device outcomes. Separates preparation from world colour and depth. | **Preferred proof.** Follow immediate work too. Preserve mixed and unknown draws. Use independent translated and hardware evidence to check the chain. |
| Replace the whole view, or skip the world traversal | Could avoid native rasterization earlier. | Defer. SFC also reads fields directly, borrows memory, updates targeting, changes effect state and calls back into the application. A replacement would inherit all those contracts. |
| Translated graphics stream alone | Sees offscreen work and actual target transitions. Useful independent control. | Keep as a witness. Translation can combine and split submissions. Correct counts and identical call descriptions can conceal the wrong triangles. |
| [Pairing 5.1](../../openspec/changes/evaluate-ue-engine-pairing/tasks.md) and [DxWrapper](../../openspec/changes/evaluate-dxwrapper-dual-frame/tasks.md) | Pairing preserves a current native image for comparison and recovery. A translator we control could expose hidden preparation, state or submission limits. | Preserve both. Use a targeted translator proof early if the existing path cannot retain a required side effect or report it. Keep the mandatory compatibility review in milestone 6 regardless of the exclusive result. |

**A critical ordering constraint.** A source call that appears to draw only a ship may cause a first-use conversion inside the translator. First establish that preparation happens independently. If the two are coupled, retain the call and test separation after the conversion, or prove an equivalent preparation path offline. An earlier cutoff could discard textures needed later in the same frame or in a later frame. Once native work has actually been omitted, a pristine same-frame native fallback cannot be assumed. Keep the established recovery checks. Never rerun simulation or substitute an old ship pose.

## What the observer needs to distinguish

### 1. Submission, batching and identity

The game borrows vertex, material and face storage. Capture the effective values or an immutable revision while valid. A branch that skips a graphics call can still reach the same continuation as a successful call. A two-pass list can report the second result after a failed first pass. A fully clipped list can return true. Counters can advance before the backend accepts anything.

Track the actual call, each pass, accepted range, drain, device request and result separately. A material switch, primitive change or arrival at the 72-triangle boundary can drain an earlier producer. Some drains are inline. A line can drain a queue and then issue its own draw. Points may queue or clip. A scalar primitive forwarded to a vector routine is one input. Software can write directly to memory at the equivalent position. Keep receiver identity with every observation.

- [Link](../../tools/ue_wrapper/exclusive/source_link.h) retains scene and ordinal. [Call pairing](../../tools/ue_wrapper/exclusive/source_calls.h) narrows the key to owner, role and revision. [Range accounting](../../tools/ue_wrapper/exclusive/source_ranges.h) can merge adjacent parts with equal pass, material pair and winding. List start, selection lengths and end offsets can still disambiguate them. This is a risk to test, **no observed live mismerge**.
- Reuse [instance tracking](../../src/transport/passive_instances.h). Make the [matching token](../../tools/ue_wrapper/exclusive/source_match.h) identify one accepted span of one placement, including piece birth, pass, effective state and target generation. Require identical results for split and merged output, including deliberate identical poses from different calls. Reject ambiguous attribution.
- The [current intake](../../tools/ue_wrapper/exclusive/source_intake.h) expects a list and selector for a fan. Its underlying tracker has direct and point paths. Cover immediate geometry, lines, points, other lists and alternate views explicitly. Keep unknowns intact. In WORK-001, **20,687 of 51,430** unexplained main draws were non-indexed. They deserve a separate test. Their shape alone cannot identify the UI.

### 2. State and texture lifetime

Capture a compact revision of effective state when work is accepted and when it drains. Keep view, projection, model-relative lights, viewport, depth attachment, test, comparison, writes, blend, alpha, winding, texture stages and sampling distinct. Record requested, cached and device-applied values separately on a divergence. Cull, shade and global blend setters can return the previous value. Begin-primitive can inherit a texture and colour set earlier. The pause and tactical point routes make useful opposite controls.

One revealing sequence starts with depth testing and writing on. Turn off just writes, then request both on. The combined setter can see testing already enabled and leave writes off. Changing comparison to always also leaves writes alone. Verify these transitions at the next actual draw. State equality in the current range tracker covers device, target and epoch only.

A logical handle can acquire new backing. An upload may return true after a failed source lock. Binding caches can advance before the device accepts the request. Track allocation, successful content revision, region and previous contents, format and key conversion, actual stage binding, subsequent consumption, loss, restore and retirement. Keep the prior backing alive for pending consumers. A translated slot number alone cannot identify a native material or prove that a shader sampled it.

### 3. Callbacks and CPU access

On hardware the application begin callback can run before device begin fails. In the other direction, entering manager end still precedes the final drain. Successful device end can invoke the application on the back surface **inside** the manager call. Waiting for the manager to return can miss interface work. A failed end can follow a successful drain. A later presentation request, accepted device operation and delivered image are three distinct observations. On software a callback can precede a failed lock, and end can call back while a lock is held. Do not transfer the hardware assumptions to software.

**An application tick, a scene and a display need separate counts.** The application can dispatch even after a skipped or failed begin. It checks the gate again before end and can reach presentation after an end failure. The front-surface post-hook can run after a failed display request. A device retry can occur without a second producer call. A queue reset can occur without drawing. Check the child results and avoid counting retries as new placements. All six scene summaries reported zero abandoned, orphaned or dropped records. That checks observer pairing only. It cannot see a tick that called neither boundary.

There is also an optional built-in screenshot path. Static evidence puts its copy after a successful paint and unlock, before presentation and before leaving the mouse guard. A worker can use the copy later. Test copy ownership and shutdown independently. A saved SFC screenshot could differ from the final paired image. The recordings do not establish use of this path or a connection to the unmatched buffer events.

Keep the [existing mapping and pitch checks](../../tools/ue_wrapper/exclusive/source_surface.h). Add evidence of which image each operation touched. Track mouse exclusion, logical lock nesting and physical mapping independently. The mouse guard and lock calls use matching displacements on different objects. Pair them by receiver and actual outcome. Check reentry, clipped exits and both surfaces after a copy, including reacquisition at a different pitch. A timer may use another thread. The [current journal](../../tools/ue_wrapper/exclusive/source_channel.h) correctly rejects unexpected producers. Establish thread and ordering evidence before considering another bounded channel.

The translator’s two packed planes are distinct from SFC’s front and back surfaces. Identify all four roles rather than assuming a correspondence. Keep the original clip, source revisions, pixel format, key, pattern phase, cursor save/restore and order. Native text reads its destination and rounds source and destination terms separately. Even an unchanged output word can hide a write. A [64 × 48 recipe](../../tools/ue_wrapper/exclusive/source_records.py) tests transport and replay. It cannot describe arbitrary game text. The [recovered glyph tests](2027-01-02-exclusive-source-observer.md) exercise the actual blending rule separately.

The correctness boundary is the **first operation that depends on the selected image**. Make the correct destination available then, or record the interface operations and replay them with the same inputs and order on a private copy of the selected image. Prove that any reads affecting gameplay still see the right values. Preserve grid, shield display, world hits, pause, targeting rectangles and next-update selection independently. Retain native handling where this is unproven.

## Measurements from existing evidence

### Camera and timing

Reopened six January 1 scene streams, checked their recorded SHA-256 values, and decoded 50,399 outer records with the [existing reader](../../tools/ue_wrapper/exclusive/observation.py). Required a frame association, no reported faults and valid end and first-primary samples. Compared all view, projection and viewport values exactly. Entry and end each matched every eligible first primary. The first in-scene setter matched none. The 373 other qualifying intervals with no primary had stable entry and end cameras, but no ship reference to compare. They do not qualify moving empty-space rendering.

For the five streams with [draw journals](../../tools/ue_wrapper/exclusive/draw_visibility.py), checked the journal and [layer records](../../tools/ue_wrapper/pairing/layer_survey.py) against saved hashes. Matched process, thread, clock and unique enclosing display interval, with a valid ordered packet and outer end before the first resolve. All 33,094 eligible intervals joined once. These are elapsed CPU timestamps in milliseconds, rounded per-run medians. A resolve is the translator converting the scene for later use. The read is the recorded staging-map milestone.

| Run by UTC start | Primary intervals | Last setter matches | Entry to resolve | Last primary call to resolve | End entry to resolve | Resolve to read |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 03:04:04 | 5,615 | 4,565 | — | — | — | — |
| 03:57:59 | 8,080 | 1,961 | 1.347 | 0.841 | 0.027 | 11.931 |
| 05:03:25 fleet | 8,268 | 900 | 4.871 | 0.634 | 0.031 | 5.966 |
| 05:49:51 fleet | 8,695 | 583 | 7.757 | 0.717 | 0.032 | 4.061 |
| 06:23:30 turnover | 3,263 | 445 | 1.292 | 0.756 | 0.030 | 12.018 |
| 18:14:15 WORK-001 | 4,788 | 509 | 1.520 | 0.932 | 0.026 | 12.062 |

The last primary timestamp is a wrapper observation. It can precede acceptance, other effects and device submission. The resolve-to-read interval includes synchronization. **None of these intervals is proven spare GPU time.** Stage known transforms and resident resources early. Add accepted changes in sequence. Do not wait for UE while SFC holds a UI lock. Measure CPU submission, GPU completion and first destination use separately.

For placement counts, discard flagged primary entries, missing revisions and invalid transforms. Within each scene use owner, role and revision, then compare full transforms. The fleets yielded 351,093 repeats among 570,444 eligible entries and 390,403 among 815,533 respectively. Each repeat immediately followed the same key and had a distinct transform. The three smaller journals had zero. These counts describe primary wrapper observations. Visibility, device success and the stricter frame publication checks each need additional evidence.

### Work and texture accounting

- [WORK-001](2027-01-01-exclusive-operations.md#first-native-work-recording) contains 5,352 display markers and 642,863 translated draw attempts. Of 632,046 main draws, 611,359 were indexed and 128,960 exceeded one native 216-index batch. The [prior correlation](2027-01-01-exclusive-surface-routes.md) describes 580,616 likely ranges. It certifies zero complete in-game ownership chains.
- Reconciled **116 of 116** preparation targets to the saved report, including input upload, dimensions, first and last bindings, count and retirement. Each next draw bound the prepared target. Of those, 114 crossed display intervals. The other two still have consumers. Keep all 116 and all potential inputs until actual use is proven. Four targets account for **24,014 of 24,711** bindings among the 13 unresolved producer hypotheses. Investigate those four first. Never hardcode run-local IDs.
- [The diagnostic survey](../../tools/ue_wrapper/exclusive/operation_survey.h) queries all 128 pixel-shader slots at each draw. That is 82,286,464 slot inspections, one bulk query per draw. Only 30,337 groups of six changed above slot one. Conversely the first pair changed 607,230 times, including first observation. Compare a state mirror updated on mutation with the full query control. Invalidate on implicit unbinding, aliasing, restore, unknown context changes and loss. Do not remove high slots. Savings are unmeasured.
- Prior isolated tests added 0.082 ms median wall time for compact labels and 20.602 ms for full translated geometry copies at 1,250 calls. Those figures do not measure the proposed live observer. Keep complete, short correctness checks separate from timing. Recalculate worst-case storage with state churn, UI operations and retirement before staging.
- The atlas references the same WORK-001 data. Its matching records cross-check the interpretation of that one recording. Two terminal buffer unmaps still prevent acceptance. Late destruction in another fixture, a plausible clipped exit or a balanced subtotal before the last display does not clear the tail.

## Priorities for a decision

1. **P0 · Prove the identity chain offline.** Keep game ownership and device epochs. Add proof of placement, state and real storage generations. Test consecutive transforms, intentionally identical placements, fragment reuse, a stable framework with a changed back surface, stale mappings, loss, restore and failed reacquisition. Each must remain distinct or be explicitly rejected.
2. **P0 · Close the gaps in event coverage.** Pair actual calls and returns across every pass, direct work, drains and device outcomes. Include failed first pass followed by success, clipped success, counter advance with rejection, cached bind failure, nested UI and cursor guards. Capture through final retirement. Require independent colour, depth, ordered range and execution evidence. Keep every uncertain operation native.
3. **P1 · Prove that preparation and UI survive the split.** Start with the high-use unknown textures and a first-use draw that also triggers preparation. Use different destination colours under identical text, hidden or overlapping geometry, a retained panel and a cursor over an edge icon. Check the next selection tick. Correct aggregate GPU counts alone already admitted a wrong selection in the [hardware control](2027-01-01-exclusive-surface-routes.md).
4. **P1 · Measure the narrow observer.** Compare full and compact controls for identical decisions and complete resource lifetimes. Time them separately from earlier scene preparation. Preserve the calibrated UE baseline, 200% Adaptive, 8× Geometry AA, 16× filtering and the 50 ms first-second / 33.33 ms steady deadlines. No proposed speedup is credited yet.
5. **P2 · Qualify one combined passive test only after the missing data can be recorded.** Include zoom, UI changes, pause, formation placements, targeting, mission turnover and the existing MCP reader. Verify staging, bounds, recovery and both preflights before requesting play. Keep 3.1d.3e, 3.2b, 3.3b, 4.1 and 4.2 open. Repeating the unchanged launcher cannot settle them.

## Specific follow-up for decomp research

| Priority | Requested evidence from the pinned builds | Why it affects the decision |
| --- | --- | --- |
| P0 | Trace concrete front/back assignments and aliases through successful and failed flip, copy, restore, reset, reentry and final release. Pair mouse and image guards on every exit, including clipped sprites. Which CPU reads reach game logic, and who releases the copy if screenshot worker creation fails? | Decides when storage is safe to reuse, which writes can be replayed and where a private UI target would be too late. |
| P0 | Locate final readers of borrowed arrays, every direct primitive entry and drain, and state fields copied at acceptance versus read at flush. Confirm the actual receivers behind sphere, fragment, grid, shield, drone and pause leads. | Decides whether existing ordered offsets suffice and what else must be recorded. A source name alone does not prove a dispatch. |
| P0 | Map successful versus skipped uploads and binds, pending-flag clearing, old contents after failure and logical handle reuse. Identify which producers can share a texture and when a first-use conversion is triggered upstream. | Narrows the 13 producer hypotheses. Only translation-side observation can prove the downstream conversion and consumer. |
| P1 | Identify every writer of the two application and presentation gates. Can either change across dispatch, and who balances an outstanding scene or lock if end is skipped? | Defines which missing boundaries are legitimate and which indicate dropped evidence. |
| P1 | Follow camera and projection installation into the HUD, model-relative lighting, targeting and next mouse update. Distinguish temporary effect cameras from tactical state and trace changed application setup through its actual consumers. | Defines when early state must be invalidated, including no-primary frames and a second mission. |
| P2 | Trace unresolved entries only when reachable from active setup, presentation, recovery or observed unknown work. Distinguish direct field reads, alternate receivers and genuinely missing contracts. | Avoids blocking a passive hardware proof on unrelated software, statistics and enumeration getters. |

For each lead request receiver, caller and callee, build comparison, conditions, read/write lifetime, failure branches, confidence and a proposed runtime discriminator. Leave timing, actual branch frequency, driver-visible bindings and displayed output to the independent runtime checks.

## Scope and confidence

Reviewed the January 2 atlas snapshot including the dependency and execution tables. Reconciled 5,082 records and 17,026 links, both client hashes and the pinned reconstruction. Independently compared the 1,780 sized routine ranges in the supplied binaries. Of 1,789 total, 1,762 are identical, 18 differ and nine are unsized. All 201 view table entries match their indexed destinations in both clients. All 200 sized view positions have matching code across clients. The separate reference-source scores are 196 exact, four partial and one unsized. Changed setup and game inputs still matter.

Of 101 hardware and 100 software positions, 73 and 68 respectively have documented static callers. The 186 distinct instructions in 57 routines do not establish exhaustive coverage or live execution. Field evidence for 45 of the 60 open positions does not close those callers. Of 764 direct transfers in the broader 780-position index, only three name one or more of these view positions as possible destinations. That bounded scan cannot exclude aliases or computed calls. The 21 dependency records and 134 site checks also identify three changed setup calls. Separately, the execution review labels 211 site records at 197 distinct addresses across 27 execution steps and seven application modes. The changed intro path has three distinct sites of its own and jumps past one decoded settings call. Even valid decoded instructions can be unreachable on a selected path. These records describe static paths. They do not establish that all 14 mode and backend combinations ran.

Evidence classes used here are binary comparison, static interpretation, saved native observations, prior controlled tests and proposed experiments. No new game, GPU or desktop test ran. The companion local cross-reference links individual atlas records and private run identifiers. Private references, captures and binaries stay outside version control.
