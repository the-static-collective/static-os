import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import ark_shards as s

NODE_A={'node_id':'11111111-1111-4111-8111-111111111111','label':'Acer'}
NODE_B={'node_id':'22222222-2222-4222-8222-222222222222','label':'MacBook'}

class ShardTests(unittest.TestCase):
    def test_partition_covers_once_and_is_stable_when_inventory_grows(self):
        sources=[f'github:owner/project-{i}' for i in range(300)]
        for total in (1,2,3,7):
            partitions=[{x for x in sources if s.selected(x,f'{i}/{total}')} for i in range(1,total+1)]
            self.assertEqual(set.union(*partitions),set(sources))
            self.assertEqual(sum(map(len,partitions)),len(sources))
            grown=sources+['github:owner/new-one']
            for i,part in enumerate(partitions,1):
                self.assertEqual(part,{x for x in grown if s.selected(x,f'{i}/{total}')} & set(sources))
    def test_join_and_exchange_independent_peer_receipts(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'a';b=Path(d)/'b';a.mkdir();b.mkdir()
            p=Path(d)/'portable.json'
            source='github:owner/project'
            initial=s.catalog(a,[source]);s.export_passport(a,p)
            s.import_passport(b,p)
            self.assertEqual(initial['mirror_id'],s.manifest(b)['mirror_id'])
            row={'provider':'GitHub','repository':'owner/project','status':'OK','remote_refs':{'refs/heads/main':'a'*40}}
            s.note_results(b,[row],NODE_B);s.export_passport(b,p);s.import_passport(a,p)
            report=s.coverage(a,NODE_A)
            self.assertIn('no local update observation',report)
            self.assertIn('peer reports: MacBook',report)
            self.assertNotIn('last local attempt OK',report)
            s.import_passport(a,p)
            self.assertEqual(len(s.manifest(a)['observations']),1)
            s.note_results(a,[row],NODE_A)
            self.assertIn('last local attempt OK',s.coverage(a,NODE_A))
            local=s.manifest(a);s.import_passport(a,p)
            self.assertEqual(len(s.manifest(a)['observations']),2)
    def test_other_ark_identity_refused(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'a';b=Path(d)/'b';a.mkdir();b.mkdir()
            before=s.manifest(b);p=Path(d)/'passport.json'
            s.export_passport(a,p)
            with self.assertRaisesRegex(ValueError,'Different Ark'): s.import_passport(b,p)
            self.assertEqual(before,s.manifest(b))
    def test_invalid_passport_and_slice_refused(self):
        for spec in ('0/3','4/3','1/0','all','1/100','../'):
            with self.assertRaises(ValueError):s.slice_numbers(spec)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'bad.json';p.write_text(json.dumps({'schema':'bad'}))
            with self.assertRaises(ValueError):s.import_passport(root,p)
            self.assertFalse((root/'.ark'/'passport.json').exists())

if __name__=='__main__':unittest.main()
