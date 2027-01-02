"""Private producer, translator and GPU witnesses on the WORK texture schedule."""
import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
import tempfile
import zlib
from collections import Counter

import stage_source as stage
import stage_source_hal as lab
import texture_lifetime as tex
import source_maps
from source_records import ROW,START,DIRECT,DONE,REQUEST,PIECE,RETURN,END,packet
from stage_source_hal import op,demand,once,sha,freeze

BUILD=stage.LAB/'texture'
BASE=tex.BUILD/'test-nimg273n'
REPLAY=tex.LAB/'work-001-0dfa073f4c70.json'


def sources():
    # Leave the old 116-item oracle and its verified observer unchanged.
    app=tex.SOURCE.read_text('utf8')
    app=once(app,'#include "hal_helpers.inc"','#include "hal_helpers.inc"\n#include "exclusive_source_texture.h"\n#include "exclusive_idle_marker.h"')
    app=once(app,'#include "hal_setup.inc"', '''#include "hal_setup.inc"
    const auto down=[&](){
        check(dev->DeleteViewport(view.Get()),"retire viewport");
        view.Reset();dev.Reset();
        check(image->DeleteAttachedSurface(0,z.Get()),"retire depth");
        z.Reset();image.Reset();
        d3.Reset();dd.Reset();first.Reset();
        if(!DestroyWindow(window))throw std::runtime_error("retire window");
    };
    if(GetEnvironmentVariableW(L"SFC_SOURCE_IDLE",nullptr,0)){
        if(IsWindowVisible(window))return 4;
        if(GetEnvironmentVariableW(L"SFC_SOURCE_RELEASE",nullptr,0)){
            auto a=GetModuleHandleW(L"Lifetime.addon32");
            auto close=a?std::bit_cast<BOOL(*)()>(GetProcAddress(a,"EndControl")):nullptr;
            if(!close||!close())return 5;
        }
        const bool markers=GetEnvironmentVariableW(L"SFC_SOURCE_IDLE_MARKERS",nullptr,0)!=0;
        if(markers)marker::report("open");
        down();
        if(markers){
            marker::report("closed");
            if(!FreeLibrary(direct))return 6;
            marker::report("retired");
        }
        if(GetEnvironmentVariableW(L"SFC_SOURCE_DIRECT_WITNESS",nullptr,0))receipt::save();
        return 0;
    }''')
    app=once(app,'    auto issue=[&](D3DTLVERTEX* verts,U length,U off){',
             '''    texture_source::Capture producer;
    auto issue=[&](D3DTLVERTEX* verts,U length,U off){
        const auto request=producer.start(length,off,ids+off);''')
    app=once(app,'        check(result,"indexed");','        producer.result(request,result);\n        check(result,"indexed");')
    app=once(app,'                if(items[i].burst==phase)textures[i].init(dd.Get(),items[i]);\n'
             '                if(items[i].burst==phase||phase==Edit)textures[i].update(items[i],i,phase==Edit);',
             '''                const bool restore=mode==Lost&&phase==Again;
                if(restore)textures[i]=Texture{};
                if(items[i].burst==phase||restore){
                    textures[i].init(dd.Get(),items[i]);
                    textures[i].update(items[i],i,false);
                    producer.prepared(i,false);
                }
                if(phase==Edit||restore){
                    textures[i].update(items[i],i,true);
                    producer.prepared(i,true);
                }''')
    app=once(app,'            t.mode=Mode(mode);','            producer.begin(mode,phase);\n            t.mode=Mode(mode);')
    app=once(app,'                if(earlier&&solo)continue;',
             '                producer.bound(i,solo,mixed&&mode!=Plain,mixed&&i%2?6:0);\n'
             '                if(earlier&&solo)continue;')
    app=once(app,'            const bool good=t.finish(pixels.data());',
             '            producer.end();\n            const bool good=t.finish(pixels.data());')
    app=once(app,'    t.close();','    t.close();\n    producer.save();\n    down();\n    receipt::save();')
    return dict(tex.hal.includes(),**{'hardware.cpp':app})


def prepare():
    tex.review(BASE)
    stage.verify_source()
    lab.prepare(BUILD,sources,parent=BASE/'Split.addon32')


def verify_producers(blob,layout):
    demand(0<len(blob)<=65536*ROW.size and not len(blob)%ROW.size,'Bad texture records')
    cursor=0
    def expect(kind,*args):
        nonlocal cursor
        demand(cursor<len(blob) and ROW.unpack_from(blob,cursor)==packet(scene,kind,*args),
               f'Producer identity mismatch scene {scene} row {cursor//ROW.size}')
        cursor+=ROW.size
    for mode in range(len(tex.MODES)):
        for phase in range(tex.AGAIN+1):
            scene=mode*(tex.AGAIN+1)+phase+1
            restored=mode==tex.LOST and phase==tex.AGAIN
            generation=2*mode+1+int(restored)
            expect(START,1,1,1)
            for i,(burst,_,_,_) in enumerate(layout,1):
                if burst==phase or restored:
                    expect(17,i,generation,1)
                if phase==tex.EDIT or restored:
                    expect(17,i,generation,2)
            seq=sent=0
            for i,(burst,_,_,single) in enumerate(layout,1):
                if phase<tex.BURSTS and burst!=phase:
                    continue
                solo=phase==tex.EDIT or phase<tex.BURSTS and single
                if mode==tex.PLAIN and solo:
                    continue
                expect(18,i,generation)
                if mode==tex.EARLY and solo:
                    continue
                roles=[1] if solo else [2]
                if phase<tex.BURSTS and not solo and mode not in (tex.PLAIN,tex.EARLY):
                    roles=[2,1] if i%2 else [1,2]
                for index,role in enumerate(roles):
                    expect(DIRECT,i,role,generation,sent+6*index)
                    expect(DONE,sent+6*index+6)
                seq+=1
                count=len(roles)
                expect(REQUEST,seq,1,seq,4,4*count,6*count,count,sent)
                for index,role in enumerate(roles):
                    expect(PIECE,i,role,generation,6*index,6,0,i,0)
                sent+=6*count
                expect(RETURN,seq,0,sent,seq,count*4)
            expect(END,sent,sent,seq,0,sent//6,0,0,0)
    demand(cursor==len(blob),'Extra producer records')
    return cursor//ROW.size


def maps(bus,pid,folder):
    # This deliberately offscreen HAL control owns no swapchain. Measure
    # startup/teardown as one device lifetime, never as a completed display.
    w=bus.work
    w.stop()
    demand(not w.fault and w.validate()==w.drain.copied,w.fault or 'Bad watermark')
    producer,thread,posted,lost,wrong,total,hz=struct.unpack('<6IQ',w.read(32,32))
    details=dict(pid=producer,thread=thread,posts=posted,lost=lost,wrong=wrong,total=total,hz=hz)
    freeze(folder/'diagnostic.json',details)
    demand(producer==pid and thread and hz and not lost and not wrong and
           0<total<=op.LIMIT and not posted,'Bad offscreen device metadata '+str(details))
    data=w.read(64,total*op.EVENT.size)
    blob=op.compress(data)
    demand(op.unpack(blob,len(data))==data,'Changed map evidence')
    with (folder/'lifetime.z').open('xb') as out:
        out.write(blob)


def run(*,idle=False,release=False,alone=False,markers=False):
    tex.review(BASE)
    stage.verify_source()
    for name,value in sources().items():
        demand((BUILD/name).read_text('utf8')==value,'Rebuild texture trial')
    stage.preflight(96*1024**2)
    folder=tex.Path(tempfile.mkdtemp(prefix='test-',dir=BUILD))
    print(folder,flush=True)
    demand(not alone or (idle and not release),'Isolated observer is an idle control only')
    for name in (*tex.INPUTS,'translated.exe','Split.addon32','schedule.bin','Lifetime.addon32'):
        if alone and name=='Split.addon32':
            continue
        src=(BUILD/name if name in ('Lifetime.addon32','translated.exe') else BASE/name)
        demand(src.resolve()==src,'Nonlocal input')
        shutil.copyfile(src,folder/name)
        demand(sha(folder/name)==sha(src),'Different copy')
    (folder/'ReShade.ini').write_bytes(tex.CONFIG)
    freeze(folder/'inputs.json',{p.name:sha(p) for p in folder.iterdir()})
    env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
    env['SFC_SOURCE_TEXTURE_TEST']='1'
    if idle:
        env['SFC_SOURCE_IDLE']='1'
    if release:
        demand(idle,'Idle control required')
        env['SFC_SOURCE_RELEASE']='1'
    if markers:
        demand(idle and alone,'Markers restricted to empty control')
        env['SFC_SOURCE_IDLE_MARKERS']='1'
    if not markers:
        env['SFC_SOURCE_DIRECT_WITNESS']='1'
    bus=source_maps.Survey()
    try:
        env['SFC_PAIR_LAYER_BUS']=bus.name
        with (folder/'draws.txt').open('xb') as log:
            with subprocess.Popen([str(folder/'translated.exe')],cwd=folder,env=env,creationflags=subprocess.CREATE_NO_WINDOW,
                                  stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT) as child:
                try:
                    result=child.wait(timeout=70)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=5)
                    raise
                demand(not result,'See private draws.txt, result '+str(result))
        if idle:
            maps(bus,child.pid,folder)
            return
        samples=folder/'samples.bin'
        demand(samples.stat().st_size==tex.RAW,'Bad readback size')
        raw=samples.read_bytes()
        with (folder/'samples.z').open('xb') as out:
            out.write(zlib.compress(raw,3))
        demand(folder.resolve()==folder and folder.parent==BUILD and samples.resolve()==samples and
               tex.compressed(folder)[2]==sha(samples)==hashlib.sha256(raw).hexdigest(),'Changed raw samples')
        samples.unlink()
        maps(bus,child.pid,folder)
    finally:
        bus.close()
    report=review(folder)
    freeze(folder/'result.json',report)
    print(json.dumps(report))



def review(folder):
    import numpy as np
    demand(folder.resolve()==folder and folder.parent==BUILD and folder.name.startswith('test-'),
           'Not a private test folder')
    tex.review(BASE)
    pins=json.loads((folder/'inputs.json').read_bytes())
    demand(pins['ReShade.ini']==hashlib.sha256(tex.CONFIG).hexdigest(),'Changed private profile')
    config=tex.configparser.ConfigParser(interpolation=None)
    config.read(folder/'ReShade.ini',encoding='utf-8-sig')
    demand(config['ADDON']['AddonPath']=='.\\' and config['GENERAL']['NoDebugInfo']=='1'
           and config['GENERAL']['NoReloadOnInit']=='1','Different effective fixture configuration')
    for name in (*tex.INPUTS,'translated.exe','Split.addon32','schedule.bin','Lifetime.addon32'):
        src=(BUILD/name if name in ('Lifetime.addon32','translated.exe') else BASE/name)
        demand(sha(src)==pins[name]==sha(folder/name),'Changed fixture dependency '+name)
    contents=(folder/'schedule.bin').read_bytes()
    demand(contents==tex.schedule(json.loads(REPLAY.read_bytes())),'Wrong preparation schedule')
    layout=list(tex.LAYOUT.iter_unpack(contents))
    evidence=verify_producers((folder/'producers.bin').read_bytes(),layout)
    stats,samples,digest=tex.compressed(folder)
    prior,images,_=tex.compressed(BASE)
    now=tex.LOST,tex.AGAIN
    before=tex.LOST,tex.REVEAL
    changed=np.count_nonzero(samples!=images,axis=(2,3,4))
    demand(np.all(changed[now]==[6768,0]) and changed.sum()==6768,'Wrong changed frame')
    demand(np.array_equal(samples[now],images[tex.PLAIN,tex.AGAIN]) and
           np.array_equal(samples[before],images[tex.PLAIN,tex.WARM]),'Stale or restored content differs')
    prior=prior.copy()
    current=dict(zip(tex.FIELDS.split(),stats[now].tolist(),strict=True))
    demand(list(current.values())[:10]==[116,116,696,696,116,116,116,0,696,464]
           and current['vendor']==int(prior[now][10]) and current['invocations']>0,
           'Did not convert the fresh generation exactly once '+str(current))
    prior[now]=stats[now]
    demand(np.array_equal(prior[:,:,:11],stats[:,:,:11]) and
           np.array_equal(prior[:,:,11]>0,stats[:,:,11]>0),'Unexplained changed GPU work')
    meta=json.loads((folder/'diagnostic.json').read_bytes())
    demand(meta['pid'] and meta['thread'] and meta['hz'] and not meta['lost'] and not meta['wrong']
           and not meta['posts'] and 0<meta['total']<=op.LIMIT,'Incomplete offscreen device')
    data=op.unpack((folder/'lifetime.z').read_bytes(),meta['total']*op.EVENT.size)
    events=(op.Event(*row) for row in op.EVENT.iter_unpack(data))
    notices=(folder/'retirements.bin').read_bytes()
    life=source_maps.direct_lifetime(events,notices,meta['thread'])
    life['receipts_sha256']=hashlib.sha256(notices).hexdigest()
    life['clock_hz']=meta['hz']
    return dict(trials=162,unchanged=161,stale_color=int(changed[now][0]),restored_all=True,
                restore_conversions=current['conversions'],restore_primitives=current['primitives'],
                producer_rows=evidence,samples=digest,lifetime=life,suppression_allowed=False,game=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','run','idle','release','alone','markers'])
    action=p.parse_args().action
    if action=='prepare':
        prepare()
    else:
        run(idle=action!='run',release=action=='release',alone=action in ('alone','markers'),markers=action=='markers')
