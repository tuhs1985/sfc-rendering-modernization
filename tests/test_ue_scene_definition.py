"""Fresh UE base definitions preserve source data and publish only once."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/rendering/ue'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/assets'))
from scene_definition import DefinitionPublisher


class DefinitionTests(unittest.TestCase):
    def test_packed_bytes_follow_modified_source_and_share_one_definition(self):
        from hashlib import sha256
        from appearance_profile import defaults
        for value in (34, 78):
            reader,frame,instance=self.fixture()
            image=reader.images['diffuse']
            image.bgra=bytes([value])*len(image.bgra)
            image.decoded_sha256=sha256(image.bgra).hexdigest()
            with tempfile.TemporaryDirectory() as folder:
                publisher=DefinitionPublisher(folder,appearance=defaults(),packed_images=True)
                path=publisher.publish(reader,frame,instance)
                data=json.loads(path.read_text())
                index=data['ue_image_pack']
                raw=(path.parent/(instance['asset']+'.sfcimg')).read_bytes()
                self.assertEqual((index['version'],index['bytes']),(1,len(raw)))
                self.assertFalse(list(path.parent.glob('*.bgra')))
                self.assertFalse(list(path.parent.glob('*.pending')))
                for group in ('images','ue_roughness','ue_emission'):
                    for desc in data.get(group,{}).values():
                        offset=index['offsets'][desc['file']]
                        pixels=raw[offset:offset+4*desc['width']*desc['height']]
                        self.assertEqual(sha256(pixels).hexdigest(),desc['sha256'])
                self.assertTrue(raw.startswith(image.bgra))

    def test_active_original_secondary_is_published_without_diffuse_processing(self):
        from appearance_profile import defaults
        reader,frame,instance=self.fixture()
        asset=reader.assets[instance['asset']]
        asset.groups=((0,0x29,'diffuse','c'*64,'illumination','d'*64,'UNPROVEN_NOT_APPLIED_AS_EMISSION'),)
        original=bytes((0,0,255,255,0,0,0,255))
        reader.images['illumination']=NS(decoded_sha256='f'*64,original_sha256='d'*64,width=1,height=2,bgra=original)
        with tempfile.TemporaryDirectory() as folder:
            p=DefinitionPublisher(folder,appearance=defaults())
            path=p.publish(reader,frame,instance);data=json.loads(path.read_text())
            self.assertEqual(data.get('ue_emission_policy'),'active-secondary-original.v1')
            self.assertEqual(data['groups'][0]['ue_emission_image'],'illumination')
            self.assertEqual(data['groups'][0]['secondary_role_evidence'],'UNPROVEN_NOT_APPLIED_AS_EMISSION')
            image=data['ue_emission']['illumination']
            self.assertEqual((image['width'],image['height']),(1,2))
            self.assertEqual((path.parent/image['file']).read_bytes(),original)
            self.assertEqual((path.parent/data['images']['diffuse']['file']).read_bytes(),reader.images['diffuse'].bgra)

    def test_optional_emission_requires_active_resolved_association_and_lit_profile(self):
        from appearance_profile import defaults
        for case in ('inactive','missing','mismatch','reference','no-profile'):
            reader,frame,instance=self.fixture();asset=reader.assets[instance['asset']]
            asset.groups=((0,9 if case=='inactive' else 0x29,'diffuse','c'*64,'illumination','d'*64,'unproven'),)
            if case!='missing':reader.images['illumination']=NS(decoded_sha256='f'*64,original_sha256=('e' if case=='mismatch' else 'd')*64,width=1,height=1,bgra=b'\xff'*4)
            profile=defaults()
            if case=='reference':profile['values']['shading']='Reference'
            with self.subTest(case=case),tempfile.TemporaryDirectory() as folder:
                path=DefinitionPublisher(folder,appearance=None if case=='no-profile' else profile).publish(reader,frame,instance)
                data=json.loads(path.read_text())
                self.assertNotIn('ue_emission',data)
                self.assertNotIn('ue_emission_image',data['groups'][0])
                self.assertTrue(data['images']['diffuse'])

    def test_same_primary_can_have_distinct_emission_and_shared_image_bytes(self):
        from appearance_profile import defaults
        reader,frame,instance=self.fixture();asset=reader.assets[instance['asset']]
        asset.corners=asset.corners*2;asset.polygons=((0,0),(1,3))
        asset.groups=((0,0x29,'diffuse','c'*64,'diffuse','c'*64,'unproven'),
                      (1,0x29,'diffuse','c'*64,'illumination','d'*64,'unproven'))
        reader.images['illumination']=NS(decoded_sha256='f'*64,original_sha256='d'*64,width=1,height=1,bgra=b'\x7f'*4)
        with tempfile.TemporaryDirectory() as folder:
            path=DefinitionPublisher(folder,appearance=defaults()).publish(reader,frame,instance)
            data=json.loads(path.read_text())
            self.assertEqual([g['ue_emission_image'] for g in data['groups']],['diffuse','illumination'])
            self.assertEqual(data['images']['diffuse'],data['ue_emission']['diffuse'])
            self.assertEqual(len(list(path.parent.glob('*.bgra'))),2)

    def test_generated_roughness_uses_existing_function_and_preserves_original(self):
        from appearance_profile import defaults
        from PIL import Image
        import roughness_maps
        profile=defaults();profile['values']['roughness_map_enabled']=True
        reader,frame,instance=self.fixture()
        original=reader.images['diffuse'].bgra
        with tempfile.TemporaryDirectory() as folder:
            publisher=DefinitionPublisher(folder,appearance=profile)
            with patch.object(roughness_maps,'pixels',wraps=roughness_maps.pixels) as generator:
                path=publisher.publish(reader,frame,instance)
                self.assertEqual(generator.call_count,1)
            data=json.loads(path.read_text());derived=data['ue_roughness']['diffuse']
            expected=roughness_maps.pixels(Image.frombytes('RGBA',(2,2),original,'raw','BGRA'),.6,.5,0,1,False,1).tobytes('raw','BGRA')
            self.assertEqual((path.parent/derived['file']).read_bytes(),expected)
            self.assertEqual(reader.images['diffuse'].bgra,original)
            self.assertEqual((path.parent/data['images']['diffuse']['file']).read_bytes(),original)
            self.assertEqual(data['asset']['content'],'a'*64)

    def test_roughness_disabled_has_no_generation_and_cache_is_profile_frozen(self):
        from appearance_profile import defaults
        from roughness_preparation import RoughnessPreparation
        import roughness_maps
        reader,frame,instance=self.fixture();profile=defaults()
        with tempfile.TemporaryDirectory() as folder,patch.object(roughness_maps,'pixels',side_effect=AssertionError('Disabled generator ran')):
            path=DefinitionPublisher(folder,appearance=profile).publish(reader,frame,instance)
            self.assertNotIn('ue_roughness',json.loads(path.read_text()))
        profile['values']['roughness_map_enabled']=True
        prep=RoughnessPreparation(profile);profile['values']['roughness_map_gamma']=4
        self.assertEqual(prep.values['roughness_map_gamma'],1)
        with patch.object(roughness_maps,'pixels',wraps=roughness_maps.pixels) as generator:
            first=prep.derive(reader.images['diffuse']);second=prep.derive(reader.images['diffuse'])
            self.assertIs(first,second);self.assertEqual(generator.call_count,1)
            equivalent=NS(**vars(reader.images['diffuse']));equivalent.original_sha256='f'*64
            other=prep.derive(equivalent)
            self.assertEqual(other[1],first[1]);self.assertEqual(other[0]['original_sha256'],'f'*64)
            self.assertEqual(generator.call_count,1)

    def test_projection_metadata_is_opt_in_and_binding_local(self):
        from appearance_profile import defaults
        reader,frame,instance=self.fixture()
        profile=defaults()
        with tempfile.TemporaryDirectory() as folder:
            data=json.loads(DefinitionPublisher(folder,appearance=profile).publish(reader,frame,instance).read_text())
            self.assertNotIn('ue_damage_projection',data)
        profile['values']['damage_projection_mode']='Triplanar'
        with tempfile.TemporaryDirectory() as folder:
            p=DefinitionPublisher(folder,appearance=profile)
            data=json.loads(p.publish(reader,frame,instance).read_text())
            self.assertTrue(data['ue_damage_projection']['qualified'])
            self.assertEqual(data['ue_damage_projection']['owner_epoch'],3)
            reader.revisions[8]=('a'*64,4,53,59)
            reader.origins[8]=dict(reader.origins[7])
            other=dict(instance,owner_epoch=4,revision=8);frame['instances'].append(other)
            shared=json.loads(p.publish(reader,frame,other).read_text())
            self.assertIn('asset_reference',shared)
            self.assertNotEqual(shared['ue_damage_projection']['seed'],data['ue_damage_projection']['seed'])
            self.assertEqual(shared['ue_damage_projection']['owner_epoch'],4)

    def fixture(self):
        asset=NS(content='a'*64,model='assets/models/fixture.mod',positions=((1,2,3),(4,5,6),(7,8,9)),
                 corners=((0,(0,0,1),(.1,.2)),(1,(0,0,1),(.3,.4)),(2,(0,0,1),(.5,.6))),
                 polygons=((0,0),),groups=((0,9,'diffuse','c'*64,'illumination','d'*64,'captured secondary association'),))
        image=NS(decoded_sha256='b'*64,original_sha256='c'*64,width=2,height=2,bgra=bytes(range(16)))
        reader=NS(session='session-A',source_pid=42,assets={'a'*64:asset},images={'diffuse':image},
                  revisions={7:('a'*64,3,53,59)},origins={7:dict(packet_sha256='e'*64,fragment=None)})
        identity=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]]
        instance=dict(session=reader.session,owner_epoch=3,revision=7,asset='a'*64,model=identity)
        snapshot=dict(session=reader.session,source_pid=42,frame=11,sequence=13,
                      camera=(identity,identity,(200,30,1720,1020,860,510)),instances=[instance])
        return reader,snapshot,instance

    def test_original_data_and_one_time_atomic_definition(self):
        reader,frame,instance=self.fixture()
        with tempfile.TemporaryDirectory() as folder:
            publisher=DefinitionPublisher(Path(folder))
            path=publisher.publish(reader,frame,instance);data=json.loads(path.read_text())
            self.assertEqual(data['positions'],[list(p) for p in reader.assets['a'*64].positions])
            self.assertEqual(data['corners'][0][2],[.1,.2])
            self.assertEqual(data['groups'][0]['secondary_filename'],'illumination')
            self.assertEqual(data['frames'][0]['source_sequence'],13)
            self.assertEqual(data['source_binding'],dict(pid=42,model=53,source=59))
            self.assertEqual((path.parent/data['images']['diffuse']['file']).read_bytes(),bytes(range(16)))
            with patch.object(Path,'write_bytes',side_effect=AssertionError('Duplicate image write')),patch.object(Path,'write_text',side_effect=AssertionError('Duplicate definition write')):
                self.assertEqual(publisher.publish(reader,frame,instance),path)

    def test_wrong_session_owner_revision_and_asset_are_rejected(self):
        for key,value in (('session','session-B'),('owner_epoch',4),('revision',8),('asset','f'*64)):
            with self.subTest(key=key),tempfile.TemporaryDirectory() as folder:
                reader,frame,instance=self.fixture();instance[key]=value
                with self.assertRaises(ValueError):DefinitionPublisher(Path(folder)).publish(reader,frame,instance)
                self.assertEqual(list(Path(folder).iterdir()),[])

    def test_publisher_cannot_overwrite_a_definition_across_sessions(self):
        reader,frame,instance=self.fixture()
        with tempfile.TemporaryDirectory() as folder:
            publisher=DefinitionPublisher(Path(folder));path=publisher.publish(reader,frame,instance);original=path.read_bytes()
            reader.session=frame['session']=instance['session']='session-B'
            with self.assertRaises(ValueError):publisher.publish(reader,frame,instance)
            self.assertEqual(path.read_bytes(),original)

    def test_recycled_revision_cannot_replace_an_immutable_definition(self):
        reader,frame,instance=self.fixture()
        with tempfile.TemporaryDirectory() as folder:
            publisher=DefinitionPublisher(Path(folder));path=publisher.publish(reader,frame,instance);original=path.read_bytes()
            reader.revisions[7]=('f'*64,3,53,59);instance['asset']='f'*64
            with self.assertRaises(ValueError):publisher.publish(reader,frame,instance)
            self.assertEqual(path.read_bytes(),original)

    def test_shared_asset_publishes_only_owner_metadata_after_first_definition(self):
        reader,frame,instance=self.fixture()
        with tempfile.TemporaryDirectory() as folder:
            publisher=DefinitionPublisher(Path(folder));first=publisher.publish(reader,frame,instance)
            other=dict(instance,owner_epoch=4,revision=8);frame['instances'].append(other)
            reader.revisions[8]=('a'*64,4,61,67);reader.origins[8]=dict(packet_sha256='f'*64,fragment=None)
            second=publisher.publish(reader,frame,other);data=json.loads(second.read_text())
            self.assertEqual(data['asset_reference'],first.name)
            self.assertNotIn('positions',data);self.assertNotIn('images',data)
            self.assertEqual(data['owner_epoch'],4);self.assertEqual(data['source_binding']['source'],67)
            self.assertLess(second.stat().st_size,4096)


if __name__=='__main__':unittest.main()
