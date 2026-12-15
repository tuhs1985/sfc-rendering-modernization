"""Offline, provenance-constrained skin correspondence. Not a live adapter."""
from dataclasses import dataclass
import numpy as np


def mesh_arrays(doc):
    positions=np.asarray(doc['positions'],dtype=float)
    triangles=np.asarray(doc['triangles'])
    if positions.ndim!=2 or positions.shape[1]!=3 or not np.isfinite(positions).all():
        raise ValueError('invalid positions')
    if triangles.ndim!=2 or triangles.shape[1]!=3 or triangles.dtype.kind not in 'iu':
        raise ValueError('invalid triangle indices')
    if triangles.size and (triangles.min()<0 or triangles.max()>=len(positions)):
        raise ValueError('triangle outside positions')
    return positions,triangles.astype(np.int64)


@dataclass
class Correspondence:
    source_positions: np.ndarray
    source_triangles: np.ndarray
    proxy_positions: np.ndarray
    proxy_triangles: np.ndarray
    source_face_ids: np.ndarray
    barycentric: np.ndarray
    inverse: np.ndarray
    report: dict

    def locate(self,face,weights,tolerance=1e-7):
        """Return all containing cells; shared-edge ambiguity remains explicit."""
        w=np.asarray(weights,dtype=float)
        if w.shape!=(3,) or not np.isfinite(w).all() or abs(w.sum()-1)>tolerance:
            raise ValueError('invalid source barycentric coordinate')
        if w.min()<-tolerance or w.max()>1+tolerance:
            raise ValueError('source point outside triangle')
        hits=[]
        for cell in np.flatnonzero(self.source_face_ids==face):
            local=w@self.inverse[cell]
            if local.min()>=-tolerance and local.max()<=1+tolerance:
                hits.append((int(cell),local))
        return hits


def qualify(source,proxy,*,tolerance=1e-7):
    """Require an explicit source face; never project to an unrelated nearest hull."""
    if not np.isfinite(tolerance) or tolerance<=0:raise ValueError('invalid tolerance')
    if source.get('units')!='sfc-native' or proxy.get('units')!='sfc-native':
        raise ValueError('coordinate units changed')
    if proxy.get('compute_ok') is not True or proxy.get('valid') is not True:
        raise ValueError('skin operation not qualified')
    if source.get('input_sha256')!=proxy.get('input_sha256') or not source.get('input_sha256'):
        raise ValueError('skin source identity mismatch')
    p,t=mesh_arrays(source);q,u=mesh_arrays(proxy)
    ids=np.asarray(proxy['source_face_ids'])
    if ids.shape!=(len(u),) or ids.dtype.kind not in 'iu' or (ids<0).any() or (ids>=len(t)).any():
        raise ValueError('invalid source-face provenance')
    b=[];maximum_plane=maximum_vertex=0.;minimum_weight=1.;flipped=0
    for cell,face in enumerate(ids):
        original=p[t[face]];points=q[u[cell]]
        edges=(original[1:]-original[0]).T
        if np.linalg.matrix_rank(edges)<2:raise ValueError('degenerate source face')
        local=np.linalg.lstsq(edges,(points-original[0]).T,rcond=None)[0].T
        weights=np.column_stack((1-local.sum(1),local))
        error=np.linalg.norm(weights@original-points,axis=1)
        maximum_plane=max(maximum_plane,float(error.max()))
        minimum_weight=min(minimum_weight,float(weights.min()))
        if error.max()>tolerance or weights.min()<-tolerance or weights.max()>1+tolerance:
            raise ValueError(f'proxy cell {cell} left source face {face}')
        old_normal=np.cross(*edges.T)
        new_normal=np.cross(points[1]-points[0],points[2]-points[0])
        if np.linalg.norm(new_normal)<=tolerance*tolerance:raise ValueError('degenerate proxy face')
        if old_normal@new_normal<=0:flipped+=1
        b.append(weights)
    bary=np.asarray(b)
    if len(bary)==0:raise ValueError('empty proxy')
    if flipped:raise ValueError('proxy orientation changed relative to source')
    inverse=np.linalg.inv(bary)
    return Correspondence(p,t,q,u,ids.astype(np.int64),bary,inverse,
        dict(schema='sfc.wrap-correspondence.diagnostic.v1',cells=len(u),
             original_faces=len(t),represented_faces=len(set(ids.tolist())),
             max_plane_error_source_units=maximum_plane,min_barycentric_weight=minimum_weight,
             tolerance_source_units=tolerance,orientation_flips=flipped,
             scope='Offline source-face containment only; not union/topology or rendering acceptance'))


def fit_corner_field(correspondence,proxy_uv,proxy_regions):
    """Fit current three-corner storage; report error rather than accepting it."""
    c=correspondence
    uv=np.asarray(proxy_uv,dtype=float).reshape(-1,3,2)
    region=np.asarray(proxy_regions).reshape(-1,3)
    if len(uv)!=len(c.proxy_triangles) or len(region)!=len(uv) or not np.isfinite(uv).all():
        raise ValueError('invalid proxy field extent')
    if not (region==region[:,:1]).all():raise ValueError('region varies inside proxy triangle')
    out=np.zeros((len(c.source_triangles),3,2));out_region=np.full((len(out),3),-1,dtype=int)
    errors=[];multi=[];rank_fail=[]
    for face in sorted(set(c.source_face_ids.tolist())):
        cells=np.flatnonzero((c.source_face_ids==face)&(region[:,0]>=0))
        if not len(cells):continue
        regions=set(region[cells,0].tolist())
        if len(regions)!=1:multi.append(face);continue
        a=c.barycentric[cells].reshape(-1,3);b=uv[cells].reshape(-1,2)
        field,_,rank,_=np.linalg.lstsq(a,b,rcond=None)
        if rank<3:rank_fail.append(face);continue
        residual=np.linalg.norm(a@field-b,axis=1)
        errors.append(dict(source_face=face,max_uv_error=float(residual.max())))
        out[face]=field;out_region[face]=next(iter(regions))
    return dict(uv=out.reshape(-1,2).tolist(),regions=out_region.reshape(-1).tolist(),
                report=dict(max_uv_error=max((e['max_uv_error'] for e in errors),default=0.),
                            face_errors=errors,multiple_stamp_faces=multi,rank_failures=rank_fail,
                            scope='Corner-field approximation only; masked original-art sampling still required'))
