"""Opt-in UE damage rest frames; no native wire/source geometry interpretation change.

Runs once in the existing definition-preparation worker. Frames are per binding;
geometry-pair proofs are cached independently of owner and survive retirement.
"""
from dataclasses import replace
import hashlib
import math
from damage_projection_alignment import Mesh, qualify_piece_alignment

METRES_PER_UNIT=305/15.897722721099854

def mesh(asset):
    return Mesh(asset.positions,tuple(tuple(asset.corners[start+i][0] for i in range(3))
                                    for _,start in asset.polygons))

class ProjectionFrames:
    def __init__(self):
        self.session=None
        self.bindings={}
        self.proofs={}
        # Single-use handoff to the surface fitter on this same worker.
        self.pending_alignment={}

    def frame(self,reader,revision):
        if self.session is not None and self.session!=reader.session:
            raise ValueError('Damage projection session changed')
        self.session=reader.session
        if revision in self.bindings:
            row=self.bindings[revision]
            return dict(row,offset=list(row['offset']))
        content,owner,_,_=reader.revisions[revision]
        fragment=reader.origins[revision].get('fragment')
        root=fragment.get('parent_owner_epoch') if fragment else owner
        row=dict(schema='sfc.ue.damage-rest.v1',session=reader.session,owner_epoch=owner,
                 revision=revision,root_owner_epoch=root,qualified=not bool(fragment),
                 scale=1.,offset=[0.,0.,0.],reason='intact object-local rest frame')
        # No runtime hash randomization or pointer-derived seed. Parent and all
        # children receive the same deterministic value in this session.
        row['seed']=int.from_bytes(hashlib.sha256(f'{reader.session}:{root}'.encode()).digest()[:4],'little')
        self.pending_alignment.clear()
        if fragment:
            # LOD changes can allocate several revisions for a single owner.
            # Count distinct proven geometries, not transport revisions.
            parents={}
            for r,(candidate,epoch,_,_) in reader.revisions.items():
                if epoch!=root or reader.origins[r].get('fragment'):continue
                a=reader.assets[candidate]
                identity=getattr(a,'geometry_content',None) or candidate
                if identity not in parents or r<parents[identity][0]:parents[identity]=(r,a)
            row.update(qualified=False,reason='parent revision missing or ambiguous')
            matches=[]
            b=reader.assets[content]
            for identity,(parent_revision,a) in parents.items():
                key=(identity,getattr(b,'geometry_content',None) or content)
                if key not in self.proofs:
                    alignment=qualify_piece_alignment(mesh(a),mesh(b))
                    if alignment.qualified:
                        self.pending_alignment[key]=alignment
                    self.proofs[key]=replace(alignment,vertex_maps=())
                proof=self.proofs[key]
                if proof.qualified:matches.append((parent_revision,proof))
                elif len(parents)==1:row.update(reason=proof.reason)
            if len(matches)==1:
                parent_revision,proof=matches[0]
                row.update(qualified=True,reason=proof.reason,parent_revision=parent_revision,
                           scale=proof.scale,offset=list(proof.translation),max_error=proof.max_position_error)
        # Parent admission can lag the fragment. A failed lookup is transient.
        if not fragment:self.bindings[revision]=row
        return dict(row,offset=list(row['offset']))

# Independent CPU reference for shader fixtures. Coordinates stay object/rest
# local; camera and actor transforms are deliberately absent.
def projection_coordinates(position,frame):
    return tuple((position[i]*frame['scale']+frame['offset'][i])*METRES_PER_UNIT for i in range(3))

def axis_weights(normal,mode,sharpness=4):
    a=tuple(abs(n) for n in normal)
    if max(a)<=0:raise ValueError('Zero projection normal')
    if mode=='Hard-axis':
        # Treat only near-equal dominant components as ties. Qualified rest
        # geometry can differ by float capture rounding; priority is X,Y,Z.
        peak=max(a);axis=next(i for i in range(3) if a[i]/peak>=1-1e-5)
        return tuple(int(i==axis) for i in range(3))
    if mode!='Triplanar' or not math.isfinite(sharpness) or not 1<=sharpness<=32:
        raise ValueError('Projection mode/sharpness')
    # Normalize first to avoid overflow for large source normals.
    w=tuple((v/max(a))**sharpness for v in a)
    return tuple(v/sum(w) for v in w)

def blend_samples(weights,rgba,emission,roughness):
    alpha=sum(w*c[3] for w,c in zip(weights,rgba));denom=max(alpha,1e-8)
    def channel(samples,n):return tuple(sum(weights[k]*rgba[k][3]*samples[k][i] for k in range(3))/denom for i in range(n))
    rgb=channel(rgba,3);si=channel(emission,3)
    rough=sum(weights[k]*rgba[k][3]*roughness[k] for k in range(3))/denom
    return rgb+(alpha,),si,rough


def volume_coverage(p, start=0., stop=.05):
    """CPU fixture for SourceLitVolume. Input is rotated rest position in tiles."""
    x,y,z=p
    u=11*x+1.3*math.sin(17*y+3*z)
    v=13*y+1.3*math.sin(19*z+4*x)
    w=12*z+1.3*math.sin(16*x+5*y)
    field=(math.sin(u)*math.cos(v)+math.sin(v)*math.cos(w)+math.sin(w)*math.cos(u)
           +.26*math.sin(3*u+2*v)*math.cos(4*w-v)
           +.12*math.sin(9*v-7*w)*math.cos(8*u+w)
           +.05*math.sin(19*w+11*u)*math.cos(21*v-u))
    def coverage(threshold):
        value=max(0.,min(1.,field-threshold))
        if value<=start: return 0.
        if value>=stop: return 1.
        t=(value-start)/(stop-start)
        return t*t*(3-2*t)
    return tuple(coverage(t) for t in (1.19,.88,.50))
