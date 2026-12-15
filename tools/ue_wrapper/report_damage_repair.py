"""Summarize the paired local recovery receipts. Reads offline diagnostic receipts only."""
import json
from damage_local_repair import reuse_ok
import csv
from pathlib import Path
from html import escape
from collections import Counter
from statistics import mean

ROOT=Path(__file__).resolve().parents[2]/'artifacts/ue-foundation/damage-benchmark/thresholds/continuity'
CHOICE={'ordinary':'Use ordinary fallback','turn':'Rotate at original size',
        'remap':'Remap locally','unchanged':'Preserve original','feather':'Feather only'}


def selected(row):
    if row['chosen']=='turn':
        return row['retry'][-1]['metrics']
    if row['chosen']=='ordinary':
        return None
    return row['feather' if row['chosen']=='feather' else 'remap']


def coverage(stats):
    return [mean(col) for col in zip(*stats['coverage'])][:3]


def report():
    page=['''<!doctype html><meta charset="utf-8"><title>Scar repair review</title>
<style>body{background:#111822;color:#dfe8ef;font:16px system-ui;max-width:980px;margin:2rem auto}img{width:100%}a,b{color:#80dfe1}section{margin:1rem 0;padding:12px;border:1px solid #314459}summary{padding:1em;cursor:pointer;background:#24364b}</style>
<h1>Damage recovery / Offline review</h1>
<p>Compare a single forced placement at the same camera angle. The first image shows the rejected or control trial. Ordinary fallback means that the trial was declined. It is not pictured. The middle and right images show alternatives, even when they fail. Each extra panel shows a rigid retry.</p>
<p>Percentages measure source pigment kept across the nine masks. A joint pass means that paint reaches both sides of the tested edge. Whole-model coverage and UE rendering remain separate tests.</p>
<a href="recovery.csv">Per-attempt data</a>''']
    with (ROOT.parent/'recovery.csv').open(newline='') as f:
        prior={(r['suite'],r['hull'],r['id']):r for r in csv.DictReader(f)}
    records=[]
    for folder in ['repair-review','thin']:
        page.append('<h2>'+('Original contacts and controls' if folder.startswith('repair') else 'Slender triangle probes')+'</h2>')
        for path in sorted((ROOT/folder).glob('*.json')):
            d=json.loads(path.read_bytes())
            rows=d['rows']
            counts=Counter(r['chosen'] for r in rows)
            page.append(f"<details {'open' if path.stem=='fca' else ''}><summary>{path.stem.upper()} / {len(rows)} trials / {counts['ordinary']} fallback / {d['seconds']:.1f} seconds</summary>")
            for r in rows:
                s=selected(r)
                if s:
                    assert s['peak']<=2.00001 and reuse_ok(r['chosen'],s['joint'],s['repeat'],s['kept'],s['preserved'])
                    assert r['chosen']!='turn' or s['joint']
                label=escape(str(r['label']))
                data=dict(suite=folder,hull=path.stem,id=label,choice=r['chosen'],original_pass=r['strict'],
                          crossing=s['joint'] if s else None,seconds=r['seconds'],tile=d['tile'])
                previous=prior.pop((folder,path.stem,label))
                if float(previous['tile'])!=d['tile'] or (previous['crossing']=='True' and not data['crossing']):
                    raise ValueError(f'Changed scar size or lost crossing at {folder}/{path.stem}/{label}')
                data.update(previous_choice=previous['choice'],previous_crossing=previous['crossing'])
                for key,stats in [('before',r['before']),('selected',s)]:
                    data.update({key+'_'+level:value for level,value in zip(['light','medium','heavy'],coverage(stats) if stats else [None]*3)})
                    data[key+'_affected']=stats['bad'] if stats else None
                records.append(data)
                pic=path.parent/(label+'.png')
                if not pic.exists():
                    continue
                note=f"Minimum kept {min(s['kept']):.1%} / edge {'painted' if s['joint'] else 'partial'}" if s else 'No accepted repair'
                page.append(f"<section><b>{label} / {CHOICE[r['chosen']]}</b> &nbsp; {note}")
                for img in (pic,path.parent/(label+'-turn.png')):
                    if img.exists() and (img==pic or r['chosen']=='turn'):
                        page.append(f'<img loading="lazy" src="{folder}/{img.name}" alt="{label}">')
                page.append('</section>')
            page.append('</details>')
    if prior:
        raise ValueError(f'Missing {len(prior)} baseline trials')
    with (ROOT/'recovery.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    (ROOT/'recovery.html').write_text('\n'.join(page),encoding='utf-8')
    print(len(records),Counter(r['choice'] for r in records))


if __name__=='__main__':
    report()
