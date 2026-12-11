# December10 — UE game-driven weapon lights

Sponsor parks emissive-flicker/highlight work with bloom and authorizes weapon
light wiring. Current calibration must stay intact. Existing ship-plan3.1–3.3,
not visible weapon-effect replacement or inferred shaped beams.
C:/Project/SFC-Modernize Engine,codex/ue-native-insertion,c96f892dirty baseline.
Reuse established source light bank and Remix activation/motion evidence. No
new native hook, wire relocation, scene-light takeover or discovery run planned.

## Implementation plan (existing OpenSpec authority)

- Native raw bank stays15MiB+384KiB/16960bytes/four4224bytecells,Frame4184bytes.
  Session/PID/frame exact stable reads, native gate/first-disabled prefix. Types1/5,
  slots2..63; preserve source positions/RGB/range and rawwords/opaque provenance.
  Bad/missing light data clears that contribution without rejecting geometry.
- Add backend-neutral Python/C++ readers and focused tests. Enable existing
  capture before copied-game hooks by initializing source/native-raw headers.
  No Remix material/configuration dependency in the new UE source reader.
- UE reads the companion bank at accepted source-frame receipt, one bank per
  scene, never per ship. Retained UPointLightComponents per native slot update
  position/color/activation; immediate native off, session/scene/stop retirement.
  Native64slot bank is SFC capacity, not a ship/model cap. No refresh throttle.
- Metric world position via existing PositionToUE; no camera-relative/source edit.
  Use native Point Light Nits/Source Radius/inverse-square support, with explicit
  adapter brightness multiplier (provisional conversion, not recovered SFC units),
  radius2source units carried from accepted Remix tuning, configurable attenuation
  radius because native range/falloff is NOT a recovered UE attenuation cutoff.
  Source-radius diffuse/inside-hull limits must be qualified; no automatic offset.
- Existing window adds optional weapon-light controls; original key/fill/Sky,
  materials/image/illumination tuning remains byte-preserved. UE interpretation
  stays backend-local, source state remains original and independent of GI.
- Saved light data + actual transport/native boundary and GPU moving/on/off
  fixture; missing/stale banks, slot reuse, teardown and no duplicate per-owner
  lights. Maintain native shields/text and fallback. Source-to-output remains
  matching frame. One focused copied-game combat checkout after preflight.
- Contracts/ICD/OpenSpec/run/status/Obsidian updated. No Git actions unless asked.

## Reservation and helper scope

One bounded interface implementer, gpt6.1-sol medium, role
.agents/roles/interface-specialist.md. Writable ONLY:
src/transport/source_effect_light_view.h,
src/transport/effect_light_source.py,
tests/test_source_effect_lights.py,tests/source_effect_light_view_tests.cpp.
No integration/source existing-file edits, UE/GPU/game/build/cook/recovery/receipts
or children/Git actions. CPU-only focused tests allowed in its own artifact folder.
Lead owns all other writes and shared resources; header API agreed below.

Header namespace sfc_source_lights; Frame exact4184byte raw native layout;
Light{slot,type,position[3],rgb[3],range}; Status{Ready,Missing,Stopped,Invalid};
snapshot(base,mappingBytes,sessionArray4,pid,frame,Frame&) stable exact match;
light(const Frame&,slot,Light&) returns1active,0off/unsupported,-1bad used fields.
Python initialize(channel,observe=False) source-bank-only; read(channel,pid,frame)
returns immutable-ish dict preserving raw provenance/words/enables plus active
lights orNone on unavailable/invalid. No backend conversion/config access.
No source/array count/power guesses; unused NaN/tail ignored. Slot prefixes include
slots0/1even though these readers emit only transient2..63.

## Completed and verified

- Neutral Python and C++ consumers preserve original bank/provenance; optional
  independent snapshot does not import Remix or add duplicate normal decoding.
- Source headers initialized before hook attach. Existing output-enabled producer
  activated; read-only viewers remain passive. Native scene-light calibration is
  not adopted. Original key/fill/Sky, geometry, images and weapon drawing unchanged.
- Retained UE Point Light components follow matching frame/slot. Native types1/5
  are explicitly interpreted as point proxies, not recovered shape. Off/stale
  records hide their contribution without rejecting ships. Stop destroys them.
- Adapter positions use metric conversion; comparison displacement follows ships.
  Nits/intensity and source/attenuation radii are explicit UE artistic settings.
  Native range is preserved but not guessed as cutoff or brightness. No offset.
- Existing window adds five optional live controls; 99 total. Legacy profile
  upgrades in memory only, preserving the existing file byte for byte.

Source tests: 9 Python, 46 MSVC /W4 /WX checks, including actual existing native
capture/publication. Saved Run281: 802 readable frames, 579 active / 223 off,
exact active-slot equality, moving positions and raw provenance preserved. This
is saved evidence, not a new UE gameplay observation.

UE Python regressions: 105 passed. Window self-test: 825 checks. Production
Shipping build/cook passed; seven changed package/window files activated with
weapon-lights-rollback and weapon-lights-activation.json under indirect-stage.
Five actual native Acquire/Commit fixtures each produced 60 commits, with zero
invalid/partial commits. Component process/queue qualification rerun because its
source fingerprint included the changed transport Python files; no receipt was
manually relabeled. Untimed calibration preflight passes, no game launched.

Standalone GPU weapon-lights-02 reuses original source type/RGB/range with
explicit diagnostic positions against a separately captured FCA. This avoids a
false cross-session pose association. With GI, manual/Sky lights and map emission
off, hull mean RGB is approximately 0.09 unlit, 25.85 at one placement and 36.59
at the other. Native source-off returns to 0.09 while retaining one hidden
component. An internal placement gives about24.00 with shadows off; it does not
prove every real internal hardpoint. Overlapping orange/blue inputs retain two
components and add the blue contribution (blue mean0.09 to51.71). Positions in
receipts use the existing metric adapter; native depth/owner passes also execute.
No normal per-frame readback or diagnostic receipt was added.

Evidence roots:
- artifacts/ue-foundation/weapon-source-tests
- artifacts/ue-foundation/appearance/weapon-lights-02
- artifacts/ue-foundation/appearance/weapon-lights-native-01

Saved calibration SHA256 remains
13b5c8b504b292b94ed1c9e58d3efdf88de47b709c7dcae97a8966bb17fe022f.
No saved preference rewritten. No source/native binary changes beyond the listed
integration; current native producer and resource/timing policy reused.

## Limits and next checkout

Native shape, physical brightness, hardpoint/weapon owner and exact attenuation
semantics remain unknown. Source Radius 2 is prior Remix art tuning, not a
measured source. Native finite-source/specular behavior does not guarantee
external hull lighting from every internal hardpoint. Shadow-off is explicit;
no automatic offset or fake always-on weapon light is applied. Existing native
owner-light bootstrap/header and bounded legacy observer remain compatibility
plumbing even though only global transient slots are currently consumed by UE.

Sponsor combat acceptance and live GPU/frame cost are still unmeasured. Run the
existing untimed calibration launcher, fire phasers/photons, watch movement/off,
change cameras and exit normally. Slowing native game time helps observe photon
lights. Test whether the new controls give useful brightness without disturbing
manual calibration. Keep bloom/emissive noise parked; no new alpha publication.

```cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_appearance_session.cmd"
```

No Git changes staged or committed.

### Final regression checkpoint

The focused existing light/damage/debris Python set passes92 tests. Its initial
failure was an obsolete break_scene_tests.exe rejecting current scene startup;
the documented build_break_tests.ps1 regenerated that fixture from unchanged
current sources. Native break-hook/piece tests and actual transport/replay checks
then passed; the92-test set was rerun and passed. No runtime component DLL or
game source changed for that refresh. Generated appearance fields match metadata,
final calibration preflight and git diff --check pass. No owned game/UE/window
process remains running. The calibration SHA256 is unchanged. All changes remain
unstaged and uncommitted.

## Sponsor visual checkout and telemetry disposition

Sponsor reports the weapon lights seem to work. This is a functional visual
pass, not a newly measured performance result or proof of every weapon class.
Review found no retained December10 gameplay run or launch snapshot: the normal
untimed CalibrationSession marks recording off and calls session_recording.finish
after verified restoration, removing working files rather than retaining run
history. No game/UE process or new interrupted-run directory remains. There is
therefore no light trace or per-frame timing to analyse from this checkout.
Do not attribute old December8 retained runs to the current weapon test.

The current saved profile now includes the sponsor's explicit tuning (including
weapon shadows enabled). Preserve it: the earlier byte-identical hash describes
implementation-time preservation, not a requirement to revert later user saves.
Recorded current weapon controls are enabled, intensity1, source radius2,
attenuation radius100, shadows on; a saved profile alone is not proof of every
live value used during the run.

Sponsor authorizes telemetry for the next damage/destruction validation and final
integrated checkout. Reuse the separate bounded diagnostic checkout (native
admission/gate records and retained result/service summary), and ensure it records
actual source/weapon-light lifecycle, readiness and presentation cost where
needed before claiming a final measured result. Normal untimed calibration and
normal play keep recording off. Do not silently enable exhaustive capture,
continuous screenshots, native weapon replay or unbounded log retention.

Status: step3 functional weapon lighting is visually accepted; its remaining
mission-lifetime/performance matrix carries into the integrated checkout rather
than being invented from this unrecorded run. Next implementation is step4,
reversible damage; then step5 live break/destruction and step6 combined ship
qualification. Bloom/emissive-noise follow-up stays parked. Planet/asteroid
coverage is separate from the ship completion gate and is not established here.
