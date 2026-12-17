"""Exercise the saved pilot lookup bytes through the isolated UE 5.8 shader."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess

import numpy as np
from view_library_layout import prep,b,ce,view
import damage_lookup
import library_atlas
import check_local_repair as repair


def fixtures(directory,game,profile,family):
    for row in prep.lib.entries(directory,json.loads((directory/'candidate.json').read_bytes())):
        raw=prep.source(game,row['path'])
        g=prep.mod.read(raw)[row['lod']]
        key=prep.lib.layout_key(g,row['lod'],prep.METRES_PER_UNIT,row['family'],
                                prep.artwork(game),row['variant'],profile)
        if row['family']!=family or key!=row['key'] or prep.lib.digest(raw)!=row['source']:
            raise ValueError('Need matching artwork family and layout')
        indices=[[g.corners[start+i][0] for i in range(3)] for _,start in g.polygons]
        xyz=np.asarray(g.points)[indices]*prep.METRES_PER_UNIT
        center=(xyz.max((0,1))+xyz.min((0,1)))/2
        span=np.ptp(xyz,axis=(0,1)).max()*1.23
        tex,corners=damage_lookup.read(directory,row['layout'],len(indices),row['atlas'])
        for direction in ([.3,.9,.45],[-.2,-.75,-.65]):
            ids,w,_=view(xyz,center,direction,span,512)
            visible=ids>=0
            addr=np.full((512,512,2),-1,'<f4')
            addr[visible]=np.einsum('ij,ijk->ik',w[visible],corners[ids[visible]])
            uv,region=library_atlas.sample(tex,corners,ids[visible],w[visible])
            yield row['path'],tex,addr,visible,uv,region


def main(args):
    root=prep.BASE.parents[1]/'atlas-proof'
    existing=root/'isolated'
    engine=args.engine/'Engine'
    version=json.loads((engine/'Build/Build.version').read_bytes())
    if (version['MajorVersion'],version['MinorVersion'])!=(5,8):
        raise ValueError('UE 5.8 required')
    profile=json.loads(args.profile.read_bytes())
    if not args.label.replace('-','').replace('_','').isalnum():
        raise ValueError('Invalid library label')
    pilot=prep.lib.safe(prep.BASE/('v2-'+args.label))
    with prep.tempfile.TemporaryDirectory(dir=root) as tmp:
        stage=Path(tmp)
        project=stage/'AtlasProof.uproject'
        shutil.copyfile(existing/project.name,project)
        shutil.copytree(existing/'Shaders',stage/'Shaders')
        shutil.copytree(existing/'Binaries',stage/'Binaries',ignore=shutil.ignore_patterns('*.pdb'))
        out=stage/'Saved/Atlas'
        out.mkdir(parents=True)
        b.rc.initialize_art(args.profile.read_bytes(),b.rc.manifest(args.game,out))
        raw=ce.artwork(args.game)
        layers=[]
        for t in range(3*args.family,3*args.family+3):
            rgb=raw[:,:,9+t*6:12+t*6]
            layers.append(np.dstack([raw[:,:,t],rgb[:,:,0],raw[:,:,12+t*6],
                                     repair.dt.roughness(rgb,profile['values'])]))
        art=np.asarray(layers,dtype='<f4')
        refs=[]
        with (out/'lookup.bin').open('wb') as f:
            f.write(struct.pack('<II',0x314b4c44,0))
            f.write(art.tobytes())
            for name,tex,addr,visible,uv,region in fixtures(pilot,args.game,profile,args.family):
                f.write(struct.pack('<II',tex.shape[1],len(tex)))
                f.write(addr.tobytes())
                f.write(tex.tobytes())
                ref=np.zeros((3,512,512,4),'f')
                for t in range(3):
                    ref[t,visible]=b.rc.q.sample(art[t],uv,region)
                ref[:,:,:,1:]*=ref[:,:,:,:1]
                refs.append((name,ref))
            if not refs:
                raise ValueError('No cases')
            f.seek(4)
            f.write(struct.pack('<I',len(refs)))
        cmd=[engine/'Binaries/Win64/UnrealEditor-Cmd.exe',project,'-run=DamageAtlas',
             '-AllowCommandletRendering','-unattended','-nop4','-nosound','-NoSplash',
             '-NoAssetRegistryCache','-NoCrashDialog','-d3d12','-stdout','-LookupOnly']
        result=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=150)
        if result.returncode:
            raise RuntimeError(result.stdout[-1700:].decode(errors='replace'))
        for i,(name,ref) in enumerate(refs):
            data=np.fromfile(out/f'lookup-{i}.bin','<f4').reshape(6,512,512,4)
            np.testing.assert_array_equal(data[:5],data[4::-1])
            np.testing.assert_array_equal(data[5],data[2]*np.array([1.,1.,2.,.5]))
            error=abs(data[:3]-ref).sum((0,1,2))/np.maximum(1,ref.sum((0,1,2)))
            print(name,i,'relative shader error',error)
            if not np.all(error<.005) or not np.all(data[:3,:,:,:1].sum((1,2))>0):
                raise AssertionError('Blank or incorrect shader output')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ('engine','game','profile'):
        p.add_argument('--'+flag,type=Path,required=True)
    p.add_argument('--label',default='pilot')
    p.add_argument('--family',type=int,choices=range(3),default=0)
    main(p.parse_args())
