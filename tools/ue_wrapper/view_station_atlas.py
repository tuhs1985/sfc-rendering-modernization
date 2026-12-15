"""Visual check of direct heavy artwork and the saved filtered station lookup."""
import argparse
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from view_library_layout import prep,b,ce,paint,view,unit
import damage_lookup


def compare(game,profile,label):
    if not label.replace('-','').isalnum():
        raise ValueError('Invalid station label')
    directory=prep.lib.safe(prep.BASE/('v2-'+label))
    marker=json.loads(prep.lib.safe(directory/'candidate.json').read_bytes())
    with prep.tempfile.TemporaryDirectory(dir=directory) as tmp:
        b.rc.initialize_art(profile.read_bytes(),b.rc.manifest(game,tmp))
        art=ce.artwork(game)
    art[:,:,:3]=art[:,:,3:6]
    art[:,:,9:27]=art[:,:,27:45]
    for row in prep.lib.entries(directory,marker):
        raw=prep.source(game,row['path'])
        g=prep.mod.read(raw)[row['lod']]
        key=prep.lib.layout_key(g,row['lod'],prep.METRES_PER_UNIT,1,prep.artwork(game),
                                row['variant'],json.loads(profile.read_bytes()))
        if row['family']!=1 or key!=row['key'] or prep.lib.digest(raw)!=row['source']:
            raise ValueError('Station inputs differ')
        layout=prep.lib.read_layout(directory,key,row['layout'],len(g.polygons))
        saved=damage_lookup.read(directory,row['layout'],len(g.polygons),row['atlas'])
        indices=[[g.corners[start+i][0] for i in range(3)] for _,start in g.polygons]
        xyz=np.asarray(g.points)[indices]*prep.METRES_PER_UNIT
        center=(xyz.max((0,1))+xyz.min((0,1)))/2
        span=np.ptp(xyz,axis=(0,1)).max()
        camera=view(xyz,center,[.2,.82,.58],span*1.04,780)
        sheet=Image.new('RGB',(1560,840),(10,17,28))
        draw=ImageDraw.Draw(sheet)
        font=ImageFont.truetype('segoeui.ttf',23)
        for i,(name,data) in enumerate([('Direct charts',layout),('Saved atlas',saved)]):
            image,coverage=paint(xyz,data,art,camera,2)
            sheet.paste(image,(i*780,52))
            draw.text((i*780+20,10),f'{name}   /   {coverage:.2f}% visible damage',fill='white',font=font)
        output=prep.lib.safe(directory/(key+'-review.png'))
        sheet.save(output)
        print(output)
        # Inspect the strongest visible lookup discrepancies at the same world
        # position, rather than hiding small marks in a full-model downsample.
        z=camera[2]
        x=unit(np.array([1.,0.,0.])-z*z[0])
        y=np.cross(x,z)
        reference=np.asarray(sheet.crop((0,52,780,832)),float)
        delta=abs(reference-np.asarray(sheet.crop((780,52,1560,832)))).mean(2)
        blocks=delta.reshape(39,20,39,20).sum((1,3))
        print('Mean visible channel error',delta[camera[0]>=0].mean())
        detail=Image.new('RGB',(1280,700),(10,17,28))
        draw=ImageDraw.Draw(detail)
        for col in range(4):
            j,i=np.unravel_index(blocks.argmax(),blocks.shape)
            blocks[max(j-4,0):j+5,max(i-4,0):i+5]=0
            focus=center+((i-19)*x+(j-19)*y)*span*1.04/39
            close=view(xyz,focus,z,span*.083,320)
            for k,data in enumerate((layout,saved)):
                image,_=paint(xyz,data,art,close,2)
                detail.paste(image,(320*col,350*k+30))
                draw.text((320*col+10,350*k),str(col+1)+('   Direct','   Atlas')[k],font=font)
        detail.save(prep.lib.safe(directory/(key+'-detail.png')))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--game',type=prep.Path,required=True)
    parser.add_argument('--profile',type=prep.Path,required=True)
    parser.add_argument('--label',default='station-check')
    args=parser.parse_args()
    compare(args.game,args.profile,args.label)
