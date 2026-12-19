"""Read the inspector's active library into a disposable single-ship UE input."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT.parent / 'SFC-Remix-Return-Test'
for directory in ('src/assets', 'src/rendering/ue', 'tools/model_inspector'):
    path = str(ROOT / directory)
    if path not in sys.path:
        sys.path.append(path)


def resolve(source, variant):
    # Never execute code from the capture, model folder or selected pack.
    import prepared_atlas
    model = (GAME / source['asset']['model']).resolve(strict=True)
    if not model.is_relative_to((GAME / 'Assets/Models').resolve()) or model.suffix.lower() != '.mod':
        raise ValueError('Expected a test-copy MOD')
    return prepared_atlas.resolve(model, variant)


def _write(path, data):
    """Publish complete files. Recheck cached bytes even on subsequent launches."""
    if path.is_symlink():
        raise ValueError('Invalid preview cache file')
    if path.is_file() and path.stat().st_size == len(data) and path.read_bytes() == data:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        pending = Path(stream.name)
        stream.write(data)
    pending.replace(path)


def _copy_images(source, folder, target):
    # Keep only companions referenced by this capture. No game directory writes.
    if 'ue_image_pack' in source:
        pack = source['ue_image_pack']
        key = pack.get('parent_content', source['asset']['content'])
        names = {key+'.sfcimg'}
    else:
        names = {image['file'] for key in ('images','ue_roughness','ue_emission')
                 for image in source.get(key, {}).values()}
    for name in names:
        if (not name or name in ('.','..') or ':' in name or Path(name).name != name
                or name.lower().endswith(('.surfacebin','.json'))):
            raise ValueError('Invalid preview companion name')
        _write(target / name, (folder / name).read_bytes())


def _surface(source, profile, info, data, sheets, model):
    import numpy as np
    from damage_projection import ProjectionFrames
    from damage_surface_preparation import SurfacePreparation

    corners = source['corners']
    count = len(corners)
    if (not count or count % 3 or len(source['damage_uv']) != count
            or not np.array_equal(model.points, source['positions'])
            or not np.array_equal([c[0] for c in model.corners], [c[0] for c in corners])
            or not np.array_equal([c[1] for c in model.corners], [c[1] for c in corners])
            or not np.array_equal(np.sort(source['indices']), np.arange(count))
            or any(a % 3 or b != a+1 or c != a+2 for a,b,c in np.reshape(source['indices'],(-1,3)))):
        raise ValueError('Capture geometry does not match the prepared MOD')
    tex, uv = data['atlas'], data['corners']
    if (tex.ndim != 3 or tex.shape[2] != 4 or tex.dtype != np.dtype('<u2')
            or not 0 < tex.shape[0] <= 4096 or not 0 < tex.shape[1] <= 1024
            or uv.shape != (count//3,3,2) or not np.isfinite(uv).all()
            or sheets.shape != (3,3,1024,1024,4) or sheets.dtype != np.uint8
            or hashlib.sha256(sheets).hexdigest() != info['planes']):
        raise ValueError('Invalid prepared atlas or material sheets')

    asset = source['asset']
    content, revision = asset['content'], asset['revision']
    reader = SimpleNamespace(session=source['session'], origins={revision:dict(fragment=None)},
        revisions={revision:(content, source['owner_epoch'], 0, 0)},
        assets={content:SimpleNamespace(geometry_content=asset.get('geometry_content',content))})
    frame = ProjectionFrames().frame(reader,revision)
    # Production surface layout, unmodified 16-bit lookup and all nine BGRA planes.
    payload = dict(width=tex.shape[1], height=tex.shape[0],
                   lookup=hashlib.sha256(tex).hexdigest(), cards=info['planes'])
    atlas = SimpleNamespace(uv=uv.reshape(-1,2).tolist(), regions=[0]*count,
                            stats=dict(accepted=1), payload=payload)
    surface = SurfacePreparation(profile).prepare(reader,revision,frame,atlas)
    return frame, surface


def prepare(scene, profile, output, layout=1):
    """One-based layout, or zero for originals. Never activate or generate a library."""
    if type(layout) is not int or not 0 <= layout <= 4:
        raise ValueError('Use layout 1 through 4, or 0 for originals')
    raw = scene.read_bytes()
    source = json.loads(raw)
    if 'ue_surface_damage' in source:
        raise ValueError('Choose the original capture instead of an already staged surface')
    original = dict(source='sfc.damage-originals.v1', layout=0)
    if not layout or not source.get('damage_uv'):
        return scene, profile, original
    try:
        if source.get('fragment') or source.get('asset_reference'):
            raise ValueError('Prepared preview needs a complete intact ship')
        settings = json.loads(profile.read_bytes())
        if settings['values']['shading'] != 'Lit':
            raise ValueError('Prepared damage needs a lit profile')
        info, data, sheets, model = resolve(source,layout-1)
        settings['values']['damage_projection_mode'] = 'Surface stamps'
        frame, surface = _surface(source,settings,info,data,sheets,model)
        source.update(ue_damage_projection=frame,ue_surface_damage=surface)
        target = output / hashlib.sha256(raw).hexdigest()[:24]
        target.mkdir(parents=True,exist_ok=True)
        if target.resolve().parent != output.resolve():
            raise ValueError('Invalid preview cache directory')
        if scene.parent.resolve() != target.resolve():
            _copy_images(source,scene.parent,target)
            _write(target / 'original.json',raw)
        _write(target / (surface['cards']+'.surfacebin'),sheets.tobytes())
        _write(target / (surface['lookup']+'.surfacebin'),data['atlas'].tobytes())
        rendered = json.dumps(settings,allow_nan=False).encode()
        session_profile = target / ('appearance-'+hashlib.sha256(rendered).hexdigest()[:24]+'.json')
        definition = target / ('layout-'+surface['geometry_key']+'.json')
        _write(session_profile,rendered)
        _write(definition,json.dumps(source,separators=(',',':'),allow_nan=False).encode())
        return definition, session_profile, dict(source='sfc.ue.damage-selection.v2',
            layout=layout, layouts=info['variants'], pack=info['pack'], name=info['name'],
            key=info['key'], geometry_key=surface['geometry_key'], cards=surface['cards'],
            lookup=surface['lookup'], model_sha256=info['source'])
    except (OSError, ImportError, ValueError, TypeError, AttributeError, KeyError, IndexError,
            OverflowError, RecursionError) as error:
        return scene,profile,dict(original,fallback=str(error) or type(error).__name__)
