"""Shared inspector and UE material selection. Never open mod code or edit originals."""
from collections import Counter
from pathlib import Path
from threading import Lock
from types import SimpleNamespace

from asset_budget import DEFAULT_BUDGET
import enhancement_store as store

MOD = 'sfc.ue.material-mod.v1'
ROUGH = ('roughness', 'roughness_map_strength', 'roughness_map_black',
         'roughness_map_white', 'roughness_map_invert', 'roughness_map_gamma')


def _overrides(wrapper, mods, warn, observed=None):
    """Ascending priority. A broken row cannot mask a working lower layer."""
    layers = {}
    for mod in mods:
        try:
            folder = store.local(wrapper, 'mods/' + mod)
            file = folder / 'mod.json'
            raw = store.read(file, 1024 * 1024)
            doc = store.document(raw)
            if (doc['schema'] != MOD or not isinstance(doc['version'], str)
                    or not 1 <= len(doc['version']) <= 128 or not isinstance(doc['overrides'], list)):
                raise ValueError('Invalid mod manifest')
            if observed is not None:
                observed[file] = store.digest(raw)
        except store.INVALID as error:
            warn(f'{mod}: {error}')
            continue
        entries = {}
        for n, item in enumerate(doc['overrides']):
            try:
                name = store.relative(item['target'])
                kind = item['kind']
                if (not name.startswith('assets/models/') or kind not in ('image', 'roughness')
                        or not isinstance(item['file'], str)):
                    raise ValueError('Expected a model image or roughness map')
                source = store.checked(item['source'])
                path = store.local(folder, item['file'])
                sha = store.checked(item['sha256'])
                key = (name, kind)
                if key in entries:
                    entries[key] = None
                    raise ValueError('Duplicate target')
                r = store.recipe(kind, name, source, mod=mod, inputs={'art':sha},
                                 options={'version':doc['version'], 'file':store.relative(item['file'])})
                entries[key] = (r, path)
            except store.INVALID as error:
                warn(f'{mod} override {n+1}: {error}')
        for key, value in entries.items():
            if value is not None:
                layers.setdefault(key, []).append(value)
    return layers


def _roughness(name, source, pixels, width, height, values):
    return store.recipe('roughness', name, source, inputs={'pixels':pixels},
                        options=dict(width=width, height=height,
                                     **{key: float(values[key]) for key in ROUGH}))


def pack_roughness(raw,info):
    gray=raw[::4]
    if raw[1::4]==gray==raw[2::4] and raw[3::4]==b'\xff'*len(gray):
        return gray,dict(info,storage='r8',bgra_sha=store.digest(raw))
    return raw,info


def unpack_roughness(raw,info):
    if info.get('storage')!='r8':
        return raw
    import numpy as np
    if len(raw)!=info['width']*info['height']:
        raise ValueError('Invalid roughness size')
    pixels=np.frombuffer(raw,dtype=np.uint8).astype('<u4')
    pixels*=0x010101
    pixels|=0xff000000
    return pixels.tobytes()


def _valid(info, size, limit):
    w, h = info['width'], info['height']
    return (type(w) is int and type(h) is int and min(w,h)>0 and w*h*4 == size <= limit)


def open_selected(wrapper):
    try:
        snapshot = store.Library(wrapper).open()
        return PreparedMaterials(snapshot) if snapshot else None
    except store.INVALID:
        return None


class PreparedMaterials:
    def __init__(self, snapshot):
        self.snapshot = snapshot
        self.counts = Counter()
        self.lock = Lock()
        self.layers = _overrides(snapshot.library.wrapper, snapshot.mods, lambda _: None)

    def count(self, key):
        with self.lock:
            self.counts[key] += 1

    def _lookup(self, request, limit, reserve=None):
        row = self.snapshot.entries.get(store.address(request))
        if not row or row['recipe'] != request:
            return None
        compact=row['info'].get('storage')=='r8'
        if compact and request['kind']!='roughness':
            return None
        if not _valid(row['info'], row['size']*(4 if compact else 1), limit):
            return None
        if reserve:
            with reserve(row['size']):
                return self.snapshot.get(request)
        return self.snapshot.get(request)

    def _find(self, request, limit, reserve=None):
        key = request['name'], request['kind']
        for mod, path in reversed(self.layers.get(key, ())):
            if request['source'] != mod['source']:
                continue
            try:
                store.read(path, DEFAULT_BUDGET.encoded_image_bytes, mod['inputs']['art'])
                result = self._lookup(mod, limit, reserve)
                if result:
                    if request['kind']=='roughness' and any(
                            result[1][key]!=request['options'][key] for key in ('width','height')):
                        continue
                    self.count('override.' + request['kind'])
                    return result
            except store.INVALID:
                continue
        return self._lookup(request, limit, reserve)

    def image(self, name, source, limit=DEFAULT_BUDGET.decoded_image_bytes, reserve=None):
        try:
            hit = self._find(store.recipe('image', name, source), limit, reserve)
            if hit:
                self.count('hit.image')
                return hit
        except store.INVALID:
            pass
        self.count('miss.image')
        return None

    def roughness(self, image, values):
        try:
            request = _roughness(image.filename, image.original_sha256, image.decoded_sha256,
                                 image.width, image.height, values)
            hit = self._find(request, DEFAULT_BUDGET.decoded_image_bytes)
            if hit:
                raw, info = hit
                if (info['width'], info['height']) == (image.width, image.height):
                    raw=unpack_roughness(raw,info)
                    # The verified generation pins both the storage digest and
                    # the identity of the exact expanded bytes sent to UE.
                    sha = (store.checked(info['bgra_sha']) if info.get('storage')=='r8'
                           else store.digest(raw))
                    self.count('hit.roughness')
                    return dict(file='roughness-'+sha+'.bgra', width=image.width, height=image.height,
                                sha256=sha, original_sha256=image.original_sha256,
                                classification=info['classification']), raw
        except store.INVALID:
            pass
        self.count('miss.roughness')
        return None


class MaterialBuilder:
    """One source checksum per build. Recheck inputs immediately before switch."""
    def __init__(self, build, game, appearance, warn):
        self.build = build
        self.game = Path(game)
        self.appearance = appearance
        self.warn = warn
        self.observed = {}
        self.layers = _overrides(build.library.wrapper, build.mods, warn, self.observed)
        self.done = set()
        self.counts = Counter()

    def verify(self):
        for path, sha in self.observed.items():
            if store.digest(store.read(path, store.OBJECT_MAX)) != sha:
                raise ValueError('Input changed during preparation: '+path.name)

    def _make(self, recipe, raw, diffuse=None):
        from scene_bundle import texture
        from PIL.Image import DecompressionBombError
        if diffuse:
            # Check against the effective colour, even when the override was
            # prepared before a higher-resolution hull mod was enabled.
            image=self.build.entries[store.address(diffuse)]['info']
            def check_size(info):
                if (image['width'],image['height'])!=(info['width'],info['height']):
                    raise ValueError('Roughness must match the colour image size')
        if self.build.reuse(recipe):
            if diffuse:
                key=store.address(recipe)
                try:
                    check_size(self.build.entries[key]['info'])
                except ValueError:
                    del self.build.entries[key]
                    self.build.reused-=1
                    raise
            self.counts['reused'] += 1
            return
        try:
            desc, pixels = texture(raw, max_decoded_bytes=DEFAULT_BUDGET.decoded_image_bytes)
        except (OSError,DecompressionBombError) as error:
            raise ValueError('Cannot decode image') from error
        info = dict(width=desc['width'], height=desc['height'])
        if recipe['kind'] == 'roughness':
            check_size(info)
            if pixels[0::4]!=pixels[1::4] or pixels[1::4]!=pixels[2::4]:
                raise ValueError('Roughness must be grayscale')
            info['classification'] = 'AUTHORED_ROUGHNESS'
            pixels,info=pack_roughness(pixels,info)
        self.build.put(recipe, pixels, info)
        self.counts['built'] += 1

    def _derive(self, image):
        from roughness_preparation import RoughnessPreparation
        prep = RoughnessPreparation(self.appearance)
        if not prep.enabled:
            return
        row = self.build.entries[store.address(image)]
        info = row['info']
        r = _roughness(image['name'], image['source'], row['sha'], info['width'], info['height'], prep.values)
        if self.build.reuse(r):
            self.counts['reused'] += 1
            return
        desc, raw = prep.derive(SimpleNamespace(width=info['width'], height=info['height'],
                              bgra=self.build.library.payload(row), decoded_sha256=row['sha'],
                              original_sha256=image['source']))
        self.build.put(r,*pack_roughness(raw,dict(width=desc['width'],height=desc['height'],
                                                  classification=desc['classification'])))
        self.counts['built'] += 1

    def add(self, name, primary):
        name = store.relative(name)
        if (name, True) in self.done or (name, primary) in self.done:
            return
        path = store.local(self.game, name)
        raw = store.read(path, DEFAULT_BUDGET.encoded_image_bytes)
        source = store.digest(raw)
        if self.observed.setdefault(path, source) != source:
            raise ValueError('Input changed during preparation')
        image = store.recipe('image', name, source)
        if (name, False) not in self.done:
            self._make(image, raw)
        for kind in ('image','roughness') if primary else ('image',):
            for r, file in self.layers.get((name, kind), ()):
                try:
                    if r['source'] != source:
                        raise ValueError('Override targets a different original image')
                    data = store.read(file, DEFAULT_BUDGET.encoded_image_bytes, r['inputs']['art'])
                    if store.address(r) not in self.build.entries:
                        self._make(r, data, image if kind=='roughness' else None)
                    self.observed[file] = r['inputs']['art']
                    if kind == 'image':
                        image = r
                except (ValueError, FileNotFoundError, PermissionError) as error:
                    self.warn(f"{r['mod']} / {name}: {error}")
        if primary:
            self._derive(image)
        self.done.add((name, primary))
