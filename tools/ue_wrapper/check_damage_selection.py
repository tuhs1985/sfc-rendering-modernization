"""Replay real prepared FCA and LPFT data in a disposable v2 selection folder."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image
import numpy as np
import damage_selection as selection
import library_atlas as atlas
import deferred_library

lib=selection.lib
prep=selection.prep


def captured_fca(game,profile,scene,folder):
    # Exercise the actual packet decoder and both readers without switching the live selection.
    import struct
    sys.path.insert(0,str(prep.ROOT/'src/runtime'))
    from source_reader import SourceReader
    from damage_resources import manifest
    from damage_surface_preparation import SurfacePreparation
    import curved_layout
    packet=prep.ROOT/json.loads(scene.read_bytes())['source_packet']
    raw=packet.read_bytes()
    reader=SourceReader(SimpleNamespace(retain_assets=False,name='Local\\SFCBridge_'+'a'*32,
                                        break_models=False),game,42)
    try:
        _,_,asset=reader._prepare_worker_transfer(struct.unpack_from('<I',raw,16)[0],
                                                  raw,packet.with_suffix('.json').read_bytes())
        settings=json.loads(profile.read_bytes())
        legacy=curved_layout.root()/'enabled.json'
        before=legacy.read_bytes()
        worker=SurfacePreparation(settings)
        worker.set_manifest(manifest(game,folder))
        worker.curved_enabled=True
        with patch.object(deferred_library,'directory_for_session',return_value=folder):
            v1=worker._layout(asset)
            assert v1.stats['curved']=='fca-join'
            binding=deferred_library.resolve(game,asset.model,asset,0,settings)
            assert binding.pack and len(set(binding.stamps))==selection.selected(folder)['stamps']
            assert deferred_library.resolve(game,asset.model,asset,1,settings) is None
            assert legacy.read_bytes()==before
            print('Captured FCA:',len(asset.polygons),'faces, legacy',v1.stats['accepted'],
                  'new',len(binding.stamps),'charts')
    finally:
        reader.close()


def exercise(game,profile,pack,cache,scene=None):
    with tempfile.TemporaryDirectory(prefix='v2-test43-',dir=prep.BASE) as tmp:
        folder=Path(tmp)
        if cache:
            for src in prep.output(cache).iterdir():
                if src.is_file() and (src.name.startswith(('atlas2-','done-')) or
                        src.suffix in ('.json','.atlas') and len(src.stem)==64):
                    shutil.copyfile(src,folder/src.name)
        art=folder/'pack with spaces'
        art.mkdir()
        data=json.loads(pack.read_bytes())
        for level in data['levels']:
            for k in ('color','illumination','roughness'):
                name=level[k]
                assert Path(name).name==name
                shutil.copyfile(pack.parent/name,art/name)
        relief=pack.parent/'relief.json'
        if relief.exists():
            shutil.copyfile(relief,art/'relief.json')
            for level in json.loads(relief.read_bytes())['levels']:
                for k in ('normal','height'):
                    name=level[k]
                    assert Path(name).name==name
                    shutil.copyfile(pack.parent/name,art/name)
        manifest=art/'pack.json'
        manifest.write_text(json.dumps(data))
        tool=[sys.executable,'-B',selection.__file__]
        common=['--label',folder.name[3:],'--game',str(game),'--profile',str(profile)]
        cmd=tool+['prepare',*common]
        custom=cmd+['--pack',str(manifest)]
        marker=folder/'selected.json'

        def run(command):
            proc=subprocess.run(command,capture_output=True,text=True)
            assert proc.returncode==0,(proc.stderr[-500:],proc.stdout[-500:])
            return [json.loads(line) for line in proc.stdout.splitlines()]

        assert run(cmd)[-1]['stamps']==0
        events=run(custom)
        assert events[-1]['stamps']==len(data['stamps']) and events[-1]['custom']==2
        progress=[e for e in events if e['state']=='cards']
        assert progress[-1]['completed']==progress[-1]['total']==2
        doc=selection.selected(folder)
        if scene:
            captured_fca(game.resolve(),profile,scene,folder)
        settings=json.loads(profile.read_bytes())
        images=prep.artwork(game)
        for row in lib.entries(folder,doc['index']):
            g=prep.mod.read(prep.source(game,row['path']))[row['lod']]
            asset=SimpleNamespace(model=row['path'],positions=g.points,corners=g.corners,polygons=g.polygons)
            args=dict(lod=row['lod'],family=0,variant=0,source=row['source'],
                      images=images,metres=prep.METRES_PER_UNIT,profile=settings)
            def read():
                return selection.resolve(folder,asset,**args)
            def runtime():
                with patch.object(deferred_library,'directory_for_session',return_value=folder):
                    return deferred_library.resolve(game.resolve(),asset.model,asset,0,settings)
            binding=runtime()
            assert binding.pack==doc['pack'] and binding.layout==row['layout']
            result=read()
            assert binding.stamps==tuple(result['ids'])
            assert result['art']=='custom'
            tex=result['atlas']
            tags=tex[...,3].astype(int)
            assert set(result['ids'])==set(result['stamps'])
            if binding.planes:
                with patch.object(deferred_library,'directory_for_session',return_value=folder):
                    staged=deferred_library.stage(binding,len(asset.polygons),folder)
                for field in ('lookup','cards'):
                    sha=staged.payload[field]
                    raw=(folder/(sha+'.surfacebin')).read_bytes()
                    assert lib.digest(raw)==sha
                    if field=='lookup':
                        actual=np.frombuffer(raw,'<u2').reshape(tex.shape)
                        cells=[sorted(result['stamps']).index(key)+1 for key in result['ids']]
                        expected=np.r_[0,np.repeat(cells,3)][tags]
                        if binding.relief:
                            assert np.array_equal(actual,tex)
                            code=actual[...,2][tags>0].astype(int)-17
                            assert np.array_equal(code%16+1,expected[tags>0])
                            ages=code%48//16
                            charts=(tags[tags>0]-1)//3
                            first=[np.unique(ages[charts==i]).item() for i in range(len(cells))]
                            if len(cells)==36:assert np.bincount(first).tolist()==[9,11,16]
                        else:
                            assert np.array_equal(actual[...,2],expected)
                        assert np.array_equal(actual[...,[0,1,3]],tex[...,[0,1,3]])
                    else:
                        assert len(raw)==36*1024**2
                assert np.allclose(staged.uv,result['corners'].reshape(-1,2))
            # Sample the lookup through barycentric addresses, rather than counting padding.
            rng=np.random.default_rng(43)
            idx=np.array([[g.corners[s+i][0] for i in range(3)] for _,s in g.polygons])
            xyz=np.asarray(g.points)[idx]
            area=np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)
            faces=rng.choice(len(xyz),size=100000,p=area/area.sum())
            bary=rng.dirichlet([1,1,1],size=len(faces))
            uv,charts=atlas.sample(tex,result['corners'],faces,bary,by_chart=True)
            totals=np.zeros(3)
            for key,stamp in result['stamps'].items():
                hits=np.isin(charts,[i for i,name in enumerate(result['ids']) if key==name])
                pts=(uv[hits]-.5)*[stamp.width_m,stamp.height_m]
                coverage=np.array([stamp.sample(pts,t)[:,3].sum() for t in range(3)])
                assert np.all(coverage>0),(key,coverage)
                totals+=coverage
            print(row['path'],len(np.unique(tags[tags>0])),'tags, sampled area %',np.round(totals/1000,3))
            assert selection.resolve(folder,asset,**dict(args,source='0'*64)) is None
            target=folder/(doc['pack']+'.pack')
            original=target.read_bytes()
            target.write_bytes(b'truncated')
            assert read()['art']=='original'
            assert runtime().atlas==row['atlas'] and not runtime().pack
            target.write_bytes(original)
            path=folder/(binding.atlas+'.atlas')
            backup=path.read_bytes()
            path.unlink()
            assert runtime().atlas==row['atlas']
            path.write_bytes(backup)
            original_atlas=folder/(row['atlas']+'.atlas')
            saved=original_atlas.read_bytes()
            original_atlas.write_bytes(b'broken')
            assert runtime() is None
            original_atlas.write_bytes(saved)
            assert runtime()==binding

        before=marker.read_bytes()
        manifest.write_text('{}')
        assert subprocess.run(custom,capture_output=True).returncode==1 and marker.read_bytes()==before
        manifest.write_text(json.dumps(data))
        rough=art/data['levels'][0]['roughness']
        with Image.open(rough) as image:
            image.convert('L').point(lambda x:255-x).save(rough)
        events=run(custom)
        assert [e['result'] for e in events if e['state']=='cards']==['reused']*2
        assert selection.selected(folder)['pack']!=doc['pack']
        assert not any(e['state'] in ('building','rasterizing') for e in events)
        data['stamps'][0]['width_m']*=1.01
        manifest.write_text(json.dumps(data))
        assert [e['result'] for e in run(custom) if e['state']=='cards']==['mapped']*2
        before=marker.read_bytes()
        with subprocess.Popen(custom,stdout=subprocess.PIPE,text=True) as child:
            start=json.loads(child.stdout.readline())
            Path(start['cancel']).touch()
            child.communicate(timeout=45)
            assert child.returncode==2 and marker.read_bytes()==before
        assert run(tool+['disable',*common])[-1]['state']=='disabled'
        assert not marker.exists() and read() is None and runtime() is None
        print('PASS original, custom, invalid, stale, corrupt, shading reuse, resized footprint, cancellation, disable')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--game',type=Path,required=True)
    p.add_argument('--profile',type=Path,required=True)
    p.add_argument('--pack',type=Path,required=True)
    p.add_argument('--cache')
    p.add_argument('--legacy-fca-scene',type=Path,help='Requires the matching existing FCA v1 selection')
    a=p.parse_args()
    exercise(a.game,a.profile,a.pack,a.cache,a.legacy_fca_scene)
