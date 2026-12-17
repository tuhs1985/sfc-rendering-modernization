"""Read-only adapter for the damage art project's progressive card and relief sidecar."""
import base64
import io
import json
import math
from pathlib import Path
import sys

from PIL import Image, ImageChops, ImageOps

TIERS = ('light', 'medium', 'heavy')


def transform(image, turns, mirror, normal=False):
    # DirectX tangent Y points down in image space. Reflect before clockwise rotation.
    if mirror:
        image = ImageOps.mirror(image)
        if normal:
            r,g,b,a = image.split()
            image = Image.merge('RGBA',(ImageOps.invert(r),g,b,a))
    for _ in range(turns % 4):
        image = image.transpose(Image.Transpose.ROTATE_270)
        if normal:
            r,g,b,a = image.split()
            image = Image.merge('RGBA',(ImageOps.invert(g),r,b,a))
    return image


def load(path):
    root = path.resolve(strict=True).parent

    def local(name):
        if not isinstance(name,str) or Path(name).name != name or ':' in name:
            raise ValueError('Expected a filename beside the manifest')
        target = (root/name).resolve()
        if target.parent != root:
            raise ValueError('Map outside artwork folder')
        return target

    def read(file):
        if file.stat().st_size > 1024*1024:
            raise ValueError('Oversized manifest')
        return json.loads(file.read_text(encoding='utf-8-sig'))

    data = read(path)
    static = path.name.lower()=='index.json' and data.get('progressive') is False
    if static:
        if (data.get('alpha')!='explicit' or data.get('normal')!='DirectX tangent space' or
                set(data.get('linear',[]))!={'roughness','height','normal-dx'}):
            raise ValueError('Unsupported static inspection layout')
        data=dict(version=1,alpha='authored',stamps=data['cells'],
                  levels=[dict(tier='static',color='color.png',illumination='emissive.png',
                               roughness='roughness.png',normal='normal-dx.png',height='height.png')])
    if type(data.get('version')) is not int or data['version'] != 1 or data.get('alpha') != 'authored':
        raise ValueError('Select a version 1 pack.json with authored alpha')
    levels = data['levels']
    relief = local('relief.json')
    if not static and relief.exists():
        extra = read(relief)
        if (extra.get('normal') != 'DirectX tangent space' or
            extra.get('height') != 'linear 16-bit, 32768 neutral' or extra.get('roughness') != 'linear'):
            raise ValueError('Unsupported relief map convention')
        if [v['tier'] for v in extra['levels']] != list(TIERS):
            raise ValueError('Misaligned relief tiers')
        for level,side in zip(levels,extra['levels']):
            level.update(normal=side['normal'],height=side['height'])
    if not static and [v['tier'] for v in levels] != list(TIERS):
        raise ValueError('Expected light, medium, heavy in order')
    stamps = data['stamps']
    if not stamps or len(stamps)>256:
        raise ValueError('Expected 1 to 256 inspection stamps')
    boxes, cards = [], []
    for s in stamps:
        x,y,w,h = s['rect']
        width = s.get('width_m')
        if not static or 'width_m' in s:
            if type(width) not in (int, float) or not 0 < width < math.inf:
                raise ValueError('Expected a positive finite width_m')
        if (not isinstance(s['id'],str) or not s['id'].strip() or
            any(c['id']==s['id'] for c in cards) or
            not all(type(n) is int for n in (x,y,w,h)) or min(x,y)<0 or min(w,h)<1):
            raise ValueError('Invalid stamp ID or rectangle')
        if any(x<r and y<b and x+w>l and y+h>t for l,t,r,b in boxes):
            raise ValueError('Overlapping stamps')
        boxes.append((x,y,x+w,y+h))
        cards.append(dict(id=s['id'],width=width,levels=[]))
    if sum((r-l)*(b-t) for l,t,r,b in boxes)>4194304:
        raise ValueError('Inspection pack exceeds 4M cropped pixels per tier')
    dims = None
    for level in levels:
        sheets = {}
        for key,mode in [('color','RGBA'),('illumination','RGB'),('roughness','L'),
                         ('normal','RGB'),('height','I;16')]:
            if key!='color' and key not in level:
                continue
            file = local(level[key])
            with Image.open(file,formats=['PNG']) as im:
                dims = dims or im.size
                if im.size!=dims or max(dims)>4096 or im.mode!=mode or im.is_animated:
                    raise ValueError(f'{file.name} must be a single {mode} PNG at {dims}')
                if key=='height':
                    sheets[key]=im.convert('I').point(lambda p:p/257).convert('L')
                else:
                    sheets[key]=im.copy()
        for card,box in zip(cards,boxes):
            if box[2]>dims[0] or box[3]>dims[1]:
                raise ValueError('Stamp outside sheet')
            maps={k:v.crop(box).convert('RGBA') for k,v in sheets.items()}
            alpha=maps['color'].getchannel('A')
            for im in maps.values():
                im.putalpha(alpha)
            maps['alpha']=alpha.convert('RGBA')
            lit=maps['color'].convert('RGB')
            if 'illumination' in maps:
                lit=ImageChops.add(lit,maps['illumination'].convert('RGB'))
            lit.putalpha(alpha)
            maps['combined']=lit
            card['levels'].append(maps)
    return cards


def encode(im):
    buf=io.BytesIO()
    im.save(buf,format='PNG',compress_level=1)
    return base64.b64encode(buf.getvalue()).decode('ascii')


if __name__=='__main__':
    try:
        cards=load(Path(sys.argv[1]))
        turns,mirror=map(int,sys.argv[2:4])
        for card in cards:
            for maps in card['levels']:
                for k,im in maps.items():
                    maps[k]=encode(transform(im,turns,mirror,k=='normal'))
        json.dump(cards,sys.stdout,separators=(',',':'))
    except (ValueError,TypeError,KeyError,AttributeError,OSError,Image.DecompressionBombError) as e:
        sys.exit('Cannot load artwork: '+str(e))
