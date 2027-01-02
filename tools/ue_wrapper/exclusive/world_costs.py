"""Private matched replay costs. Never use these intervals as live frame times."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
import world_fleet as fleet
import world_encounter as encounter
import world_paint_window as paint
from world_fleet import s,world,render,sky,require,sha
from world_session import layers

ROOT=world.ROOT
EXE=ROOT/'tests/ue_exclusive_world.cpp'
FLEET='d24fd3d4f83e535540fbae6777b76952cd4422f78e72056803b933b64faaa801'
STAGES=('normalize','adaptive','clear_sky','geometry','resolve','readback_copy',
        'cpu_submit','cpu_map_wait','cpu_pack','wall_to_packed')


SHADER=ROOT/'tools/remix_runtime/ship_triangle_shader.h'
BASE_SHADER='9344a92c620cff0f007ac197894d9cd2048b750c5a121e866e4197725e825bf2'


def scene_shader(text):
    """Private specialization for a complete UE world with no intervening SFC draws."""
    require(hashlib.sha256(text.encode()).hexdigest()==BASE_SHADER,'Recheck the shared shader first')
    first=text.index('float3 crease(')
    last=text.index('struct Output{',first)
    # For a direct fit the resolved slot supplies the only possible member.
    crease=text[first:last].replace('float3 result){','float3 result,uint resolvedOwner){')
    text=text[:first]+crease.replace('owner','resolvedOwner')+text[last:]
    # Normalization admits original only from the same table (or zero for
    # uncovered). Triangle coverage uses that table too. Keep the full local
    # search and fallback, including the original depth on a complete miss.
    text=text.replace('if(owner!=match && owner!=original)discard;','')
    text=text.replace('if(owner!=match)discard;', 'if(!match)discard;')
    return text.replace('crease(q,target,slot,o.color.rgb)','crease(q,target,slot,o.color.rgb,match)')


def scene_headers(tmp):
    headers=tmp/'scene'
    headers.mkdir()
    # Quoted includes resolve relative to each parent. Keep both parents
    # identical, while overriding just the shader in the scratch include path.
    for name in ('ship_replacement_compositor.h','ship_triangle_coverage.h'):
        (headers/name).write_bytes(SHADER.with_name(name).read_bytes())
    resolved=scene_shader(SHADER.read_text(encoding='utf8'))
    (headers/SHADER.name).write_text('#define SFC_WORLD_SCENE_SHADER\n'+resolved,encoding='utf8')
    return headers


def bounded_headers(tmp):
    """Compile only inside the scratch directory. Never stage a player build."""
    headers=tmp/'bounded'
    headers.mkdir()
    def specialize(name,digest,parts):
        src=SHADER.with_name(name).read_text(encoding='utf8')
        require(hashlib.sha256(src.encode()).hexdigest()==digest,'Recheck '+name)
        for old,new in parts:
            require(src.count(old)==1,'Unmatched specialization in '+name)
            src=src.replace(old,new)
        (headers/name).write_text(src,encoding='utf8')

    specialize('ship_triangle_geometry.h','d987f93d2946e9e1fa433768869bb0c8c08a9bab417106fcd02e29d0a2996507',[
        ('namespace ship_triangle {','#include "ue_exclusive_world_bounds.h"\nnamespace ship_triangle {'),
        ('struct Geometry {','struct Geometry {\n    world_lab::Bounds box;'),
        ('g.count=h.indices;','g.box.include(payload.data(),h.vertices);g.count=h.indices;')])
    specialize('ship_triangle_coverage.h','e3521638bab901d4f6d0ba847bf672ea5ed51b50f6c496e466ee3a74819011e2',[
        ('    bool matches(','''    D3D11_RECT scissor(UINT owner,D3D11_RECT full)const{
        for(UINT i=0;i<count;++i)if(layout.names[i]==owner){
            const auto& draw=draws[i];
            return draw.mesh->box.project(draw.data.clip,full);
        }
        return full;
    }
    bool matches(''')])
    specialize('ship_replacement_compositor.h','888eee7236e765eb9943398e482828b5b3323ffd0b627fa88796c7beed3f9e3e',[
        ('r.MultisampleEnable=TRUE;','r.MultisampleEnable=TRUE;r.ScissorEnable=TRUE;'),
        ('  deferred->RSSetViewports(1,&vp);','''  const auto* v=key.viewport;
  const D3D11_RECT full{LONG(v[0]),LONG(v[1]),LONG(v[0]+v[2]),LONG(v[1]+v[3])};
  const auto area=triangles?triangles->scissor(key.owner,full):full;
  deferred->RSSetScissorRects(1,&area);
  deferred->RSSetViewports(1,&vp);''')])
    return headers


def build(tmp,*,timed,once=False,bounded=False):
    require(not (once and bounded),'Select one variant')
    vc=Path(os.environ['ProgramFiles'])/'Microsoft Visual Studio/18/Community/VC/Auxiliary/Build/vcvars32.bat'
    dirs=('artifacts/ue-interior-build','tools/remix_runtime','tools/d3d9_proof',
          'tools/native_insertion','src/rendering/ue','src/transport')
    flags=' '.join(f'/I"{ROOT/name}"' for name in dirs)
    extra='/DSFC_WORLD_METER' if timed else ''
    output='meter.exe' if timed else 'control.exe'
    if once:
        flags=f'/I"{scene_headers(tmp)}" '+flags
        extra+=' /DSFC_WORLD_ONCE'
        output='scene.exe'
    if bounded:
        flags=f'/I"{bounded_headers(tmp)}" /I"{EXE.parent}" '+flags
        output='bounded.exe'
    params=(f'"{vc}" >nul && cl /nologo /std:c++20 /EHsc /MT /O2 /W4 /WX /DSFC_INTERIOR_AA '
            f'{extra} {flags} "{EXE}" /Fe:{output} /link /Brepro '
            'd3d11.lib dxgi.lib d3dcompiler.lib advapi32.lib ole32.lib user32.lib')
    r=subprocess.run(f'"{os.environ["ComSpec"]}" /d /s /c "{params}"',cwd=tmp,
                     stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=100)
    require(r.returncode==0,'Offline client failed '+r.stdout.decode(errors='replace')[:1250])
    return tmp/output


def decode(text):
    samples=[]
    local=[]
    for line in text.splitlines():
        values=line.split()
        if values and values[0]=='local' and len(values)==2:
            local.append(int(values[1]))
            continue
        require(len(values)==len(STAGES)+2 and values[0]=='meter' and int(values[1])==len(samples)+8,
                'Incomplete or reordered samples')
        row=np.asarray(values[2:],float)
        require(np.isfinite(row).all() and (row>=0).all() and row[:6].sum()>0 and row[-1]>0 and
                abs(row[6:9].sum()-row[9])<.01,'Incorrect or unavailable interval')
        samples.append(dict(zip(STAGES,row.tolist()),gpu_span=float(row[:6].sum())))
    require(len(samples)==24 and len(local)==1 and local[0]>0,'Incomplete local-memory or timing result')
    return samples,local[0]


def stats(samples):
    return {k:np.percentile([s[k] for s in samples],[50,95,100]).round(3).tolist() for k in samples[0]}


def client(app,packet,extra=False):
    proc=subprocess.run([str(app),'--sky'],input=packet,capture_output=True,cwd=app.parent,
                        env=render.environment(),timeout=90,creationflags=subprocess.CREATE_NO_WINDOW)
    log=proc.stderr.decode(errors='replace')
    size=1920*1080
    require(proc.returncode==0 and len(proc.stdout)==size*(70 if extra else 4),
            f'Failed standalone comparison ({proc.returncode}) '+log[-650:])
    pixels=proc.stdout[:4*size]
    if extra:
        actual=np.frombuffer(proc.stdout,'<u2',size,4*size).reshape(1080,1920)
        require(np.array_equal(layers.packed(s.rgb(pixels),True),actual),'Incorrect 565 conversion')
        samples,local=decode(log)
        data=memoryview(proc.stdout)[size*6:]
        words=np.frombuffer(data,'<u4').reshape(1080,4,1920,2,2)
        resolved=np.frombuffer(pixels,'u1').reshape(1080,1920,4)[:,:,3]
        diagnostic=check_samples(words,resolved)
        return pixels,dict(samples=samples,summary=stats(samples),local_bytes=local,**diagnostic,
                           sample_sha256=hashlib.sha256(data).hexdigest()),words
    return pixels


def check_samples(words,resolved):
    # RESOLVE can round at intermediate stages. Decode its count rather
    # than assuming a specific rounding order. Byte parity is checked
    # independently on both the original targets and their final resolve.
    alpha=words[...,0]>>24
    z=words[...,1].view('<f4')
    require(((alpha==0)|(alpha==255)).all() and ((z>=0)&(z<=1)).all() and
            np.array_equal(z<1,alpha==255),'Invalid geometry sample')
    coverage=np.count_nonzero(alpha,axis=(1,3)).astype(np.int32)
    require((coverage==0).any() and (coverage>0).any() and
            np.array_equal(coverage,(8*resolved.astype(np.int32)+127)//255),'Sample readback coverage')
    return dict(covered_samples=int(coverage.sum()),
                largest_rounding_eighths=int(np.abs(255*coverage-8*resolved.astype(np.int32)).max()))


def require_parity(original,plain,each,once):
    require(original==plain==each[0]==once[0],'Resolved colour or alpha differs')
    require(each[1]['sample_sha256']==once[1]['sample_sha256'],'Sample colour or depth differs')


def compare_output(each,other):
    """Report a rejected experiment without throwing away the evidence."""
    a=np.frombuffer(each[0],np.uint8).reshape(-1,4)
    b=np.frombuffer(other[0],np.uint8).reshape(-1,4)
    rgb=np.abs(a[:,:3].astype(np.int16)-b[:,:3])
    def packed(x):
        return layers.packed(s.rgb(x),True)
    metrics=dict(rgb_pixels=int(np.count_nonzero(rgb.any(axis=1))),
                 rgb_peak=int(rgb.max()),alpha=int(np.count_nonzero(a[:,3]!=b[:,3])),
                 packed=int(np.count_nonzero(packed(each[0])!=packed(other[0]))),
                 samples=0,depth=0,coverage=0)
    if each[1]['sample_sha256']!=other[1]['sample_sha256']:
        left,right=each[2],other[2]
        metrics.update(samples=int(np.count_nonzero(left[...,0]!=right[...,0])),
                       depth=int(np.count_nonzero(left[...,1]!=right[...,1])),
                       coverage=int(np.count_nonzero((left[...,0]^right[...,0])>>24)))
        require(metrics['samples'] or metrics['depth'],'Inconsistent sample check')
    if not any(metrics.values()):
        require_parity(each[0],each[0],each,other)
    return dict(exact=not any(metrics.values()),**metrics)


def reference(name,view):
    root=world.LAB/name
    receipt=root/'results.json'
    active=name=='sample-007'
    require(active or name=='fleet-002','Unexpected benchmark')
    require(receipt.resolve()==receipt and sha(receipt)==(paint.RECEIPT if active else FLEET),
            'Recording receipt changed')
    prior=json.loads(receipt.read_bytes())
    row=next(t for t in prior['views'] if t['frame']==view['frame'] and t['scene']==view['scene'])
    require(row['viewport']==view['viewport'],'Different saved view')
    path=root/(('world' if active else 'fleet')+f"-{view['frame']:04}.png")
    require(path.resolve()==path and sha(path)==(row['files'][path.name] if active else row['sha256']),
            'Changed image')
    with Image.open(path) as im:
        require(im.mode=='RGB' and im.size==(1920,1080),'Changed image shape')
        return np.asarray(im)


def compare(tmp,name,defs,views,skies,assets,apps):
    report,track=s.capture(tmp,defs,views,skies)
    results=[]
    with render.geometry(assets) as header:
        for view in views:
            k=view['frame']
            stem=f"scene-{view['scene']}"
            reads=tmp/'ships'
            render.receipt(view,(reads/(stem+'.txt')).read_text(encoding='utf8'),0)
            planes=[render.unpack((reads/f'{stem}.{kind}.z').read_bytes()) for kind in ('bgra','depth','ids')]
            backdrop=render.unpack((tmp/'sky-1'/f'{stem}.bgra.z').read_bytes())
            require(not sky.check_uv(report,track[k],backdrop)['unexplained'],'Unverified sky')
            expected=reference(name,view)
            packet=render.resolve_packet(header,assets,view,planes,backdrop)
            # Keep the old published helper as the oracle on the new readbacks.
            original=client(render.RESOLVE,packet)
            plain=client(apps[0],packet)
            order=((1,2,3),(2,3,1),(3,1,2))[len(results)%3]
            costs={i:client(apps[i],packet,True) for i in order}
            require(original==plain==costs[1][0],'Changed control against published resolver')
            delta={variant:compare_output(costs[1],costs[i])
                   for i,variant in ((2,'single'),(3,'bounded'))}
            cost,single,bounded=[costs[i][1] for i in (1,2,3)]
            diff=np.abs(s.rgb(original).astype(np.int16)-expected)
            dynamic=int(np.any(diff!=0,axis=2).sum())
            record=dict(source=name,frame=k,scene=view['scene'],viewport=view['viewport'],
                        draws=len(view['draws']),rgba_sha256=hashlib.sha256(original).hexdigest(),
                        readback_sha256=[hashlib.sha256(p).hexdigest() for p in [*planes,backdrop]],
                        different_from_saved=dynamic,worst_saved_delta=int(diff.max()),
                        order=order,single=single,bounded=bounded,delta=delta,**cost)
            print(name,k,len(view['draws']),'changed',dynamic,
                  'gpu',cost['summary']['gpu_span'][0],'scene',single['summary']['gpu_span'][0],
                  'bounded',bounded['summary']['gpu_span'][0],
                  'changed samples',[x['samples'] for x in delta.values()],flush=True)
            results.append(record)
            del packet,planes,backdrop,costs
    return results


def scenario(tmp,name,apps):
    if name=='fleet-002':
        path,route,session,pins,rows,views,slots,revisions,skies,*_=fleet.source()
        defs,assets=fleet.definitions(tmp,path,route,session,rows,views,slots,revisions)
    else:
        reader=encounter.Contact()
        path,route,session,views,_,skies,details,pins=s.inputs(
            encounter.RUN,s.ink.catalog(),reader=reader,extra=(2784,3168,3264,3360))
        models,_=encounter.index(path,reader)
        defs,assets,packets=s.prepare(tmp,path,views,route,session,details['controlled'])
        additional,_=encounter.include(defs,session,views,models,skies)
        require(not assets.keys()&additional.keys(),'Same slot')
        assets.update(additional)
        pins={**pins,**packets}
    require(s.sealed(path,pins)==pins,'Changed source')
    results=compare(tmp,name,defs,views,skies,assets,apps)
    require(s.sealed(path,pins)==pins,'Changed source at exit')
    return results


def run(tag,scene):
    require(re.fullmatch('cost-[0-9]{3}',tag) and scene in ('fleet-002','sample-007'),'Use cost-NNN and a sealed case')
    output=world.LAB/tag
    require(output.resolve()==output and not output.exists(),'Need a new cost receipt')
    expected=json.loads((world.LAB/'fleet-002/results.json').read_bytes())['inputs']
    def baseline():
        return [s.stage_world.verify(),sha(render.RESOLVE),sha(world.PROFILE)]
    require(baseline()==expected and expected[-1]==world.PROFILE_SHA,'Changed host or calibration')
    world.preflight(840*1024**2)
    with TemporaryDirectory(dir=world.LAB,prefix='standalone-cost-') as where:
        tmp=Path(where)
        apps=[build(tmp,timed=False),build(tmp,timed=True),build(tmp,timed=True,once=True),
              build(tmp,timed=True,bounded=True)]
        pins={k.name:sha(k) for k in apps}
        print('Matched controls built',flush=True)
        data=scenario(tmp,scene,apps)
        require(pins=={k.name:sha(k) for k in apps},'Different helpers at exit')
    require(len(data)==(6 if scene=='fleet-002' else 12) and baseline()==expected,'Different scene or host')
    totals=stats([sample for row in data for sample in row['samples']])
    single=stats([sample for row in data for sample in row['single']['samples']])
    bounded=stats([sample for row in data for sample in row['bounded']['samples']])
    exact={k:all(row['delta'][k]['exact'] for row in data) for k in ('single','bounded')}
    report=dict(source=scene,host=expected,clients=pins,views=data,summary=totals,single=single,
                bounded=bounded,exact=exact,
                fixed_pixels=len(data)*1920*1080,inspected_samples=len(data)*1920*1080*8,
                source_shader=BASE_SHADER,
                unit='microseconds p50,p95,max',warmups=8,repeats=24,
                live=False,includes_ue_render=False,includes_sfc=False,includes_input_upload=False,
                description='Warm GPU inputs, fixed pose, one synchronous staging map per iteration')
    output.mkdir()
    with (output/'results.json').open('x',encoding='utf8') as f:
        json.dump(report,f,indent=2)
    world.preflight()
    print(tag,exact,totals['gpu_span'],single['gpu_span'],bounded['gpu_span'],flush=True)


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('Usage: world_costs.py cost-NNN fleet-002|sample-007')
    run(sys.argv[1],sys.argv[2])
