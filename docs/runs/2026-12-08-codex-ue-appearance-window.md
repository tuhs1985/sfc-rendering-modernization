# UE configure-and-launch implementation — December8

Approved by sponsor go after the controls audit. OpenSpec configure-ue-appearance
owns scope/tasks. Existing branch codex/ue-native-insertion at c96f892; dirty baseline
contains only audit docs plus private .codex-attachments and windows-memory-audit.md.
No Git commit/push/merge authorized. No original game/settings or Remix changes.

## Assignment ledger

One gpt-6.1-sol medium helper: complete independent Windows frontend outcome.
Exclusive writes: tools/ue_wrapper/appearance_window.cs,
build_appearance_window.ps1, start_appearance_session.cmd. Read contract:
src/rendering/ue/appearance-controls.json and UE specialist role brief. No edits
outside those files, no child agents/GPU/game/UE build/receipt/Git actions. Reserved
helper artifacts only artifacts/ue-foundation/appearance-window. Lead owns profiles,
UE material/capture, metadata, tests/docs and serialized shared builds/GPU.
GUI can progress independently of UE shader work; no duplicated implementation.
Shared allowance baseline65/stop50; latest65. No attribution of exact task cost.

## Implemented

New OpenSpec change configure-ue-appearance is separate from the completed16/16
ship increment. Shared57-field metadata, Python validator/atomic snapshot and
native parser agree on exact keys/types/ranges/version. New environment opt-in
SFC_UE_APPEARANCE_PROFILE becomes a unique GUI launch snapshot before UAC, then a
per-run backend snapshot and -SFCAppearance argument. Invalid values fail before
SFC launch. No-profile SourceService performs no profile-file I/O. Explicit CMD
arguments survive elevation; only the child receives environment overrides.

Native Windows Forms frontend has profiles, six tabs, sliders with useful travel
plus full numeric entry, type-dependent controls, descriptions, scoped reset and
Save & Launch. It fits short/720p working areas and wraps long help. Profiles are
user settings under appearance/profiles and protected from evidence cleanup;
launch-snapshots are owned working files removed on exit/failure. GUI edits during
a running child do not alter its frozen settings. No new GUI package/browser.
Helper gpt-6.1-sol medium completed only assigned files, with independent boundary/
layout self-tests; lead integrated. No measured per-agent savings/cost attributed.

Cooked SourceLit uses DefaultLit, sRGB primary textures and parameterized BaseColor,
Roughness/Specular/Metallic. Original geometry/UV/normals/images remain unchanged.
Manual key/fill Directional/Point/Spot/Rect actors use native units and the existing
basis UE=(-SFC.Z,SFC.X,SFC.Y); positive elevation raises the source above SFC world-Z.
Positions are SFC world coordinates, not hardpoints or source-follow bindings.
No active source-light/weapon integration, illumination-map fabrication or GI claim.

Colour capture opts into FinalColorLDR, fixed manual exposure, grading and proper
SDR encoding (TargetGamma2.2; the pinned engine notes its default2.2 means sRGB),
on the unchanged UNORM target to avoid a second hardware conversion. Reference
retains gamma1/raw source-colour behavior. Depth restores the previous capture
source rather than forcing HDR afterward. Owner capture saves/restores the entire
post-process state and remains a linear numeric float pass. AA/bloom/ambient AO/
DOF/lens effects/grain/vignette/GI/reflections are explicitly off for calibration.
No original game/settings, Remix appearance, native timing/queue or wire changes.

Rendering qualification pins semantic profile keys/types/ranges/defaults separately
from display-only labels/help/notes. A wording edit must not demand another GPU
campaign; a regression verifies that presentation leaves the fingerprint unchanged
while changed defaults invalidate it. This is a development qualification policy,
not another per-frame check.

## Verification

- Python profile tests began RED for missing implementation and snapshot/argument
  behavior; now strict values, duplicates, atomic replacement, snapshot isolation,
  no-profile/no-file-I/O and native metadata/semantic coherence pass.
- Frontend headless478assertions include actual cmd child/env/argument routing,
  spaced/ampersand paths, inferred runas configuration without prompting UAC,
  atomic profiles, useful slider spans and high-value preservation, snapshot
  isolation/failure cleanup and all field layouts at normal/short window sizes.
  Actual screenshots ready.png/ready-1..5.png live under appearance-window.
- UE native parser and SFC light-axis automation passes under NullRHI (one test,
  no warnings/errors). Source-derived direction assertions cover azimuth0/90 and
  elevation90. Final Shipping package rebuilt successfully; generated materials
  came from the pinned editor/content commandlet, no engine patch.
- Final compiled package GPU/native receipts are appearance-contract-20261208-*
  under native-insertion: player/additive/replacement and six-owner mixed FCA/NCL
  baseline, lit, all-dark, strongly graded and viewport-change paths each60commits,
  zero post-first misses/invalid/partial. Mixed baseline481suppressed; profile
  variants360each. All-dark confirms colour luminance is not ownership coverage;
  grading does not contaminate numeric depth/owner output.
- Actual image controls: appearance/pixels-ready/qualified.json records16rendered
  profiles: lights off, exposure, roughness, metallic, tint, grading, filtering,
  specular, shadows, source angle, bearing and Point/Spot/Rect. Local lights must
  actually illuminate, not simply produce a different black image. Specular cases
  use a controlled highlight from the captured camera reflected about SFC world-Z;
  the unhelpful initial light-away-from-highlight probe is retained, not waived.
- Original-colour reference-ready check passes, including about99.7percent within
  three pixel levels. This is separate from intentional lit appearance changes.

Intermediate compile failure C4456 (local Key shadowed an owner key) was fixed by
renaming the parameter variable; no runtime issue was concealed. Earlier gamma1
lit comparison outputs are intermediate diagnostics, not the accepted colour path.
Existing first-mode failures/old receipts remain evidence rather than active gates.

## Scope and sponsor checkout

Use [the window guide](../UE_APPEARANCE.md) and familiar F-CA skirmish. Default Lit
is a starting profile, not a calibrated SFC light conversion. Try key elevation/
intensity, Roughness/Specular and image controls; save/relaunch to apply. Reference
selects the old proof. First checkout retains90second tactical cue/285second workflow
ceiling and existing bounded recording, not an untimed release. No game was launched
by agents. Actual frontend UAC consent and in-game visual calibration are sponsor
checkout items. Weapon lights, illumination maps, Sky Light/environment, AA/mips/
supersampling and UE feature parity remain separate. Changes uncommitted/unmerged;
public Remix alpha untouched.

## Final launcher and housekeeping checkpoint

Final focused Python selection passes160tests (83UE,25asset,12scene,10native gate,
12startup,3runtime support,10session exit,5controller shutdown). The cohort receipt
fixture now includes the semantic appearance contract and rejects a stale one.
Native worker qualification passes in the desktop session; the sandbox-only mapping
failure is retained in final-component-check.log, not misreported as a runtime pass.
Three normal launcher preflights and the selected Lit cohort profile preflight pass.
OpenSpec strict validation passes. Sponsor gameplay remains pending.

Final preflight initially exceeded the existing decimal20GB reservation. Removed only
1188 byte-identical definition files from this task's superseded appearance native
campaigns (508.44MiB), after hashing against retained appearance-contract copies.
Reports, current qualification, source fixtures, user profiles and comparison images
remain. Inventory: artifacts/ue-foundation/native-insertion/appearance-redundant-definition-cleanup.json.
No evidence-budget or runtime policy was relaxed. Final renderer source was unchanged
by the receipt-fixture/doc/housekeeping corrections; GPU campaigns were not repeated.
