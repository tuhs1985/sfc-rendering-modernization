"""Launch-time UE appearance profiles, independent of source data and Remix."""
import copy,json,math,os,tempfile,hashlib,re
from pathlib import Path
SCHEMA=Path(__file__).with_name('appearance-controls.json')
LIMIT=64*1024

def live_channel(environment):
    name=environment.get('SFC_UE_APPEARANCE_LIVE')
    if name and not re.fullmatch(r'Local\\SFCUEAppearance-[0-9a-f]{32}',name):raise ValueError('Invalid live appearance channel')
    return name

def _unique(pairs):
    out={}
    for key,value in pairs:
        if key in out:raise ValueError('Duplicate appearance key: '+key)
        out[key]=value
    return out

def metadata():
    return json.loads(SCHEMA.read_text(encoding='utf-8'))

def contract_fingerprint():
    # Labels/help/layout are presentation. Only accepted profile semantics pin
    # native qualification; a wording edit must not demand another GPU campaign.
    schema=metadata();fields=[]
    for field in sorted(schema['fields'],key=lambda f:f['key']):
        fields.append({key:field[key] for key in ('key','type','default','min','max','options','optional') if key in field})
    raw=json.dumps(dict(schema_version=schema['schema_version'],fields=fields),sort_keys=True,separators=(',',':')).encode()
    return hashlib.sha256(raw).hexdigest()

def spatial_scale(profile):
    return profile['values'].get('quality_scale','100%').removesuffix('%')

def interior_aa(profile):
    mode = profile['values'].get('quality_interior_aa','Off') if profile else 'Off'
    return ('Off','Adaptive','Bends only').index(mode)

def triangle_coverage(profile):
    return profile is not None and profile['values'].get('quality_aa')=='Triangle coverage'

def defaults():
    return dict(schema_version=1,values={f['key']:f['default'] for f in metadata()['fields']})

def validate(profile):
    fields={f['key']:f for f in metadata()['fields']}
    if not isinstance(profile,dict) or set(profile)!={'schema_version','values'} or type(profile['schema_version']) is not int or profile['schema_version']!=1:
        raise ValueError('Appearance profile schema_version must be1')
    profile=copy.deepcopy(profile)
    values=profile['values']
    if isinstance(values,dict):
        for key,field in fields.items():
            if field.get('optional'):values.setdefault(key,field['default'])
    if not isinstance(values,dict) or set(values)!=set(fields):raise ValueError('Appearance profile fields do not match supported controls')
    for key,f in fields.items():
        v=values[key]
        if f['type']=='number':valid=type(v) in (int,float) and math.isfinite(v) and f['min']<=v<=f['max']
        elif f['type']=='bool':valid=type(v) is bool
        else:valid=type(v) is str and v in f['options']
        if not valid:raise ValueError('Invalid appearance value: '+key)
    for i in range(2):
        if values[f'light{i}_type']=='Spot' and values[f'light{i}_inner_cone']>values[f'light{i}_outer_cone']:
            raise ValueError('Inner Cone Angle exceeds Outer Cone Angle')
    if values['roughness_map_enabled'] and values['roughness_map_black']>=values['roughness_map_white']:
        raise ValueError('Roughness map Black Level must be lower than White Level')
    if values['damage_feather_start_percent']>values['damage_feather_percent']:
        raise ValueError('Damage feather start must not exceed stop')
    if values['emissive_enabled'] and values['emissive_black']>=values['emissive_white']:
        raise ValueError('Emissive Black Level must be lower than White Level')
    if values['gi_method']=='Lumen' and values['lumen_ray_lighting_mode']!='Hit Lighting':
        raise ValueError('Lumen GI requires Ray Lighting Mode: Hit Lighting for runtime ships')
    return copy.deepcopy(profile)

def load(path):
    with Path(path).open('rb') as f:raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError('Appearance profile exceeds64KiB')
    try:return validate(json.loads(raw.decode('utf-8-sig'),object_pairs_hook=_unique))
    except (UnicodeError,json.JSONDecodeError) as error:raise ValueError('Invalid appearance JSON') from error

def save_atomic(path,profile):
    raw=json.dumps(validate(profile),indent=2,allow_nan=False).encode('utf-8')
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix='appearance-',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)

def snapshot_from_environment(environment,folder):
    original=environment.get('SFC_UE_APPEARANCE_PROFILE')
    if not original:return None
    values=load(original)
    path=Path(folder)/'appearance-profile.json'
    save_atomic(path,values)
    return path.resolve()
