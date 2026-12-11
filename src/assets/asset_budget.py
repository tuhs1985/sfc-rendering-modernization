"""Startup-frozen source preparation limits; byte budgets never resize assets."""
from contextlib import contextmanager
from dataclasses import dataclass, fields
from pathlib import Path
from threading import Condition
import tomllib

MiB = 1024 * 1024


@dataclass(frozen=True)
class AssetBudget:
    mesh_bytes: int = 16 * MiB
    encoded_image_bytes: int = 128 * MiB
    decoded_image_bytes: int = 128 * MiB
    image_session_bytes: int = 0
    source_session_bytes: int = 0
    preparation_bytes: int = 512 * MiB
    definition_bytes: int = 128 * MiB

    def __post_init__(self):
        per_file = {'mesh_bytes', 'encoded_image_bytes', 'decoded_image_bytes', 'definition_bytes'}
        for field in fields(self):
            value = getattr(self, field.name)
            maximum = 2**31 - 1 if field.name in per_file else (2**32-1 if field.name=='image_session_bytes' else 4 * 1024**3)
            minimum = 0 if field.name in {'image_session_bytes', 'source_session_bytes'} else 1
            if type(value) is not int or not minimum <= value <= maximum:
                raise ValueError(f'Invalid asset budget: {field.name}')
        if not 2 * MiB <= self.mesh_bytes <= 128 * MiB:
            raise ValueError('Mesh byte budget must be 2..128MiB')
        if ((self.image_session_bytes and self.decoded_image_bytes > self.image_session_bytes)
                or (self.image_session_bytes and self.source_session_bytes
                    and self.image_session_bytes > self.source_session_bytes)):
            raise ValueError('Decoded/image/source budget ordering')
        if self.source_session_bytes and self.mesh_bytes * 4 > self.source_session_bytes:
            raise ValueError('Source budget cannot hold four mesh transfers')
        if self.preparation_bytes < self.encoded_image_bytes + 3 * self.decoded_image_bytes:
            raise ValueError('Preparation budget cannot hold one image decode')


DEFAULT_BUDGET = AssetBudget()


def load_budget(path=None):
    """Read once at startup; omitted path uses compatibility defaults, no I/O."""
    if path is None:
        return DEFAULT_BUDGET
    with Path(path).open('rb') as stream:
        raw = stream.read(16 * 1024 + 1)
    if len(raw) > 16 * 1024:
        raise ValueError('Asset budget profile exceeds 16KiB')
    try:
        data = tomllib.loads(raw.decode('utf-8'))
    except (UnicodeError, tomllib.TOMLDecodeError) as error:
        raise ValueError('Invalid asset budget TOML') from error
    keys = {field.name for field in fields(AssetBudget)}
    if set(data) != {'assets'} or not isinstance(data['assets'], dict) or set(data['assets']) != keys:
        raise ValueError('Asset budget profile keys')
    return AssetBudget(**data['assets'])


class ScratchBudget:
    """Aggregate transient reservations. Only preparation workers may wait."""
    def __init__(self, limit):
        self.limit = limit
        self.used = 0
        self.closed = False
        self.condition = Condition()

    @contextmanager
    def reserve(self, amount, *, wait=False):
        with self.condition:
            if type(amount) is not int or not 0 < amount <= self.limit:
                raise ValueError('Preparation scratch byte budget')
            while not self.closed and self.used + amount > self.limit:
                if not wait:
                    raise ValueError('Preparation scratch byte budget busy')
                self.condition.wait()
            if self.closed:
                raise ValueError('Preparation cancelled')
            self.used += amount
        try:
            yield
        finally:
            with self.condition:
                self.used -= amount
                self.condition.notify_all()

    def close(self):
        with self.condition:
            self.closed = True
            self.condition.notify_all()
