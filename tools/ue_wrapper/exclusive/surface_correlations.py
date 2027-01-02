"""Extra offline checks for WORK-001. A pattern fit is never a GPU or source receipt.

Use the exact local meshes as hypotheses. Test against each observed interval,
not just the first appearance. Never associate resources across processes,
extrapolate a missing owner, infer a UI role from residue, or describe a
model name as a unique projectile ID. The test copy is opened read-only.
"""
from collections import Counter, defaultdict
import hashlib
from itertools import takewhile
from pathlib import Path
import struct

import numpy as np

from draw_visibility import model
from operation_trace import demand
import review_models as models
from surface_routes import matches

MODS={
    'kff/kff_brk.mod':'25751e698c1da8b89780cf954756ae88845e68808b96f1e67e88d439cad3c924',
    'space/space04.mod':'dd6e81ded4f733edaf410faaeb8860d19af8bad27dd868525a5d02e998067428',
    'missile/missile.mod':'e89e7eb79772ada83963d97bb8e70d304047fb1b357af236a873fa715cdab299',
}
# Homogeneous D3D clip volume (-w <= x,y <= w, 0 <= z <= w).
PLANES=np.array([[1,0,0,1],[-1,0,0,1],[0,-1,0,1],[0,1,0,1],[0,0,1,0],[0,0,-1,1]])


def clipped_indices(polygons):
    """Sutherland-Hodgman against just the crossed planes. Counts after triangulation."""
    distances=polygons@PLANES.T
    counts=Counter()
    for i in np.flatnonzero(~(distances<0).all(axis=1).any(axis=1)):
        vertices=list(polygons[i])
        for p in np.flatnonzero((distances[i]<0).any(axis=0)):
            fresh=[]
            for a,b in zip(vertices,vertices[1:]+vertices[:1]):
                x,y=PLANES[p]@a,PLANES[p]@b
                if x>=0:
                    fresh.append(a)
                if x*y<0:
                    fresh.append(a+(b-a)*x/(x-y))
            vertices=fresh
        if len(vertices)>2:
            counts[int(i)]=3*(len(vertices)-2)
    return counts


def grouped(draws):
    """Merge only consecutive cuts on exactly the same indexed texture."""
    result=[]
    for e in draws:
        demand(e.op==2 and e.g==1 and e.f and not e.f%3,'Unexpected triangle range')
        if result and result[-1][0]==e.d:
            result[-1][1]+=e.f
        else:
            result.append([e.d,e.f])
    return result


def end_of_pass(draws,at,indices):
    demand(at<len(draws) and indices>0,'Missing pass')
    tex=draws[at].d
    while at<len(draws) and draws[at].d==tex and indices>0:
        demand(draws[at].op==2 and draws[at].g==1 and draws[at].f>0
               and not draws[at].f%3,'Unsupported cut')
        indices-=draws[at].f
        at+=1
    demand(indices==0,'Partial or merged pass')
    return at,tex


def sample(root,name):
    p=root/name
    demand(not Path(name).is_absolute() and '..' not in Path(name).parts and p.is_file()
           and p.resolve()==p and p.is_relative_to(root),'Unknown model input')
    return p


def dimensions(root,name):
    with sample(root,name).open('rb') as stream:
        data=stream.read(26)
    demand(len(data)==26 and data[:2]==b'BM' and struct.unpack_from('<I',data,14)[0]>=40,
           'Unsupported material image')
    w,h=struct.unpack_from('<ii',data,18)
    demand(w>0 and h,'Missing dimensions')
    return [w,abs(h)]


class LocalModel:
    def __init__(self,root,name):
        # review_origins.model_index loads the project's existing MOD parser.
        import prepared_break
        import break_preload
        raw=sample(root,name).read_bytes()
        demand(hashlib.sha256(raw).hexdigest()==MODS[name],'Local model changed')
        geom,_=prepared_break.decode(raw,0)
        self.materials=break_preload.materials(raw)
        self.points=np.column_stack((geom.points,np.ones(len(geom.points))))
        self.triangles=np.array([v[0] for v in geom.corners]).reshape(-1,3)
        self.faces=np.array([m for m,_ in geom.polygons])
        self.anchors=self.points[self.triangles[:,0],:3]
        # Use original per-face, not interpolated vertex, normals.
        block=next(s for tag,s in break_preload.sections(raw) if tag==b'MOD0')
        self.normals=np.ndarray((len(self.faces),3),'<f4',block,
                                16+12*len(self.points)+16,(112,4)).copy()

    def projected(self,cam,pose):
        view,proj=np.reshape(cam[:32],(2,4,4))
        return self.points@(proj@view@np.reshape(pose,(4,4))).T

    def surface(self,cam,pose,first,count):
        demand(0<=first<first+count<=len(self.faces),'Foreign surface range')
        s=slice(first,first+count)
        mv=np.reshape(cam[:16],(4,4))@np.reshape(pose,(4,4))
        eye=np.linalg.solve(mv,[0.,0.,0.,1.])[:3]
        mask=np.einsum('ij,ij->i',self.normals[s],eye-self.anchors[s])>0
        use=self.triangles[s][mask]
        x,y,z,w=self.projected(cam,pose)[use.ravel()].T
        demand(len(use) and np.all((w>0)&(np.abs(x)<=w)&(np.abs(y)<=w)&(z>=0)&(z<=w)),
               'Clipped, invalid or empty source')
        return self.faces[s][mask]


def indexed_materials(rows,materials,bindings):
    """Names join the intact model and BRK even though their material tables differ."""
    runs=[]
    for j in (2,1):
        ids=[bindings[materials[i][j]] for i in rows]
        start=np.r_[0,np.flatnonzero(np.diff(ids))+1]
        runs.extend((ids[i],3*int(n)) for i,n in zip(start,np.diff(np.r_[start,len(ids)])))
    return runs


class Correlations:
    """Count disjoint related draws only. Leave everything else unclassified."""
    def __init__(self,root,library,stream,meshes):
        self.root=root
        self.meshes=meshes
        self.calls=defaultdict(list)
        for row in models.ROW.iter_unpack(stream):
            self.calls[row[0]].append(row)
        self.spans=Counter()
        self.indices=Counter()
        self.counts=Counter()
        self.surfaces={}
        self.by_owner={}
        self.resources={}
        self.residue=Counter()
        self.bound=Counter()
        self.initial=Counter()
        self.main_count=0
        self.pairs={}
        self.controls=Counter()
        for g in library['submissions']:
            name='space/space04.mod' if g['route']=='alternate' else 'kff/kff_brk.mod'
            demand([(s.lower(),v) for s,v in g['matches']]==[(name,0)],'Ambiguous model or LOD')
        self.sky=LocalModel(root,'space/space04.mod')
        self.brk=LocalModel(root,'kff/kff_brk.mod')
        self.missile=LocalModel(root,'missile/missile.mod')
        demand(len(self.missile.materials)==1,'New missile material layout')

    def link(self,key,resource):
        demand(resource and self.resources.setdefault(key,resource)==resource,
               'Unstable texture association')

    def check_space(self,draws,cam,row):
        demand(row[3]==4 and row[2]==1 and len(self.sky.faces)==row[4],
               'Unverified alternate camera path')
        points=self.sky.projected(cam,model(row[-2]))
        counts=Counter()
        for i,n in clipped_indices(points[self.sky.triangles]).items():
            counts[self.sky.materials[self.sky.faces[i]][1]]+=n
        # There is a non-indexed prefix before this scene's first two passes.
        demand(draws[0].op==1,'Unexpected scene prefix')
        batch=list(takewhile(lambda e:e.op==2,draws[1:]))
        runs=grouped(batch)
        demand(counts and [n for _,n in runs]==[sum(counts.values()),*counts.values()],
               'Incompatible alternate camera cuts')
        for name,(resource,_) in zip(counts,runs[1:],strict=True):
            self.link('space/'+name,resource)
        return 1+len(batch)

    def intact(self,epoch,bindings):
        for rev,(mesh,_,_) in self.meshes.items():
            refs=mesh['refs']
            names={}
            for item in refs['resources']:
                tex=bindings[(epoch,refs['owner_epoch'],rev,item['id'])]
                names[item['requested'].casefold()]=tex
                self.link(item['filename'].lower(),tex)
            demand(len(set(names.values()))==len(refs['resources']),'Missing or shared texture')
            self.surfaces[rev]=names
            self.by_owner[refs['owner_epoch']]=names

    def check_piece(self,draws,cam,row):
        _,_,parent,_,start,_,_,_=models.provenance(row[-1],row[4],5)
        faces=self.brk.surface(cam,model(row[-2]),start,row[4])
        runs=indexed_materials(faces,self.brk.materials,self.by_owner[parent])
        solutions=[(a,b) for a,b,bound in matches(draws,runs) if all(t==u for t,u in bound.items())]
        demand(len(solutions)==1,'Breakup surface is ambiguous')
        lo,mid=solutions[0]
        hi,first=end_of_pass(draws,mid,len(faces)*3)
        hi,second=end_of_pass(draws,hi,len(faces)*3)
        demand(first!=second and self.pairs.setdefault('following_piece',[first,second])==[first,second],
               'Different repeated passes following a piece')
        return lo,mid,hi

    def check_missile(self,draws,cam,row,cursor,outputs):
        demand(row[-1].rstrip(b'\0')==b'missile.mod' and row[4]==len(self.missile.faces),
               'Unverified other model')
        n=3*len(self.missile.surface(cam,model(row[-2]),0,row[4]))
        # Derive from two previously unseen preparations at first use. Both
        # dimensions are identical. No single binding is assigned a shader role.
        if 'named_model' not in self.pairs:
            sizes=[dimensions(self.root,'missile/'+name+'.bmp') for name in self.missile.materials[0][1:]]
            demand(sizes[0]==sizes[1],'Revisit missile hypothesis')
            found=[]
            for e in draws[cursor:]:
                t=outputs.get(e.d)
                if t and t['produced'][0]==e.frame and t['viewport']==sizes[0] and e.d not in found:
                    found.append(e.d)
            demand(len(found)==2,'Ambiguous initial named-model pair')
            self.pairs['named_model']=found
        a,b=self.pairs['named_model']
        lo=next((j for j in range(cursor,len(draws)) if draws[j].d==a),None)
        demand(lo is not None,'Missing named-model pass')
        mid,left=end_of_pass(draws,lo,n)
        hi,right=end_of_pass(draws,mid,n)
        demand((left,right)==(a,b),'Named-model pair changed')
        if hi<len(draws) and draws[hi].op==2 and draws[hi].f==6:
            self.controls['six_after_named']+=1
            self.controls['six_after_named_last']+=int(hi==len(draws)-1)
        return lo,hi

    def observe(self,main,labels,entry,bindings,outputs):
        f,_,cams,_,_,_=entry
        taken=[label.startswith('candidate_') for label in labels]
        def tally(a,b,role):
            demand(0<=a<b<=len(main) and not any(taken[a:b]),'Overlap in pattern inventory')
            taken[a:b]=[True]*(b-a)
            self.spans[role]+=b-a
            self.indices[role]+=sum(e.f for e in main[a:b])
            self.counts[role]+=1
        samples=self.calls.pop(f.seq)
        demand(cams['first']==cams['unqualified'] and cams['first'],'Unknown alternate view')
        k=self.check_space(main,cams['unqualified'],samples[0])
        tally(1,k,'alternate')
        if len(samples)>1:
            demand(cams['begin']==cams['draw'] and cams['draw'],'Unknown model view')
            if not self.surfaces:
                self.intact(f.epoch,bindings)
        cursor=k
        for row in samples[1:]:
            demand(row[5]&models.SAME_VIEW,'Unverified secondary camera')
            if row[3]==5:
                lo,mid,hi=self.check_piece(main,cams['draw'],row)
                tally(lo,mid,'break_base')
                tally(mid,hi,'break_following')
            elif row[3]==6:
                continue  # Exact pair and piece verified by review_models before this pass.
            else:
                demand(row[3]==1,'Unexpected unnamed model')
                lo,hi=self.check_missile(main,cams['draw'],row,cursor,outputs)
                tally(lo,hi,'named_model')
            demand(lo>=cursor,'Reordered model')
            cursor=hi
        self.main_count+=len(main)
        for draw,used,label in zip(main,taken,labels,strict=True):
            if not used:
                self.residue[('indexed_' if draw.op==2 else 'draw_')+label]+=1
            if draw.d in outputs:
                self.bound['associated_range' if used else 'remaining_range']+=1
            else:
                self.initial[str(draw.d)]+=1

    def report(self,patterns,book):
        demand(not self.calls and not patterns.counts['changed_bindings'],'Unreviewed calls or unstable mapping')
        for key,resource in self.resources.items():
            path='assets/models/'+key+'.bmp' if key.startswith('space/') else key
            demand(path.startswith('assets/models/') and path.endswith('.bmp')
                   and dimensions(self.root,path[len('assets/models/'):])==book.outputs[resource]['viewport'],
                   'Incompatible local texture dimensions')
        demand(self.spans['named_model']==sum(book.outputs[i]['bindings'] for i in self.pairs['named_model'])
               and self.spans['break_following']==sum(book.outputs[i]['bindings'] for i in self.pairs['following_piece']),
               'Additional bindings outside observed model groups')
        linked=[*self.resources.values(),*self.pairs['named_model'],*self.pairs['following_piece']]
        demand(len(linked)==len(set(linked)) and set(linked)<=book.outputs.keys(),'Conflicting texture fits')
        demand(sum(self.bound.values())==sum(r['bindings'] for r in book.outputs.values())
               and sum(self.bound.values())+sum(self.initial.values())==self.main_count
               and not patterns.counts['overlap_or_reorder'],'Unexplained binding or double-count')
        return dict(attempts=self.spans,indices=self.indices,groups=self.counts,
                    main=self.main_count,remaining=sum(self.residue.values()),by_position=self.residue,
                    prepared_bindings=self.bound,other_slot_zero=self.initial,
                    ship_textures={str(k):len(v) for k,v in self.surfaces.items()},
                    local_bmp_checks=len(self.resources)+2,controls=self.controls,
                    by_shape=self.pairs,associated=len(linked),
                    other_targets=sorted(book.outputs.keys()-set(linked)),source_classified=False,
                    scope='Geometry and shape comparisons only. A material fit is not proof of use.')
