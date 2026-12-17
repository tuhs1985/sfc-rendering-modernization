"""Offline sizing study. Same heavy starbase artwork and projected coverage goal."""
import argparse
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from view_library_layout import prep,b,ce,view,paint,Mesh
import damage_policy as policy


def compare(game,profile):
    out=prep.output('station-study')
    with prep.tempfile.TemporaryDirectory(dir=out) as tmp:
        b.rc.initialize_art(profile.read_bytes(),b.rc.manifest(game,tmp))
        art=ce.artwork(game)
    # Present the starbase triplet in the review shader's first three slots.
    art[:,:,:3]=art[:,:,3:6]
    art[:,:,9:27]=art[:,:,27:45]
    g=prep.mod.read(prep.source(game,'assets/models/kbs/kbs.mod'))[0]
    mesh=Mesh(list(g.points),[[g.corners[start+i][0] for i in range(3)] for _,start in g.polygons])
    xyz=b.xyz_m(mesh)
    surface=b.Surface(mesh.positions,mesh.triangles,b.rc.w.METRES_PER_UNIT)
    center=(xyz.max((0,1))+xyz.min((0,1)))/2
    span=np.ptp(xyz,axis=(0,1)).max()
    camera=view(xyz,center,[.2,.82,.58],span*1.04,590)
    target=b.rc.masks.sum((0,1))*16.45/b.rc.masks[...,2].sum()
    target[:3]=[3.92,7.8,16.45]
    target*=b.rc.options['density']/2
    sheet=Image.new('RGB',(1770,680),(10,17,28))
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('segoeui.ttf',21)
    for i,factor in enumerate([1.,np.sqrt(span/305),span/305]):
        tile=b.rc.options['tile']*.625*b.rc.options['scar_scale']*factor
        marks,_=policy.s.candidate_pool(mesh,xyz,surface,round(3500/factor**1.85),tile,turns=True)
        layers,lengths=policy.batch(xyz,b.VIEWS[0],marks)
        chosen,training=policy.choose(layers,policy.dart_order(marks,18*factor),sum(lengths),target)
        layout=dict(charts=[dict(region=m['region'],rows=[(face,np.eye(3),uv)
                            for face,uv in m['uv'].items()]) for m in (marks[k] for k in chosen)])
        image,cover=paint(xyz,layout,art,camera,2)
        sheet.paste(image,(i*590,54))
        draw.text((i*590+20,12),f'{"ABC"[i]}   {factor:.2f}x scar width   /   {len(chosen)} placements',fill='white',font=font)
        draw.text((i*590+20,640),f'Visible in this view   {cover:.1f}%',fill='white',font=font)
        print(factor,len(chosen),training[5],cover,flush=True)
    sheet.save(out/'scale.png')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--game',type=prep.Path,required=True)
    p.add_argument('--profile',type=prep.Path,required=True)
    args=p.parse_args()
    compare(args.game,args.profile)
