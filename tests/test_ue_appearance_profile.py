import copy,json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
for part in ('src/rendering/ue','src/assets','src/runtime','src/transport'):
    sys.path.insert(0,str(ROOT/part))
from appearance_profile import defaults,validate,load,save_atomic,snapshot_from_environment

class AppearanceTests(unittest.TestCase):
    def test_optional_break_power_keeps_legacy_lighting(self):
        p=defaults()
        v=p['values']
        for k in list(v):
            if k.startswith('emissive_break_'):del v[k]
        v.update(emissive_strength=3,damage_emissive_strength=5)
        restored=validate(p)['values']
        self.assertFalse(restored['emissive_break_enabled'])
        self.assertEqual(restored['emissive_break_peak'],2.5)
        self.assertEqual({k:restored[k] for k in v},v)
        for key,bad in [('peak',3.1),('rate',-1),('duration',0)]:
            with self.assertRaises(ValueError):
                validate(dict(p,values=dict(v,**{'emissive_break_'+key:bad})))

    def test_damage_roughness_defaults_are_optional_and_independent(self):
        p=defaults();original=p['values']['roughness'];keys=['damage_roughness_'+k for k in ('dark','bright','red','green','blue')]
        self.assertEqual([p['values'][k] for k in keys],[.9,.35,.95,.85,.8])
        legacy=copy.deepcopy(p)
        for k in keys:del legacy['values'][k]
        restored=validate(legacy)
        self.assertEqual(restored['values']['roughness'],original)
        self.assertEqual([restored['values'][k] for k in keys],[.9,.35,.95,.85,.8])
        for value in (-.01,1.01,float('nan')):
            bad=copy.deepcopy(p);bad['values'][keys[0]]=value
            with self.assertRaises(ValueError):validate(bad)

    def test_feather_start_is_optional_and_endpoints_must_be_ordered(self):
        p=defaults();self.assertEqual(p['values'].get('damage_feather_start_percent'),0)
        p['values'].pop('damage_feather_start_percent');p['values']['damage_feather_percent']=7
        before=copy.deepcopy(p);upgraded=validate(p);self.assertEqual(p,before)
        self.assertEqual(upgraded['values']['damage_feather_start_percent'],0)
        self.assertEqual(upgraded['values']['damage_feather_percent'],7)
        upgraded['values']['damage_feather_start_percent']=2;validate(upgraded)
        upgraded['values']['damage_feather_start_percent']=8
        with self.assertRaises(ValueError):validate(upgraded)
        upgraded['values']['damage_feather_start_percent']=7;validate(upgraded)

    def test_damage_controls_upgrade_preserves_saved_calibration(self):
        expected=dict(damage_feather_percent=5,damage_transition_seconds=.15,damage_emissive_strength=1)
        p=defaults()
        self.assertEqual({k:p['values'].get(k) for k in expected},expected)
        for key in expected:p['values'].pop(key)
        p['values'].update(emissive_strength=7,emissive_raytraced_multiplier=3,light0_intensity=3.7)
        before=copy.deepcopy(p);upgraded=validate(p)
        self.assertEqual(p,before)
        for key,value in before['values'].items():self.assertEqual(upgraded['values'][key],value)
        for key in expected:
            for value in (-1,float('nan'),float('inf'),True):
                invalid=copy.deepcopy(upgraded);invalid['values'][key]=value
                with self.assertRaises(ValueError):validate(invalid)
        upgraded['values'].update(damage_emissive_strength=20,damage_feather_percent=0,damage_transition_seconds=0)
        accepted=validate(upgraded)
        self.assertEqual(accepted['values']['emissive_strength'],7)
        self.assertEqual(accepted['values']['emissive_raytraced_multiplier'],3)

    def test_weapon_controls_upgrade_without_changing_calibration(self):
        expected=dict(weapon_lights_enabled=True,weapon_intensity=1,
                      weapon_source_radius=2,weapon_attenuation_radius=100,weapon_shadows=False)
        p=defaults()
        self.assertEqual({k:p['values'].get(k) for k in expected},expected)
        for k in expected:p['values'].pop(k)
        p['values'].update(light0_intensity=3.7,light1_enabled=False,sky_intensity=.23)
        before=copy.deepcopy(p);result=validate(p)
        self.assertEqual(p,before)
        for k,v in before['values'].items():self.assertEqual(result['values'][k],v)
        for k in ('weapon_intensity','weapon_source_radius','weapon_attenuation_radius'):
            for value in (-1,float('nan'),float('inf'),True):
                bad=copy.deepcopy(result);bad['values'][k]=value
                with self.assertRaises(ValueError):validate(bad)
    def test_final_gather_quality_is_optional_neutral_and_preserves_calibration(self):
        p=defaults();self.assertEqual(p['values'].get('lumen_final_gather_quality'),1)
        p['values'].pop('lumen_final_gather_quality');p['values'].update(emissive_raytraced_multiplier=20,light1_enabled=False)
        before=copy.deepcopy(p);upgraded=validate(p);self.assertEqual(p,before)
        self.assertEqual(upgraded['values']['lumen_final_gather_quality'],1)
        for k,v in before['values'].items():self.assertEqual(upgraded['values'][k],v)
        for value in (0,-1,float('nan'),float('inf'),True):
            bad=copy.deepcopy(upgraded);bad['values']['lumen_final_gather_quality']=value
            with self.assertRaises(ValueError):validate(bad)
        upgraded['values']['lumen_final_gather_quality']=2
        self.assertEqual(validate(upgraded)['values']['emissive_raytraced_multiplier'],20)

    def test_raytraced_emission_multiplier_preserves_legacy_strength_and_profile(self):
        p=defaults()
        self.assertEqual(p['values'].get('emissive_raytraced_multiplier'),1)
        p['values'].pop('emissive_raytraced_multiplier')
        p['values'].update(emissive_strength=7,sky_intensity=.23,base_multiplier=.37)
        before=copy.deepcopy(p);upgraded=validate(p)
        self.assertEqual(p,before)
        self.assertEqual(upgraded['values']['emissive_raytraced_multiplier'],1)
        for k,v in before['values'].items():self.assertEqual(upgraded['values'][k],v)
        for value in (-1,float('nan'),float('inf'),True):
            bad=copy.deepcopy(upgraded);bad['values']['emissive_raytraced_multiplier']=value
            with self.assertRaises(ValueError):validate(bad)
        upgraded['values']['emissive_raytraced_multiplier']=20
        self.assertEqual(validate(upgraded)['values']['emissive_strength'],7)

    def test_indirect_modes_default_off_and_preserve_old_profile(self):
        p=defaults();expected=dict(gi_method='None',reflection_method='None',lumen_ray_lighting_mode='Hit Lighting')
        self.assertEqual({k:p['values'].get(k) for k in expected},expected)
        for k in expected:p['values'].pop(k)
        before=copy.deepcopy(p);upgraded=validate(p)
        self.assertEqual(p,before)
        for k,v in expected.items():self.assertEqual(upgraded['values'][k],v)
        upgraded['values'].update(gi_method='Lumen',lumen_ray_lighting_mode='Hit Lighting for Reflections')
        with self.assertRaisesRegex(ValueError,'Hit Lighting'):validate(upgraded)
        upgraded['values']['lumen_ray_lighting_mode']='Hit Lighting'
        self.assertEqual(validate(upgraded)['values']['gi_method'],'Lumen')
    def test_emission_defaults_upgrade_without_editing_saved_diffuse_or_lights(self):
        p=defaults();expected=dict(emissive_enabled=True,emissive_strength=1,emissive_tint_r=1,
            emissive_tint_g=1,emissive_tint_b=1,emissive_desaturation=0,emissive_gamma=1,
            emissive_black=0,emissive_white=1,emissive_diffuse_modulation=False)
        self.assertEqual({k:p['values'].get(k) for k in expected},expected)
        for k in expected:p['values'].pop(k)
        p['values']['base_multiplier']=.37;before=copy.deepcopy(p)
        upgraded=validate(p);self.assertEqual(p,before)
        self.assertEqual(upgraded['values']['base_multiplier'],.37)
        for k,v in expected.items():self.assertEqual(upgraded['values'][k],v)
        upgraded['values'].update(emissive_black=.8,emissive_white=.2)
        with self.assertRaises(ValueError):validate(upgraded)
    def test_native_culling_controls_upgrade_without_changing_saved_values(self):
        profile=defaults()
        expected={'raytracing_culling':'3','raytracing_culling_radius':57555412,
                  'raytracing_culling_angle':1,'light0_shadow_distance':76740552,
                  'light1_shadow_distance':76740552,'unbuilt_shadow_radius':383702752}
        for key,value in expected.items():self.assertEqual(profile['values'].get(key),value)
        for key in expected:profile['values'].pop(key)
        before=copy.deepcopy(profile);upgraded=validate(profile)
        self.assertEqual(profile,before)
        for key,value in expected.items():self.assertEqual(upgraded['values'][key],value)
        bad=copy.deepcopy(upgraded);bad['values']['raytracing_culling']='4'
        with self.assertRaises(ValueError):validate(bad)
    def test_native_scale_shadow_bias_defaults_without_rewriting(self):
        old=defaults();old['values'].pop('raytracing_normal_bias');before=copy.deepcopy(old)
        upgraded=validate(old);self.assertEqual(upgraded['values']['raytracing_normal_bias'],.01);self.assertEqual(old,before)
    def test_raytraced_shadow_fields_preserve_existing_profiles(self):
        old=defaults();old['values'].pop('light0_raytraced_shadows');old['values'].pop('light1_raytraced_shadows')
        before=copy.deepcopy(old);profile=validate(old)
        self.assertEqual(old,before)
        for index in range(2):self.assertFalse(profile['values'][f'light{index}_raytraced_shadows'])
    def test_comparison_defaults_upgrade_without_writing_profile(self):
        old=defaults();old['values'].pop('comparison_enabled');old['values'].pop('comparison_separation')
        original=copy.deepcopy(old);upgraded=validate(old)
        self.assertFalse(upgraded['values']['comparison_enabled']);self.assertEqual(upgraded['values']['comparison_separation'],16)
        self.assertEqual(old,original)

    def test_live_channel_identity_and_arguments(self):
        from appearance_profile import live_channel
        self.assertIsNone(live_channel({}))
        name='Local\\SFCUEAppearance-'+'a'*32
        self.assertEqual(live_channel({'SFC_UE_APPEARANCE_LIVE':name}),name)
        for bad in ('global','Local\\Other-'+'a'*32,name+'x'):
            with self.assertRaises(ValueError):live_channel({'SFC_UE_APPEARANCE_LIVE':bad})
        from source_service import SourceService
        from types import SimpleNamespace as NS
        s=SourceService.__new__(SourceService);s.executable=Path('host.exe');s.reader=NS(session='test',source_pid=42);s.publisher=NS(folder=Path('definitions'));s.appearance_snapshot=Path('profile.json');s.environment={'SFC_UE_APPEARANCE_LIVE':name}
        self.assertIn('-SFCAppearanceLive='+name,s.arguments())
    def test_sky_controls_and_legacy_profile_preserve_user_values(self):
        current=defaults()
        self.assertFalse(current['values']['sky_enabled'])
        self.assertEqual(current['values']['sky_intensity'],1)
        legacy=copy.deepcopy(current)
        for key in list(legacy['values']):
            if key.startswith('sky_'):del legacy['values'][key]
        legacy['values']['roughness']=.23
        original=copy.deepcopy(legacy)
        upgraded=validate(legacy)
        self.assertEqual(legacy,original)
        self.assertEqual(upgraded['values']['roughness'],.23)
        self.assertFalse(upgraded['values']['sky_enabled'])
        self.assertEqual(set(upgraded['values']),set(current['values']))
        for value in (-1,float('nan'),True):
            invalid=copy.deepcopy(current);invalid['values']['sky_intensity']=value
            with self.assertRaises(ValueError):validate(invalid)

    def test_native_metadata_keys_match_profile_contract(self):
        import re
        native=ROOT/'src/ue_wrapper/Plugins/SFCBridge/Source/SFCBridgeRuntime/Private'
        fields=(native/'SFCAppearanceFields.inl').read_text()
        keys=set(re.findall(r'TEXT\("([a-z0-9_]+)"\),',fields))
        self.assertEqual(keys,set(defaults()['values']))
        import importlib.util
        spec=importlib.util.spec_from_file_location('appearance_fields_generator',ROOT/'tools/ue_wrapper/generate_appearance_fields.py')
        generator=importlib.util.module_from_spec(spec);spec.loader.exec_module(generator)
        self.assertEqual(fields,generator.render())

    def test_presentation_does_not_invalidate_render_contract(self):
        from appearance_profile import contract_fingerprint,metadata
        schema=metadata();before=contract_fingerprint()
        schema['notes']='Different UI explanation'
        schema['fields'][0]['label']='Different label'
        with patch('appearance_profile.metadata',return_value=schema):self.assertEqual(contract_fingerprint(),before)
        schema['fields'][-1]['default']='Nearest'
        with patch('appearance_profile.metadata',return_value=schema):self.assertNotEqual(contract_fingerprint(),before)

    def test_defaults_and_exact_contract(self):
        p=defaults();self.assertEqual(p['values']['shading'],'Lit');self.assertEqual(validate(p),p)
        legacy=copy.deepcopy(p)
        for key in list(legacy['values']):
            if key.startswith('roughness_map_'):del legacy['values'][key]
        self.assertFalse(validate(legacy)['values']['roughness_map_enabled'])
        p['values'].update(roughness_map_enabled=True,roughness_map_black=.8,roughness_map_white=.2)
        with self.assertRaises(ValueError):validate(p)
        p=defaults()
        for change in ('extra','missing','nan','bool','version','enum','cone'):
            q=copy.deepcopy(p)
            if change=='extra':q['values']['unknown']=1
            if change=='missing':del q['values']['roughness']
            if change=='nan':q['values']['roughness']=float('nan')
            if change=='bool':q['values']['metallic']=True
            if change=='version':q['schema_version']=2
            if change=='enum':q['values']['filter']='Fancy'
            if change=='cone':q['values'].update(light0_type='Spot',light0_inner_cone=80,light0_outer_cone=40)
            with self.subTest(change=change),self.assertRaises(ValueError):validate(q)
    def test_real_roundtrip_snapshot_and_independence(self):
        with tempfile.TemporaryDirectory(prefix='SFC appearance ') as folder:
            p=Path(folder)/'profile.json';first=defaults();save_atomic(p,first)
            out=snapshot_from_environment({'SFC_UE_APPEARANCE_PROFILE':str(p)},Path(folder)/'run')
            first['values']['roughness']=.1;save_atomic(p,first)
            self.assertEqual(load(out)['values']['roughness'],.6)
            bad=copy.deepcopy(first);bad['values']['roughness']=2
            with self.assertRaises(ValueError):save_atomic(p,bad)
            self.assertEqual(load(p),first)
    def test_no_environment_has_no_file_access(self):
        with patch('appearance_profile.load',side_effect=AssertionError):
            self.assertIsNone(snapshot_from_environment({},Path('not-created')))
    def test_malformed_duplicate_and_oversized_file(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'bad.json'
            for text in ('{}','{"schema_version":1,"schema_version":1,"values":{}}',' '*65537):
                p.write_text(text)
                with self.assertRaises(ValueError):load(p)
    def test_profile_arguments_only_when_snapshot_selected(self):
        from source_service import SourceService
        from types import SimpleNamespace as NS
        s=SourceService.__new__(SourceService);s.executable=Path('host.exe');s.reader=NS(session='test',source_pid=42);s.publisher=NS(folder=Path('definitions'))
        self.assertFalse(any(a.startswith('-SFCAppearance=') for a in s.arguments()))
        s.appearance_snapshot=Path('C:/space dir/profile.json')
        self.assertIn('-SFCAppearance=C:\\space dir\\profile.json',s.arguments())
