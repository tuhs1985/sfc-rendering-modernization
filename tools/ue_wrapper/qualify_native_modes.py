"""Reject conflicting native modes before assets or output receiver startup; no SFC."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
from qualify_registry import ROOT,SceneChannel,wire,runtime_exe
sys.path.insert(0,str(ROOT/'src/rendering/ue'))
from native_output_service import additive_environment,replacement_environment

def run(exe,consumer,output):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False);results=[]
    for name,mode,envmode,x in (('additive-with-replacement',['-SFCNativeAdditive'],'replacement',0),
        ('replacement-offset',['-SFCNativeReplacement'],'replacement',1),
        ('replacement-with-additive',['-SFCNativeReplacement'],'additive',0),
        ('conflicting-modes',['-SFCNativeReplacement','-SFCNativeAdditive'],'both',0)):
        folder=output/name;folder.mkdir();definitions=folder/'definitions';definitions.mkdir()
        channel=SceneChannel(create=True);process=None
        try:
            wire.initialize(channel);channel.write(12,struct.pack('<I',1));channel.write(wire.OFFSET+12,struct.pack('<I',os.getpid()))
            env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
            env=(additive_environment if envmode=='additive' else replacement_environment)(env)
            env['SFC_REMIX_CALIBRATION_SCENE']=channel.name
            if envmode=='both':env['SFC_NATIVE_INSERTION_ADDITIVE']='1'
            args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=480','-nosound','-nolog','-SFCDiagnostics',f'-SFCOutput={folder}',
                  f'-SFCSourceMap={channel.name}',f'-SFCSourcePID={os.getpid()}',f'-SFCParentPID={os.getpid()}',f'-SFCDefinitionDirectory={definitions}',
                  f'-SFCGpuConsumer={consumer.resolve()}',f'-SFCWorldOffsetX={x}','-SFCWorldOffsetY=0','-SFCWorldOffsetZ=0']+mode
            process=subprocess.Popen(args,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            code=process.wait(timeout=30);reason=(folder/'rejected.txt').read_text(encoding='utf-8-sig')
            if code not in (0,2) or not reason or list(definitions.iterdir()):raise ValueError(f'Bad native mode not rejected: {name}, {code}')
            results.append(dict(case=name,exit=code,reason=reason,assets=0))
        finally:
            if process is not None and process.poll() is None:process.terminate();process.wait(timeout=5)
            channel.close()
    (output/'qualified.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('exe','consumer','output'):p.add_argument(name,type=Path)
    a=p.parse_args();run(a.exe,a.consumer,a.output)
