# Damage projection planning/research — December11

Branch codex/damage-texture-followup,base30e40c0. User requests plan and at least
two materiallydifferent alternatives to parked triplanar idea. Planning/research
only; no implementation/default/profile change or game/GPU/editor launch.
OpenSpec evaluate-damage-projection owns proposal/design/spec/tasks. Options:
Aobject-local blendedtriplanar,BdedicatedsurfaceUV/bake,Cattacheddecals,Dimproved
hard-axis projection. Recommendation Aprototype vs baseline/Dcontrol,choicepending.

Verified current mapping is independent UV1/modelspace dominantface-plane,not hull
UV0. Original images/black-feather/opaque material/severity/repair/fragmentheavy
remain. FCA3493positions,BRK3497(3493unique) reordered/slightlyscaled;extent ratio
~1.0035546fits nearestpositions with max5.70e-7sourceerror. No bind/topology proof
or universal scaleinference. Parent/fragment mapping requiresqualifiedsharedframe.
Sponsor observes squishing. Native-style tie selector collapses4validFCAfaces:
6349/6350/6352/6353have dominantX==Y,Z0,nonzero3Darea.1376/6370normalprojection
area ratios<.8. Verified geometric distortion,not proven match to observedpixels.
OptionalD can correcttie/physicalpitch; baseline muststayexact.

Researchmetadata under artifacts/ue-foundation/damage-projection-research; original
captures unchanged. PublicEpicdocs expose5.9;5.8URLs inaccessible. Pinned5.8.4
GeometryScripting MeshUVFunctions.h confirmsPatchBuilder/XAtlasAPI; editorUVinterface
isnotruntimeunwrap. WorldAlignedTexture swimming/localnormal caveat,CustomizedUV
linear-vsnonlinear andDBuffer/emissive separatepass documented; shader/GPU/native
return viability still needs tests afterapproval. No dependencies installed.

Savedcalibration SHA unchanged7e71c7676ccbb7462732b399c6eb7e5d6ff22be1bbd2c167bcbed63271163f3a.
No commits or source edits; only proposedplanning/evidence docs and researchJSON.
Shared dailybaseline34/latest31/stop19,nooverride; no agents. OpenSpec validation
and diffcheck pass. Next sponsorselectsoption/experiment; then apply approvedplan,
no automatic adoption. Do not require another general combat run for knownmapping.
