"""Saved FCA rest-frame and optional projection GPU comparison; never launches SFC.

CPU preparation uses current decoders/publisher. Camera placement is explicitly
synthetic. GPU readbacks/timestamps serialize these fixtures, not normal play.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace as NS

import numpy as np
from PIL import Image
from qualify import ROOT, runtime_exe

for part in ('src/rendering/ue', 'src/assets', 'src/transport'):
    sys.path.insert(0, str(ROOT / part))
from appearance_profile import load, save_atomic
from source_reader import SourceReader
from scene_definition import DefinitionPublisher
from damage_resources import manifest
from damage_projection import mesh, projection_coordinates
from damage_projection_alignment import qualify_alignment
from qualify_live_appearance import Channel, close_window


def close_projection_probe(process):
    # A closing UE window can disappear while render resources drain. This
    # diagnostic-only allowance follows an already posted close; no terminate.
    try:
        close_window(process)
    except (subprocess.TimeoutExpired, RuntimeError):
        if process.poll() is None:process.wait(timeout=30)
        if process.returncode != 0:raise



def prepare(capture, camera, profile, game, output):
    capture,camera,profile,game,output=(p.resolve() for p in (capture,camera,profile,game,output))
    output.mkdir(parents=True, exist_ok=False)
    reference = json.loads(camera.read_text(encoding='utf-8-sig'))['frames'][0]
    reference = copy.deepcopy(reference)
    view = np.asarray(reference['view'], float)
    center = view @ np.asarray(reference['model']) @ np.array([0, 0, 0, 1])
    view[:3, 3] -= center[:3] * 2 / 3
    reference.update(view=view.tolist(), viewport=[0, 0, 512, 288])
    receiver = NS(retain_assets=False, break_models=True, name='Local\\SFCBridge_' + 'd' * 32)
    reader = SourceReader(receiver, game, os.getpid())
    launch = load(profile)
    if launch['values']['damage_projection_mode']=='SFC-derived':launch['values']['damage_projection_mode'] = 'Triplanar'
    publisher = DefinitionPublisher(output, appearance=launch)
    records = []
    originals = {}
    # Latest saved fixture: intact owner1/revision1, owner2/revision3; four pieces each, reordered.
    for revision in (1, 3, 5, 6, 7, 8, 9, 10, 11, 12):
        packet = capture / f'LIVE-SCENE-001-asset-{revision}.bin'
        refs = packet.with_suffix('.json')
        raw, names = packet.read_bytes(), refs.read_bytes()
        originals[str(packet)] = hashlib.sha256(raw).hexdigest()
        originals[str(refs)] = hashlib.sha256(names).hexdigest()
        owner = json.loads(names)['owner_epoch']
        started = time.perf_counter()
        _, decoded, asset = reader._prepare_worker_transfer(owner, raw, names)
        reader._admit_prepared(revision, decoded, asset)
        prepared = time.perf_counter()
        instance = dict(session=reader.session, owner_epoch=owner, revision=revision,
                        asset=asset.content, model=reference['model'])
        snapshot = dict(session=reader.session, source_pid=reader.source_pid, frame=1, sequence=1,
                        camera=(reference['view'], reference['projection'], reference['viewport']), instances=[instance])
        path = publisher.publish(reader, snapshot, instance)
        published = time.perf_counter()
        data = json.loads(path.read_text())
        data.update(source_packet=str(packet.relative_to(ROOT)),
                    source_scope='Original saved geometry/UV/images; synthetic common close camera/model placement, not captured simultaneous breakup')
        path.write_text(json.dumps(data, separators=(',', ':')), encoding='utf-8')
        rest = data['ue_damage_projection']
        assert rest['qualified'], rest
        records.append(dict(revision=revision, owner=owner, path=str(path), rest=rest,
                            preparation_ms=1000 * (prepared - started), publication_ms=1000 * (published - prepared),
                            adapter_extra_uv_bytes=len(asset.corners) * 32))
    intact = reader.assets[reader.revisions[1][0]]
    pieces = [reader.assets[reader.revisions[r][0]] for r in (5, 6, 7, 8)]
    proof = qualify_alignment(mesh(intact), tuple(mesh(p) for p in pieces))
    assert proof.qualified, proof
    # Coordinate proof across every matched point, including after the parent
    # is retired. No pose is used to infer a bind and no source array is edited.
    parent_frame = publisher.projection.frame(reader, 1)
    maximum = 0.
    for revision, piece, mapping in zip((5, 6, 7, 8), pieces, proof.vertex_maps):
        frame = publisher.projection.frame(reader, revision)
        for point, index in zip(piece.positions, mapping):
            a = projection_coordinates(point, frame)
            b = projection_coordinates(intact.positions[index], parent_frame)
            maximum = max(maximum, float(np.linalg.norm(np.subtract(a, b))))
    assert maximum < 2e-5, maximum
    reader.retired_epochs[1] = 2
    assert publisher.projection.frame(reader, 5)['seed'] == parent_frame['seed']
    first = {reader.origins[r['revision']]['fragment']['index']: r for r in records[2:6]}
    second = {reader.origins[r['revision']]['fragment']['index']: r for r in records[6:]}
    for index in first:
        a, b = first[index], second[index]
        assert a['owner'] != b['owner']
        assert reader.revisions[a['revision']][0] == reader.revisions[b['revision']][0]
        assert a['rest']['seed'] != b['rest']['seed']
    assert len(reader.assets) == 5, len(reader.assets)
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in originals.items())
    result = dict(result='SAVED_REST_COORDINATES_QUALIFIED', records=records,
                  scale=proof.scale, offset=proof.translation, max_source_error=proof.max_position_error,
                  max_damage_coordinate_error_metres=maximum, triangle_count=len(intact.polygons),
                  unique_assets=len(reader.assets), bindings=len(records), original_sha256=originals,
                  scope='Object-local rest correspondence, not exact world-space continuity at fragment birth')
    (output / 'prepared.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    return result


def statistics(values):
    a = np.asarray(values, float)
    return dict(median=float(np.median(a)), p95=float(np.percentile(a, 95)),
                p99=float(np.percentile(a, 99)), maximum=float(a.max()), samples=len(a))


def compare(exe, prepared, profile, game, output):
    exe,prepared,profile,game,output=(p.resolve() for p in (exe,prepared,profile,game,output))
    output.mkdir(parents=True, exist_ok=False)
    source = json.loads(prepared.read_text())
    scene = Path(source['records'][0]['path'])
    before = profile.read_bytes()
    report = dict(scope='512x288 stationary original FCA; private instantaneous tier fixture; diagnostic serialized colour capture, not fleet/game FPS', cases={})
    # Mirrored ordering limits simple warm-cache/order bias, without claiming confidence.
    for index, mode in enumerate(('SFC-derived', 'Hard-axis', 'Triplanar', 'Volumetric', 'Volumetric', 'Triplanar', 'Hard-axis', 'SFC-derived')):
        folder = output / f'{index}-{mode}'
        folder.mkdir()
        cfg = folder / 'launch.json'
        launch = load(profile)
        launch['values']['damage_projection_mode'] = mode
        launch['values']['damage_transition_seconds'] = 0 # Explicit static-tier diagnostic; saved fade remains untouched.
        save_atomic(cfg, launch)
        library = manifest(game, folder)
        args = [str(runtime_exe(exe)), '-windowed', '-ResX=640', '-ResY=360', '-nosound', '-nolog',
                '-SFCDiagnostics', '-SFCStillLightingProbe', '-SFCStillLightingPasses=both',
                '-SFCStillLightingTiming', '-SFCStillLightingSamples=64', f'-SFCDamageProbe={library}',
                f'-SFCScene={scene}', f'-SFCAppearance={cfg}', f'-SFCOutput={folder.resolve()}']
        started = time.perf_counter()
        with (folder / 'process.log').open('wb') as log:
            child = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT, timeout=120)
        if child.returncode:
            raise RuntimeError(f'Projection renderer failed: {folder}')
        receipt = json.loads((folder / 'still-lighting.json').read_text(encoding='utf-8-sig'))
        damage = json.loads((folder / 'damage-70.json').read_text(encoding='utf-8-sig'))
        assert damage['projection_mode'] == mode
        assert damage['instances'][0]['damage_rest_qualified']
        assert damage['instances'][0]['tier'] == 2
        assert damage['instances'][0]['weights']==[0,0,1]
        photos = sorted(folder.glob('still-*.bmp'))
        assert len(photos) == 64
        mask = np.fromfile(folder / 'physical-ship-mask.bin', np.uint8).reshape(288, 512) != 0
        pixels = {}
        for photo in photos:
            tick = int(photo.stem.split('-')[-1][:-5])
            image = np.asarray(Image.open(photo).convert('RGB')).copy()
            if tick in (65, 67, 69, 71, 75, 79, 127):
                pixels[tick] = image
                Image.fromarray(image).save(folder / f'frame-{tick}.png')
            photo.unlink()  # Lossless representative PNGs, not 64 redundant images.
        changed = int((abs(pixels[71].astype(int) - pixels[65].astype(int)).max(2)[mask] > 5).sum())
        assert changed > 0, (mode, 'No visible heavy damage')
        # Full repair restores the image in the same mode; different mappings
        # need not place different original severity images at identical scars.
        final_damage=json.loads((folder/'damage-127.json').read_text(encoding='utf-8-sig'))
        assert final_damage['instances'][0]['weights']==[0,0,0], final_damage
        repaired = float(abs(pixels[127].astype(float) - pixels[65].astype(float))[mask].mean())
        assert repaired < 2, (mode, repaired)
        report['cases'][folder.name] = dict(mode=mode, coverage=int(mask.sum()), heavy_changed_pixels=changed,
            repaired_mean_difference=repaired, process_seconds=time.perf_counter() - started,
            capture_gpu_ms=statistics(receipt['capture_gpu_ms'][-65:-1]),
            damage=damage, image_sha256={str(k): hashlib.sha256(v.tobytes()).hexdigest() for k, v in pixels.items()})
        (output / 'observations.json').write_text(json.dumps(report, indent=2))
        print(folder.name, report['cases'][folder.name]['capture_gpu_ms'], flush=True)
    assert profile.read_bytes() == before
    report.update(result='PROJECTION_GPU_DAMAGE_REPAIR_PASS', profile_unchanged=True,
                  sample_graph_counts={'SFC-derived': 9, 'Hard-axis': 9, 'Triplanar': 27, 'Volumetric': 27},
                  sample_count_scope='Constructed damage texture-sample nodes, not compiled instruction count or total frame multiplier')
    (output / 'qualified.json').write_text(json.dumps(report, indent=2))
    return report


def live(exe, prepared, profile, game, output, *, modes=("Hard-axis", "Triplanar", "Volumetric", "Surface stamps")):
    """Exercise actual live IPC, pixels, fixed mode and retained build counts."""
    exe, prepared, profile, game, output = (p.resolve() for p in (exe, prepared, profile, game, output))
    output.mkdir(parents=True, exist_ok=False)
    inputs = json.loads(prepared.read_text())
    scene = Path(inputs['records'][0]['path'])
    original = profile.read_bytes()
    results = {}
    for mode in modes:
        folder = output / mode
        folder.mkdir()
        cfg = folder / 'launch.json'
        launch = load(profile)
        launch['values']['damage_projection_mode'] = mode
        save_atomic(cfg, launch)
        library = manifest(game, folder)
        channel = Channel()
        process = None
        captures = {}
        receipts = []
        try:
            args = [str(runtime_exe(exe)), '-windowed', '-ResX=640', '-ResY=360', '-nosound', '-nolog',
                    '-SFCDiagnostics', '-SFCLiveAppearanceCheck', f'-SFCLiveDamageManifest={library}',
                    '-SFCLiveDamageTier=2', f'-SFCScene={scene}', f'-SFCAppearance={cfg}',
                    f'-SFCOutput={folder}', f'-SFCAppearanceLive={channel.name}']
            with (folder / 'process.log').open('wb') as log:
                process = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT)
                cases = [('initial', {}, 1), ('tile', {'damage_projection_tile': 150}, 1),
                         ('rotation', {'damage_projection_rotation_z': 45}, 1),
                         ('offset', {'damage_projection_offset_x': 30}, 1),
                         ('variation', {'damage_projection_variation': 30}, 1),
                         ('restore', {}, 1), ('locked-mode', {'damage_projection_mode': 'SFC-derived'}, 2)]
                if mode == 'Surface stamps':
                    cases=[('initial',{},1),('tint',{'tint_r':.3},1),
                           ('restore',{},1),('locked-tile',{'damage_projection_tile':150},2),
                           ('locked-mode',{'damage_projection_mode':'SFC-derived'},2)]
                if mode == 'Triplanar':
                    cases.insert(-2, ('sharpness', {'damage_projection_sharpness': 1}, 1))
                for name, changes, status in cases:
                    candidate = copy.deepcopy(launch)
                    candidate['values'].update(changes)
                    revision = channel.publish(candidate)
                    photo = folder / f'live-{revision}00000.bmp'
                    stats = folder / f'live-{revision}.json'
                    deadline = time.monotonic() + 90
                    while True:
                        if process.poll() is not None:
                            raise RuntimeError('Live projection renderer exited: ' + mode)
                        try:
                            if channel.word(36) == revision and channel.word(40) == status:
                                receipt = json.loads(stats.read_text(encoding='utf-8-sig'))
                                with Image.open(photo) as opened:
                                    picture = np.asarray(opened.convert('RGB')).copy()
                                break
                        except (OSError, ValueError):
                            pass
                        if time.monotonic() > deadline:
                            raise RuntimeError('Missing matched live projection pixels: ' + name)
                        time.sleep(.01)
                    assert receipt['damage']['projection_mode'] == mode
                    assert receipt['damage']['instances'][0]['weights'] == [0, 0, 1]
                    captures[name] = picture
                    receipts.append(dict(name=name, status=status, receipt=receipt))
                    Image.fromarray(picture).save(folder / (name + '.png'))
                    photo.unlink()
                close_projection_probe(process)
            assert process.returncode == 0
            counts = {tuple(item['receipt'][key] for key in ('asset_builds', 'image_builds', 'material_builds')) for item in receipts}
            assert len(counts) == 1, 'Live coordinates rebuilt retained assets'
            baseline = captures['initial'].astype(int)
            differences = {name: int((abs(image.astype(int) - baseline).max(2) > 5).sum()) for name, image in captures.items()}
            for name in (('tint',) if mode=='Surface stamps' else ('tile', 'rotation', 'offset', 'variation')):
                assert differences[name] > 10, (mode, name, differences)
            if mode == 'Triplanar':
                assert differences['sharpness'] > 10, differences
            for name in (('restore','locked-mode','locked-tile') if mode=='Surface stamps' else ('restore','locked-mode')):
                assert abs(captures[name].astype(float) - baseline).mean() < 1, (mode, name)
            results[mode] = dict(cases=receipts, changed_pixels=differences, retained_build_counts=list(counts)[0])
            print('Live projection PASS', mode, differences, flush=True)
        finally:
            if process and process.poll() is None:
                close_projection_probe(process)
            channel.close()
    assert profile.read_bytes() == original
    result = dict(result='PROJECTION_LIVE_CONTROLS_PASS', cases=results, profile_unchanged=True)
    (output / 'qualified.json').write_text(json.dumps(result, indent=2))
    return result


def pieces(exe, prepared, profile, game, output, *, modes=("Hard-axis", "Triplanar", "Volumetric", "Surface stamps")):
    """Four saved pieces, fixed-heavy colour/SI/roughness path."""
    exe, prepared, profile, game, output = (p.resolve() for p in (exe, prepared, profile, game, output))
    output.mkdir(parents=True, exist_ok=False)
    source = json.loads(prepared.read_text())
    saved = profile.read_bytes()
    results = []
    for item in source['records'][2:6]:
        scene = Path(item['path'])
        for mode in modes:
            folder = output / f"{item['revision']}-{mode}"
            folder.mkdir()
            cfg = folder / 'launch.json'
            launch = load(profile)
            launch['values']['damage_projection_mode'] = mode
            save_atomic(cfg, launch)
            library = manifest(game, folder)
            args = [str(runtime_exe(exe)), '-windowed', '-ResX=640', '-ResY=360', '-nosound', '-nolog',
                    '-SFCDiagnostics', '-SFCStillLightingProbe', '-SFCStillLightingPasses=both',
                    f'-SFCDamageProbe={library}', f'-SFCScene={scene}', f'-SFCAppearance={cfg}',
                    f'-SFCOutput={folder}']
            with (folder / 'process.log').open('wb') as log:
                child = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT, timeout=120)
            assert child.returncode == 0, folder
            damage = json.loads((folder / 'damage-64.json').read_text(encoding='utf-8-sig'))
            state = damage['instances'][0]
            assert state['native_fixed_heavy'] and state['weights'] == [0, 0, 1]
            assert state['damage_rest_qualified'] and state['damage_rest_root'] == 1
            coverage = np.fromfile(folder / 'physical-ship-mask.bin', np.uint8)
            assert coverage.sum() > 0
            for photo in folder.glob('still-*.bmp'):
                if photo.stem.startswith('still-71'):
                    Image.open(photo).save(folder / 'heavy.png')
                photo.unlink()
            results.append(dict(revision=item['revision'], mode=mode, damage=damage, coverage=int(coverage.sum())))
            print('Piece PASS', item['revision'], mode, flush=True)
    assert profile.read_bytes() == saved
    result = dict(result='PROJECTION_SAVED_PIECES_GPU_PASS', cases=results, profile_unchanged=True,
                  scope='Synthetic common archived pose; not live fragment-birth/world-position continuity acceptance')
    (output / 'qualified.json').write_text(json.dumps(result, indent=2))
    return result


def invalid(exe, prepared, profile, game, output):
    """Malformed backend metadata must retain the ship and legacy damage pixels."""
    exe, prepared, profile, game, output = (p.resolve() for p in (exe, prepared, profile, game, output))
    output.mkdir(parents=True, exist_ok=False)
    source = Path(json.loads(prepared.read_text())['records'][0]['path'])
    original = source.read_bytes()
    saved = profile.read_bytes()
    cases = [('baseline', None), ('session', {'session': 'wrong-session'}),
             ('owner', {'owner_epoch': 999}), ('revision', {'revision': 999}),
             ('root', {'root_owner_epoch': 999}), ('scale', {'scale': 0})]
    results = {}
    baseline = None
    for name, change in cases:
        data = json.loads(original)
        if change:
            data['ue_damage_projection'].update(change)
        # Images retain their exact existing relative bindings. This is a fresh
        # diagnostic definition, never a mutation of a published/source packet.
        scene = source.with_name('invalid-projection-' + name + '-' + hashlib.sha256(str(output).encode()).hexdigest()[:8] + '.json')
        assert not scene.exists()
        scene.write_text(json.dumps(data))
        folder = output / name
        folder.mkdir()
        cfg = folder / 'launch.json'
        launch = load(profile)
        launch['values'].update(damage_projection_mode='SFC-derived' if change is None else 'Triplanar',
                                damage_transition_seconds=0)
        save_atomic(cfg, launch)
        library = manifest(game, folder)
        args = [str(runtime_exe(exe)), '-windowed', '-ResX=640', '-ResY=360', '-nosound', '-nolog',
                '-SFCDiagnostics', '-SFCStillLightingProbe', '-SFCStillLightingPasses=both',
                f'-SFCDamageProbe={library}', f'-SFCScene={scene}', f'-SFCAppearance={cfg}', f'-SFCOutput={folder}']
        with (folder / 'process.log').open('wb') as log:
            child = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT, timeout=120)
        assert child.returncode == 0, name
        damage = json.loads((folder / 'damage-70.json').read_text(encoding='utf-8-sig'))
        assert damage['instances'][0]['damage_rest_qualified'] == (change is None)
        assert damage['instances'][0]['weights'] == [0, 0, 1]
        image = np.asarray(Image.open(next(folder.glob('still-710*.bmp'))).convert('RGB')).copy()
        mask = np.fromfile(folder / 'physical-ship-mask.bin', np.uint8).reshape(288, 512) != 0
        if baseline is None:
            baseline = image
            baseline_mask = mask
        assert np.array_equal(mask, baseline_mask)
        difference = float(abs(image.astype(float) - baseline.astype(float))[mask].mean())
        assert difference < 1, (name, difference)
        for photo in folder.glob('still-*.bmp'):
            photo.unlink()
        results[name] = dict(damage=damage, fallback_mean_pixel_difference=difference, coverage=int(mask.sum()))
        print('Metadata fallback PASS', name, difference, flush=True)
    assert source.read_bytes() == original and profile.read_bytes() == saved
    result = dict(result='PROJECTION_METADATA_FALLBACK_GPU_PASS', cases=results, original_inputs_unchanged=True)
    (output / 'qualified.json').write_text(json.dumps(result, indent=2))
    return result


def pattern(exe, prepared, profile, game, output):
    """Recognizable synthetic field on assembled rest pieces; no game art edits.

Only non-overlapping interior piece pixels are compared: independently rendered
pieces cannot establish which overlapping surface the assembled ship occludes.
"""
    exe, prepared, profile, output = (p.resolve() for p in (exe, prepared, profile, output))
    output.mkdir(parents=True, exist_ok=False)
    records = json.loads(prepared.read_text())['records']
    original_profile = profile.read_bytes()
    y, x = np.mgrid[:256, :256]
    grid = np.stack((48 + ((x // 32) % 2) * 160, 48 + ((y // 32) % 2) * 160,
                     48 + (((x + y) // 32) % 2) * 160), axis=2).astype(np.uint8)
    Image.fromarray(grid).save(output / 'grid.bmp')
    library = output / 'diagnostic-grid.json'
    library.write_text(json.dumps(dict(schema='sfc.damage-originals.v1', root=str(output),
        pairs=[dict(family=i//3, severity=i%3, primary='grid.bmp', companion='grid.bmp') for i in range(9)])))
    results = {}
    for mode in ('Hard-axis', 'Triplanar'):
        photos, masks = [], []
        for item in [records[0]] + records[2:6]:
            source = Path(item['path'])
            data = json.loads(source.read_bytes())
            if data.get('fragment'):
                frame = data['ue_damage_projection']
                correction = np.eye(4)
                correction[:3, :3] *= frame['scale']
                correction[:3, 3] = frame['offset']
                data['frames'][0]['model'] = (np.asarray(data['frames'][0]['model']) @ correction).tolist()
            data['source_scope'] = 'Synthetic rest-assembled geometry pose and diagnostic colour field; not live destruction timing'
            scene = source.with_name('pattern-' + mode + '-' + str(item['revision']) + '-' + hashlib.sha256(str(output).encode()).hexdigest()[:8] + '.json')
            assert not scene.exists()
            scene.write_text(json.dumps(data))
            folder = output / (mode + '-' + str(item['revision']))
            folder.mkdir()
            cfg = folder / 'launch.json'
            launch = load(profile)
            launch['values'].update(damage_projection_mode=mode, damage_transition_seconds=0,
                light0_enabled=False, light1_enabled=False, sky_enabled=False, gi_method='None', reflection_method='None',
                emissive_enabled=True, emissive_strength=1, damage_emissive_strength=1, emissive_gamma=1,
                emissive_black=0, emissive_white=1, emissive_desaturation=0, emissive_diffuse_modulation=False,
                emissive_tint_r=1, emissive_tint_g=1, emissive_tint_b=1, emissive_raytraced_multiplier=0,
                exposure=0, saturation=1, contrast=1, gamma=1, gain=1, offset=0, filter='Bilinear')
            save_atomic(cfg, launch)
            args = [str(runtime_exe(exe)), '-windowed', '-ResX=640', '-ResY=360', '-nosound', '-nolog',
                    '-SFCDiagnostics', '-SFCStillLightingProbe', '-SFCStillLightingPasses=both',
                    f'-SFCDamageProbe={library}', f'-SFCScene={scene}', f'-SFCAppearance={cfg}', f'-SFCOutput={folder}']
            with (folder / 'process.log').open('wb') as log:
                child = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT, timeout=120)
            assert child.returncode == 0, folder
            photo = next(folder.glob('still-710*.bmp'))
            image = np.asarray(Image.open(photo).convert('RGB')).copy()
            Image.fromarray(image).save(folder / 'grid.png')
            photos.append(image)
            masks.append(np.fromfile(folder / 'physical-ship-mask.bin', np.uint8).reshape(288, 512) != 0)
            for photo in folder.glob('still-*.bmp'):
                photo.unlink()
        count = np.stack(masks[1:]).sum(0)
        metrics = []
        for image, mask in zip(photos[1:], masks[1:]):
            visible = mask & masks[0] & (count == 1)
            # Erode one pixel to exclude raster boundary coverage differences.
            interior = visible.copy()
            for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                interior &= np.roll(visible, (dy, dx), (0, 1))
            error = abs(image.astype(float) - photos[0].astype(float))[interior]
            assert len(error) > 50, (mode, 'Insufficient unique visible piece pixels')
            mean = float(error.mean())
            assert mean < 1, (mode, mean)
            metrics.append(dict(compared_pixels=len(error), mean_rgb_difference=mean, max_rgb_difference=float(error.max())))
        results[mode] = metrics
        print('Diagnostic rest pattern PASS', mode, metrics, flush=True)
    assert profile.read_bytes() == original_profile
    result = dict(result='PROJECTION_REST_PATTERN_GPU_PASS', cases=results, saved_profile_unchanged=True,
                  scope='Synthetic rest assembly, unambiguous interior pixels only. Not live birth-pose continuity or every occluded surface.')
    (output / 'qualified.json').write_text(json.dumps(result, indent=2))
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='action', required=True)
    a = sub.add_parser('prepare')
    for key in ('capture', 'camera', 'profile', 'game', 'output'):
        a.add_argument(key, type=Path)
    a = sub.add_parser('compare')
    for key in ('exe', 'prepared', 'profile', 'game', 'output'):
        a.add_argument(key, type=Path)
    for action in ('live', 'pieces', 'invalid', 'pattern'):
        a = sub.add_parser(action)
        if action in ('live','pieces'):
            a.add_argument('--modes', nargs='+', choices=['Hard-axis','Triplanar','Volumetric','Surface stamps'],
                           default=argparse.SUPPRESS)
        for key in ('exe', 'prepared', 'profile', 'game', 'output'):
            a.add_argument(key, type=Path)
    args = vars(p.parse_args())
    action = args.pop('action')
    {'prepare': prepare, 'compare': compare, 'live': live, 'pieces': pieces, 'invalid': invalid, 'pattern': pattern}[action](**args)
