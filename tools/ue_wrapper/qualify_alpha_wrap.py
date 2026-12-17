"""Isolated development reference for official CGAL 6.0.1 Windows bindings.

Never imported by normal play. Dependency path must be explicitly provided.
Generated topology is approximate and carries no exact source-face provenance.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import time
from types import SimpleNamespace

from benchmark_wrap_candidates import memory, windows_api


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--dependency', type=Path, required=True)
    cli.add_argument('--input', type=Path, required=True)
    cli.add_argument('--output', type=Path, required=True)
    cli.add_argument('--alpha', type=float, required=True)
    cli.add_argument('--offset', type=float, required=True)
    args = cli.parse_args()
    if min(args.alpha,args.offset) <= 0 or not all(map(math.isfinite,(args.alpha,args.offset))):
        cli.error('positive finite native-unit parameters required')
    if args.output.exists() or args.output.with_suffix('.off').exists():
        raise FileExistsError('reference output already exists')
    sys.path.insert(0, str(args.dependency.resolve()))
    from CGAL import CGAL_Alpha_wrap_3 as aw
    from CGAL.CGAL_Kernel import Point_3
    from CGAL.CGAL_Polyhedron_3 import Polyhedron_3
    dependency=args.dependency.resolve()
    if not Path(aw.__file__).resolve().is_relative_to(dependency):
        raise ValueError('CGAL module resolved outside isolated dependency')
    metadata=(dependency/'cgal-6.0.1.post202410241521.dist-info/METADATA').read_text(encoding='utf-8')
    if 'Version: 6.0.1.post202410241521' not in metadata:
        raise ValueError('reference binding version mismatch')
    _,api = windows_api()
    baseline = memory(SimpleNamespace(_handle=-1),api)
    print('WRAP_BASELINE_READY',baseline.PrivateUsage,baseline.WorkingSetSize,flush=True)
    source = json.loads(args.input.read_text(encoding='utf-8-sig'))
    if source['units'] != 'sfc-native':
        raise ValueError('wrong input units')
    positions, triangles = source['positions'], source['triangles']
    if not positions or not triangles or any(len(p)!=3 or not all(map(math.isfinite,p)) for p in positions):
        raise ValueError('invalid input positions')
    if any(len(t)!=3 or len(set(t))!=3 or any(type(i) is not int or not 0<=i<len(positions) for i in t) for t in triangles):
        raise ValueError('invalid input triangle')
    # Reuse the established fixture hash algorithm, without trusting its claim.
    canonical=json.dumps({key:source[key] for key in ('positions','triangles')},separators=(',',':'),sort_keys=True).encode()
    if hashlib.sha256(canonical).hexdigest()!=source['input_sha256']:
        raise ValueError('input geometry digest mismatch')
    points, faces = aw.Point_3_Vector(),aw.Polygon_Vector()
    points.reserve(len(positions))
    faces.reserve(len(triangles))
    start = time.perf_counter()
    for p in positions:
        points.append(Point_3(*p))
    for t in triangles:
        face = aw.Int_Vector()
        for i in t:
            face.append(i)
        faces.append(face)
    convert_seconds = time.perf_counter()-start
    result = Polyhedron_3()
    start = time.perf_counter()
    aw.alpha_wrap_3(points,faces,args.alpha,args.offset,result)
    elapsed = time.perf_counter()-start
    off = args.output.with_suffix('.off')
    result.write_to_file(str(off))
    # Direct double export: OFF writer defaults round coordinates too coarsely
    # for the tiny-gap control. OFF is an inspection artifact only.
    extract_start=time.perf_counter()
    verts=list(result.vertices())
    indices={v:i for i,v in enumerate(verts)}
    vertices=[[v.point().x(),v.point().y(),v.point().z()] for v in verts]
    output_faces=[]
    for facet in result.facets():
        edge=facet.halfedge()
        face=[]
        for _ in range(3):
            face.append(indices[edge.vertex()])
            edge=edge.next()
        if edge!=facet.halfedge():
            raise ValueError('nontriangle output cycle')
        output_faces.append(face)
    if not vertices or not output_faces:
        raise ValueError('empty exported wrap')
    report = {k:source[k] for k in ('units','metres_per_unit','packet_sha256','geometry_sha256','input_sha256')}
    report.update(operation='cgal-alpha-wrap',binding_version='6.0.1.post202410241521',
        alpha=args.alpha,offset=args.offset,elapsed_seconds=elapsed,conversion_seconds=convert_seconds,
        extraction_seconds=time.perf_counter()-extract_start,
        baseline_private_bytes=baseline.PrivateUsage,baseline_working_set_bytes=baseline.WorkingSetSize,
        input_file_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),positions=vertices,
        triangles=output_faces,compute_ok=bool(vertices and output_faces),valid=result.is_valid() and result.is_closed(),
        exact_source_face_provenance=False,error='',input_triangle_count=len(triangles))
    args.output.write_text(json.dumps(report,separators=(',',':'))+'\n',encoding='utf-8')
    print(json.dumps({'triangles':len(output_faces),'elapsed_seconds':elapsed,'closed':result.is_closed()}))
    return int(not report['valid'])


if __name__ == '__main__':
    raise SystemExit(main())
