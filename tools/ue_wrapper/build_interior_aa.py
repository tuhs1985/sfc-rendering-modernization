"""Bake the pinned SMAA shaders and tables into a private native build."""
import argparse
import ctypes as ct
from pathlib import Path
import tempfile

from check_smaa import setup

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT/'artifacts/ue-interior-build/ShipInteriorData.h'


def compile_shader(source, entry, target):
    # ID3DBlob derives from IUnknown. No GPU or compiler subprocess required.
    api = ct.WinDLL('d3dcompiler_47.dll').D3DCompile
    ptr = ct.c_void_p
    api.argtypes = [ct.c_char_p, ct.c_size_t, ct.c_char_p, ptr, ptr, ct.c_char_p,
                    ct.c_char_p, ct.c_uint, ct.c_uint, ct.POINTER(ptr), ct.POINTER(ptr)]
    api.restype = ct.c_int32
    code, error = ptr(), ptr()

    def call(blob, index, result_type):
        table = ct.cast(blob,ct.POINTER(ct.POINTER(ptr)))[0]
        return ct.WINFUNCTYPE(result_type,ptr)(table[index])(blob)

    def contents(blob):
        return ct.string_at(call(blob,3,ptr),call(blob,4,ct.c_size_t))

    try:
        hr = api(source,len(source),None,None,None,entry,target,1<<15,0,ct.byref(code),ct.byref(error))
        if hr<0 or not code:
            raise RuntimeError(contents(error).decode('utf-8','replace') if error else hex(hr))
        return contents(code)
    finally:
        for blob in (error,code):
            if blob:
                call(blob,2,ct.c_uint)


def bake(source, output):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        setup(source,folder)
        shader = (folder/'ship_interior_aa.hlsl').read_bytes()
        library = (folder/'SMAA.fxh').read_bytes()
        for idx,name in enumerate((b'LinearSampler',b'PointSampler')):
            start = library.index(b'SamplerState '+name+b' {')
            end = library.index(b'};',start)+2
            library = library[:start]+b'SamplerState '+name+b' : register(s%d);'%idx+library[end:]
        src = (b'#define SMAA_PRESET_HIGH\n#define Detect SMAALumaEdgeDetectionPS\n'
               +shader.replace(b'#include "SMAA.fxh"',library))
        data = dict(area=(folder/'AreaTex.bin').read_bytes(), search=(folder/'SearchTex.bin').read_bytes(),
                    vertex=compile_shader(src,b'main',b'vs_4_1'))
        for mode,name in ((1,'adaptive'),(2,'bends')):
            program = b'#define SHAPE_WEIGHT %d\n'%mode+src
            if mode==1:
                data['edge'] = compile_shader(program,b'Edge',b'ps_4_1')
                data['weight'] = compile_shader(program,b'Weight',b'ps_4_1')
            data[name] = compile_shader(program,b'Blend',b'ps_4_1')
    # Emit only precompiled binary data. Keep the original notice with the local build.
    parts = ['#pragma once',library[:library.index(b'*/')+2].decode('ascii'),'namespace ship_smaa_data {']
    for name,raw in data.items():
        parts.append('inline constexpr unsigned char '+name+'[]={')
        parts.extend(','.join(map(str,raw[i:i+32]))+',' for i in range(0,len(raw),32))
        parts.append('};')
    parts.append('}\n')
    generated = '\n'.join(parts).encode('ascii')
    if not output.is_file() or output.read_bytes()!=generated:
        output.parent.mkdir(exist_ok=True,parents=True)
        with tempfile.NamedTemporaryFile(dir=output.parent,delete=False) as f:
            f.write(generated)
        Path(f.name).replace(output)
    print('SMAA bytecode and lookup tables', sum(map(len,data.values())), 'bytes')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT.parent/'SFC-Remix-Return-Test/reshade-shaders')
    parser.add_argument('--output',type=Path,default=DEFAULT)
    args=parser.parse_args()
    bake(args.source,args.output)
