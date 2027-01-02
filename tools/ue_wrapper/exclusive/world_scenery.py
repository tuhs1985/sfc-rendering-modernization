"""Isolated scenery checks against the same sealed observation as the ships."""
from collections import Counter
from pathlib import Path
import re
import runpy
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import world_replay as world
from world_replay import require
import review_origins as origins
import review_models
import draw_visibility
import prepared_break
import sfc_mod_geometry as geometry
import sfc_mod_materials as materials

MODELS=origins.b.TEST/'Assets/Models'
BLENDER_SHA='c9e9b4a55a05ba00750c4fcd7ddd4206f1c08344405fcd4bcf5570487e8ae53a'
STREAMS={'model-draws':'227b5bea8d7793c03f1f17156c4e9480b767614aebd532c15257599728db0a3d',
         'outer-scenes':'c26d01df971de680a65325cc21619e7f02bd4dad3cd25c3b674aac7cb4aaa298'}

def stream(name):
    p=world.RUN/(name+'.bin.z')
    require(p.resolve()==p and world.sha(p)==STREAMS[name],'Recorded scenery input changed')
    return origins.o.storage.load(world.RUN,name)

def choose(index,key):
    hits=origins.candidates(index,key)
    require(len(hits)==1 and re.fullmatch(r'space/space\d\d\.mod',hits[0][0],re.I),
            'Unknown or ambiguous scenery model')
    return tuple(hits[0])

def same_axes(draw,sky):
    return bool(draw and sky and len(draw)==len(sky)==38 and all(
        sky[k]==(0 if k in (3,7,11) else draw[k]) for k in range(38)))

def submissions(read_stream=stream):
    total,skipped,library=origins.model_index(MODELS)
    require(not skipped,'Incomplete library lookup')
    models={}
    keys=Counter()
    for row in review_models.ROW.iter_unpack(read_stream('model-draws')):
        if row[3]!=4:
            continue
        seq,frame,ordinal,route,faces,flags=row[:6]
        require(seq not in models and ordinal==1 and flags==89,'Ambiguous alternate draw')
        n,count,_,_,_,_,digest,_=review_models.provenance(row[-1],faces,route)
        key=n,count,digest
        model=draw_visibility.model(row[-2])
        require(model is not None,'Missing background transform')
        models[seq]=(frame,choose(library,key),model,key)
        keys[key]+=1
    result={}
    for f,_,cams in origins.o.rows(read_stream('outer-scenes')):
        if not f.primary:
            continue
        require(f.seq in models and not f.faults and cams['first']==cams['unqualified']
                and same_axes(cams['draw'],cams['first']),'Unproven alternate camera')
        frame,asset,model,key=models[f.seq]
        require(frame==f.frame and f.frame not in result,'Ambiguous background frame')
        result[frame]=dict(scene=f.seq,model=world.matrix(model),asset=asset,key=key,
                           camera=cams['first'],draw=cams['draw'])
    return result,dict(files=total,alternate=sum(keys.values()),tactical=len(result),
                       candidates={choose(library,k)[0]:n for k,n in keys.items()})

def verify_mesh(mesh,labels,reference):
    require(tuple(reference['vertices'])==mesh.points and not reference['unknown'] and
            len(reference['polygons'])==len(mesh.polygons)==len(labels),'LOD mismatch')
    for (group,first),part,p in zip(mesh.polygons,labels,reference['polygons']):
        require(group==p['material'] and len(p['corners'])==3,'Material or primitive changed')
        for i,c in enumerate(p['corners']):
            ref=(c['index'],struct.unpack_from('<3f',c['raw'],4),c['uv'])
            require(mesh.corners[first+i]==ref and part==struct.unpack_from('<H',c['raw'],2)[0],
                    'Mismatched corner index, label, normal or UV')

def crosscheck(reader):
    """Optional independent check. No Blender application or add-on installation."""
    require(world.sha(reader)==BLENDER_SHA,'Recheck Blender reader revision')
    parse=runpy.run_path(str(reader))['parse_model']
    counts={k:Counter() for k in ('planet','asteroid','space')}
    for folder in sorted(MODELS.iterdir()):
        family=next((c for c in counts if folder.name.lower().startswith(c)),None)
        if not family or not folder.is_dir():
            continue
        stats=counts[family]
        for f in sorted(folder.glob('*.mod')):
            require(f.resolve()==f and f.is_file() and f.stat().st_size<=64*1024**2,'Invalid scenery path')
            raw=f.read_bytes()
            ref=parse(raw)
            stats['models']+=1
            try:
                geometry.read(raw)
            except ValueError as exc:
                if str(exc)!='Unsupported corner':
                    raise
                stats['plain_rejected']+=1
            for lod,m in enumerate(ref['meshes']):
                mesh,labels=prepared_break.decode(raw,lod)
                verify_mesh(mesh,labels,m)
                stats['levels']+=1
                stats['corners']+=len(mesh.corners)
                stats['nonzero_upper']+=3*sum(v!=0 for v in labels)
                rows=materials.describe(f,raw,mesh,lod,len(ref['meshes']))['materials']
                require(len(rows)==len(ref['materials']),'Material count mismatch')
                for row,original in zip(rows,ref['materials']):
                    require(row['flags']==original['flags'],'Material flags differ')
                    for k in ('diffuse','illumination'):
                        binding=row[k]
                        if binding is None:
                            require(not original[k],'Missing texture reference')
                        else:
                            require(binding['name']==original[k] and binding['status']=='resolved',
                                    'Texture reference changed or unresolved')
                            stats[k]+=1
    return counts

if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit('Usage: world_scenery.py path/to/mod_format.py')
    print(crosscheck(Path(sys.argv[1])))
    print(submissions()[1])
