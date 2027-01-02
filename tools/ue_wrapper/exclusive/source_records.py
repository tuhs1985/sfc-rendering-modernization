"""Independent reference for the private 64 x 48 Device3 exercise, never game truth."""
from array import array
import hashlib
import struct
from operation_trace import demand

ROW=struct.Struct('<10I')
(START,ENTER,EXIT,SELECT,SELECTED,DIRECT,DONE,REQUEST,PIECE,RETURN,END,FAILURE,
 SURFACE,WRITER,SLICE)=range(1,16)


def partition(labels,calls):
    """Intersect ordered, proven triangle-list runs with translated commands.

    The caller must prove order and primitive correspondence independently.
    A count-only match is never evidence for order.
    """
    parts=[]
    i=used=0
    for j,n in enumerate(calls):
        demand(0<n<=0xffffffff and n%3==0,'Unknown translated primitive')
        offset=0
        while offset<n:
            demand(i<len(labels),'Extra translated indices')
            owner,size=labels[i]
            demand(owner>0 and 0<size<=216 and size%3==0,'Unknown source range')
            take=min(size-used,n-offset)
            parts.append((j,offset,take,owner))
            offset+=take
            used+=take
            if used==size:
                i+=1
                used=0
    demand(i==len(labels) and not used,'Missing translated indices')
    return parts


def packet(scene,kind,*words):
    return (scene,kind,*words,*([0]*(8-len(words))))


def recipe(scene,reverse,partial,*,swapped=False):
    # Synthetic app truth is defined before the issue calls. In particular,
    # never derive part identity from the indices copied by the recorder.
    rows=[]
    def add(kind,*args):
        rows.append(packet(scene,kind,*args))
    add(START,1,1,1)
    expected=[[2,1] if reverse else [1,2],[3],[4],[5],[6],[7]]
    sent=lists=accepted=draws=0
    for j,owners in enumerate(expected):
        if partial and j in (1,2):
            continue
        offset=0
        if partial and not j:
            owners=[1 if swapped else 2]
            offset=0 if reverse!=swapped else 6
        count=6*len(owners)
        ix=[0,1,2,2,1,3,4,5,6,6,5,7]
        fp=2166136261
        for v in ix[offset:offset+count]:
            fp=((fp^v)*16777619)&0xffffffff
        add(SLICE,j,offset,count,4 if j else 8,4 if offset else 0,fp)
        for p,owner in enumerate(owners):
            if owner in (1,3,4):
                lists+=1
                add(ENTER,owner,1,1,1,sent,2*p,4*p,lists)
                add(SELECT,0,lists,sent,2*p,4*p)
                add(SELECTED,1,lists,sent,2*p+2,4*p+4,6)
                add(EXIT,1,lists,sent,2*p+2,4*p+4,6,1)
            else:
                add(DIRECT,owner,2,1,sent+6*p)
                add(DONE,sent+6*p+6)
            accepted+=1
        draws+=1
        add(REQUEST,draws,1,draws,4,len(owners)*4,count,len(owners),sent)
        for p,owner in enumerate(owners):
            role=1 if owner in (1,3,4) else 2
            add(PIECE,owner,role,1,6*p,6,int(role==1))
        sent+=count
        add(RETURN,draws,0,sent,draws,len(owners)*4)
    add(END,sent,sent,draws,0,accepted,0,0,lists)
    return rows


def parse(rows,scene,reverse,partial):
    expected=recipe(scene,reverse,partial)
    demand(len(rows)==len(expected),'Incomplete producer trace')
    for index,(actual,control) in enumerate(zip(rows,expected)):
        demand(actual==control,f'Producer, order or result mismatch in {scene} at {index}')
    return [(row[2],row[6]) for row in rows if row[1]==PIECE]


def writer_recipe(scene,style,pitch):
    box=(17,15,21,20) if style==0 else (0,0,64,48)
    start=packet(scene,SURFACE,1,0,pitch,64,48,0xf800,0x7e0,31)
    parts=[packet(scene,WRITER,3,0xfff6,0)]
    shade=packet(scene,WRITER,3,0x842,1)
    if style:
        parts.insert(0 if style==1 else 1,shade)
    return [start,packet(scene,WRITER,1,*box,16,14 if not style else 15,0xfff6),
            packet(scene,WRITER,2,0xcffa40,0xff48fa,0xff03ff,0xff48fa,0xfffa40,0xff2000,0xeb1000),
            *parts,packet(scene,WRITER,4,12,32,22,36,0x3ff),packet(scene,WRITER,5,42,19),
            packet(scene,SURFACE,2,0)]


def replay(before,packet_list,scene,style):
    """This fixture uses a 15-step glyph. SFC's independent 8-bit rule differs."""
    demand(len(before)==64*48*2 and packet_list,'No CPU surface')
    pitch=packet_list[0][4]
    demand(128<=pitch<=65536 and pitch%2==0 and packet_list==writer_recipe(scene,style,pitch),
           'Unmatched HUD operation')
    # Hardware readbacks are dense row copies of the pitched surface.
    plane=array('H',bytes(before))
    l,t,r,b,gx,gy=packet_list[1][3:9]
    for _,_,kind,a,c,d,e,f,*_ in packet_list[3:-1]:
        if kind==3:
            for y,encoded in enumerate(packet_list[2][3:]):
                for x in range(6):
                    col,row=gx+x+c,gy+y+c
                    if not (l<=col<r and t<=row<b):
                        continue
                    k=(encoded>>((5-x)*4)&15)>>c
                    i=row*64+col
                    value=plane[i]
                    plane[i]=sum((((value>>s&m)*(15-k)+(a>>s&m)*k+7)//15)<<s
                                 for s,m in ((0,31),(5,63),(11,31)))
        elif kind==4:
            for y in range(c,e):
                for x in range(a,d):
                    plane[y*64+x]^=f
        else:
            # An explicit same-value store. No retained sample mask can be
            # inferred merely from equality of packed words.
            demand(kind==5 and (a,c)==(42,19),'Missing no-op')
    return plane


def evaluate(path,raw,graphics,base):
    import hardware_operations as hal
    from operation_trace import frames,OPS
    demand(8<path.stat().st_size<=8+8192*ROW.size,'Source journal extent')
    stream=path.read_bytes()
    demand(stream[:8]==b'SFCSRC01' and (len(stream)-8)%ROW.size==0,'Source packet alignment')
    rows=list(ROW.iter_unpack(stream[8:]))
    matches=merged=mixed=draws=calls=pieces=words=0
    problems=[]
    seen=0
    records=hal.results(raw)
    for (r,pixels),(control,reference),commands in zip(records,hal.results(base),frames(graphics),strict=True):
        view,style,mode,scene=r[:4]
        demand(r[:12]==control[:12] and pixels==reference,'Source recorder changed reference pixels')
        first=seen
        while seen<len(rows) and rows[seen][0]==scene and rows[seen][1]!=SURFACE:
            seen+=1
        trace=rows[first:seen]
        first=seen
        while seen<len(rows) and rows[seen][0]==scene:
            seen+=1
        strokes=rows[first:seen]
        edited=replay(pixels[:hal.PLANE],strokes,scene,style)
        demand(edited.tobytes()==pixels[hal.PLANE:2*hal.PLANE],'CPU ordering or destination drift')
        words+=len(edited)
        rev=bool((view+style)%2)
        partial=mode in (1,2,3,7,8)
        translated=[e.f for e in commands if OPS[e.op]=='indexed']
        # Each deliberate fault must be caught in its own witness.
        if mode==8:
            try:
                parse(trace,scene,rev,partial)
            except ValueError:
                demand(trace[1][3]==(6 if rev else 0),'Different mixed negative')
                demand(trace==recipe(scene,rev,partial,swapped=True),'Missing swapped world owner')
                problems.append('wrong_half')
                continue
            raise ValueError('Undetected swapped half')
        labels=parse(trace,scene,rev,partial)
        demand(sum(length for _,length in labels)==r[7],'Source index drift')
        draws+=r[6]
        calls+=len(translated)
        pieces+=len(labels)
        mixed+=sum(row[1]==REQUEST and row[8]>1 for row in trace)
        if mode==7:
            demand(sum(translated)==r[7]+6,'Wrong clipped control')
            try:
                partition(labels,translated)
            except ValueError:
                problems.append('extra_source')
                continue
            raise ValueError('Undetected clipped world work')
        parts=partition(labels,translated)
        merged+=len(parts)-len(translated)
        if mode==3:
            demand(r[19]==1 and r[12]>sum(translated)+8,'Missing independent driver witness')
            problems.append('hidden_driver')
            continue
        matches+=1
    demand(seen==len(rows) and matches==63 and problems==['hidden_driver','extra_source','wrong_half']*9,
           'Negative controls, bounds or counts differ')
    return dict(displays=len(records),matched_baselines=len(records),controls=matches,failed_as_expected=len(problems),
                calls_except_swaps=draws,translated_except_swaps=calls,pieces_except_swaps=pieces,
                merged_boundaries=merged,mixed=mixed,packed_words_verified=words,
                color_depth_samples_verified=hal.TRIALS*2*64*48*8,events=seen,bytes=len(stream),
                sha256=hashlib.sha256(stream).hexdigest(),game=False,suppression_allowed=False)
