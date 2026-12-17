# Damage density system review — December12

Sponsor redirects current work to damage density, explicitly asks Astra to
identify why the implementation resists that goal. Retain current settings and
scar size. Destruction readiness is secondary, not this increment's priority.

Assignment: one GPT-6.3 Astra Medium independent architectural/algorithm review,
explicit sponsor exception to standing Sol-only role brief. Actual checkout
C:/Project/SFC-Modernize Engine, branch codex/damage-texture-followup, base30e40c0,
extensive existing dirty source/docs/assets/tests preserved. Read UE specialist
role brief. Exclusive writable paths: NONE. Read-only saved-data CPU experiments
allowed; return measurements through chat, lead records results. No GPU/game,
build, source/profile edits, Git, nested agents or external messages. Lead owns
continuity/plan/accounting. Shared Dec12baseline99stop84; latest98available,
shareddecline1point, not attributable task cost. Attach timeout; existing daemon
state remains available, no duplicate daemon. Need actual bottlenecks, constraints
and smallest coherent recommendation; do not just increase arbitrary multipliers.

## Astra Medium review: measured constraints
One explicitly requested GPT-6.3 Astra Medium reviewed production read-only and
ran bounded in-memory CPU sweeps. Lead independently confirmed the legacy5.7%
constant, low alpha-weighted coverage and baseline-relative stop condition.
No GPU or live gameplay qualification, writes by helper, runtime or profile edits.

Same saved Y30, scar scale1.25, actual source footprint and standard-heavy image.
Coverage estimates below use96area samples per triangle; useful for this sweep,
not substitutes for the prior16384sample independent acceptance measurements.

| Model / requested density |1.5|2|3|4|
| --- | ---: | ---: | ---: | ---: |
| FCA approximate painted fraction |8.80%|10.23%|11.17%|11.17%|
| FCA marks |23|26|28|28|
| FCA preparation seconds |1.27|3.84|5.09|6.41|
| HCA approximate painted fraction |9.48%|10.23%|10.23%|10.23%|
| HCA marks |13|14|14|14|
| HCA preparation seconds |.16|1.10|1.59|1.98|

All cases have zero sampled standard-heavy painted-edge disagreements. This is an
algorithm plateau, not proof of maximum physically possible damage coverage.
Footprint-loading/import cost excluded from layout times; no first-model timings.

### Why density and size resist the desired result
1. Historical target is sparse and relative: TARGET_FRACTION=.057 in
   damage_surface.py:29–30 deliberately held an earlier comparison fixed.
   _adjust:504–510 targets baseline paint×density. Growing existing scars1.25
   produces1.5625area, already exceeding1.5; lines591–610 add no new marks.
   This honors the latest explicit area definition but makes modest density
   adjustments visually inert while size growth has already met that area.
2. Whole-face ownership over-reserves space: _shape_fit:423 rejects any kept face
   already assigned. Each face has one interpolated atlas location/region in
   DamageProjectionMaterial.h:52–65. At1.5 FCA reserves~30350m²(40%hull) to paint
   ~6680(8.8%); HCA~33608(56%) to paint~5691(9.5%). Some transparent surround is
   required; these differences are not all reclaimable. Layering alone cannot
   solve folds on HCA.
3. Search is narrow and greedy: retain existing intents first, fixed centroid
   origins and projected orientation, with relocated originals only if growth
   fails. New marks try three motifs at one median-derived area; no in-face
   offsets, rotation sweep or continuous placement/refitting. Settings preservation
   does not require retaining prior scar positions; this anchor policy is ours.
4. Minimum new-mark mass rejects otherwise useful fill: _adjust:591–606 uses
   median baseline mass×size². A process-only diagnostic lowering ADDITION mass
   to.75² of that value at density2 preserves all grown originals and permits FCA
   +8new instead of+3 (~10.98%paint), HCA+6instead of+1 (~12.03%). This is evidence
   the policy matters, not an approved change to scar size or guaranteed art.
5. Fold/stretch/boundary/ambiguity guards have real purposes. At density4 FCA
   rejects487overlap,267fold,155boundary,138stretch,14ambiguous from1089trials;
   HCA652fold,134stretch,101overlap from901. Removing those guards can reintroduce
   broken, stretched or cut artwork. More repetitions consume time without better
   packing. Initial hull admission remains independent, but optional map readiness
   and CPU contention can get worse.

## Recommended next design, not implemented
First replace the baseline-locked greedy placement policy with a bounded joint
packing comparison: preserve numeric settings and desired large-scar scale, allow
positions/orientations to change, target painted area/distribution, try alternate
positions/rotations before shrinkage. Report requested/achieved hull paint and
per-region distribution rather than a single legacy multiplier/proxy. Test saved
FCA and HCA with fixed physical scar sizes and a time budget. Do not silently
reinterpret saved density semantics or turn this into shader/transport redesign.
A second modest fill-size tier is a distinct option only if sponsor accepts the
appearance; it should complement rather than replace the desired large scars.

If whole-face reservation still dominates after improved packing, separately
compare a layered/baked damage representation that allows multiple scars on one
triangle. That is a larger change and must preserve hull continuity and shared
colour/emission/roughness masks. No need to adopt it before the smaller policy
comparison. Use existing alpha sources and adapter-only coordinates. Keep genuine
fold/state/identity protections and the initial-load separation.

Sponsor priority is DAMAGE DENSITY, not destruction handover. Keep that known
handover recorded, but do not make it the next implementation focus. No density
or size tuning was changed by this review; current profile hash remains
093d31d885568888f94e09f3267c7b76421f0d5645166931db413fe6302a4361.

Astra's first proposed bounded option was a separate post-growth coverage target
plus a75%-linear secondary size tier for additions, supported by the in-memory
experiment. Lead recommends joint placement/rotation comparison FIRST because
sponsor repeatedly requested larger scars and rejected a field of small marks.
These are distinct design options, not an assertion the joint planner is already
proven superior. A post-growth target must be explicit, not silently remap the
saved baseline-relative multiplier. Actual feasibility remains a prototype gate.
