"""Local, line-delimited MCP stdio server. No listener or arbitrary file tools."""
import base64
import json
import uuid
import re
import math
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
VIEWER = ROOT/'artifacts/inspector/art-agent-v2/bin/Inspector/release/SFCInspector.exe'
MODELS = ROOT.parent/'SFC-Remix-Return-Test/Assets/Models'
ART = ROOT.parent/'SFC-Damage-Art-Review'
ART_PROJECT = ROOT.parent/'SFC-Modernize Engine - Damage Stamp Art'
VERSIONS = ('2025-11-25','2025-06-18','2025-03-26','2024-11-05')


def number(low, high, integer=False):
    return dict(type='integer' if integer else 'number', minimum=low, maximum=high)


def tool(name, description, props=None, required=()):
    return dict(name=name, description=description, inputSchema=dict(
        type='object', properties=props or {}, required=list(required), additionalProperties=False))


PATH = dict(type='string',minLength=1,maxLength=1024)
BOOL = dict(type='boolean')
TOOLS = {item['name']:item for item in [
    tool('get_state','Inspect the current session, stamp IDs, tiers, camera, light offset and live status.'),
    tool('load_model','Start the visible inspector or change hull. Path relative to the copied Models folder, e.g. fca/FCA.MOD.',
         dict(path=PATH),['path']),
    tool('load_material_pack','Load or refresh damage artwork pack.json or static index.json. Relative to SFC-Damage-Art-Review, e.g. Pilot-02/pack.json. Also accepts absolute paths in the art project. No hull mod loader yet.',
         dict(path=PATH),['path']),
    tool('place_damage','Set stamp ID, tier (0 repairs), scale, clockwise quarter turns and mirror. Optional x,y are normalized viewport coordinates measured from top left. Omit both to keep anchor.',
         dict(stamp=PATH,tier=number(0,3,True),scale=number(.1,3),turns=number(0,3,True),mirror=BOOL,
              x=number(0,1),y=number(0,1))),
    tool('orbit_camera','Absolute yaw and pitch in degrees. Zoom relative to framed size. Reset first to restore framing.',
         dict(yaw=number(-3600,3600),pitch=number(-3600,3600),zoom=number(.2,20),reset=BOOL)),
    tool('pan_camera','Drag the hull by fractions of viewport width and height at the focus plane. Positive dx moves right, positive dy moves down. orbit_camera(reset=true) recentres.',
         dict(dx=number(-1,1),dy=number(-1,1)),['dx','dy']),
    tool('set_inspection','Update one or more inspection controls. Check get_state for supported modes and the ID legend.',
         dict(mode=dict(type='string',enum=['textured','clay','clay_wireframe','normals','material_id','break_pieces']),
              shading=dict(type='string',enum=['imported','faceted']),
              clay_colour=dict(type='string',pattern='^#[0-9a-fA-F]{6}$'),roughness=number(0,1),
              lighting=dict(type='string',enum=['studio','profile']),studio_angle=number(-180,180),
              preset=dict(type='string',enum=['matte','satin']),sky_strength=number(0,5),
              sky_contrast=number(0,1),shadow_depth=number(0,1),
              softness=number(0,20),spotlight=BOOL,ground_shadow=BOOL,spot_angle=number(-180,180),
              spot_elevation=number(5,85),spot_strength=number(0,10),
              light_degrees=number(-180,180,True),show_damage=BOOL,ambient_occlusion=BOOL,contact_shadows=BOOL)),
    tool('set_lighting','Rotate the profile rig, varied sky and optional spotlight in degrees. A uniform sky has no preferred direction. Zero resets.',
         dict(degrees=number(-180,180,True)),['degrees']),
    tool('set_live','Start or stop embedded UE. The artist can watch and edit the same window.',
         dict(enabled=BOOL),['enabled']),
    tool('load_atlas','Validate the current hull against the selected prepared gameplay library. Returns scar IDs, first-hit stages and transition seconds.'),
    tool('atlas_control','Control prepared damage. Seek by integer stage 0..3. Wait for the matching live frame. Manual restores the stamp.',
         dict(action=dict(type='string',enum=['manual','next','previous','seek','wait']),
              stage=number(0,3,True)),['action']),
    tool('capture_render','Return a fresh matched PNG and settings. Optional save writes a generated PNG under artifacts/inspector/captures. Optional A/B slot.',
         dict(backend=dict(type='string',enum=['ue','fast']),save=BOOL,slot=dict(type='string',enum=['A','B'])),['backend']),
    tool('compare_variants','Return both remembered PNGs and their captured settings, A then B.'),
    tool('close_inspector','End this client’s viewer session and discard its two temporary captures.'),
]}
TOOLS['set_inspection']['inputSchema']['minProperties']=1


def validate(name, args):
    if name not in TOOLS or not isinstance(args,dict):
        raise ValueError('Unknown tool or invalid arguments')
    schema=TOOLS[name]['inputSchema']
    if len(args)<schema.get('minProperties',0):
        raise ValueError('Supply at least one inspection control')
    props=schema['properties']
    if set(args)-set(props) or set(schema['required'])-set(args):
        raise ValueError('Missing or unsupported argument')
    for key,value in args.items():
        spec=props[key]
        kind=spec['type']
        if kind=='string':
            ok=isinstance(value,str) and 0<len(value)<=1024 and ('enum' not in spec or value in spec['enum'])
            if ok and 'pattern' in spec:
                ok=re.fullmatch(spec['pattern'],value) is not None
        elif kind=='boolean':
            ok=type(value) is bool
        else:
            ok=type(value) in (int,float) and (kind!='integer' or type(value) is int) and spec['minimum']<=value<=spec['maximum'] and math.isfinite(value)
        if not ok:
            raise ValueError('Invalid '+key)
    if name=='atlas_control' and (args['action']=='seek')!=('stage' in args):
        raise ValueError('Supply stage only with seek')
    if ('x' in args)!=('y' in args):
        raise ValueError('Supply both x and y')
    if 'path' not in args:
        return args
    model=name=='load_model'
    roots=(MODELS,) if model else (ART,ART_PROJECT)
    raw=Path(args['path'])
    if raw.drive.startswith('\\\\') or ':' in str(raw)[len(raw.drive):] or '..' in raw.parts:
        raise ValueError('Expected a local path under the model or art library')
    candidate=roots[0]/raw
    if not any(candidate.is_relative_to(root) for root in roots):
        raise ValueError('Path outside the model or art library')
    target=candidate.resolve(strict=True)
    if not any(target.is_relative_to(root.resolve()) for root in roots) or not target.is_file():
        raise ValueError('Path outside the model or art library')
    if model and target.suffix.lower()!='.mod' or not model and target.name.lower() not in ('pack.json','index.json'):
        raise ValueError('Expected a .mod model, pack.json or index.json')
    return dict(args,path=str(target))


def text(value):
    return dict(type='text',text=json.dumps(value,ensure_ascii=False))


class Inspector:
    def __init__(self):
        self.child=None
        self.captures={}

    def close(self):
        child,self.child=self.child,None
        self.captures.clear()
        if child:
            try:
                child.stdin.close()
                child.wait(timeout=12)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
            finally:
                child.stdout.close()

    def call(self,name,args):
        args=validate(name,args)
        if self.child and self.child.poll() is not None:
            self.close()
        if name=='close_inspector':
            self.close()
            return [text({'open':False})]
        if name=='compare_variants':
            if len(self.captures)!=2:
                raise ValueError('Capture both A and B first')
            return self.captures['A']+self.captures['B']
        if self.child is None:
            if name=='get_state':
                return [text({'open':False,'next':'load_model'})]
            if name!='load_model':
                raise ValueError('Load a model first')
            if not VIEWER.is_file():
                raise ValueError('Build the art-agent inspector as described in the inspector guide')
            env=dict(os.environ,SFC_INSPECT_ROOT=str(ROOT),SFC_INSPECT_PYTHON=sys.executable)
            self.child=subprocess.Popen([VIEWER,'--art-session'],cwd=ROOT,env=env,
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,encoding='utf-8')
        slot=args.pop('slot',None)
        if slot:
            self.captures.pop(slot,None)
        self.child.stdin.write(json.dumps(dict(name=name,args=args))+'\n')
        self.child.stdin.flush()
        line=self.child.stdout.readline()
        if not line:
            self.close()
            raise ValueError('Inspector closed. Load the model again.')
        reply=json.loads(line)
        if 'error' in reply:
            raise ValueError(reply['error'])
        if name!='capture_render':
            return [text(reply)]
        metadata=dict(slot=slot,backend=args['backend'],state=reply['state'])
        if args.get('save'):
            folder=ROOT/'artifacts/inspector/captures'
            folder.mkdir(parents=True,exist_ok=True)
            target=folder/(uuid.uuid4().hex+'.png')
            with target.open('xb') as output:
                output.write(base64.b64decode(reply['png'],validate=True))
            metadata['path']=str(target)
        result=[text(metadata),
                dict(type='image',mimeType='image/png',data=reply['png'])]
        if slot:
            self.captures[slot]=result
        return result


def handle(client,request):
    method=request.get('method')
    params=request.get('params',{})
    if method=='initialize':
        version=params.get('protocolVersion')
        return dict(protocolVersion=version if version in VERSIONS else VERSIONS[0],
                    capabilities={'tools':{}},serverInfo=dict(name='sfc-inspector',version='0.1.0'))
    if method=='ping':
        return {}
    if method=='tools/list':
        return dict(tools=list(TOOLS.values()))
    if method=='tools/call':
        try:
            return dict(content=client.call(params['name'],params.get('arguments',{})))
        except (ValueError,KeyError,OSError,TypeError,OverflowError) as exc:
            return dict(isError=True,content=[dict(type='text',text=str(exc)[:500])])
    raise LookupError('Method not found')


def main():
    client=Inspector()
    try:
        for line in sys.stdin.buffer:
            response=dict(jsonrpc='2.0',id=None)
            try:
                req=json.loads(line)
                if not isinstance(req,dict) or req.get('jsonrpc')!='2.0' or not isinstance(req.get('method'),str):
                    raise ValueError('Invalid request')
                if 'id' not in req:
                    continue
                response['id']=req['id']
                if not isinstance(req.get('params',{}),dict):
                    raise ValueError('Invalid params')
                response['result']=handle(client,req)
            except json.JSONDecodeError:
                response['error']=dict(code=-32700,message='Parse error')
            except LookupError:
                response['error']=dict(code=-32601,message='Method not found')
            except ValueError as exc:
                response['error']=dict(code=-32600,message=str(exc))
            print(json.dumps(response,separators=(',',':')),flush=True)
    finally:
        client.close()


if __name__=='__main__':
    main()
