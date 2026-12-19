"""Inspect actual Slate window pixels, independently of target RGB readback."""
import argparse
import json
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image
from qualify_stream import runtime_exe


def _sample_axis(length, source, scale):
    # Slate snaps the two vertices independently, then samples pixel centres.
    # Rounding just the fitted size would shift high-contrast details.
    size = source * scale
    start = int(np.floor((length - size) / 2 + .5))
    end = int(np.floor((length + size) / 2 + .5))
    if end <= start:
        raise ValueError('Inspection fit has no visible pixels')
    pixels = np.arange(length, dtype=np.float32)
    uv = (pixels + .5 - start) * (source / (end - start))
    inside = (pixels >= start) & (pixels < end)
    position = (uv - .5).clip(0, source - 1)
    first = position.astype(np.intp)
    return first, np.minimum(first + 1, source - 1), (position - first).astype(np.float32), inside


def compare_pixels(source, actual):
    """Compare display-ready target RGB against a capture of the Slate widget."""
    h, w = actual.shape[:2]
    sh, sw = source.shape[:2]
    scale = min(w / sw, h / sh)
    x0, x1, fx, in_x = _sample_axis(w, sw, scale)
    y0, y1, fy, in_y = _sample_axis(h, sh, scale)
    fx = fx[None, :, None]
    fy = fy[:, None, None]

    def row(y):
        return (1 - fx) * source[y[:, None], x0] + fx * source[y[:, None], x1]

    expected = (1 - fy) * row(y0) + fy * row(y1)
    expected[~in_y] = 0
    expected[:, ~in_x] = 0
    # Keep the Exit control out of both tests. Use only the raw target to
    # select colour samples so blacked-out areas cannot hide a regression.
    reference = expected[64:].max(axis=2)
    wanted = reference > 25
    seen = actual[64:].max(axis=2) > 25
    union = np.count_nonzero(wanted | seen)
    iou = np.count_nonzero(wanted & seen) / union if union else 0
    if wanted.sum() < 100 or iou < .88:
        raise ValueError(f'Inspection lost textured surface or aspect-fit placement: IoU={iou:.4f}')
    surface = reference > 5
    delta = actual[64:][surface] - expected[64:][surface]
    error = np.abs(delta)
    mean = float(error.mean())
    p95 = float(np.percentile(error, 95))
    if mean > 2 or p95 > 4:
        raise ValueError(f'Inspection RGB differs from raw target: mean absolute={mean:.3f}, p95={p95:.3f} / 255')
    return dict(actual_widget_pixels=True, window=[w, h], target=[sw, sh], coverage_iou=iou,
                opaque_surface_visible=True, rgb_pixels=int(surface.sum()), rgb_mean_abs=mean,
                rgb_p95_abs=p95, rgb_mean_bias=float(delta.mean()))


def run(exe,scene,output,width=1280,height=800,appearance_profile=None):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    args=[str(runtime_exe(exe)),'-windowed',f'-ResX={width}',f'-ResY={height}','-nosound','-nolog',
        '-unattended','-NoWrite',f'-UserDir={output / "user"}',
        f'-SFCScene={scene.resolve()}','-SFCDiagnostics',f'-SFCOutput={output}','-SFCExit','-SFCInspectionCheck']
    if appearance_profile:
        args.append(f'-SFCAppearance={appearance_profile.resolve()}')
    result=subprocess.run(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=90)
    if result.returncode or (output/'rejected.txt').exists():raise ValueError('Packaged inspection failed')
    window=output/'inspection.bmp'
    if not window.exists():raise ValueError('Missing actual inspection-widget pixels')
    with Image.open(output/'ship.bmp') as source, Image.open(window) as actual:
        report=compare_pixels(np.asarray(source.convert('RGB')), np.asarray(actual.convert('RGB')))
    (output/'qualified.json').write_text(json.dumps(report,indent=2));return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('exe','scene','output'):p.add_argument(key,type=Path)
    p.add_argument('--width',type=int,default=1280);p.add_argument('--height',type=int,default=800)
    p.add_argument('--appearance-profile',type=Path);a=p.parse_args()
    print(json.dumps(run(a.exe,a.scene,a.output,a.width,a.height,a.appearance_profile),indent=2))
