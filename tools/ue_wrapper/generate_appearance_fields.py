"""Regenerate the UE field table from the shared appearance control metadata."""
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
DEST=ROOT/'src/ue_wrapper/Plugins/SFCBridge/Source/SFCBridgeRuntime/Private/SFCAppearanceFields.inl'
def render():
    meta=json.loads((ROOT/'src/rendering/ue/appearance-controls.json').read_text(encoding='utf-8'))
    lines=['// Generated from src/rendering/ue/appearance-controls.json. Keep metadata validation test green.']
    for f in meta['fields']:
        kind={'number':'n','bool':'b','choice':'c'}[f['type']]
        initial=float(f['default']) if f['type'] in ('number','bool') else 0
        lines.append('{TEXT("%s"), \'%s\', %.17g, %.17g, TEXT("%s"), %s, %.17g, TEXT("%s")},'%(f['key'],kind,f.get('min',0),f.get('max',0),'|'.join(f.get('options',[])),'true' if f.get('optional') else 'false',initial,f['default'] if f['type']=='choice' else ''))
    return '\n'.join(lines)+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');a=p.parse_args()
    text=render()
    if a.check:
        if DEST.read_text(encoding='utf-8')!=text:raise SystemExit('Regenerate SFCAppearanceFields.inl from current metadata')
    else:DEST.write_text(text,encoding='utf-8')
