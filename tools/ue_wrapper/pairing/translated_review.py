"""Certify only the isolated 64x48 Device3 fixture. This cannot approve gameplay."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import struct

ROW = struct.Struct('<7I')
FRAME = 64*48*8*8
MODES = ('full', 'absent', 'mirror', 'remove', 'lost draw', 'reuse', 'unknown edit',
         'batch mirror','ship last','ship first','missing span','expired span')
SPANS=struct.Struct('<8I')


def require_spans(epoch,mode,witness):
    """Two known fixture submissions. Draw counts alone are never evidence."""
    a,b=(epoch,1,6),(epoch,2,6)
    expected={7:(*a,*b,0,12),8:(*a,*b,0,6),9:(*b,*a,6,6),
              10:(*a,0,0,0,0,0),11:(*a,epoch-1,2,6,0,0)}
    if epoch<2 or mode not in expected or witness!=expected[mode]:
        raise ValueError('Wrong or stale ownership witness')


HUD = ('bar', 'matching ink', 'destination XOR', 'unchanged', 'hidden write',
       'clipped glyph', 'shadow then ink', 'ink then shadow', 'same-value glyph')


def expected(mode,split=0):
    """All callbacks, including the synchronization draw after the inspected scene."""
    def world(step,count=6):
        return (step,2,count,28,40,0,8)
    start=[world(30,12 if mode==0 else 6)] if mode<2 else [world(12),world(22)]
    if mode>=7:
        start=[world(30,12)]
    if split:
        start=[world(split),world(30)]
    return start + [world(40),world(50),world(55),
                    (60,4,28,0,0,0,0), (60,1,4,57,0,57,1),
                    (60,3,0,0,0,0,0), (60,5,1,0,0,0,0), (60,6,0,0,0,0,0),
                    (91,5,2,0,0,0,0), (91,6,0,0,0,0,0), (91,3,0,0,0,0,0),
                    (91,1,4,28,0,0,8), world(100)]


def require_trace(mode,mask,issued,rejected,rows):
    split=rows[0][0] if rows and rows[0][0] in (11,21,23) else 0
    if (mode not in range(len(MODES)) or
            (split and (0<mode<7 or (split!=23 and split!=(11 if mode==9 else 21)))) or
            rows!=expected(mode,split)):
        raise ValueError('Unrecognized callback sequence')
    if split==23 and mode==0:
        raise ValueError('Unrecognized callback sequence')
    controls=((0,0,0),(0,0,0),(31,5,0),(31,4,0),(31,3,1),(31,4,0),(31,3,2),
              (31,6 if split else 5,0),(31,5,0),(31,5,0),(1,0,3),(1,0,3))
    control=controls[mode]
    if (mask,issued,rejected)!=control:
        raise ValueError(f'Incomplete branch or invalid recovery for {MODES[mode]}')


def different(a,b):
    if not a or len(a)!=len(b) or len(a)%8:
        raise ValueError('Truncated sample pairs')
    if a==b:
        return 0
    return sum(x!=y for x,y in zip(memoryview(a).cast('Q'),memoryview(b).cast('Q')))


def check_points(full,absent,view,hud):
    def point(image,x,y,rgba,depth):
        offset=(y*64+x)*64
        if image[offset:offset+64]!=struct.pack('<4Bf',*rgba,depth)*8:
            raise ValueError(f'Wrong reference at {x},{y} in pose {view}, HUD {hud}')
    for image in (full,absent):
        point(image,28,28,(24,48,192,255),.25)  # near opaque occluder
        point(image,1,1,(24,40,56,255),1)
        if view==2:
            point(image,2,8,(24,40,56,255),1)  # cropped viewport
    point(full,18,7,(200,32,32,255),.5)
    point(absent,18,7,(48,96,24,255),.85)
    # A previously hidden additive effect is present on the clean surface.
    # Check the untouched row as well as the packed neighbour of a changed glyph.
    point(full,18,13,(200,32,32,255),.5)
    point(absent,18,13,(64,112,120,255),.85)
    point(full,18,14,(206,32,33,255) if hud in (5,6,7) else (200,32,32,255),.5)
    point(absent,18,14,(66,113,123,255) if hud>=5 else (64,112,120,255),.85)
    if hud>=5:
        # Explicit hole or partial coverage. Preserve the original subpixel
        # depth and test that order and destination really affect the colour.
        fg,bg={
            5:((206,32,33),(66,113,123)),
            6:((156,81,66),(99,117,99)),
            7:((123,52,49),(66,85,82)),
            8:((200,32,32),(107,93,99)),
        }[hud]
        point(full,18,16,(*fg,255),.5)
        point(absent,18,16,(*bg,255),.85)
    point(full,18,28,(132,32,80,191),.5)
    point(absent,18,28,(64,72,124,191),.85)  # destination-dependent alpha
    if hud==0:
        point(full,18,20,(255,231,0,255),.5)
        point(absent,18,20,(255,231,0,255),.85)


def label(before,hud,match):
    """Independent small-font oracle for the lab's explicit RGB565 contract."""
    if hud not in (5,6,7,8) or len(before)!=64*48*2:
        raise ValueError('Unknown test glyph or surface')
    # Each nibble gives the original 4-bit glyph coverage, left to right.
    mask=('cffa40','ff48fa','ff03ff','ff48fa','fffa40','ff2000','eb1000')
    x0,y0=(16,14) if hud==5 else (16,15)
    out=bytearray(before)
    pixels=memoryview(out).cast('H')
    def apply(shadow):
        colour=0x0842 if shadow else match if hud==8 else 0xfff6
        for j,row in enumerate(mask):
            for i,ch in enumerate(row):
                x,y=x0+i+shadow,y0+j+shadow
                if hud==5 and not (17<=x<21 and 15<=y<20):
                    continue
                weight=int(ch,16)//(2 if shadow else 1)/15
                old=pixels[64*y+x]
                new=0
                for shift,bits in ((0,31),(5,63),(11,31)):
                    a,b=(old>>shift)&bits,(colour>>shift)&bits
                    new|=round(a+(b-a)*weight)<<shift
                pixels[64*y+x]=new
    if hud==6:
        apply(True)
    apply(False)
    if hud==7:
        apply(True)
    return bytes(out)


def review(stream):
    digest=hashlib.sha256()
    def take(n):
        raw=stream.read(n)
        if len(raw)!=n:
            raise ValueError('Incomplete translation evidence')
        digest.update(raw)
        return raw
    magic=take(8)
    if magic not in (b'SFC51RT2',b'SFC51RT3',b'SFC51RT4'):
        raise ValueError('Missing before/after reference stream')
    checks=[]
    glyphs=magic!=b'SFC51RT2'
    batches=magic==b'SFC51RT4'
    modes=len(MODES) if batches else 7
    ordered=collisions=0
    merged=split=automatic=0
    unique=set()
    for view in range(3):
        seen={}
        words={}
        reference=None
        for hud,kind in enumerate(HUD if glyphs else HUD[:5]):
            originals=[]
            sides={}
            prior=[]
            alternate={}
            words[hud]=[]
            for mode in range(modes):
                if mode<2:
                    words[hud].append((take(64*48*2),take(64*48*2)))
                v,h,m,mask,issued,rejected,n=ROW.unpack(take(ROW.size))
                if (v,h,m)!=(view,hud,mode) or n not in (len(expected(mode)),len(expected(mode))+1):
                    raise ValueError('Unexpected test case or callback count')
                rows=list(ROW.iter_unpack(take(ROW.size*n)))
                require_trace(mode,mask,issued,rejected,rows)
                if mode>=7:
                    if (rows[0][0]==23)!=(hud==5):
                        raise ValueError('Wrong forced split control')
                    if rows[0][0]==30:merged+=1
                    else:
                        split+=1
                        automatic+=int(rows[0][0]!=23)
                    require_spans(1+(view*len(HUD)+hud)*modes+mode,mode,SPANS.unpack(take(SPANS.size)))
                prior.append(take(FRAME))
                if mode>=2:
                    alternate[mode]=take(FRAME)
                originals.append(take(FRAME))
                if mode>=2:
                    sides[mode]=take(FRAME)
            a,b=prior[:2]
            check_points(a,b,view,3)
            if reference is None:
                reference=(a,b)
            if (a,b)!=reference or any(x!=a for x in prior[2:]) or alternate[2]!=a:
                raise ValueError('Original or mirrored 3D pass changed before UI')
            if any(alternate[i]!=b for i in (3,5,6)) or alternate[4] in (a,b):
                raise ValueError('Clean 3D layer or missing-shield control failed')
            full,clean=originals[:2]
            if hud==3 and (full,clean)!=(a,b):
                raise ValueError('Unedited UI changed the native image')
            for before,after in ((a,full),(b,clean)):
                if memoryview(before).cast('I')[1::2]!=memoryview(after).cast('I')[1::2]:
                    raise ValueError('The foreground changed native depth')
            check_points(full,clean,view,hud)
            if full==clean or any(f!=full for f in originals[2:]):
                raise ValueError('Missing removal or changed native scene')
            if sides[2]!=full or sides[3]!=clean:
                raise ValueError('A branch differed from its independent render')
            if sides[4]!=full or sides[6]!=full:
                raise ValueError('Did not get the matching native recovery image')
            if batches:
                if alternate[7]!=a or alternate[8]!=b or alternate[9]!=b:
                    raise ValueError('Wrong scene after selecting a batch range')
                if sides[7]!=full or sides[8]!=clean or sides[9]!=clean:
                    raise ValueError('Wrong private image after combined draw')
                if sides[10]!=full or sides[11]!=full or alternate[10]!=alternate[11] or alternate[10] in (a,b):
                    raise ValueError('Missing or expired span did not recover')
            bad=different(sides[5],clean)
            if bool(bad)!=(hud!=3) or memoryview(sides[5]).cast('I')[1::2]!=memoryview(clean).cast('I')[1::2]:
                raise ValueError('Negative control failed to isolate the foreground')
            wrong_rows=[i for i in range(48) if sides[5][i*4096:(i+1)*4096]!=clean[i*4096:(i+1)*4096]]
            if hud==0 and wrong_rows!=[18]:
                raise ValueError('The unexpected adjacent-row result changed')
            seen[hud]=(full,clean)
            checks.append(dict(view=view,hud=kind,changed=different(full,clean),
                               reuse_mismatch=bad,reuse_rows=wrong_rows))
        if (words[3][0]!=words[4][0] or words[3][0][0]!=words[3][0][1] or
                words[3][1][0]!=words[4][1][0] or words[3][1][1]==words[4][1][1]):
            raise ValueError('The real mapped RGB565 buffers did not reproduce the ambiguity')
        if seen[3][0]!=seen[4][0] or seen[3][1]==seen[4][1]:
            raise ValueError('Ambiguous edit histories not reproduced')
        if glyphs:
            match=struct.unpack_from('<H',words[3][0][0],2*(20*64+18))[0]
            for h in range(5,9):
                for k,(before,after) in enumerate(words[h]):
                    if before!=words[3][k][0] or after!=label(before,h,match):
                        raise ValueError('Wrong glyph, clip, order or destination blend')
            if any(words[6][k][1]==words[7][k][1] or seen[6][k]==seen[7][k] for k in (0,1)):
                raise ValueError('The overlap control did not distinguish command order')
            if (words[8][0]!=words[3][0] or seen[8][0]!=seen[3][0] or
                    words[8][1]==words[3][1] or seen[8][1]==seen[3][1]):
                raise ValueError('Same-colour glyph was lost or changed the original')
            ordered+=1
            collisions+=1
        unique.add(seen[3][0])
    if len(unique)!=3 or stream.read(1):
        raise ValueError('Missing movement or unexpected bytes')
    report=dict(scope='Isolated translated GPU fixture only',sha256=digest.hexdigest(),
                cases=len(checks),renders=len(checks)*modes,pairs_per_comparison=len(checks)*FRAME//8,
                pre_hud_mirror=len(checks),pre_hud_removal=len(checks),
                original_unchanged=len(checks)*(modes-2),mirror_matches=len(checks),removal_matches=len(checks),
                restored=len(checks)*(4 if batches else 2),ambiguous_histories=len(unique),
                bad_reuse_cases=sum(bool(c['reuse_mismatch']) for c in checks),tests=checks)
    if glyphs:
        report.update(ordered_pairs=ordered,glyph_collisions=collisions)
    if batches:
        if merged<1 or split<15 or merged+split!=len(checks)*5:
            raise ValueError('Missing merged or separated draws')
        report.update(merged=merged,split=split,automatic_splits=automatic,
                      batch_mirrors=len(checks),batch_removals=2*len(checks),batch_restored=2*len(checks))
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    path=parser.parse_args().input
    with (gzip.open(path,'rb') if path.suffix=='.gz' else path.open('rb')) as source:
        print(json.dumps(review(source),indent=2))
