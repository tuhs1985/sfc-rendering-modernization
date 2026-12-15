"""Compatibility imports for existing standalone damage analyses."""
from pathlib import Path
import sys

_assets = str(Path(__file__).resolve().parents[2] / 'src' / 'assets')
if _assets not in sys.path:
    sys.path.insert(0, _assets)

from sfc_mod_geometry import Geometry, match, ordered_geometry as identity, read, triangles
