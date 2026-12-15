"""Compare disk results with retained source packets. No game process required."""
import argparse
import hashlib
import json
from pathlib import Path
from load_model import inspect
from mesh_decode import decode_mesh


def verify(repo,game):
    audit=repo/'artifacts/ue-foundation/Shipping/surface-20261211/density-audit/models.json'
    seen=set()
    for row in json.loads(audit.read_bytes())['results']:
        path=repo/row['packet']
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=row['packet_sha256']:
            raise ValueError('Stale packet')
        mesh=decode_mesh(raw,path.with_suffix('.json').read_bytes())
        data=inspect(game/row['model'])
        for field in ('points','corners','polygons'):
            if data[field]!=tuple(mesh[field]):
                raise ValueError((row['model'],field))
        resources={r['id']:r['filename'].replace(chr(92),'/').casefold()
                   for r in mesh['refs']['resources']}
        total=0
        for group in mesh['groups']:
            binding=data['materials'][group['group']]
            if binding['flags']!=group['flags']:
                raise ValueError('Different flags')
            for role,channel,flag in [('primary','diffuse',1),('secondary','illumination',32)]:
                if not group['flags'] & flag:
                    continue
                item=binding[channel]
                if (item['offset']!=group[role+'_name_offset'] or not item['path'] or
                    Path(item['path']).relative_to(game.resolve()).as_posix().casefold()!=resources[group[role]]):
                    raise ValueError((row['model'],group['group'],role))
                total+=1
        print(row['model'],len(data['polygons']),total)
        seen.add(row['model'])
    if len(seen)<2:
        raise ValueError('Need multiple hulls')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('repo',type=Path)
    parser.add_argument('game',type=Path)
    args=parser.parse_args()
    verify(args.repo,args.game)
