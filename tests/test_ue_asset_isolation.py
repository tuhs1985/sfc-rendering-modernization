"""Primary/base preparation and per-asset failure isolation; no SFC/GPU."""
import json
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
for part in ('src/rendering/ue', 'src/runtime', 'src/assets', 'src/transport'):
    sys.path.insert(0, str(ROOT / part))
from source_reader import SourceReader
from scene_definition import DefinitionPublisher


def reader():
    return SourceReader(NS(retain_assets=False, name='Local\\SFCBridge_'+'a'*32,
                           break_models=False, revisions={}), ROOT, 42)


def mesh(owner=7, secondary=99):
    h = [0]*64; h[2]=256; h[4]=owner; h[10]=8; h[12]=9
    return dict(header=h, refs=dict(resources=[dict(id=1, filename='diffuse.bmp')],
        model_filename='model.mod', secondary_role='UNPROVEN'),
        groups=[dict(group=0, flags=0x23, primary=1, secondary=secondary, secondary_name_offset=123)],
        points=[(0.,0.,0.)], corners=[(0,(0.,0.,1.),(0.,0.))]*3,
        polygons=[(0,0)], geometry_sha256='a'*64, packet_sha256='b'*64, memory_bytes=100)


class AssetIsolationTests(unittest.TestCase):
    def test_valid_primary_survives_secondary_evidence_and_evidence_is_published(self):
        r=reader(); data=mesh()
        image=NS(filename='diffuse.bmp',original_sha256='c'*64,decoded_sha256='d'*64,
                 width=1,height=1,bgra=b'\x10\x20\x30\xff')
        with patch.object(r,'_image',return_value=image) as load:
            asset=r._prepare_decoded(data)
        load.assert_called_once_with('diffuse.bmp')
        self.assertEqual(asset.groups[0][2],'diffuse.bmp')
        self.assertIsNone(asset.groups[0][4])
        self.assertEqual(asset.secondary_evidence[0]['resource_id'],99)
        self.assertEqual(asset.secondary_evidence[0]['name_offset'],123)
        r.images['diffuse.bmp']=image; r._install_prepared(1,data,asset)
        instance=dict(session=r.session,owner_epoch=7,revision=1,asset=asset.content,model=[])
        snapshot=dict(session=r.session,source_pid=42,frame=1,sequence=1,
                      camera=([],[],[0,0,1,1]),instances=[instance])
        with tempfile.TemporaryDirectory() as folder:
            path=DefinitionPublisher(Path(folder)).publish(r,snapshot,instance)
            definition=json.loads(path.read_text())
            self.assertEqual(definition['secondary_evidence'],list(asset.secondary_evidence))
            self.assertEqual(definition['groups'][0]['primary']['filename'],'diffuse.bmp')

    def test_consumed_bad_asset_is_acked_once_and_good_transfer_keeps_admitting(self):
        from source_reader import AssetUnavailable
        r=reader(); acks=[]
        transfers={0:(1,1,7,b'bad',b'refs'),1:(1,2,8,b'good',b'refs')}
        r.receiver.channel=NS(asset_transfer=lambda slot:transfers.get(slot),
            acknowledge=lambda slot,generation:(acks.append((slot,generation)),transfers.pop(slot,None)))
        r.source_header=lambda:{}; r.enable_background()
        good=NS(content='e'*64)
        r._prepare_transfer=lambda owner,*args:('identity'+str(owner),mesh(owner),
            AssetUnavailable('Missing primary image') if owner==7 else good)
        installed=[]; r._install_prepared=lambda rev,data,asset:installed.append(rev)
        try:
            end=time.monotonic()+2
            while len(acks)<2 and time.monotonic()<end:r.admit();time.sleep(.001)
            self.assertEqual(installed,[2]); self.assertEqual(sorted(acks),[(0,1),(1,1)])
            self.assertIn(1,r.unavailable_assets); self.assertNotIn(1,r.revisions)
            for _ in range(3):r.admit()
            self.assertEqual(len(acks),2)
        finally:r.close()

    def test_unknown_revision_identity_still_fails_without_ack(self):
        from source_reader import AssetUnavailable
        r=reader();acks=[];r.receiver.revisions[1]='different'
        r.receiver.channel=NS(asset_transfer=lambda slot:(1,1,7,b'bad',b'refs') if slot==0 else None,
                              acknowledge=lambda *args:acks.append(args))
        r.source_header=lambda:{};r.enable_background()
        r._prepare_transfer=lambda *args:('identity',mesh(),AssetUnavailable('Missing primary'))
        try:
            r.admit();end=time.monotonic()+1
            while not next(iter(r.preparation.pending.values())).done() and time.monotonic()<end:time.sleep(.001)
            with self.assertRaisesRegex(ValueError,'Reused asset revision'):r.admit()
            self.assertFalse(acks)
        finally:r.close()

    def test_primary_file_error_becomes_asset_unavailability_not_arbitrary_decoder_failure(self):
        from source_reader import AssetUnavailable
        r=reader()
        with patch('live_scene.decode_mesh',return_value=mesh()), patch.object(r,'_image',side_effect=OSError('missing')):
            _,_,asset=r._prepare_transfer(7,b'packet',b'refs')
        self.assertIsInstance(asset,AssetUnavailable)
        with patch('live_scene.decode_mesh',side_effect=ValueError('Mesh checksum')):
            with self.assertRaisesRegex(ValueError,'Mesh checksum'):r._prepare_transfer(7,b'packet',b'refs')

    def test_optional_file_failure_keeps_known_association_and_primary_is_loaded_first(self):
        r=reader();data=mesh();data['refs']['resources'].append(dict(id=99,filename='missing-secondary.bmp'))
        calls=[]
        def load(name):
            calls.append(name)
            if name!='diffuse.bmp':raise OSError('missing')
            return NS(filename=name,original_sha256='c'*64)
        with patch.object(r,'_image',side_effect=load):asset=r._prepare_decoded(data)
        self.assertEqual(calls,['diffuse.bmp','missing-secondary.bmp'])
        self.assertEqual(asset.groups[0][4],'missing-secondary.bmp')
        self.assertIsNone(asset.groups[0][5])
        self.assertEqual(asset.secondary_evidence[0]['filename'],'missing-secondary.bmp')

    def test_resolved_asset_content_identity_remains_unchanged(self):
        import hashlib
        r=reader();data=mesh(secondary=0)
        with patch.object(r,'_image',return_value=NS(filename='diffuse.bmp',original_sha256='c'*64)):
            asset=r._prepare_decoded(data)
        expected=hashlib.sha256(bytes.fromhex(data['geometry_sha256'])+
                               json.dumps(list(asset.groups),separators=(',',':')).encode()).hexdigest()
        self.assertEqual(asset.content,expected);self.assertFalse(asset.secondary_evidence)

    def test_budget_unavailability_does_not_publish_or_exceed_existing_budget(self):
        import dataclasses
        r=reader();r.asset_budget=dataclasses.replace(r.asset_budget,source_session_bytes=1024**3)
        limit=r.asset_budget.source_session_bytes;r.asset_bytes=limit
        asset=NS(content='e'*64)
        r._admit_prepared(1,mesh(),asset)
        self.assertIn(1,r.unavailable_assets);self.assertFalse(r.revisions)
        self.assertEqual(r.asset_bytes,limit)

    def test_default_source_retention_grows_past_previous_limit(self):
        r=reader();r.asset_bytes=4*1024**3
        r._admit_prepared(1,mesh(),NS(content='e'*64,secondary_evidence=()))
        self.assertIn(1,r.revisions)
        self.assertFalse(r.unavailable_assets)
        self.assertGreater(r.asset_bytes,4*1024**3)

    def test_retired_failed_owner_is_not_revived_or_reported_as_new_admission(self):
        from source_reader import AssetUnavailable
        r=reader();r.retired_epochs[7]=10
        r._admit_prepared(1,mesh(),AssetUnavailable('missing'))
        self.assertFalse(r.unavailable_assets);self.assertFalse(r.revisions)

    def test_unresolved_native_ids_do_not_split_shared_content_or_cross_binding_evidence(self):
        r=reader();first=mesh();second=mesh(owner=8,secondary=100)
        with patch.object(r,'_image',return_value=NS(filename='diffuse.bmp',original_sha256='c'*64)):
            a=r._prepare_decoded(first);b=r._prepare_decoded(second)
        self.assertEqual(a.content,b.content)
        r._install_prepared(1,first,a);r._install_prepared(2,second,b)
        self.assertEqual(len(r.assets),1)
        self.assertEqual(r.origins[1]['secondary_evidence'][0]['resource_id'],99)
        self.assertEqual(r.origins[2]['secondary_evidence'][0]['resource_id'],100)

    def test_native_inactive_secondary_fields_are_not_used_as_texture_references(self):
        r=reader();data=mesh();data['groups'][0]['flags']=3
        with patch.object(r,'_image',return_value=NS(filename='diffuse.bmp',original_sha256='c'*64)) as load:
            asset=r._prepare_decoded(data)
        load.assert_called_once_with('diffuse.bmp')
        self.assertIsNone(asset.groups[0][4])
        self.assertEqual(asset.secondary_evidence[0]['status'],'inactive')
        self.assertEqual(asset.secondary_evidence[0]['resource_id'],99)

    def test_failed_image_cache_does_not_pin_traceback_or_prevent_later_retry(self):
        from background_preparation import ImageCache
        cache=ImageCache()
        with self.assertRaises(OSError):cache.get('image',lambda:(_ for _ in ()).throw(OSError('missing')))
        self.assertNotIn('image',cache.jobs)
        self.assertEqual(cache.get('image',lambda:b'now available'),b'now available')

    def test_unavailable_worker_result_retains_message_without_pixel_buffer_traceback(self):
        from source_reader import AssetUnavailable
        r=reader()
        with patch('live_scene.decode_mesh',return_value=mesh()),patch.object(r,'_image',side_effect=OSError('missing')):
            _,_,failure=r._prepare_transfer(7,b'packet',b'refs')
        self.assertIsInstance(failure,AssetUnavailable)
        self.assertIsNone(failure.__traceback__);self.assertIsNone(failure.__cause__)


if __name__=='__main__':unittest.main()
