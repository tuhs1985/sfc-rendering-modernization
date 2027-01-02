"""Build and verify a separate passive graphics observer using the paired fixtures."""
import argparse
import json
import re
from datetime import datetime,timezone
from pathlib import Path

import observation as outer
from operation_trace import Survey,read,demand
from pin_baseline import ROOT,freeze,inventory
from experiment_storage import preflight
import layer_receipt
import stage_layers
import stage_present
import prove_route

HERE=Path(__file__).resolve().parent
BUILD=ROOT/'artifacts/ue-exclusive/operations/observer'
SOURCE=BUILD/'observed.cpp'
ADDON=BUILD/'SFCRemixReturn.dll'
EXE=stage_layers.EXE
HEADER=HERE/'operation_survey.h'
RUNS=ROOT/'artifacts/remix-runtime/runs'
sha=stage_present.sha


def source():
    text=stage_layers.observe(stage_present.STAGED.read_text(encoding='utf8'))
    demand(text==stage_layers.SOURCE.read_text(encoding='utf8') and 'sfc_work::' not in text,
           'Recheck original route observer')
    for knot,extra in [('#include "layer_survey.h"','#include "operation_survey.h"'),
                       *[(f'    sfc_layers::events({s});',f'    sfc_work::events({s});')
                         for s in ('true','false')]]:
        demand(text.splitlines().count(knot)==1,'Review SDK observer registration')
        text=text.replace(knot+'\n',knot+'\n'+extra+'\n')
    return text


def stage():
    layer_receipt.verify()
    preflight(32*1024**2)
    demand(BUILD.resolve()==BUILD,'Unexpected observer path')
    BUILD.mkdir(exist_ok=True,parents=True)
    SOURCE.write_text(source(),encoding='utf8')


def check_control(folder):
    """Independently re-check the known target switch, bad plane and no-depth controls."""
    original=layer_receipt.recorded(folder,'observation.json',offscreen=False)['route']
    review=read(folder,original)
    demand((review['frames'],review['routes'],review['to_display'],
            review['different_target_draws'],review['no_depth_draws'],
            review['submitted_scene_draws'],review['unrouted_draws'])==(6,5,5,1,1,6,3)
           and len(review['examples'])==1 and review['examples'][0]['frame']==3
           and review['examples'][0]['reason']=='pack',
           'Unexpected dependency graph '+str(review))
    return review


def hidden():
    layer_receipt.verify()
    demand(SOURCE.read_text(encoding='utf8')==source(),'Rebuild private graphics probe')
    preflight(32*1024**2)
    # The supervisor requires its fixture to live under this runs folder.
    folder=RUNS/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f-work-fixture')
    folder.mkdir()
    print(folder,flush=True)
    import sys
    prove_route.check(folder,files=sys.modules[__name__],monitor_type=Survey)
    result=check_control(folder)
    freeze(folder/'work-check.json',result)
    print(json.dumps(result))
    return folder


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['source','hidden'])
    args=parser.parse_args()
    if args.action=='source':
        stage()
    else:
        hidden()
