"""Create a local gallery from the offline scored fit receipts."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageFont,ImageDraw
from view_damage_thresholds import OUT,view,render,unit
from score_damage_thresholds import artwork


def pictures(data,atlas,rows,ranks):
    # Only draw the test mark. Unrelated scars can hide cut edges.
    data['regions']=np.full(len(data['xyz']),-1)
    size=1860
    ratio=size/390
    for key in sorted({r['direction'] for r in ranks}):
        if not key:
            continue
        ids,w,z=view(data['xyz'],np.zeros(3),json.loads(key),390,size)
        x=unit(np.array([1.,0.,0.])-z*z[0])
        axes=np.stack([x,np.cross(x,z)],1)
        for r in ranks:
            if r['direction']!=key:
                continue
            m=rows[int(r['index'])]
            center=np.mean(m['line'],0)
            px,py=np.rint((center@axes)*ratio+size/2).astype(int)
            window=np.s_[py-133:py+133,px-133:px+133]
            pic=render(data,atlas,m,(ids[window],w[window],z))
            pic.save(OUT/('fit-'+r['rank']+'.png'))
        del ids,w


def sheet(ranks,indices,name):
    width=266
    img=Image.new('RGB',(3*280+14,((len(indices)+2)//3)*324+65),'#14202e')
    pen=ImageDraw.Draw(img)
    def label(x,y,text,size,color):
        pen.text((x,y),text,font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',size),fill=color)
    label(14,10,'FCA   /   Heavy damage      •      Rank by estimated quality',23,'white')
    for i,rank in enumerate(indices):
        x,y=14+i%3*280,57+i//3*324
        r=ranks[rank-1]
        img.paste(Image.open(OUT/f'fit-{rank}.png'),(x,y))
        label(x,y+269,f"#{rank}     {float(r['score']):.1f} pts     Joint {r['joint']}",17,'#87ddff')
        label(x,y+292,f"Missing {float(r['lost']):.0%}    Bright loss {float(r['bright_lost']):.0%}",15,'#d5dfe8')
    img.save(OUT/(name+'.png'))


def gallery(ranks,revised=False):
    html="""<!doctype html><meta charset="utf-8"><title>FCA scar review</title>
<style>body{background:#101823;color:#e1eaf4;font:16px system-ui;margin:24px}main{display:grid;grid-template-columns:repeat(auto-fill,minmax(266px,1fr));gap:14px}article{background:#1b2a39;padding:10px}img{width:100%}b{color:#87ddff}header{position:sticky;top:0;background:#101823;padding:14px 0}select,input{padding:6px}p{max-width:85ch}</style>
<h1>FCA / Scar placement review</h1>
<p>One heavy scar at a time, neutral hull, orthographic diagnostic views. Lower rank number means higher estimated quality across all attempts. Filter by joint to compare retries. Each image uses a challenging view selected for that attempt. Click to flag examples for review. Flags last only while the page is open.</p>
<header><select id="gate"><option value="review">Geometry passed</option><option value="">All attempts</option><option>fold</option><option>stretch</option><option>unseen</option></select> <input id="joint" placeholder="Joint e.g. 21-27"> <span id="total"></span> &nbsp; Flagged <span id="flags"></span></header><main>"""
    for r in ranks:
        k=r['rank']
        comparison=(f"Old {r['score']} / Distorted {r['bad_area']:.1%}<br>" if revised else '')
        points=r['revised'] if revised else float(r['score'])
        html+=f"""<article data-g="{r['gate']}" data-j="{r['joint']}" data-r="{k}">
<img loading="lazy" src="fit-{k}.png"><b>#{k} &nbsp; {points:.1f} pts</b> &nbsp; {r['joint']} / trial {r['trial']}<br>
{comparison}Missing {float(r['lost']):.1%} · Bright loss {float(r['bright_lost']):.1%}<br>
{r['gate']} · Old rule {'pass' if r['current']=='True' else 'reject'}</article>"""
    html+="""</main><script>
const cards=[...document.querySelectorAll('article')],selected=new Set();
function filter(){let n=0;for(const c of cards){c.hidden=!!((gate.value&&gate.value!=c.dataset.g)||(joint.value&&joint.value.trim()!=c.dataset.j));if(!c.hidden)n++}total.textContent=n+' attempts'}
gate.onchange=joint.oninput=filter;filter();
for(const c of cards)c.onclick=()=>{let id=c.dataset.r;if(selected.has(id))selected.delete(id);else selected.add(id);c.style.outline=selected.has(id)?'3px solid orange':'';flags.textContent=[...selected].join(', ')}
</script>"""
    if revised:
        html=html.replace('Lower rank number means higher estimated quality across all attempts.',
                          'Sorted by revised quality. Numbers retain original review IDs. Distorted means painted surface beyond 2x local scale or directional ratio.')
    (OUT/('stretch.html' if revised else 'gallery.html')).write_text(html,encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for key in ['game','profile']:
        parser.add_argument('--'+key,type=Path,required=True)
    args=parser.parse_args()
    with (OUT/'ranking.csv').open() as stream:
        ranks=list(csv.DictReader(stream))
    rows=json.loads((OUT/'fits.json').read_text())
    pictures(dict(np.load(OUT/'geometry.npz')),artwork(args.game,args.profile),rows,ranks)
    gallery(ranks)
