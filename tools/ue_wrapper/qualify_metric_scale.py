"""Check the approved complete FCA reference and actual packaged metric geometry.

No SFC launch. The existing qualifier independently checks original source pixels
and, when requested, the actual shared GPU colour/depth/owner return boundary.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from qualify import run


def qualify(exe, scene, output, *, gpu_consumer=None, procedural=False):
    scene=scene.resolve();output=output.resolve()
    source=json.loads(scene.read_text(encoding='utf-8-sig'))
    if source['asset']['model'].lower()!='assets/models/fca/fca.mod':
        raise ValueError('Supply the saved sponsor FCA reference, not an inferred ship size')
    vertices=np.asarray(source['positions'],dtype=float)
    span=np.ptp(vertices,axis=0)
    if abs(span[0]-15.897722721099854)>1e-6 or span.argmax()!=0:
        raise ValueError('Reference FCA geometry changed; do not silently recalibrate')
    model=np.asarray(source['frames'][0]['model'],dtype=float)
    if not np.allclose(model[:3,:3].T@model[:3,:3],np.eye(3),rtol=0,atol=1e-6):
        raise ValueError('Reference instance has size scaling or shear')
    before=hashlib.sha256(scene.read_bytes()).hexdigest()
    receipt=run(exe,scene,output,procedural=procedural,
                gpu_exchange=gpu_consumer is not None,gpu_consumer=gpu_consumer,
                gpu_depth=gpu_consumer is not None)
    expected=30500/span[0]
    actual=receipt['ue_centimeters_per_source']
    if abs(actual-expected)>1e-7:
        raise ValueError('Packaged conversion differs from measured approved reference')
    # The basis swaps XYZ -> -ZXY. Bounds come from the built UE mesh, not
    # reproduced source metadata, and include every retained source corner.
    metric=np.asarray(receipt['ue_mesh_extent_cm'])
    if not np.allclose(metric,span[[2,0,1]]*expected,rtol=0,atol=.02):
        raise ValueError('Actual mesh was omitted, scaled twice, or used a wrong basis')
    if hashlib.sha256(scene.read_bytes()).hexdigest()!=before:
        raise ValueError('Source reference was changed')
    report=dict(result='UE_FCA_METRIC_SCALE_QUALIFIED',source=str(scene),
                source_sha256=before,source_span=span.tolist(),
                centimeters_per_source=actual,ue_mesh_extent_cm=metric.tolist(),
                longitudinal_meters=metric[1]/100,procedural=procedural,
                gpu_depth=receipt.get('gpu_depth'),source_unchanged=True)
    (output/'metric-qualified.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2));return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('exe','scene','output'):parser.add_argument(key,type=Path)
    parser.add_argument('--gpu-consumer',type=Path)
    parser.add_argument('--procedural',action='store_true')
    args=parser.parse_args()
    qualify(args.exe,args.scene,args.output,gpu_consumer=args.gpu_consumer,procedural=args.procedural)
