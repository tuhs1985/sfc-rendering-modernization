"""Build only the standalone 150% area replay. No runtime shader edits."""
from pathlib import Path
import argparse
import subprocess

ROOT = Path(__file__).resolve().parents[2]
AREA = """
    Output o;o.color=float4(colour.Load(int3(pick,0)).rgb,1);o.z=z;
    if(scale!=150 || any(extent*2!=size*3) || any(q!=pick) || original!=match)return o;
    // One 1.5x1.5 footprint intersects four texels. Parity selects the
    // fully covered texel; the other widths are each half a texel.
    uint2 rel=target-origin;
    int2 a=int2(base+rel*3/2);
    if(any(a+1>=int2(width,height)))return o;
    float lo=1, hi=0;
    bool complete=true;
    [unroll]for(int k=0;k<8;k++){
        complete=complete && slots.Load(target,k)==slot;
        float d=triangleDepth.Load(target,k);
        complete=complete && d>=0 && d<1;
        lo=min(lo,d);hi=max(hi,d);
    }
    float3 sum=0;
    [unroll]for(int i=0;i<4;i++){
        int2 t=int2(i&1,i>>1);
        int2 pos=a+t;
        float d=sourceDepth(pos);
        complete=complete && sourceOwner(pos)==match && d>=0 && d<1;
        lo=min(lo,d);hi=max(hi,d);
        int2 w=2-abs(t-int2(rel&1));
        sum+=colour.Load(int3(pos,0)).rgb*(w.x*w.y);
    }
    if(complete && (hi-lo)*pitch<=4*(farDepth-hi))o.color.rgb=sum/9;
    return o;
"""


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    shader = (ROOT/'tools/remix_runtime/ship_triangle_shader.h').read_text()
    marker = '    Output o;o.color=float4(colour.Load(int3(pick,0)).rgb,1);o.z=z;return o;'
    if shader.count(marker)!=1:
        raise ValueError('Recheck resolve shader before applying experiment')
    # Include the ordinary header first for pragma once, preserving the
    # production visibility shader. Substitute only the fixture resolve.
    variant = shader.split('inline constexpr char resolveShader[]=',1)[1].replace(marker,AREA)
    cpp = out/'area.cpp'
    cpp.write_text('#define resolveShader stockResolve\n#include "ship_triangle_shader.h"\n'
                   '#undef resolveShader\nnamespace ship_triangle { inline constexpr char resolveShader[]='
                   +variant+'\n#include "ue_smaa_internal.cpp"\n')
    subprocess.run(['cl','/nologo','/std:c++20','/O2','/EHsc','/MT','/W4','/WX',
                    '/Itests','/Itools/d3d9_proof','/Itools/remix_runtime',str(cpp),
                    '/Fo:'+str(out/'area.obj'),'/Fe:'+str(out/'area.exe'),
                    '/link','d3d11.lib','d3dcompiler.lib','dxgi.lib','ole32.lib'],cwd=ROOT,check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    build(parser.parse_args().output.resolve())
