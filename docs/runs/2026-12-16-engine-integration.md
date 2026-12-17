# Engine and inspector integration — December 16

The engine checkpoint d094ad3 joins the published artwork and inspector through
eaec94c. The sponsor accepted the [FCA layout and breakup](2026-12-16-codex-progressive-release.md#fca-gameplay-follow-up-december-16)
and saw [hull light flicker](2026-12-16-codex-break-illumination.md) in game.
Visibility duration remains a tuning preference. This is a development milestone.

## Combined checkout

The inspector shader generator expected the earlier material graph and image
cache key. Updated the staging substitutions to extend only the base SourceLit
graph and reuse independent hull and damage emission. The profile regression
now checks that saved layout choices are replaced in memory by the shared defaults.
An isolated staging test exercises the source substitutions.

- 86 focused engine tests and 32 inspector tests passed. Strict OpenSpec
  validation passed for projection, library, flicker and inspector atlas changes.
- Rebuilt the inspector from combined sources with UE 5.8.4. The material
  commandlet reported zero errors and four warnings. The installed standalone
  inspector and saved profiles were left alone.
- Four offscreen 1280 × 960 FCA renders used one camera, the breakup profile
  and the 32-site Progressive-01 selection. Relative to pristine, light, medium
  and heavy changed 1,690, 7,347 and 22,129 pixels by over ten codes in at least
  one RGB channel. Local evidence is in artifacts/ue-foundation/engine-merge-1216.
  No new game run or matched damaged gameplay frame comparison.

## Remaining qualification

Keep the changes open in OpenSpec. Library 5.2–5.5 still cover owner variants,
late arrivals and restart, comparative timing, package isolation and broader
gameplay including replaced models. The earlier roster pass used Pilot-02.
The current runtime selects variant zero. Flicker still needs multi-parent,
pause, survivor, late binding and teardown evidence. Older projection trials
do not establish support for all hulls. Scuffs and manual editing are separate.
