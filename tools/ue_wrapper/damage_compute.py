"""OpenCL 1.2 backend for short-lived preparation workers. No editor dependency."""
import ctypes as ct
from collections import defaultdict
from time import perf_counter as clock
import numpy as np
import library_atlas as atlas
from damage_kernels import SOURCE

ptr=ct.c_void_p
size=ct.c_size_t


def select_device(cl):
    count=ct.c_uint()
    if cl.clGetPlatformIDs(0,None,ct.byref(count)) or not count.value:
        raise RuntimeError('No OpenCL platform')
    platforms=(ptr*count.value)()
    if cl.clGetPlatformIDs(count.value,platforms,None):
        raise RuntimeError('OpenCL enumeration failed')
    choices=[]
    for platform in platforms:
        if cl.clGetDeviceIDs(ptr(platform),ct.c_ulonglong(4),0,None,ct.byref(count)) or not count.value:
            continue
        devices=(ptr*count.value)()
        if cl.clGetDeviceIDs(ptr(platform),ct.c_ulonglong(4),count.value,devices,None):
            continue
        for address in devices:
            dev=ptr(address)
            def info(code):
                value=ct.c_uint64()
                if cl.clGetDeviceInfo(dev,code,size(8),ct.byref(value),None):
                    return 0
                return value.value
            # Available GPU, compiler, FP64, 128-wide groups, bounded allocation.
            if (info(0x1027) and info(0x1028) and info(0x1032) and info(0x1004)>=128
                    and info(0x1010)>=64*1024**2 and info(0x101f)>=512*1024**2):
                choices.append((info(0x101f),dev))
    if not choices:
        raise RuntimeError('No suitable OpenCL GPU')
    return max(choices,key=lambda item:item[0])[1]


class Device:
    """One context per child. Process exit releases the context and driver resources."""
    hybrid=True

    def __init__(self):
        self.cl=ct.WinDLL('OpenCL.dll',winmode=0x800)
        for name in ('Context','CommandQueue','ProgramWithSource','Kernel','Buffer'):
            getattr(self.cl,'clCreate'+name).restype=ptr
        dev=select_device(self.cl)
        buf=ct.create_string_buffer(8192)
        self.check(self.cl.clGetDeviceInfo(dev,0x102b,size(len(buf)),buf,None))
        self.name=buf.value.decode(errors='replace')
        ctx=self.ctx=ptr(self.cl.clCreateContext(None,1,ct.byref(dev),None,None,None))
        if not ctx:
            raise RuntimeError('OpenCL context failed')
        self.q=ptr(self.cl.clCreateCommandQueue(ctx,dev,ct.c_ulonglong(0),None))
        src=ct.c_char_p(SOURCE)
        program=ptr(self.cl.clCreateProgramWithSource(ctx,1,ct.byref(src),None,None))
        if not self.q or not program:
            raise RuntimeError('OpenCL initialization failed')
        if self.cl.clBuildProgram(program,1,ct.byref(dev),b'-cl-std=CL1.2',None,None):
            self.cl.clGetProgramBuildInfo(program,dev,0x1183,size(len(buf)),buf,None)
            raise RuntimeError(buf.value)
        self.kernels={n:ptr(self.cl.clCreateKernel(program,n.encode(),None)) for n in ['fit','paint','visibility']}
        if not all(self.kernels.values()):
            raise RuntimeError('Missing preparation kernel')
        self.buffers={}
        self.cost=defaultdict(float)

    @staticmethod
    def check(code):
        if code:
            raise RuntimeError('OpenCL status '+str(code))

    def buffer(self,key,a,upload=True):
        if not 0<a.nbytes<=64*1024**2:
            raise ValueError('GPU buffer outside worker budget')
        buf,capacity=self.buffers.get(key,(None,0))
        if capacity<a.nbytes:
            if buf:
                self.check(self.cl.clReleaseMemObject(buf))
            buf=ptr(self.cl.clCreateBuffer(self.ctx,ct.c_ulonglong(1),size(a.nbytes),None,None))
            if not buf:
                raise MemoryError(key)
            self.buffers[key]=(buf,a.nbytes)
        if upload:
            assert a.flags.c_contiguous
            t=clock()
            self.check(self.cl.clEnqueueWriteBuffer(self.q,buf,1,size(0),size(a.nbytes),ptr(a.ctypes.data),0,None,None))
            self.cost['upload']+=clock()-t
        return buf

    def run(self,name,n,out,buf,*args):
        kernel=self.kernels[name]
        for i,arg in enumerate(args):
            self.check(self.cl.clSetKernelArg(kernel,i,size(ct.sizeof(arg)),ct.byref(arg)))
        t=clock()
        self.check(self.cl.clEnqueueNDRangeKernel(self.q,kernel,1,None,ct.byref(size(n)),
                   ct.byref(size(128)) if name=='paint' else None,0,None,None))
        self.check(self.cl.clFinish(self.q))
        self.cost['kernel_sync']+=clock()-t
        t=clock()
        if out.nbytes>self.buffers[buf][1]:
            raise ValueError('Readback exceeds buffer')
        buf=self.buffers[buf][0]
        self.check(self.cl.clEnqueueReadBuffer(self.q,buf,1,size(0),size(out.nbytes),ptr(out.ctypes.data),0,None,None))
        self.cost['readback']+=clock()-t
        self.cost['calls']+=1
        return out


    def ensure_pack(self,pack):
        if getattr(self,'shape',None)==pack.shape:
            return
        self.cells={k:i for i,k in enumerate(pack.stamps)}
        data=np.stack([s.alpha_planes for s in pack.stamps.values()]).astype(np.float64)
        self.all=self.buffer('all',data)
        self.shape=pack.shape

    def raster(self,pack,normals,xyz,layout,density,support,width=1024,height=4096,*,by_chart,fit,frame):
        if not (frame and by_chart and fit and np.isfinite(density) and density>0):
            raise ValueError('Unsupported GPU raster')
        by_face=defaultdict(list)
        repair=set()
        geometry=xyz[...,[2,0,1]]*[-1,1,1]
        n=normals[...,[2,0,1]]*[-1,1,1]
        tangent=np.cross(np.where(abs(n[:,:,2:3])<.9,[0,0,1],[0,1,0]),n)
        tangent/=np.maximum(np.linalg.norm(tangent,axis=-1,keepdims=True),1e-12)
        for i,c in enumerate(layout['charts']):
            stamp=pack.stamps[c['key']]
            for face,tri,uv in c['rows']:
                tri=np.asarray(tri)
                uv=np.asarray(uv)
                if abs(np.linalg.det(tri))<1e-12:
                    raise ValueError('Degenerate subtriangle')
                outside=(abs(tri[[[1,2],[2,0],[0,1]]])<1e-7).all(1).any(1)
                p=tri@geometry[face]
                edges=uv[1:]-uv[0]
                if abs(np.linalg.det(edges))<1e-15:
                    # The CPU only rejects this candidate if it actually wins a texel.
                    repair.add(face)
                    du=dv=np.zeros(3)
                else:
                    du,dv=np.linalg.solve(edges,p[1:]-p[0])
                by_face[face].append([*np.linalg.inv(tri).flat,*outside,*uv.flat,
                    stamp.width_m,stamp.height_m,self.cells[c['key']],c['age'],1+3*i+c['region'],
                    *du,*np.cross(du,dv)])
        density=atlas.fit_density(xyz,layout,density,width,height)
        rects=list(atlas.rectangles(xyz,by_face,density,width,height))
        rows=max(y+h for _,_,_,y,_,h in rects)
        tex=np.zeros((rows,width,4),'<u2')
        corners=np.full((len(xyz),3,2),-1.,dtype='f')
        jobs,faces,charts=[],[],[]
        for face,xy,x,y,w,h in rects:
            corners[face]=(xy+[x,y])/[width,rows]
            inverse=np.linalg.inv(np.column_stack([xy,np.ones(3)]))
            jobs.extend((len(faces),start) for start in range(0,w*h,128))
            first=len(charts)
            charts.extend(by_face[face])
            faces.append([x,y,w,h,first,len(charts),*inverse.flat,*n[face].flat,*tangent[face].flat])
        if len(faces[0])!=33 or len(charts[0])!=29:
            raise ValueError('Bad GPU record')
        self.run('paint',len(jobs)*128,tex,'tex',self.all,self.buffer('jobs',np.array(jobs,np.int32)),
                 self.buffer('faces',np.array(faces,float)),self.buffer('charts',np.array(charts,float)),
                 self.buffer('tex',tex),ct.c_int(width))
        # A cut triangle may have multiple subtriangles for one stamp. Use
        # the reference tie-breaking order for these rectangles without
        # consulting the CPU output or changing any chart coordinates.
        if self.hybrid:
            risky=[r for r in rects if r[0] in repair or
                   len({s[22] for s in by_face[r[0]]})<len(by_face[r[0]])]
            self.cost['cpu_rects']+=len(risky)
            self.cost['rects']+=len(rects)
            if risky:
                fixed,_=atlas.build(xyz,layout,density,support,width,height,by_chart=True,
                                    frame=frame,repair={r[0] for r in risky})
                for face,xy,x,y,w,h in risky:
                    tex[y:y+h,x:x+w]=fixed[y:y+h,x:x+w]
        tags=tex[...,3]
        if not tags.any() or tags.max()>3*len(layout['charts']) or tex[...,2].max()>1023:
            raise ValueError('Invalid GPU raster output')
        return tex,corners


    def visibility(self,xyz,points,ids,n,cpu):
        from layout_inputs import directions
        lo,hi=xyz.min(1),xyz.max(1)
        mid=(lo+hi)/2
        nodes=[]
        order=[]
        def add(ix):
            j=len(nodes)
            a=lo[ix].min(0)-1e-8
            b=hi[ix].max(0)+1e-8
            row=[*a,*b,0,0,0]
            nodes.append(row)
            if len(ix)<=8:
                row[7]=len(order)
                order.extend(ix)
                row[8]=len(order)
            else:
                axis=(b-a).argmax()
                h=len(ix)//2
                ix=ix[np.argpartition(mid[ix,axis],h)]
                add(ix[:h]);add(ix[h:])
            row[6]=len(nodes)
        add(np.arange(len(xyz)))
        tri=np.column_stack((xyz[:,0],xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0],np.arange(len(xyz))))[order]
        dirs=[]
        verts=np.unique(xyz.reshape(-1,3),axis=0)
        for v in directions(n):
            right=np.cross(v,[0,1,0]);right/=np.linalg.norm(right)
            frame=np.stack([right,np.cross(v,right),v],1)
            span=np.ptp(verts@frame,axis=0).max()/64
            dirs.append([*v,span])
        out=np.zeros(len(ids)*n,np.uint8)
        tree=self.buffer('nodes',np.asarray(nodes,float))
        triangles=self.buffer('tri',tri)
        views=self.buffer('dirs',np.array(dirs))
        # Bound the duration of a single dispatch on display adapters.
        for start in range(0,len(ids),2048):
            end=min(start+2048,len(ids))
            block=out[start*n:end*n]
            self.run('visibility',len(block),block,'r',tree,triangles,
                     self.buffer('pts',np.ascontiguousarray(points[start:end],dtype=float)),
                     self.buffer('ids',ids[start:end].astype(np.int32)),views,
                     self.buffer('r',block,False),ct.c_int(n),ct.c_int(len(nodes)))
        if out.max()>2:
            raise ValueError('Invalid GPU ray response')
        vis=(out.reshape(-1,n)==1).any(1)
        suspect=(~vis)&(out.reshape(-1,n)==2).any(1)
        if suspect.any():vis[suspect]=cpu(xyz,points[suspect],ids[suspect],n,128)
        return vis

    def verify(self):
        """Check a buried point and an exposed point, then a complete lit atlas."""
        from types import SimpleNamespace
        from damage_cards import Stamp
        from layout_inputs import expose_cpu
        from damage_relief import orientations
        p=np.array([[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]],float)
        xyz=p[[[0,1,2],[1,2,3],[0,1,3],[0,2,3]]]
        pts=np.array([[0.,0.,0.],[3.,3.,3.]])
        ids=np.array([-1,-1])
        if self.visibility(xyz,pts,ids,96,expose_cpu).tolist()!=[False,True]:
            raise ValueError('GPU visibility check failed')
        pixels=np.zeros((256,256,8),np.float32)
        pixels[32:224,32:224,3]=1.
        stamp=Stamp(1.,1.,(pixels,)*3)
        pack=SimpleNamespace(stamps={'test':stamp},shape='self-test')
        self.ensure_pack(pack)
        xyz=np.array([[[0.,0.,0.],[2.,0.,0.],[0.,1.,0.]]])
        normals=np.zeros_like(xyz)
        normals[:,:,2]=1
        frame=orientations(xyz,normals)
        layout=dict(faces=1,charts=[dict(key='test',age=0,region=0,
                    rows=[(0,np.eye(3),np.array([[.1,.2],[.8,.2],[.1,.9]]))])])
        def support(uv,index):
            return np.where(((uv>=0)&(uv<=1)).all(1),stamp.alpha_at(uv-.5)[:,0]-.5,-1.)
        args=(xyz,layout,96.,support)
        opts=dict(by_chart=True,fit=True,frame=frame)
        start=clock()
        cpu=atlas.build(*args,**opts)
        elapsed=clock()-start
        actual=self.raster(pack,normals,*args,**opts)
        start=clock()
        actual=self.raster(pack,normals,*args,**opts)
        if clock()-start>=elapsed:
            raise RuntimeError('CPU faster on the warm raster check')
        if any(not np.array_equal(a,b) for a,b in zip(cpu,actual)):
            raise ValueError('GPU raster check failed')
        self.cost.clear()
