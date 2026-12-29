"""Projected area measurements for placement and validation."""
import numpy as np
import layout_inputs as rc
from damage_surface import Surface

TILE = 78.125
VIEWS = [(12,280,0), (12,420,0), (24,420,0), (24,420,37), (24,420,113)]


def xyz_m(mesh):
    return np.asarray(mesh.positions)[mesh.triangles]*rc.w.METRES_PER_UNIT


def areas(xyz):
    return np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)/2


def refine(mesh):
    pts = list(mesh.positions)
    faces, mid = [], {}
    for i,j,k in mesh.triangles:
        for x,y in ((i,j),(j,k),(k,i)):
            if (x,y) not in mid:
                mid[x,y] = mid[y,x] = len(pts)
                pts.append(tuple((np.array(pts[x])+pts[y])*.5))
        a,b,c = mid[i,j],mid[j,k],mid[k,i]
        faces.extend([(i,a,c),(a,j,b),(c,b,k),(a,b,c)])
    return rc.Mesh(pts,faces)


def summary(rows):
    # Resample entire directions, never pretend adjacent pixels are independent.
    rows = np.asarray(rows,float)
    draw = np.random.default_rng(17).integers(len(rows),size=(1000,len(rows)))
    sums = rows[draw].sum(1)
    interval = np.percentile(100*sums[:,1:]/sums[:,:1],[2.5,97.5],axis=0)
    return dict(percent=(100*rows[:,1:].sum(0)/rows[:,0].sum()).round(6).tolist(),
                interval=interval.round(6).tolist(), pixels=int(rows[:,0].sum()))


def samples(xyz, view):
    count,size,angle = view
    c,s = np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
    return rc.visible_samples(xyz@np.array([[c,-s,0],[s,c,0],[0,0,1]]),size,count)
