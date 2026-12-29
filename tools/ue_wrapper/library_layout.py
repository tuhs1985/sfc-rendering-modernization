"""Prepare atlas chart records from disk geometry without a captured packet."""
from pathlib import Path
import json
import numpy as np
import layout_metrics as b
import damage_exterior as exterior
import damage_rotation as rotation
import damage_adaptive as adaptive
import layout_candidates as roster
from damage_projection_alignment import Mesh
from damage_resources import PAIRS,manifest
from damage_library import digest,safe,scar_factor


def images(game):
    return [digest(safe(game/'Assets/Textures'/name).read_bytes())
            for pair in PAIRS for name in pair]


def station_repair(samples,placements,reserve,tile):
    """Keep unchanged marks and refill only from independently qualified positions."""
    pack=rotation.pack
    keep=[]
    for mark in placements:
        stats=samples.measure(mark['uv'],mark['region'],tile)
        if stats['coverage'][2] and pack.retry.needs_retry(stats):
            continue
        keep.append(mark)
    lost=len(placements)-len(keep)
    if not lost:
        return placements,0,0
    target=pack.coverage(pack.layers(samples,placements),samples.size)
    result=pack.fill(pack.layers(samples,keep),pack.layers(samples,reserve),samples.size,target)
    return keep+[reserve[i] for i in result['added']],lost,len(result['added'])


class VariantGeometry:
    """One dedicated child, one verified source/LOD/profile. Never cache stamp results."""
    def __init__(self):
        self.key=None
        self.skin=self.samples=self.thickness=None
        self.projections={}
        self.free=64*1024**2

    def bind(self,key):
        if self.key!=key:
            self.__init__()
            self.key=key

    def distances(self,tri,faces,points):
        # Adaptive sampling uses a fixed seed, but verify the sampled positions.
        token=(digest(faces.tobytes()),digest(points.tobytes()))
        if self.thickness is None or self.thickness[0]!=token:
            self.thickness=(token,roster.normal_distances(tri,faces,points))
        return self.thickness[1]

    def project(self,xyz,view):
        key=(xyz.shape,xyz.dtype.str,digest(xyz.tobytes()),view)
        if key in self.projections:
            yield from self.projections[key]
            return
        rows=[]
        left=self.free
        for ids,weights in b.samples(xyz,view):
            left-=ids.nbytes+weights.nbytes
            if left>=0:
                rows.append((ids,weights))
            else:
                rows.clear()
            yield ids,weights
        if left>=0:
            self.free=left
            self.projections[key]=rows


def generate(game,work,geometry,profile,variant,family,art,cache=None):
    # One worker process owns the preparation modules and current source snapshot.
    source=manifest(game,work)
    b.rc.initialize_art(json.dumps(profile).encode(),source)
    if images(game)!=art:
        raise ValueError('Damage artwork changed during preparation')
    options=b.rc.options
    mesh=Mesh(list(geometry.points),[[geometry.corners[start+i][0] for i in range(3)]
                                     for _,start in geometry.polygons])
    xyz=b.xyz_m(mesh)
    factor=scar_factor(np.ptp(xyz,axis=(0,1)).max(),family)
    tile=options['tile']*.625*options['scar_scale']*factor
    if not np.isfinite(tile) or tile<=0:
        raise ValueError('Invalid physical tile')
    project=cache.project if cache is not None else b.samples
    if cache is None or cache.samples is None:
        skin=exterior.skin(mesh,96)
        samples=rotation.pack.retry.Samples(skin,(24,280,0),family)
        if cache is not None:
            cache.skin,cache.samples=skin,samples
    else:
        skin,samples=cache.skin,cache.samples
    marks,pool=roster.initial(mesh,factor,variant,tile=tile,density=options['density'],project=project)
    visible=set(skin.parent)
    marks,pool=([m for m in seq if visible.intersection(m['uv'])] for seq in (marks,pool))
    if not marks:
        raise ValueError('No supported placements')
    reserve=[] if family==1 else None
    report,_,updated,added=rotation.pack.repack(samples,marks,set(),pool,tile,reserve=reserve)
    base=updated+added
    if family==0:
        reference=adaptive.REFERENCE
        try:
            adaptive.REFERENCE=reference*(options['density']/2.)
            base,_=adaptive.local(mesh,samples,base,report,tile,tile/8,
                                  cache.distances if cache is not None else roster.normal_distances,variant)
        finally:
            adaptive.REFERENCE=reference
    placements=rotation.diversify(samples,base,tile,variant)
    if placements:
        checks=[roster.validate(skin,base,placements,[],view,project=project) for view in b.VIEWS[-2:]]
        if not all(check['within'] for check in checks):
            placements=base
        coverage=np.mean([check['final' if placements is not base else 'before']
                          for check in checks],axis=0).tolist()
    repair={}
    if family==1 and placements:
        placements,rejected,refilled=station_repair(samples,placements,reserve,tile)
        if placements and rejected:
            checks=[roster.validate(skin,placements,placements,[],view) for view in b.VIEWS[-2:]]
            coverage=np.mean([check['final'] for check in checks],axis=0).tolist()
        repair=dict(station_rejected=rejected,station_refilled=refilled)
    if not placements:
        raise ValueError('No supported charts')
    # Store source-face addresses and barycentric subtriangles, never source models.
    charts=[]
    for mark in placements:
        rows=[]
        for face,uv in sorted(mark['uv'].items()):
            rows.append([int(skin.parent[face]),skin.bary[face].tolist(),uv.tolist()])
        if rows:
            charts.append(dict(region=int(mark['region']),rows=rows))
    return dict(faces=len(mesh.triangles),charts=charts,coverage=coverage,**repair,
                residual=sum(bool(r['residual']) for r in report['changes']))
