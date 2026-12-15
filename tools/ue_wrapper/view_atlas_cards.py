"""Plot diagnostic coverage from the 3B.2 GPU readback over the offline FCA surface."""
import csv
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from atlas_cards import OUT,ROOT,SIZE,c
from view_damage_thresholds import view,unit


def base(model):
    xyz=np.load(c.OUT/'geometry.npz')['xyz']
    with (c.OUT/'ranking.csv').open() as f:
        rank=list(csv.DictReader(f))[int(model[3:])-1]
    row=json.loads((c.OUT/'fits.json').read_bytes())[int(rank['index'])]
    m=np.load(ROOT/(model+'.npz'))
    center=np.mean(row['line'],axis=0)
    ids,w,z=view(xyz,center,json.loads(rank['direction']),float(m['tile'])*.67,SIZE)
    normals=unit(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]))
    n=normals[ids]
    n*=np.where(n@z<0,-1.,1.)[...,None]
    shade=.28+.45*np.maximum(0,n@unit(z+[.5,.65,.5]))+.27*(n@z)
    hull=shade[...,None]*[174,189,200]
    hull[ids<0]=[10,17,28]
    return hull,shade,np.isin(ids,m['ids'])


def main():
    jobs=json.loads((OUT/'results.json').read_bytes())
    font=ImageFont.truetype('segoeui.ttf',21)
    big=ImageFont.truetype('segoeuib.ttf',25)
    for model in sorted({j['model'] for j in jobs}):
        hull,shade,valid=base(model)
        group=[(i,j) for i,j in enumerate(jobs) if j['model']==model]
        step=SIZE+8
        sheet=Image.new('RGB',(step*len(group)+8,step*2+94),'#0a111c')
        draw=ImageDraw.Draw(sheet)
        draw.text((12,4),f'FCA  /  Crossing {model[3:]}     •     Light damage above, heavy below',font=big,fill='#e2efff')
        for col,(i,j) in enumerate(group):
            path=OUT/f'lookup-{i}.bin'
            data=np.fromfile(path,'<f4').reshape(6,SIZE,SIZE,4)
            left=8+col*step
            repeated=max(row[2] for row in j['tiers'])
            draw.text((left+4,44),f"{chr(65+col)}    {j['width']:.1f} m    /    {repeated:.1%} peak repeat",font=font,fill='#81d9ff')
            for k,tier in enumerate([0,2]):
                a,red,glow,_=np.moveaxis(data[tier],-1,0)
                # Diagnostic false colour: only the red component of each map was exported.
                rgb=hull*(1-a[...,None])+red[...,None]*shade[...,None]*[215,212,203]+glow[...,None]*[268,122,28]
                rgb[~valid]=hull[~valid]
                sheet.paste(Image.fromarray(np.clip(rgb,0,255).astype('u1')),(left,77+k*step))
        sheet.save(OUT/(model+'-comparison.png'))


if __name__=='__main__':
    main()
