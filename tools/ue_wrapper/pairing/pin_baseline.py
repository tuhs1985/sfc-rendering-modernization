"""Freeze or recheck the installed A control. Development only, never starts SFC."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / 'artifacts'
OUT = ART / 'engine-pairing'
CHECKPOINT = '8fc82b507353b5625100d5e5076f3a6189bb672b'
TRIAL = ART / 'bridge-simulator/transfer52'
SHIPPING = ART / 'ue-foundation/Shipping'
PROFILE = ART / 'rim28/flash.json'


def inventory(files, root):
    result = {}
    for path in sorted(set(files)):
        with path.open('rb') as src:
            result[path.relative_to(root).as_posix()] = hashlib.file_digest(src, 'sha256').hexdigest()
    return result


def differences(original, current):
    return sorted(k for k in original.keys() | current.keys() if original.get(k) != current.get(k))


def freeze(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as writer:
        json.dump(data, writer, sort_keys=True, indent=2)
        writer.write('\n')


def display():
    # Device names here are desktop routing information. Qualify DXGI LUID separately.
    class Adapter(ctypes.Structure):
        _fields_ = [('size', ctypes.c_uint), ('device', ctypes.c_wchar * 32),
                    ('name', ctypes.c_wchar * 128), ('flags', ctypes.c_uint),
                    ('id', ctypes.c_wchar * 128), ('key', ctypes.c_wchar * 128)]

    user = ctypes.windll.user32
    devices = {}
    info = Adapter(ctypes.sizeof(Adapter))
    i = 0
    while user.EnumDisplayDevicesW(None, i, ctypes.byref(info), 0):
        i += 1
        if not info.flags & 1:
            continue
        # DEVMODEW with dmSize at byte 68, display fields at 172..187.
        mode = ctypes.create_string_buffer(220)
        ctypes.c_uint16.from_buffer(mode, 68).value = len(mode)
        if not user.EnumDisplaySettingsW(info.device, -1, mode):
            raise ctypes.WinError()
        devices[info.device] = dict(name=info.name, primary=bool(info.flags & 4),
                                    width=ctypes.c_uint.from_buffer(mode, 172).value,
                                    height=ctypes.c_uint.from_buffer(mode, 176).value,
                                    hz=ctypes.c_uint.from_buffer(mode, 184).value)
    if sum(i['primary'] for i in devices.values()) != 1:
        raise RuntimeError('No single active primary desktop')
    return devices


def snapshot():
    sys.path.insert(0, str(ROOT/'tools/ue_wrapper'))
    from run_source_session import preflight, package, TEST, BIN, critical_hashes
    from coordinator import SOURCE, protected_ini_sha256, launcher_paths, compat_flags, DLL
    from component_qualification import require_qualification
    from qualify_native_gate import require_cohort_qualification

    subprocess.run(['git', 'merge-base', '--is-ancestor', CHECKPOINT, 'HEAD'], cwd=ROOT, check=True)
    preflight()
    require_qualification()
    require_cohort_qualification(replacement=True)
    exe = package()
    paths = [exe, PROFILE, TRIAL/'fleet-warm.json', TRIAL/'check.cmd',
             SHIPPING/'build-receipt.json', DLL, ART/'m1/bin/m1_controller.exe',
             ART/'remix-runtime/native-light-tests/m1_light_component.dll',
             ART/'ue-foundation/gpu-exchange/ue_output_receiver.exe',
             *(BIN/name for name in ['return_launcher.exe', 'return_host.exe', 'SFCRemixReturn.dll'])]
    for directory in [TRIAL/'data', SHIPPING/'package/Windows']:
        if not directory.is_dir():
            raise FileNotFoundError(directory)
        paths.extend(p for p in directory.rglob('*') if p.is_file()
                     and 'Saved' not in p.parts and p.suffix.lower() not in ('.pdb', '.log'))
    for pattern in ['ue-foundation/appearance/profiles/*.json', 'ue-foundation/appearance/*.json',
                    'ue-foundation/appearance-window/*.json', 'rim28/*.json',
                    'ue-foundation/native-insertion/*qualification.json']:
        paths.extend(ART.glob(pattern))
    configs = [p for p in TEST.iterdir() if p.is_file() and p.suffix.lower() in
               ('.ini', '.conf', '.cfg', '.json') and p.name.lower() != 'sfc.ini']
    for pattern in ['SFC*/appearance/profiles/*.json', 'SFC*/appearance/*.json', 'SFC*/data/*selected*.json']:
        configs.extend(TEST.glob(pattern))
    copied = critical_hashes(TEST)
    copied['sfc.ini'] = protected_ini_sha256((TEST/'sfc.ini').read_bytes())
    values = json.loads(PROFILE.read_bytes())['values']
    gpu = subprocess.run(['nvidia-smi', '--query-gpu=name,pci.bus_id,memory.total,driver_version',
                          '--format=csv,noheader'], text=True, capture_output=True, check=True)
    return dict(schema=1, checkpoint=CHECKPOINT, test=copied, accepted=critical_hashes(SOURCE),
                launcher=launcher_paths(), compat=compat_flags(), display=display(),
                devices=gpu.stdout.splitlines(), settings=inventory(configs, TEST),
                quality={k: v for k, v in values.items() if k.startswith('quality_')},
                assets=inventory(paths, ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--freeze', action='store_true', help='Create once. Default is verification.')
    args = parser.parse_args()
    data = snapshot()
    record = OUT/'native-control.json'
    if args.freeze:
        freeze(record, data)
    saved = json.loads(record.read_bytes())
    changed = differences(saved, data)
    if changed:
        for key in changed:
            fields = differences(saved[key], data[key]) if isinstance(data.get(key), dict) else []
            print(key, *fields[:8])
        raise SystemExit('Baseline changed. Inspect before proceeding.')
    print('Control verified', data['display'], data['devices'], data['quality'], len(data['assets']),
          'files, manifest SHA-256', hashlib.sha256(record.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
