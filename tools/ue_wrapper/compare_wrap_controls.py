"""Read-only analytical qualification of approximate wrap control outputs."""
import argparse
import json
from pathlib import Path

import numpy as np
from qualify_wrap_skin import topology


def depths(points, axis, u, v):
    xy = [i for i in range(3) if i != axis]
    a,b,c = points.transpose(1,0,2)
    def cross(x,y):
        return x[...,0]*y[...,1]-x[...,1]*y[...,0]
    det = cross((b-a)[:,xy],(c-a)[:,xy])
    valid = np.abs(det)>1e-15
    a,b,c,det = a[valid],b[valid],c[valid],det[valid]
    delta=np.array([u,v])-a[:,xy]
    s=cross(delta,(c-a)[:,xy])/det
    t=cross((b-a)[:,xy],delta)/det
    take=(s>=-1e-10)&(t>=-1e-10)&(s+t<=1+1e-10)
    z=a[:,axis]+s*(b-a)[:,axis]+t*(c-a)[:,axis]
    result=[]
    for value in sorted(z[take]):
        if not result or abs(value-result[-1])>1e-8:
            result.append(float(value))
    return result


def probe_control(name, source, proxy):
    points=np.asarray(proxy['positions'],float)[proxy['triangles']]
    probes=[]
    def add(label,axis,u,v,check):
        hits=depths(points,axis,u,v)
        probes.append(dict(label=label,axis=axis,u=u,v=v,hits=hits,passed=bool(check(hits))))
    if name.startswith('gap'):
        x0=source['components'][0]['maximum'][0]
        x1=source['components'][1]['minimum'][0]
        centres=[(r['minimum'][0]+r['maximum'][0])/2 for r in source['components']]
        mid=(x0+x1)/2
        for y,z in ((.31,.47),(.53,.61),(.73,.39)):
            add('two intact separated solids',0,y,z,lambda h:len(h)==4 and h[0]<centres[0]<h[1]<mid<h[2]<centres[1]<h[3])
        add('gap stays empty',2,mid,.51,lambda h:len(h)==0)
    elif name=='hole':
        for x,y in ((.45,.47),(.53,.51),(.56,.55)):
            add('through opening',2,x,y,lambda h:len(h)==0)
        for x,y in ((.3,.51),(.7,.51)):
            add('retained solid beside opening',2,x,y,lambda h:len(h)>=2)
    elif name=='open':
        for x,y in ((.31,.47),(.53,.61),(.73,.39)):
            add('missing bottom remains open',2,x,y,lambda h:len(h)>=1 and min(h)>.9)
        add('opposite walls retained',0,.51,.53,lambda h:len(h)>=2 and min(h)<.1 and max(h)>.9)
    return probes


def inspect(name,source,proxy):
    identity_keys=('units','metres_per_unit','packet_sha256','geometry_sha256','input_sha256')
    if any(source[k]!=proxy[k] for k in identity_keys):
        raise ValueError('source/proxy identity mismatch')
    topology_report=topology(proxy['positions'],proxy['triangles'])
    probes=probe_control(name,source,proxy)
    basic=(proxy['compute_ok'] and proxy['valid'] and topology_report['boundary_edges']==0
           and not topology_report['winding_conflicts'] and not topology_report['nonmanifold_edges']
           and not topology_report['degenerate_faces'])
    if name.startswith('gap'):
        basic &= len(topology_report['components'])==2
    if name=='overlap':
        basic &= len(topology_report['components'])==1
    return dict(operation=proxy['operation'],triangles=len(proxy['triangles']),
        components=len(topology_report['components']),boundary_edges=topology_report['boundary_edges'],
        nonmanifold_edges=len(topology_report['nonmanifold_edges']),
        winding_conflicts=topology_report['winding_conflicts'],degenerate_faces=topology_report['degenerate_faces'],
        signed_volume=sum(c['signed_volume'] for c in topology_report['components']),
        elapsed_compute_seconds=proxy['elapsed_seconds'],probes=probes,
        control_geometry_passed=bool(basic and all(p['passed'] for p in probes)),
        transfer_qualified=False)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--directory',type=Path,required=True)
    cli.add_argument('--suffix',required=True,help='e.g. alpha-02 or solidify-128')
    cli.add_argument('--cases',nargs='+',default=['overlap','gap-practical','gap','hole','open'])
    args=cli.parse_args()
    report={}
    for name in args.cases:
        source=json.loads((args.directory/(name+'.input.json')).read_text(encoding='utf-8-sig'))
        output=args.directory/(name+'.'+args.suffix+'.proxy.json')
        if not output.exists():
            report[name]=dict(control_geometry_passed=False,transfer_qualified=False,error='missing output; inspect process measurement')
            print(name,report[name])
            continue
        proxy=json.loads(output.read_text(encoding='utf-8-sig'))
        report[name]=inspect(name,source,proxy)
        print(name,json.dumps({k:v for k,v in report[name].items() if k!='probes'}))
    path=args.directory/(args.suffix+'.control-checks.json')
    path.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return int(not all(v['control_geometry_passed'] for v in report.values()))


if __name__=='__main__':
    raise SystemExit(main())
