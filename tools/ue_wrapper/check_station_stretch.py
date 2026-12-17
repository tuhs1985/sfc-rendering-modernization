"""Rank final station charts by visible stretched heavy pigment, after rotations."""
import argparse
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from view_library_layout import prep,b,ce,view,paint,Mesh
import damage_lookup
import damage_retry as retry


def review(game,profile,label,compare=None):
    if not label.replace('-','').isalnum():
        raise ValueError('Invalid review label')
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
        if compare:
            if not compare.replace('-','').isalnum():
                raise ValueError('Invalid comparison label')
            newer=prep.lib.safe(prep.BASE/('v2-'+compare))
            index=json.loads(prep.lib.safe(newer/'candidate.json').read_bytes())
            replacement,=prep.lib.entries(newer,index,prep.lib.slot(row['path'],row['lod'],1,row['variant']))
            if replacement['source']!=row['source'] or replacement['key']!=key:
                raise ValueError('Mismatched comparison')
            newer_atlas=damage_lookup.read(newer,replacement['layout'],len(g.polygons),replacement['atlas'])
        if row['family']!=1 or (not compare and key!=row['key']) or prep.lib.digest(raw)!=row['source']:
            raise ValueError('Station inputs differ')
        layout=prep.lib.read_layout(directory,row['key'],row['layout'],len(g.polygons))
        saved=damage_lookup.read(directory,row['layout'],len(g.polygons),row['atlas'])
        mesh=Mesh(list(g.points),[[g.corners[start+i][0] for i in range(3)] for _,start in g.polygons])
        xyz=b.xyz_m(mesh)
        span=np.ptp(xyz,axis=(0,1)).max()
        tile=b.rc.options['tile']*.625*b.rc.options['scar_scale']*prep.lib.scar_factor(span,1)
        skin=ce.e.skin(mesh,96)
        bytri={(int(f),t.tobytes()):i for i,(f,t) in enumerate(zip(skin.parent,skin.bary))}
        samples=retry.Samples(skin,(24,280,0),1)
        ranks=[]
        blank=0
        for index,mark in enumerate(layout['charts']):
            coords={bytri[f,np.asarray(t).tobytes()]:np.asarray(uv) for f,t,uv in mark['rows']}
            stats=samples.measure(coords,mark['region'],tile)
            if not stats['coverage'][2]:
                blank+=1
                continue
            if retry.needs_retry(stats):
                ranks.append((stats['coverage'][2]*stats['bad'],index,stats,coords))
        print('charts, flagged during fit, no heavy samples, final visible flags',len(layout['charts']),
              layout['residual'],blank,len(ranks))
        if not ranks:
            continue
        n=min(3 if compare else 6,len(ranks))
        canvas=Image.new('RGB',(1260,455*((n+2)//3)),(10,17,28))
        draw=ImageDraw.Draw(canvas)
        font=ImageFont.truetype('segoeui.ttf',20)
        if compare:
            canvas=Image.new('RGB',(1260,910),(10,17,28))
            draw=ImageDraw.Draw(canvas)
        for i,(_,idx,stats,coords) in enumerate(sorted(ranks,reverse=True)[:n]):
            mark=layout['charts'][idx]
            mass=samples.paint(coords,mark['region'])
            f=max(mass,key=lambda k:mass[k].sum())
            focus=np.average(samples.by_face[f]@skin.xyz[f],axis=0,weights=mass[f])
            t=skin.xyz[f]
            z=np.cross(t[1]-t[0],t[2]-t[0])
            z/=np.linalg.norm(z)
            if abs(z[0])>.999:
                z=z+[0,.03,0]
            def camera(direction):
                cam=view(xyz,focus,direction,tile*.65,420)
                return cam,np.linalg.norm(cam[1][210,210]@xyz[cam[0][210,210]]-focus)
            cam,err=min([camera(z),camera(-z)],key=lambda v:v[1])
            image,_=paint(xyz,saved,art,cam,2)
            x,y=i%3*420,i//3*455
            canvas.paste(image,(x,y+33))
            draw.text((x+10,y+4),f"Stamp {idx+1}    |    {stats['bad']:.0%} stretch flag",font=font)
            if compare and i<3:
                image,_=paint(xyz,newer_atlas,art,cam,2)
                canvas.paste(image,(x,488))
                draw.text((x+10,459),'After automatic replacement',font=font)
            print(idx+1,stats,round(err,1))
        canvas.save(prep.lib.safe(newer/'comparison.png' if compare else directory/'stretch.png'))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--game',type=prep.Path,required=True)
    p.add_argument('--profile',type=prep.Path,required=True)
    p.add_argument('--label',default='large-station')
    p.add_argument('--compare')
    args=p.parse_args()
    review(args.game,args.profile,args.label,args.compare)
