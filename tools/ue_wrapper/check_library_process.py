"""Private copied-install test. Only scratch v2 output is published here."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import prepare_damage_library as backend


def exercise(game,profile):
    backend.BASE.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=backend.BASE,prefix='v2-trial-') as tmp:
        root=Path(tmp)
        args=['--game',str(game),'--profile',str(profile),'--label',root.name[3:]]
        tool=Path(backend.__file__)
        lpft='assets/models/lpft/lpft.mod'
        fca='assets/models/fca/fca.mod'
        command=[sys.executable,'-B',str(tool),*args]
        def complete(*names):
            result=subprocess.run(command+list(names),capture_output=True,check=True,text=True)
            return [json.loads(line) for line in result.stdout.splitlines()]
        def failed(cmd):
            result=subprocess.run(cmd,capture_output=True,text=True)
            if result.returncode==0 or marker.read_bytes()!=before:
                raise AssertionError('Unexpected publication')
            return result.stderr.strip().splitlines()[-1]
        first=complete(lpft)
        marker=root/'candidate.json'
        before=marker.read_bytes()
        assert first[-1]['entries']>=1
        print('first',first,flush=True)
        print('space',failed(command+['--reserve',str(2**60),lpft]))
        with subprocess.Popen(command+[lpft,fca],stdout=subprocess.PIPE,text=True) as process:
            for line in process.stdout:
                event=json.loads(line)
                if event['state']=='start':
                    cancel=Path(event['cancel'])
                    assert cancel.parent==root
                if event['state']=='building':
                    assert event['path']==fca
                    cancel.touch()
            assert process.wait(timeout=15)==2
        assert marker.read_bytes()==before
        assert any(r['state']=='reuse' for r in complete(lpft))
        print('cancel and resume OK',flush=True)
        # Exit the actual process after fsync, immediately before the atomic switch.
        code="""import os,sys
sys.path.insert(0,sys.argv.pop(1))
import prepare_damage_library as b
real=os.replace
def interrupted(src,dst):
    if dst.name=='candidate.json':
        os._exit(75)
    real(src,dst)
b.lib.os.replace=interrupted
b.main()"""
        crash=subprocess.run([sys.executable,'-B','-c',code,str(tool.parent),*args,lpft],
                             capture_output=True,text=True)
        assert crash.returncode==75 and marker.read_bytes()==before,crash.stderr
        print('interrupted switch OK')
        bad=root/'fixture'
        textures=bad/'Assets/Textures'
        models=bad/'Assets/Models'
        textures.mkdir(parents=True)
        models.mkdir()
        for pair in backend.PAIRS:
            for name in pair:
                (textures/name).write_bytes(b'inert fixture')
        (models/'broken.mod').write_bytes(b'MDLS')
        fixture=command.copy()
        fixture[fixture.index('--game')+1]=str(bad)
        print('malformed',failed(fixture+['assets/models/broken.mod']))
        target=root/'external'
        target.mkdir()
        (target/'sample.mod').write_bytes(b'MDLS')
        redirect=models/'redirect'
        if sys.platform=='win32':
            import _winapi
            _winapi.CreateJunction(str(target),str(redirect))
        else:
            redirect.symlink_to(target,target_is_directory=True)
        try:
            attempt=subprocess.run(fixture+['assets/models/redirect/sample.mod'],capture_output=True,text=True)
            assert attempt.returncode and 'Redirected library path' in attempt.stdout
            assert marker.read_bytes()==before
        finally:
            if sys.platform=='win32':
                redirect.rmdir()
            else:
                redirect.unlink()
        print('redirect refused')
        receipt=next(root.glob('done-*'))
        (root/(receipt.read_text()+'.json')).write_bytes(b'{}')
        assert any(r['state']=='built' for r in complete(lpft))
        assert marker.read_bytes()==before
        print('corrupt layout regenerated')
        atlas=next(root.glob('*.atlas'))
        original=atlas.read_bytes()
        atlas.write_bytes(original[:-1])
        result=complete(lpft)
        assert any(r['state']=='rasterized' for r in result)
        assert not any(r['state']=='building' for r in result)
        assert marker.read_bytes()==before and atlas.read_bytes()==original
        assert not any(r['state'] in ('building','rasterizing') for r in complete(lpft))
        print('corrupt atlas regenerated independently and reused')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game',required=True,type=Path)
    parser.add_argument('--profile',required=True,type=Path)
    args=parser.parse_args()
    exercise(args.game,args.profile)
