# Existing wrapping candidates — December 12, 2026

## Scope and state
Sponsor requests planning before further work. Primary checkout is
C:/Project/SFC-Modernize Engine, codex/damage-texture-followup, HEAD30e40c0,
with previous uncommitted work preserved. No new helper, engine operation,
build, game run, installation or normal-path code change in this increment.
[Authoritative plan](../../openspec/changes/evaluate-damage-projection/design.md#established-wrapping-comparison--december-12).

## Read-only qualification performed
- Local pinned UE5.8.4 source includes GeometryCore TImplicitSolidify and the
  ModelingOperators FVoxelSolidifyMeshesOp caller. It uses fast winding numbers
  and marching cubes. Thus it is not a demonstrated fix for open-sheet ambiguity.
  Caller optional shell extrusion is deliberately not part of the proposed control.
- FWrapMesh is deformation preserving source topology, not an exterior extractor.
- CGAL Alpha Wrapping accepts triangle soups and produces an enclosing valid
  manifold surface. Its alpha/offset control cavity entry and surface offset;
  preserved real gaps and transfer back to SFC still require qualification.
  Package reference identifies GPL; official licensing offers commercial terms.
  This is a dependency classification, not a legal determination or runtime adoption.
- Only UE_5.8 is present under C:/Project/Dependencies. No CGAL installed or
  downloaded in this increment. A reference dependency closure is still pending.
- Saved FCA is exactly305m along its longest dimension at the existing scale.
  Longest-axis128/256/512cells correspond to2.383/1.191/.596m before padding.
  A full-cube single-float field would be8/64/512MiB, respectively; this is
  arithmetic only, NOT actual UE sparse-grid memory or a CGAL memory estimate.
- Existing gap control is .0001native units (~1.919mm), not a measured minimum
  opening on FCA. A coarse uniform grid cannot be presumed to retain it. Retain
  the stress case alongside practical gap controls; no brute-force resolution rise.

Exact inspected source/input hashes and arithmetic:
artifacts/ue-foundation/wrap-proof-20261212/slicer-source-audit.json.
The previous full union remains rejected; local crossing proof remains retained.

## Decision and next action
Use the existing isolated fixture for a small UE solidify control first, with
explicit serial process deadlines/memory reporting. Terminate an unsuccessful
candidate early. Alpha wrapping is the principal different classification approach
for the following comparison, subject to an isolated reference dependency gate.
Do not write a custom slicer, add product dependencies, rebuild Shipping or request
another game capture. Geometry quality, original-triangle transfer and measured
resource cost are separate gates. No runtime worker/cache or startup safety claim
can be made from this source audit. All saved settings remain untouched.

## Verification
Strict OpenSpec validation passed; 21 local document link targets exist and
Git whitespace validation passed. All 10 protected file hashes match the preceding
proof, including all six saved profiles. No executable implementation changes,
so no renderer/GPU regressions were rerun. Benchmark and rendering results are pending.

## Upstream sources
- [Cura mesh fixes](https://support.ultimaker.com/articles/Knowledge/1667418045074).
- [CGAL Alpha Wrapping algorithm](https://doc.cgal.org/latest/Alpha_wrap_3/index.html).
- [CGAL package and GPL label](https://doc.cgal.org/6.2/Alpha_wrap_3/group__PkgAlphaWrap3Ref.html).
- [CGAL official licensing](https://www.cgal.org/license.html).

## Execution assignment — current continuation
Sponsor authorizes Astra as needed. One GPT6.3Astra Medium UE specialist owns only tools/ue_wrapper/wrap_proof/ and tests/test_wrap_solidify.py, implementing the isolated solidify control and source/schema tests. No nested agents, builds, game/GPU, dependencies, settings or Git actions. Primary checkout codex/damage-texture-followup HEAD30e40c0; existing dirty union fixture retained. Lead owns runner, build/NullRHI resource reservation, actual measurements, OpenSpec/docs and integration. Shared weekly91 at dispatch, daily baseline99/stop84; no new override. Agent source outcome overlaps no lead writer and permits independent runner work; elapsed/actual rework reported, per-agent usage unavailable.


## Executed comparison — same-day continuation

### Outcome
The existing algorithms are usable development tools, but neither tested
configuration qualifies for live whole-ship damage preparation. No further
resolution escalation, full-ship retries, material integration or gameplay test
is justified from this result. The current damage renderer remains unchanged.

| Candidate / case | Geometry outcome | Compute time | End-to-end | Peak process private memory |
| --- | --- | --- | --- | --- |
| UE solidify 128, overlap | Joined closed exterior | 0.105 s | 5.31 s | 1,112 MiB |
| UE solidify 128, practical gap | Two separate parts retained | 0.109 s | 5.14 s | 1,133 MiB |
| UE solidify 128, open sheet | Wrong: seals the missing floor | 0.122 s | 5.20 s | 1,157 MiB |
| CGAL coarse, overlap | Joined closed exterior | 0.188 s | 0.45 s | 25 MiB |
| CGAL coarse, practical gap | Wrong: joins separate parts | 0.138 s | 0.39 s | 24 MiB |
| CGAL coarse, open sheet | Opening retained | 0.744 s | 1.36 s | 60 MiB |
| CGAL finer, practical gap | Two separate parts retained | 0.988 s | 1.75 s | 83 MiB |
| CGAL finer, open sheet | Opening retained; 610,744 triangles | 12.10 s | 25.42 s | 611 MiB |
| CGAL finer, complete raw FCA | No completed output; stopped by deadline | unfinished | 60.09 s | 733 MiB |

UE private memory includes the headless editor (~945 MiB baseline in first case),
not per-model allocation. CGAL has ~14 MiB process baseline and no editor.
End-to-end includes startup, conversion, export and shutdown; compute is reported
separately. Full FCA consumed59.406CPU seconds, no GPU. None of these are game
frame timings or measured impact on initial ship readiness. Only final FCA run
uses the latest CPU accounting; earlier records do not invent that field.

Coarse CGAL uses alpha=.05, offset=.001 native units. Finer uses .02/.0002.
The practical gap is .1native (~1.92m); the retained stress gap is .0001native
(~1.919mm). UE128 and coarse CGAL fail the stress gap; finer CGAL passes practical
separation, the through-hole and open-sheet controls but is not claimed to pass
the stress gap. No brute-force tiny-gap refinement was attempted. One full-FCA
run was diagnostic resource characterization after relevant practical controls,
not candidate acceptance or a waiver of the unresolved tiny-gap requirement.
For FCA, fine alpha is ~.384m and offset ~3.84mm. No source faces were removed or
repaired; the raw nonmanifold soup is accepted by CGAL's input API.

### Reproducible boundaries and evidence
- Isolated UE commandlet source under tools/ue_wrapper/wrap_proof, explicit
  -Operation=Solidify -Cells=128 or256, one case per process. Union output names
  and old behavior remain separate. Actual controls used128;256/512 not run after
  the open-sheet failure. No claim that a higher resolution repairs classification.
- Official CGAL project wheel6.0.1.post202410241521 cp312/win_amd64,25,062,953bytes,
  SHA2562389d5fb8ed3d77344e43813ea1c2a7b590368fa89a6dfc742b2ca615c311ea9.
  Compared against official PyPI metadata; GPL/commercial texts retained in the
  ignored isolated dependency. No environment install, application import or
  release manifest change. It is CGAL6.0.1, not the current6.2manual version.
- benchmark_wrap_candidates.py uses Windows memory counters and a kill-on-close
  job: suspended creation, assign ownership, then resume verified primary thread.
  Uses absolute monotonic deadline, finite parameter checks, child-supplied
  baseline, bounded output growth and final limit samples. Cancellation stops
  only that job. Process creation itself is synchronous; Windows CreateProcess
  blocking cannot be interrupted until it returns. Root-process counters do not
  claim aggregate child CPU/memory. The UE fixture completes without shader/GPU work.
- Global supervisor accounts cumulative retained output before each CGAL run;
  per-case runner cannot refund deleted/rotated files. On completion total proof
  directory is316,184,646bytes (includes prior evidence/DLL/dependency), below the
  additional512MiBexperiment envelope. No live runtime model/cache caps were added.
- compare_wrap_controls.py tests staggered rays, preserved thin parts, component
  separation, open-floor absence and through-holes, plus independent topology.
  A missing thin slab cannot pass merely because a gap ray is empty. Identity
  mismatch rejects output. Proxy topology never claims exact source-face lineage.

Root: artifacts/ue-foundation/wrap-proof-20261212/.
Authoritative compact result: candidate-comparison.json; control geometry:
solidify-128.control-checks.json, alpha-04.control-checks.json and
alpha-05.control-checks.json. Each case has proxy/measurement JSON; incomplete
FCA has measurement+log only. Hash-pinned reference-dependency/manifest.json
records the wheel origin and extracted files. Controls generated approximate
surfaces, NOT installed painted ships. No original-triangle artwork transfer,
cache, fragment inheritance or base-publication proof was performed for them.

### Corrections and negative evidence retained
The initial sandbox build could not acquire UE's batch lock; process inspection
confirmed only our command was waiting. Stopped that exact process and built
successfully in desktop context,9actions/~39.5s. First sandbox UE invocation
exited0with no marker/output; recorded as missing-baseline, never a successful
benchmark. Headless desktop runs succeeded. This changes no SFC launcher behavior.

Astra Medium independent review found OFF default coordinate rounding, a process-
ownership race and limit-accounting gaps. Final alpha04/05 export direct CGAL
vertex doubles, verify dependency path/version and source geometry digest.
OFF files remain inspection-only. The runner now assigns suspended children to
its job, checks transient peaks and final output/time limits, and does not count
file deletion as refunded output. Earlier alpha01 outputs are rounded and are
superseded. Alpha02/03 also included an unnecessary geometry-helper import that
loaded NumPy/assets and added~800MiBprivate commit; open03hit the private limit.
Removed that import and repeated the final measurements. These earlier failures
are retained and are not CGAL algorithm memory results.

### Verification, ownership and cleanup
31focused wrap tests pass, including13actual Windows process tests and5control
geometry/identity tests. Four new source-string tests were removed: actual UE
controls exercise that boundary without mirroring implementation layout. Existing
13geometry/mapping tests remain. The isolated UE fixture compiled and executed;
no Shipping cook/build, game/GPU run or normal launcher change. All10protected
hashes match, including six saved appearance profiles. Old local union and its
original-triangle transfer proof remain unchanged.

Astra6.3Medium source outcome took~3m20s, with two follow-up read-only reviews.
Lead owned integration/runner/control measurements and fixed review findings.
No overlapping writers/nested team/Git actions. Per-agent usage and any numerical
speedup versus inline work are unavailable; review found substantive defects,
but the comparison is not a controlled agent-efficiency measurement.

Removed only the verified exited fixture's rebuilt Intermediate directory:
2,665,044,994bytes (~2.48GiB), keeping DLL, sources, logs and qualification data.
Exact path/manifest solidify-scratch-cleanup.json. No owned engine/game processes
remain. Ordinary rendering, settings and the current good damage behavior stay
unchanged; nothing staged/committed/pushed.

### Disposition and next decision
Whole-model exact self-union fails open-sheet classification; whole-model alpha
wrapping at the tested fidelity exceeds the preparation envelope. The controls
confirm that robust wrapping exists, but global fidelity is expensive and small
gaps are parameter-sensitive. Do not adopt either or automatically relax gaps.

The next candidate should bound work spatially around verified intersecting
junctions, reusing the successful local union and source correspondence, or use
preconverted/cached geometry for future authored mods. That is a proposed next
increment, not a silently implemented hybrid. First measure local neighborhood
size and projection ambiguity from saved FCA before choosing another algorithm.
The requested whole-ship transfer and optional-cache/base-loading qualification
remain blocked. No sponsor gameplay checkout is needed at this point.

## Research extension assignment
Sponsor asks research and solutions, including retaining current method; no implementation authorized in this increment. One GPT6.3Astra Medium independent verifier, read-only current mapping/material/proof assessment. Exclusive writes:none; no GPU/build/game/capture/dependency/agent/Git actions. Primary checkout codex/damage-texture-followup HEAD30e40c0 with all dirty work preserved. Lead owns upstream research, comparison report and documentation. Shared weekly91, Dec12baseline99/stop84; no override. Return feasibility, materially distinct alternatives and unsupported assumptions, not a second implementation plan.
