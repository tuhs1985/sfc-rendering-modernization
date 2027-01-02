"""Private observer build and evidence. Does not alter B, C or the installed renderer."""
import argparse
import gzip
import shutil
import json
import os
from pathlib import Path
import subprocess

import layer_survey
import stage_present
from pin_baseline import ROOT, OUT, inventory, freeze

HERE=Path(__file__).resolve().parent
LAB=OUT/'layers'
BUILD=LAB/'route'
SOURCE=BUILD/'observed.cpp'
ADDON=BUILD/'SFCRemixReturn.dll'
HEADER=HERE/'layer_survey.h'


def observe(src):
    if 'sfc_layers::' in src or 'layer_survey.h' in src:
        raise ValueError('Survey already present')
    for anchor,addition in [('#include "paired_final.h"','#include "layer_survey.h"'),
            *[(f'    reshade::{verb}_event<reshade::addon_event::present>(sfc_pair::beforeNativePresent);',
               f'    sfc_layers::events({flag});')
              for verb,flag in (('register','true'),('unregister','false'))]]:
        if src.splitlines().count(anchor)!=1:
            raise ValueError('Review paired event registration')
        src=src.replace(anchor+'\n',anchor+'\n'+addition+'\n',1)
    return src


EXE=BUILD/'d3d11_return_fixture.exe'


def stage():
    stage_present.receipt()
    BUILD.mkdir(exist_ok=True,parents=True)
    SOURCE.write_text(observe(stage_present.STAGED.read_text('utf8')),encoding='utf8')


def fixture(folder):
    from translated_review import review
    if folder.parent!=LAB or not folder.name.startswith('translated-'):
        raise ValueError('Unexpected isolated test path')
    inputs=json.loads((folder/'inputs.json').read_text('utf-8-sig'))
    for name in ('translated.exe','Split.addon32','dxgi.dll','DDraw.dll','D3DImm.dll','dgVoodoo.conf'):
        if stage_present.sha(folder/name)!=inputs[name].lower():
            raise ValueError('Changed fixture dependency '+name)
    if inputs['dxgi.dll'].lower()!=stage_present.FULL_SHA or inputs[HEADER.name].lower()!=stage_present.sha(HEADER):
        raise ValueError('Observer or runtime changed after compilation')
    bus=layer_survey.Survey()
    try:
        env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
        env['SFC_PAIR_LAYER_BUS']=bus.name
        with (folder/'trace.txt').open('xb') as out,(folder/'error.txt').open('xb') as err:
            with subprocess.Popen([str(folder/'translated.exe')],cwd=folder,env=env,stdout=out,stderr=err,
                                  creationflags=subprocess.CREATE_NO_WINDOW) as child:
                try:
                    code=child.wait(timeout=25)
                except subprocess.TimeoutExpired:
                    child.kill()
                    raise
        if code:
            raise ValueError((folder/'error.txt').read_text(errors='replace')[-800:])
        with (folder/'scenes.bin').open('rb') as raw:
            result=review(raw)
        packed=folder/'scenes.bin.gz'
        with (folder/'scenes.bin').open('rb') as raw,gzip.open(packed,'xb',compresslevel=4) as target:
            shutil.copyfileobj(raw,target)
        with gzip.open(packed,'rb') as raw:
            if review(raw)!=result:
                raise ValueError('Compressed evidence mismatch')
        probe=bus.collect(folder,child.pid,[],fixture=True)
    finally:
        bus.close()
    freeze(folder/'result.json',dict(inputs=inputs,comparison=result,callbacks=probe))
    print('Independent render checks:',result['renders'], 'Observed native HUD paths:',probe['paired_route'])
    if (probe['discarded'] or probe['other_thread_events'] or probe['complete_to_buffer'] or
            probe['records']!=result['renders'] or probe['paired_route']!=result['renders']):
        raise ValueError('Fixture did not observe the offscreen path on every image')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['fixture','source'])
    options=parser.parse_args()
    if options.mode=='source':
        stage()
    else:
        fixture(Path.cwd().resolve())
