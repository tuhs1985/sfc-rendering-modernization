"""Read-only evidence for an axis-preserving rest-BRK -> intact damage frame.

This deliberately bounded solver proposes positive uniform scale/translation from
bounds, then proves point bijection and complete oriented triangle multisets. It
does not solve rotations, general affine fits, owner identity, bind time or poses.
Only ``qualified`` results may define an artistic object-local rest field.
This does not establish a live world-space bind. No source mesh or normal is modified.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import product
import math


@dataclass(frozen=True)
class Mesh:
    positions: tuple
    triangles: tuple
    normals: tuple | None = None  # optional stored per-triangle normals


@dataclass(frozen=True)
class AlignmentResult:
    status: str
    reason: str
    scale: float | None = None
    translation: tuple | None = None
    vertex_maps: tuple = ()  # each piece vertex -> intact vertex index
    max_position_error: float | None = None
    normals_verified: bool = False
    limitations: tuple = ()

    @property
    def qualified(self):
        return self.status == 'qualified'

    @property
    def affine(self):
        """Column-vector 3x4 candidate; failure candidates are diagnostic only."""
        if self.scale is None:
            return None
        return tuple(tuple(self.scale if i == j else 0. for j in range(3)) +
                     (self.translation[i],) for i in range(3))


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def _length(a):
    return math.hypot(*a)


def _unit(a):
    return tuple(v / _length(a) for v in a)


def _cyclic(face):
    return min(face, face[1:] + face[:1], face[2:] + face[:2])


def _validate(mesh, area_tolerance):
    if not mesh.positions or not mesh.triangles:
        raise ValueError('empty positions or triangles')
    for p in mesh.positions:
        if len(p) != 3 or not all(math.isfinite(v) for v in p):
            raise ValueError('nonfinite or malformed position')
    for face in mesh.triangles:
        if len(face) != 3 or any(type(i) is not int or not 0 <= i < len(mesh.positions) for i in face):
            raise ValueError('invalid triangle indices')
        a, b, c = (mesh.positions[i] for i in face)
        if _length(_cross(_sub(b, a), _sub(c, a))) <= area_tolerance:
            raise ValueError('degenerate triangle')
    if mesh.normals is not None:
        if len(mesh.normals) != len(mesh.triangles):
            raise ValueError('normal count differs from triangle count')
        for n in mesh.normals:
            if len(n) != 3 or not all(math.isfinite(v) for v in n) or _length(n) <= 0:
                raise ValueError('nonfinite or zero normal')


def qualify_alignment(intact, pieces, *, position_tolerance=1e-6,
                      normal_tolerance=1e-5, area_tolerance=1e-12):
    """Qualify complete partition geometry, with tolerances in source units.

    Position tolerance is Euclidean distance AFTER mapping into intact units.
    Normal tolerance is Euclidean distance between unit stored normals. Area
    tolerance is minimum cross-product length (twice area), in each input's units.
    Exact duplicate coordinates are welded for correspondence only. Distinct
    coordinates with multiple possible matches are rejected rather than guessed.
    Missing normals are explicitly reported; oriented topology remains required.
    Unsupported rotation/shear/nonuniform scale receives no guessed mapping.
    """
    return _qualify_alignment(intact, pieces, position_tolerance=position_tolerance,
                              normal_tolerance=normal_tolerance,
                              area_tolerance=area_tolerance, subset=False)


def qualify_piece_alignment(intact, piece, *, position_tolerance=1e-6,
                            normal_tolerance=1e-5, area_tolerance=1e-12):
    """Qualify one piece's object-local rest mapping without sibling arrival.

    Requires its FULL retained position set to biject to intact positions. Its
    oriented triangle multiset must be a subset of intact, preserving duplicate
    counts and any available stored normals. Does not prove complete partition
    coverage or a live world-space bind. This qualifies only an optional damage
    projection frame, not mesh admission. Tolerances follow qualify_alignment.
    """
    return _qualify_alignment(intact, (piece,), position_tolerance=position_tolerance,
                              normal_tolerance=normal_tolerance,
                              area_tolerance=area_tolerance, subset=True)


def _qualify_alignment(intact, pieces, *, position_tolerance, normal_tolerance,
                       area_tolerance, subset):
    limitations = ('axis-preserving positive uniform scale and translation only',
                   'same-frame owner/bind relationship not established')
    if subset:
        limitations += ('oriented triangle subset only; complete partition coverage not established',)
    candidate = {}

    def result(status, reason, **extra):
        return AlignmentResult(status, reason, limitations=limitations, **candidate, **extra)

    try:
        if not all(math.isfinite(v) and v > 0 for v in
                   (position_tolerance, normal_tolerance, area_tolerance)) or normal_tolerance >= 2:
            raise ValueError('invalid tolerances')
        if not pieces:
            return result('missing_relationship', 'complete rest partition set required')
        for mesh in (intact, *pieces):
            _validate(mesh, area_tolerance)
        target = tuple(dict.fromkeys(tuple(p) for p in intact.positions))
        source = tuple(dict.fromkeys(tuple(p) for mesh in pieces for p in mesh.positions))
        if len(target) != len(source):
            return result('point_set_mismatch', 'different unique position counts')
        lo_t = tuple(min(p[i] for p in target) for i in range(3))
        lo_s = tuple(min(p[i] for p in source) for i in range(3))
        span_t = tuple(max(p[i] for p in target)-lo_t[i] for i in range(3))
        span_s = tuple(max(p[i] for p in source)-lo_s[i] for i in range(3))
        # Nonzero volume bounds alone are not a proof; point/topology checks follow.
        if any(v <= position_tolerance for v in (*span_t, *span_s)):
            return result('unsupported_geometry', 'three nonzero coordinate spans required')
        axis = max(range(3), key=lambda i: span_s[i])
        scale = span_t[axis] / span_s[axis]
        translation = tuple(lo_t[i] - scale*lo_s[i] for i in range(3))
        if not math.isfinite(scale) or not all(map(math.isfinite, translation)):
            raise ValueError('nonfinite candidate transform')
        candidate.update(scale=scale, translation=translation)
        if any(abs(span_t[i]-scale*span_s[i]) > 2*position_tolerance for i in range(3)):
            return result('unsupported_transform', 'bounds incompatible with uniform scale')
        cells = defaultdict(list)
        def cell(p):
            return tuple(math.floor(v/position_tolerance) for v in p)
        for i, p in enumerate(target):
            cells[cell(p)].append(i)
        offsets = tuple(product((-1, 0, 1), repeat=3))
        matched, errors = {}, []
        for p in source:
            mapped = tuple(scale*p[i]+translation[i] for i in range(3))
            key = cell(mapped)
            nearby = [(i, _length(_sub(mapped, target[i])))
                      for offset in offsets
                      for i in cells.get(tuple(key[j]+offset[j] for j in range(3)), ())]
            possible = [(i, e) for i, e in nearby if e <= position_tolerance]
            if len(possible) > 1:
                return result('ambiguous_positions', 'distinct target positions within tolerance')
            if not possible:
                return result('point_set_mismatch', 'transformed position has no target')
            matched[p] = possible[0][0]
            errors.append(possible[0][1])
        if len(set(matched.values())) != len(target):
            return result('ambiguous_positions', 'position correspondence is not bijective')
        target_ids = {p: i for i, p in enumerate(target)}
        target_faces = [tuple(target_ids[tuple(intact.positions[i])] for i in face) for face in intact.triangles]
        source_faces, source_normals = [], []
        maps = []
        first_indices = {}
        for i, p in enumerate(intact.positions):
            first_indices.setdefault(tuple(p), i)
        for mesh in pieces:
            ids = tuple(matched[tuple(p)] for p in mesh.positions)
            maps.append(tuple(first_indices[target[i]] for i in ids))
            source_faces.extend(tuple(ids[i] for i in face) for face in mesh.triangles)
            if mesh.normals is not None:
                source_normals.extend(mesh.normals)
        target_unoriented = Counter(tuple(sorted(f)) for f in target_faces)
        source_unoriented = Counter(tuple(sorted(f)) for f in source_faces)
        topology_matches = (source_unoriented <= target_unoriented if subset
                            else source_unoriented == target_unoriented)
        if not topology_matches:
            return result('topology_mismatch', 'unoriented triangle multiset is not an intact subset' if subset
                          else 'complete unoriented triangle multisets differ')
        target_oriented = Counter(map(_cyclic, target_faces))
        source_oriented = Counter(map(_cyclic, source_faces))
        winding_matches = (source_oriented <= target_oriented if subset
                           else source_oriented == target_oriented)
        if not winding_matches:
            return result('winding_mismatch', 'oriented triangle multiset is not an intact subset' if subset
                          else 'oriented triangle multisets differ')
        normals_verified = intact.normals is not None and all(m.normals is not None for m in pieces)
        if normals_verified:
            normals = defaultdict(list)
            for face, normal in zip(target_faces, intact.normals):
                normals[_cyclic(face)].append(_unit(normal))
            for face, normal in zip(source_faces, source_normals):
                choices = normals[_cyclic(face)]
                match = next((i for i, n in enumerate(choices)
                              if _length(_sub(n, _unit(normal))) <= normal_tolerance), None)
                if match is None:
                    return result('normal_mismatch', 'stored unit normals differ at corresponding triangles')
                choices.pop(match)
        else:
            limitations += ('stored normals unavailable',)
        return result('qualified', 'complete point bijection and oriented triangle subset verified' if subset
                      else 'complete point bijection and oriented triangle multiset verified',
                      vertex_maps=tuple(maps), max_position_error=max(errors), normals_verified=normals_verified)
    except (ValueError, TypeError, IndexError, OverflowError) as exc:
        return result('invalid_input', str(exc))
