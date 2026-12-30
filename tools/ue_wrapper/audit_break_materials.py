"""Read-only comparison of active material roles across all eligible model LODs."""
import argparse
import json
from pathlib import Path
import damage_selection
import layout_inputs
from break_preload import sections
from prepared_break import decode
from sfc_mod_geometry import read
from sfc_mod_materials import describe


def inventory(path, split):
    roles = set()
    missing = set()
    pairs = set()
    raw = path.read_bytes()
    levels = sum(tag == b'MOD0' for tag, _ in sections(raw))
    intact = None if split else read(raw)
    for lod in range(levels):
        mesh = decode(raw,lod)[0] if split else intact[lod]
        level = describe(path,raw,mesh,lod,levels)
        for row in level['materials']:
            if not row['faces']:
                continue
            pair = []
            for role in ('diffuse', 'illumination'):
                ref = row[role]
                if ref:
                    if ref['path']:
                        roles.add((role, Path(ref['path']).name.casefold()))
                    else:
                        missing.add((role, ref['name'], ref['status']))
                pair.append(ref['name'].casefold() if ref else '')
            pairs.add(tuple(pair))
    return roles, pairs, missing


def audit(game):
    for name in sorted(layout_inputs.inventory(game)[0]):
        path = game/name
        child = path.with_name(path.stem+'_brk.mod')
        if not child.is_file():
            yield dict(model=name, status='no-brk')
            continue
        try:
            base, pairs, _ = inventory(path, False)
            roles, extra, missing = inventory(child, True)
            yield dict(model=name, status='checked', exclusive=sorted(roles-base),
                       new_pairs=sorted(extra-pairs), unresolved=sorted(missing))
        except (ValueError, OSError, IndexError, KeyError, ArithmeticError) as exc:
            yield dict(model=name, status='unsupported', reason=str(exc))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', type=Path, default=damage_selection.GAME)
    print(json.dumps(list(audit(parser.parse_args().game)), indent=2))
