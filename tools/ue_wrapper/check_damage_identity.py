"""Compare independent disk decode to census, the Blender oracle and retained packets."""
import argparse
from collections import Counter
from dataclasses import replace
import json
from pathlib import Path
import struct

import damage_identity as di
import damage_benchmark as b
import roster_census as rc


def compare(game,reader):
    entries,excluded = rc.inventory(game)
    report = json.loads((rc.OUT/'census.json').read_bytes())
    old = report['models']
    oracle = rc.reader(reader)
    variants = {}
    for name,roles in entries.items():
        raw = (game/name).read_bytes()
        if old[name]['sha256']!=rc.w.digest(raw):
            raise ValueError(f'Stale census {name}')
        g = di.read(raw)
        mesh,obj,_,count = rc.geometry(game,name,oracle)
        corners = tuple((c['index'],struct.unpack_from('<3f',c['raw'],4),c['uv'])
                        for poly in obj['polygons'] for c in poly['corners'])
        materials = tuple((poly['material'],3*i) for i,poly in enumerate(obj['polygons']))
        if count!=len(g) or g[0]!=di.Geometry(tuple(mesh.positions),materials,corners):
            raise ValueError(f'Decoder mismatch {name}')
        variants[name] = g
        old[name]['roles'] = dict(Counter(roles))
    evidence = {}
    for row in json.loads(rc.w.AUDIT.read_bytes())['results']:
        name = row['model']
        if name not in entries:
            continue
        path = rc.w.ROOT/row['packet']
        raw = path.read_bytes()
        if rc.w.digest(raw)!=row['packet_sha256']:
            raise ValueError('Stale packet')
        packet = rc.w.decode_mesh(raw,path.with_suffix('.json').read_bytes())
        g = di.Geometry(*(tuple(packet[k]) for k in ('points','polygons','corners')))
        lod = di.match(variants[name],g)
        sha = old[name]['sha256']
        key = di.identity(g,sha,lod,rc.w.METRES_PER_UNIT)
        for bad in [replace(g,corners=g.corners[1:]+g.corners[:1]),
                    replace(g,points=tuple(tuple(2*x for x in p) for p in g.points)),
                    replace(g,polygons=g.polygons[::-1])]:
            try:
                di.match(variants[name],bad)
            except ValueError:
                continue
            raise ValueError('Changed packet accepted')
        if key in (di.identity(g,sha,lod+1,rc.w.METRES_PER_UNIT),
                   di.identity(g,'replacement',lod,rc.w.METRES_PER_UNIT),
                   di.identity(g,sha,lod,1.)):
            raise ValueError('Stale identity accepted')
        evidence[name] = key
    if not {'fca','fbch','rln'}<={Path(name).stem for name in evidence}:
        raise ValueError('Missing packet control')
    # Multi-LOD negative control only, outside the preparation roster.
    levels = di.read((game/'Assets/Models/fcx/fcx.mod').read_bytes())
    if len(levels)!=3 or any(di.match(levels,g)!=i for i,g in enumerate(levels)):
        raise ValueError('LOD ambiguity')
    images = {}
    for pair in rc.PAIRS:
        for filename in pair:
            path = game/'Assets/Textures'/filename
            with rc.Image.open(path) as image:
                image.load()
                images[filename] = rc.w.digest(path.read_bytes())
    b.OUT.mkdir(parents=True,exist_ok=True)
    report.update(models={k:old[k] for k in entries},excluded=excluded,
                  verification=evidence,images=images)
    (b.OUT/'scoped.json').write_text(json.dumps(report,sort_keys=True),encoding='utf8')
    print(len(entries),'paths',len({old[k]['geometry_key'] for k in entries}),'geometries',
          len(evidence),'packets',len(images),'images',Counter(excluded.values()))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--game',type=Path,required=True)
    parser.add_argument('--reader',type=Path,required=True)
    args = parser.parse_args()
    compare(args.game,args.reader)
