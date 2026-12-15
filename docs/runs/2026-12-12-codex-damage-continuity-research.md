# Damage continuity: feasible alternatives — December 12, 2026

## Scope and recommendation
Research requested by the sponsor after the bounded wrap comparison. This is a
read-only technical assessment with documentation, not a new implementation or
an accepted algorithm change. Primary checkout C:/Project/SFC-Modernize Engine,
codex/damage-texture-followup HEAD30e40c0, existing dirty work preserved. One
explicitly authorized GPT6.3Astra Medium independent review; lead owns upstream
research and this report. No new tests, builds, GPU/game/capture, installations,
settings changes or Git actions in this research increment.

**Recommendation:** retain the current fitted surface charts as baseline. Compare
one shared projector across verified intersecting parts before building more skin
geometry. Compare local curved charts only where that projection distorts the art.
A richer coordinate store or baked map is a storage decision after mapping is
qualified. Native decals and whole wrapping remain alternatives, not assumed wins.
The existing method may remain the best general fallback; no performance gain or
visual quality improvement is claimed for these unimplemented proposals.

## What the current method already solves
`src/rendering/ue/damage_surface.py` welds coincident source positions, unfolds
across edges having two incident faces and fits local shared chart coordinates.
It is independent of original hull UVs and material boundaries where geometry
actually connects. It already retains original artwork, physical scar scale,
density, tier blending and shared colour/alpha/SI/roughness sampling.

The unresolved case is geometric: independently modelled parts can intersect
without sharing a topological edge. The chart cannot walk from one to the other.
Independent markings can then disappear under a second part or fail to continue
onto it. Replacing the whole renderer, changing original hull UVs, or switching
only the chart solver cannot by itself create that missing relationship.

`DamageProjectionMaterial.h` SurfaceCoordinates interpolates three UV values per
original triangle and selects one region. This is an affine map per triangle.
Other projection modes have a different packed rest-position path; their data
must not be assumed to exist in the Surface material automatically.

## Evidence and the limits of the previous result
[Measured comparison](2026-12-12-codex-wrap-candidate-plan.md#executed-comparison--same-day-continuation)
proved local exact union and original-triangle reference painting, but not global
union. UE solidification seals open sheets. CGAL fine full FCA timed out at60.09s,
733MiBprivate peak, no output. That rejects the tested configuration for fast
preparation; it is not proof that every alpha-wrap setting or coarse proxy fails.

The tested FCA alpha=.02native is about.384m; offset=.0002 is about3.84mm on a
305mship. A painting proxy need not match the fidelity of a final printed model.
CGAL explicitly exposes a tightness/complexity tradeoff through alpha and offset.
A coarser proxy plus accurate projection therefore remains possible, unmeasured.
[CGAL parameter documentation](https://doc.cgal.org/latest/Alpha_wrap_3/index.html).
Do not promise speed or retained gaps from this possibility. A coarse proxy can
lose a bridge detail, connect distinct parts, or project paint onto the wrong side.

Also distinguish two requirements: preserving original visible gaps (visible
geometry is unchanged under all proposals) and preventing the painting field from
jumping across a gap. A proxy can bridge empty space without rendering geometry
there, yet still assign a scar to the wrong neighboring component. Current strict
gap checks protect the second behavior. Changing their semantics is an explicit
art/behavior decision, not a performance optimization to hide silently.

Read-only census of the saved full-FCA intersection segments finds1763segments
between84component pairs, involving1358of6370source faces (~21.3%) and all48fan-
split components. The successful saucer/bridge pair accounts for130segments.
Local work has a smaller potential domain than remeshing the whole solid, but
there are many interactions. Do not extrapolate9msfor one joint to a total cost.

## Option comparison

| Option | What it changes | Principal benefit | Principal limitation | Status |
| --- | --- | --- | --- | --- |
| Current charts | No algorithm change | Accepted appearance, connected-surface wrapping, tiny coordinate metadata | No continuation across unconnected intersections | Working baseline |
| One shared projector per scar | Same spatial coordinate function for every eligible intersecting face | Can cross a part join without a skin or curved-field transfer | Grazing faces distort; receiver selection still needed | Strongest inexpensive hypothesis |
| Local joined chart | Introduce mapping-only intersection adjacency, then parameterize a bounded patch | True curved wrapping across saucer/bridge/rim | Exterior selection and corner representation remain difficult | Local exact-union reference exists, runtime absent |
| Native UE decals / decal meshes | UE projection/rendering of separate decals | Existing engine facilities, original UV independence | GPU overdraw, receiver isolation, GI/RT/SI/owner return need qualification | Supported upstream, unqualified here |
| Baked atlas or per-triangle field | More precise storage of a qualified mapping | Partial triangles, multiple marks and exact piecewise mapping | Bake, filtering, texel density, RAM/VRAM; does not infer connections | Established family, no candidate implemented |
| Coarser or local approximate skin | Reduce wrap precision or spatial domain, project back | Could avoid global exact topology requirements | Cost/ambiguity/gap quality still unknown | Fine global candidate failed; others unmeasured |
| Preconverted authored mapping | Move expensive work out of live fallback | Best control over topology and load-time cost | Asset/mod authoring pipeline, coverage and revision maintenance | Long-term option, not requested asset work |

## 1. Shared projector: a useful exact mathematical property
Give one scar a rest-space centre C and two tangent axes T and B. Use the same
scale and atlas offset for all its qualified receiving faces:

```text
u(P) = dot(P - C, T) / scale + atlas_u
v(P) = dot(P - C, B) / scale + atlas_v
```

This is affine. Barycentric interpolation of its original corner values gives
exactly the same function at every point of the triangle. Thus at the same
physical intersection point, both triangles produce the same scar UV, even if
the intersection passes through a triangle interior. No independently fitted
proxy map is needed for this planar case. This is a mathematical property, not
a claim about floating-point raster precision or GPU texture filtering.

Each mark gets its own frame and receiver set. It does not switch projection
axes independently on each face, as normal-based/triplanar methods can. That
distinction is relevant to the earlier smeared/squashed artwork feedback.

The existing three-corner representation can express this case when a triangle
has one region and eligibility needs no subtriangle mask. That makes it the best
first comparison: no assumption that a new wire format is necessary. Full selected
triangles still sample original art with the existing alpha/SI/roughness controls.

Limitations are substantial: a top-down projector compresses a vertical saucer
rim; a bounding box can catch backfaces, buried portions or unrelated components;
a single region cannot express arbitrary partial eligibility or overlapping marks.
Receiver qualification must use actual intersection/exterior evidence, not just
proximity or a larger sphere. Side/depth clipping may need more shader data.
Continuity in UV does not guarantee equal derivatives/mip selection on both sides.

Three.js provides a concrete established clipped-projector implementation and
explicitly warns of distortion around corners. It demonstrates the technique,
not a drop-in UE dependency or proof of our PBR behavior.
[Official DecalGeometry documentation](https://threejs.org/docs/pages/DecalGeometry.html),
[implementation](https://raw.githubusercontent.com/mrdoob/three.js/master/examples/jsm/geometries/DecalGeometry.js).

## 2. Local curved mapping: reuse the mathematics and engine tools
A harder but more faithful approach is to create mapping-only routes at proven
part intersections and fit the scar on that local surface. It can follow the rim
rather than treating a vertical side as a grazing projection. Actual empty gaps
must not be linked. A simple graph link alone does not decide which sheet is
buried, nor does it ensure all original samples receive a unique exterior map.

UE5.8already contains `TMeshLocalParam` with planar and discrete exponential-map
modes, bounded by graph distance, and GeometryScript's `ComputeMeshLocalUVParam`
uses it. Installed headers and caller were read. This avoids inventing another
local parameterization solver, but expects connected input; it does not supply
missing intersection connectivity. A mapping-only patch with qualified connections
would still be our responsibility.
[Epic API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/GeometryCore/TMeshLocalParam).
[Original local-decal research](https://cindygr.github.io/publication/2006-01-01-Interactive-decal-compositing-with-discrete-exponential-maps).

The exact local proof already provides crossing segments and provenance. Its
reference field has continuous sampled channels; independent corner fitting left
.07334atlas-pixel residual and about.07067peak alpha jump near sharp art edges.
First compare shared seam constraints or a planar bridge before assuming a richer
storage format is mandatory. If approximation remains visible, use piecewise
source-barycentric lookup or a dedicated damage-coordinate bake; do not change
visible model tessellation merely to make the proof pass.

A robust nonmanifold Laplacian is an existing option if solver robustness becomes
the problem. It handles poor/nonmanifold input numerically, but it does not find
or join geometrically intersecting disconnected components by itself.
[Sharp and Crane's paper/code overview](https://www.cs.cmu.edu/~kmcrane/Projects/NonmanifoldLaplace/index.html).
Changing the current solver is not the first response to missing adjacency.

## 3. Native decals: useful, but not automatically the cheapest integration
Epic supports projected decals and mesh decals. Mesh decals can follow explicitly
shaped geometry, while projected decals can distort on steep corners. We would
need per-owner attachment/eligibility, no spill onto neighboring ships, overlapping
mark behavior, repair/tier fades, fragment inheritance and camera-independent
appearance. Mesh decals introduce extra primitives; projected decals shift work
toward rasterized volume coverage/overdraw rather than eliminating it.
[Mesh decals](https://dev.epicgames.com/documentation/unreal-engine/using-mesh-decals-in-unreal-engine?lang=en-US).

Epic documents emissive and AO as separate deferred passes rather than ordinary
DBuffer inputs. The pinned5.8renderer source confirms a separate Emissive stage.
That makes equivalence to today's actual hull-material damage emission/roughness
a qualification question. Do not infer Lumen hit-lighting parity from a glowing
screen decal. Current colour capture uses SceneColorHDR and a show-only list;
colour, numeric owner/depth and returned composition must all stay coherent.
A PATH_TRACING decal shader exists in the pinned engine, but that does not prove
the active Lumen hardware-ray path evaluates the same decals.
[Decal material behavior](https://dev.epicgames.com/documentation/unreal-engine/decal-materials-in-unreal-engine?lang=en-US).
Latest Epic decal pages currently resolve to5.9;5.8versioned URLs were unavailable.
Only the noted5.8source features were independently checked locally; no new live
feature claim is made from newer documentation.

## 4. Atlas/per-face storage: solves representation, not exterior inference
Disney Ptex demonstrates per-face texturing and adjacency-aware filtering without
manual hull UVs. This does not automatically establish which intersecting pieces
should share paint. We do not need to adopt Ptex itself to use a per-triangle or
unique damage-coordinate atlas.
[Disney Ptex overview](https://www.disneyanimation.com/open-source/ptex/).

An atlas could store only damage coordinates/region, keeping source colour, SI
and roughness shared and preserving live shading controls. Baking every colour,
SI and roughness variant per ship is much larger. Illustrative arithmetic only:
one uncompressed2048-square RGBA8map is16MiB; nine such maps are144MiBbefore mips.
A real coordinate encoding, compression and lookup design needs separate sizing.
There is no measured memory/performance result for a new atlas in this project.

Gutters, mips, chart IDs, nonlinear interpolation and partial-face masks matter.
Simply generating new UVs or copying a different texture does not fix continuity.
A GPU bake trades CPU preparation for VRAM/GPU work; it does not make preparation
free or prove it cannot contend with ship rendering.

## Smallest decision experiment, not implementation authorization
Use identical source art, scale, rotation, physical centre and severity on the
saved FCA. Disable packing changes in the comparison so placement cannot hide
mapping differences. Compare:

1. Current fitted chart as baseline.
2. One shared affine projector on the proven saucer/bridge receiver pair.
3. Bounded joined curved chart using existing local-union evidence and Epic local
   parameterization where appropriate.

Inspect original source triangles at the bridge, flat saucer, saucer rim, nacelle/
pylon intersection, thin backface and a real gap. Include all assigned/unassigned
cells and common alpha for colour/SI/roughness. Measure seam mismatch, visible
area, scar dimensions/foreshortening, leakage and regional distribution, not only
a favourable image. Record CPU stages, cold/cache costs, peak/retained memory and
map size. Only then qualify GPU derivatives/filtering, fragment coordinates and
actual base-publication independence. No sponsor gameplay is needed to select
between these offline candidates. Do not change saved tuning for the experiment.

Possible decisions: keep current charts if neither improves the troublesome
joins; use shared projectors only at low-distortion intersections; use local
curved maps for the difficult joins if their measured benefit justifies cost.
None requires making every ship watertight first. A global skin remains a
potential offline/mod authoring tool rather than a live prerequisite.

## Research provenance and safe state
Astra6.3Medium independently reviewed current code and representation and proposed
the shared-projector affine argument, while the lead researched upstream tools,
checked pinned sources and read the retained intersection census. No new model
experiment was executed in this research slice. All previous failed evidence and
the successful local proof are retained. No side-by-side visual improvement or
performance gain has been demonstrated for the new recommendations. Existing
settings, renderer, source assets, gameplay and accepted damage remain untouched.
