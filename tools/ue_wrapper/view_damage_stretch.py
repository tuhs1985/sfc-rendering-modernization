"""Reproduce the sponsor's seven FCA reject overlays plus one control."""
from gallery_damage_thresholds import OUT,unit,view,render
from damage_thresholds import b
import argparse,csv,json
from pathlib import Path
import numpy as np
from PIL import Image
parser=argparse.ArgumentParser()
for key in ['game','profile']:
    parser.add_argument('--'+key,type=Path,required=True)
args=parser.parse_args()
game,profile=args.game,args.profile
with (OUT/'stretch.csv').open() as stream:
    R=list(csv.DictReader(stream))
rows=json.loads((OUT/'fits.json').read_text())
xyz=np.load(OUT/'geometry.npz')['xyz']
from damage_stretch import local,artwork
from PIL import ImageFont,ImageDraw
data=dict(np.load(OUT/'geometry.npz'))
data['regions']=np.full(len(xyz),-1)
atlas=artwork(game,profile)
review=[52,55,70,99,152,155,175,11]
board=Image.new('RGB',(914,1036),'#101b28')
pen=ImageDraw.Draw(board)
def text(x,y,t,c='#e0ebff',size=17):
 pen.text((x,y),t,font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',size),fill=c)
text(12,10,'FCA   /   Original review IDs      •      Local distortion on painted surfaces',size=22)
text(12,48,'Amber   2–4×            Red   4× or more            Unmarked   below 2×        •        #11 is a control','#ffcf86')
for j,number in enumerate(review):
 r=next(r for r in R if int(r['rank'])==number)
 m=rows[int(r['index'])]
 a,d,w,g=local(xyz[m['ids']],np.array(m['coords']),78.125,m['region'],atlas)
 vec=json.loads(r['direction'])
 z=unit(np.array(vec))
 x=unit(np.array([1.,0.,0.])-z*z[0])
 axes=np.stack([x,np.cross(x,z)],1)
 center=np.mean(m['line'],axis=0)
 origin=np.rint(center@axes*1860/390)@axes.T*390/1860
 ids,weights,z=view(xyz,origin,vec,266*390/1860,266)
 look=np.full(len(xyz),-1)
 look[m['ids']]=np.arange(len(a))
 ok=(ids>=0)&(look[ids]>=0)
 ix=look[ids[ok]]
 uv=np.einsum('ij,ijk->ik',weights[ok],np.array(m['coords'])[ix])
 al=b.rc.q.sample(atlas,uv,m['region'])[:,0]
 risk=np.maximum(a,d)[ix]
 im=render(data,atlas,m,(ids,weights,z))
 pixels=np.asarray(im).copy()
 intensity=(.84*al*(risk>2))[:,None]
 pixels[ok]=(1-intensity)*pixels[ok]+intensity*np.where(risk[:,None]>=4,[255,36,66],[255,171,15])
 left=12+454*(j%2)
 top=86+235*(j//2)
 for off,pic in [(0,im),(216,Image.fromarray(pixels))]:
  board.paste(pic.resize((202,202),Image.Resampling.LANCZOS),(left+off,top))
 text(left,top+204,f"#{number}    {float(r['score']):.1f} → {float(r['revised']):.1f} pts      {float(r['bad_area']):.1%} affected")
board.save(OUT/'stretch-review.png')
