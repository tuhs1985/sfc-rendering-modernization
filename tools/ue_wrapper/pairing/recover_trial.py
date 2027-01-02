"""Explicit, development-only recovery of one deferred native B or C trial."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil

from native_control import TEST
from coordinator import CRITICAL, critical_hashes, game_running
from copied_preferences import protected_ini_sha256
import graphics_transaction as tx
from pin_baseline import freeze
from runtime_context import CONTEXT


def recover(run, *, execute=False):
    run=Path(run)
    if (CONTEXT.release or run.is_symlink() or run.is_junction() or
            not re.fullmatch(r'\d{8}-\d{6}-\d{6}-in-game',run.name) or
            run.resolve().parent!=CONTEXT.artifact('remix-runtime/runs').resolve()):
        raise ValueError('Select one exact development trial folder')
    if (TEST!=CONTEXT.game_root or TEST.is_symlink() or TEST.is_junction() or
            TEST.resolve().is_relative_to(CONTEXT.accepted_root.resolve())):
        raise ValueError('Expected the isolated development copy')
    if game_running():
        raise RuntimeError('Exit SFC normally before checking recovery')
    receipt=run/'recovery.json'
    if receipt.exists():
        raise ValueError('Already recovered. Review the existing receipt.')
    manifest=json.loads((run/'manifest.json').read_bytes())
    result=json.loads((run/'result.json').read_bytes())
    control=json.loads(CONTEXT.artifact('engine-pairing/native-control.json').read_bytes())
    qualified=manifest.get('full_support_qualification') or {}
    trial=manifest.get('presenter_trial')
    if (trial not in ('B','C') or result.get('presenter_trial')!=trial or
            any(d.get('probe')!='PAIRED-NATIVE-001' for d in (manifest,result)) or
            any(manifest.get(key) is not False for key in ('original_suppressed','native_output',
                 'tester_config_owned','reshade_config_isolated')) or
            qualified.get('ue_read_only') is not True or qualified.get('source_component')!=
            control['assets']['artifacts/remix-runtime/native-light-tests/m1_light_component.dll'] or
            result.get('result')!='PARTIAL' or result.get('final_report_complete') is not True or
            result.get('gate_controller_left_running') is not False or
            result.get('broad_proxy_restored') is not False or
            'proxy rollback deferred' not in (result.get('error') or '')):
        raise ValueError('Expected a completed paired report with deferred rollback')
    expected=control['test']
    original=dict(manifest['copied_critical_before'])
    original['sfc.ini']=manifest['copied_sfc_protected_sha256']
    backup=run/'dxgi-original.rollback'
    if (original!=expected or set(expected)!=set(CRITICAL) or expected['dxgi.dll']!=tx.OLD_SHA or
            tx.digest(backup)!=tx.OLD_SHA or tx.digest(run/'ReShade.original.ini')!=expected['ReShade.ini']):
        raise ValueError('Trial backup does not match the frozen control')

    def verify_files():
        hashes=critical_hashes(TEST)
        protected=dict(hashes)
        protected['sfc.ini']=protected_ini_sha256((TEST/'sfc.ini').read_bytes())
        if (protected['dxgi.dll'] not in (tx.OLD_SHA,tx.FULL_SHA) or
                any(protected[name]!=expected[name] for name in CRITICAL if name!='dxgi.dll')):
            raise ValueError('Unrecognized proxy or changed protected settings. No overwrite.')
        return hashes

    verify_files()
    if not execute:
        return 'Paired rollback verified. No writes.'
    log=TEST/'ReShade.log'
    saved=run/'ReShade.recovery.log'
    if log.exists() and not saved.exists():
        if log.stat().st_size>16*1024**2:
            raise ValueError('Graphics log exceeds the bounded recovery size')
        with log.open('rb') as src,saved.open('xb') as dst:
            shutil.copyfileobj(src,dst)
    # The configuration already matches. Only the known temporary proxy may change.
    current=verify_files()
    if game_running():
        raise RuntimeError('SFC restarted. No game files changed.')
    if current['dxgi.dll']==tx.FULL_SHA:
        tx.restore_test_proxy(TEST/'dxgi.dll',backup)
    after=verify_files()
    if after['dxgi.dll']!=tx.OLD_SHA:
        raise ValueError('Proxy verification failed')
    freeze(receipt,dict(utc=datetime.now(timezone.utc).isoformat(),probe=manifest['probe'],
                        game_absent_verified=True,proxy_restored=True,config_restored=True,
                        critical_after=after,historical_result_unchanged=True))
    return 'Verified recovery recorded in '+str(receipt)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path)
    parser.add_argument('--execute',action='store_true',help='Restore after all read-only checks pass')
    args=parser.parse_args()
    print(recover(args.run,execute=args.execute))
