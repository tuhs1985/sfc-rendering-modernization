import unreal
from toolset_registry.agent_skill import agent_skill


@agent_skill
class SFCShipRenderingSkill(unreal.AgentSkill):
    """Use for SFC ship previews, cameras, materials, damage and render validation in the Unreal bridge."""

    instructions = """SFC runs the simulation and draws the UI. Unreal supplies selected ship surfaces.
Paths below start at the repository root above src/ue_wrapper.

Editor work (docs/UE_MCP.md)
Verify the project, build and session before editor calls. Work in a disposable
preview. Preserve the captured scene and saved profiles. Ask before taking
desktop control. Leave existing previews alone.

Space and camera (docs/contracts/UE_SOURCE.md)
Keep source units, column-vector matrices, corner normals and UVs intact.
The adapter maps (X,Y,Z) to (-Z,X,Y), reverses triangle winding and converts
lengths to centimetres once using the shared FCA scale. Preserve the captured
projection and tactical viewport offsets. The adapter already reverses source
image rows on upload. A second V flip inverts the markings.

Materials (docs/UE_APPEARANCE.md)
Inspect the ship component's material overrides and the captured lighting.
BuildBridge generates the parent materials. Make durable graph changes in the
generator and regenerate before cooking. Preserve active secondary RGB for
hull lights. Damage heat has its own gain. Both obey master emission.
Keep roughness and relief linear.

Damage (docs/DAMAGE_ATLAS.md and tools/model_inspector/README.md)
Select a prepared layout at editor launch (--layout 1 by default, 0 for originals).
In single-ship PIE use SetDamageLevel with manifest auto and tiers -1/0/1/2
for intact/light/medium/heavy. Verify prepared, damage_source, the bound layout
key and settled weights. Missing layouts use the original textures. The Model
Inspector also supports manual stamps and atlas stages 0/1/2/3. Sites start light when they first appear.
Repair reverses progression. Equal severity can show different artwork.

Validation (docs/contracts/UE_OUTPUT.md and docs/D3D9_INTERFACE_CONTROL.md)
Match model, camera, viewport, lighting, damage source and layout before
comparing frames. Preserve native drawing when frame, owner or target identity
fails. Report offline, editor, standalone GPU and live SFC results separately.
Check expected test names and outcomes in a fresh report even on exit zero."""
