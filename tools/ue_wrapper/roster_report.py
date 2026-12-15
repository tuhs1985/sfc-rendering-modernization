"""Render an offline, sortable summary of a local roster census."""
import csv
import json
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parents[2]/'artifacts/ue-foundation/roster-census'


def rows(report):
    for path, item in sorted(report['models'].items()):
        roles = item['roles']
        group = 'ship' if 'ship' in roles else 'pf' if 'pf' in roles else 'fighter' if 'fighter' in roles else 'station'
        row = dict(Model=Path(path).stem.upper(), Group=group, References=sum(roles.values()))
        if 'error' in item:
            yield dict(row, Error=item['error'], Path=path)
            continue
        art = 'station' if group=='station' else 'ship'
        row.update(Span=round(max(item['span_m']),1), Triangles=item['triangles'],
                   Parts=item['components'], Intersections=item['crossing_pairs'],
                   Area=round(item['area_m2']), Exposed=round(item['reachable_m2']),
                   Hidden=round(100*(1-item['reachable_m2']/item['area_m2']),1),
                   Stamps=item['marks'])
        for level, value in zip(('Light','Medium','Heavy'),item[art]):
            row[level] = round(value,2)
        row['Reserved'] = round(100*item['occupied_triangles']/item['triangles'],1)
        row['GeometryKey'] = item['geometry_key']
        row.update(Seconds=round(item['elapsed_s'],2), Path=path, Error='',
                   SharpEdges=item['sharp_edges'], OpenEdges=item['open_edges'],
                   LayoutSeconds=item['layout_s'], WorkerPeakMiB=item['worker_peak_mb'])
        for family in ('ship','station','organic'):
            for level,value in zip(('Light','Medium','Heavy'),item[family]):
                row[family+level] = value
        yield row


def write(report):
    data = list(rows(report))
    columns = list(dict.fromkeys(k for row in data for k in row))
    with (OUT/'roster.csv').open('w',newline='',encoding='utf-8-sig') as out:
        writer = csv.DictWriter(out,columns)
        writer.writeheader()
        writer.writerows(data)
    headers = ['Model','Group','Span','Triangles','Parts','Intersections','Hidden',
               'Reserved','Stamps','Light','Medium','Heavy','Seconds']
    html = """<!doctype html><html lang=en><meta charset=utf-8>
<title>SFC · Hull census</title>
<style>
body{background:#0c1724;color:#dfebf5;font:15px system-ui;margin:3vw}
h1{font-weight:550;margin:5px 0}p{color:#afc2d6;max-width:92ch;line-height:1.5}
small,a{color:#64ded3}input,select{background:#152638;color:white;border:1px solid #355066;padding:9px;margin-right:12px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;margin-top:16px}
td,th{padding:8px;text-align:right;border-bottom:1px solid #233446}
td:first-child,th:first-child{text-align:left;font-weight:bold}
th{position:sticky;top:0;background:#183049;color:#9adfd9;cursor:pointer}
tr:hover{background:#203348}td:nth-child(12){color:#ffcd87}
</style><small>SFC MODERNIZE &nbsp; / &nbsp; OFFLINE ANALYSIS</small>
<h1>Hull damage census</h1>
<p>Ordinary surface stamps across 12 views. Light, medium and heavy show visible hull coverage in percent.
Stations use station artwork. Ships and pseudo-fighters use standard ship artwork.
Span is the longest model-axis extent in metres at FCA scale. Hidden is estimated percent of surface unseen from 24 directions.
Intersections count component pairs crossing transversely. Reserved is the percent of triangles assigned to stamps. Seconds include analysis and layout generation. Click a heading to sort.</p>
<input type=search placeholder="Find a model" aria-label="Find a model">
<select aria-label="Group"><option value="">All groups</option><option>ship</option><option>pf</option><option>station</option></select>
<span></span> · <a href="roster.csv">Detailed CSV</a>
<table><thead><tr>"""
    html += ''.join(f'<th>{key}</th>' for key in headers)+'</tr></thead><tbody>'
    for row in data:
        html += '<tr title="'+escape(row['Error'] or row['Path'])+'">'
        html += ''.join('<td>'+escape(str(row.get(k,'—')))+'</td>' for k in headers)+'</tr>'
    html += """</tbody></table><script>
const body=document.querySelector('tbody'), rows=[...body.rows],
q=document.querySelector('input'), group=document.querySelector('select');
function filter(){
 let n=0;
 for(const row of rows){
  row.hidden=!row.cells[0].textContent.includes(q.value.toUpperCase()) ||
    (group.value!=='' && row.cells[1].textContent!==group.value);
  if(!row.hidden)n++;
 }
 document.querySelector('span').textContent=n+' of '+rows.length;
}
q.oninput=group.onchange=filter;filter();
document.querySelectorAll('th').forEach((header,i)=>{
 let sign=i<2?1:-1;
 header.onclick=()=>{
 if(i<2)rows.sort((a,b)=>sign*a.cells[i].textContent.localeCompare(b.cells[i].textContent,'en',{numeric:true}));
 if(i>=2)rows.sort((a,b)=>sign*(parseFloat(a.cells[i].textContent)-parseFloat(b.cells[i].textContent)));
 body.append(...rows);sign=-sign;
 };
});
</script></html>"""
    (OUT/'roster.html').write_text(html,encoding='utf-8')


if __name__=='__main__':
    write(json.loads((OUT/'census.json').read_bytes()))
