"""Disk MOD materials. Preserve source UVs and never open paths from a model."""
from collections import Counter, defaultdict
from pathlib import Path, PureWindowsPath
from struct import unpack_from
from sfc_mod_geometry import read


def tables(raw):
    data={}
    pos=44
    while pos<len(raw):
        tag,size=unpack_from('<4sI',raw,pos)
        if tag in (b'MATS',b'STRS'):
            if tag in data:
                raise ValueError('Duplicate material or string table')
            data[tag]=raw[pos+8:pos+8+size]
        pos+=8+size+(-size)%4
    if len(data)!=2:
        raise ValueError('Missing material or string table')
    return data[b'MATS'],data[b'STRS']


def inspect(path,lod=0):
    path=Path(path).resolve(strict=True)
    if path.suffix.lower()!='.mod':
        raise ValueError('Choose a .mod file')
    raw=path.read_bytes()
    variants=read(raw)
    if not 0<=lod<len(variants):
        raise ValueError('Unknown LOD')
    mesh=variants[lod]
    return describe(path, raw, mesh, lod, len(variants))


def texture_files(path):
    """Resolve texture names using this model's siblings only."""
    files=defaultdict(list)
    for file in path.parent.iterdir():
        if (file.suffix.lower() in ('.bmp','.png','.jpg','.jpeg','.tga','.dds') and
                file.is_file() and file.resolve().parent==path.parent):
            for key in (file.name,file.stem):
                files[key.casefold()].append(file)
    return files


def binding(files,name,offset,sibling=False):
    hits=files[name.casefold()]
    path=(hits[0].name if sibling else str(hits[0])) if len(hits)==1 else None
    return dict(name=name,offset=offset,path=path,
                status='resolved' if len(hits)==1 else 'ambiguous' if hits else 'missing')


def describe(path, raw, mesh, lod, levels):
    """Use an already checked model or a decoded, labelled BRK level."""
    mats,strings=tables(raw)
    files=texture_files(path)

    def texture(offset):
        idx=unpack_from('<I',mats,offset)[0]
        end=strings.find(b'\0',idx)
        if end<0:
            raise ValueError('Invalid texture name offset')
        name=strings[idx:end].decode('cp1252')
        if not name or name in ('.','..') or PureWindowsPath(name).name!=name or ':' in name:
            raise ValueError('Invalid local texture name')
        return binding(files,name,idx)

    counts=Counter(group for group,_ in mesh.polygons)
    rows=[]
    pos=0
    while pos<len(mats):
        if len(mats)-pos<28:
            raise ValueError('Truncated material')
        flags=unpack_from('<I',mats,pos)[0]
        size=36 if flags & 32 else 28
        if len(mats)-pos<size:
            raise ValueError('Truncated illumination binding')
        rows.append(dict(flags=flags,faces=counts[len(rows)],
                         diffuse=texture(pos+24) if flags & 1 else None,
                         illumination=texture(pos+32) if flags & 32 else None))
        pos+=size
    if not counts or max(counts)>=len(rows):
        raise ValueError('Missing polygon material')
    return dict(model=str(path),lod=lod,levels=levels,materials=rows,
                points=mesh.points,corners=mesh.corners,polygons=mesh.polygons)
