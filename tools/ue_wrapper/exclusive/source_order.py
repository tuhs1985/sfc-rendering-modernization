"""Triangle order for unambiguous synthetic lists, offline only."""


def correspond(source,translated):
    """Validate exact submitted triangles before intersecting any counts.

    Return (source call, translated draw, first index in draw, elements).
    A repeated triangle in two source calls has no unique range witness.
    """
    if not source or not translated or any(not x or len(x)%3 for batch in (source,translated) for x in batch):
        raise ValueError('Expected complete triangle lists')
    known={}
    for i,batch in enumerate(source):
        for k in range(0,len(batch),3):
            tri=tuple(batch[k:k+3])
            if known.setdefault(tri,i)!=i:
                raise ValueError('Ambiguous cross-call ownership')
    out=[]
    i=used=0
    for j,group in enumerate(translated):
        offset=0
        while offset<len(group):
            if i>=len(source):
                raise ValueError('Unclaimed draw')
            count=min(len(group)-offset,len(source[i])-used)
            if group[offset:offset+count]!=source[i][used:used+count]:
                raise ValueError('Triangle order or payload differs')
            out.append((i,j,offset,count))
            offset+=count
            used+=count
            if used==len(source[i]):
                i+=1
                used=0
    if i!=len(source) or used:
        raise ValueError('Missing native work')
    return out
