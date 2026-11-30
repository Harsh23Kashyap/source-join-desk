import copy
import unittest
import packet


class PacketTests(unittest.TestCase):
    def setUp(self):
        self.questions = {'q':{'question':'Compare the sources','split':'test','family':'model_hop','bundle_ids':['model:a','model:b']}}
        self.routes = {'q':{policy:[{'id':'model:a','score':1.0,'reason':'bm25'}, {'id':'model:b','score':.5,'reason':'bm25'}] for policy in packet.POLICIES}}
        self.value = packet.canonical('a'*64,self.questions,self.routes,'q','linked_coverage',3,['model:a'],'Check the missing card.')

    def test_partial_personal_packet_is_not_complete_bundle(self):
        self.assertFalse(self.value['audit']['complete_attached_bundle'])
        self.assertEqual(self.value['audit']['attached_source_recall'],.5)
        self.assertEqual(packet.verify(self.value,'a'*64,self.questions,self.routes),self.value)

    def test_changed_evidence_extra_code_and_stale_hash_are_rejected(self):
        for field in ('question','extra_code','study_sha256'):
            value = copy.deepcopy(self.value);value[field]='changed'
            with self.assertRaises(ValueError):packet.verify(value,'a'*64,self.questions,self.routes)

    def test_unknown_duplicate_and_over_budget_sources_are_rejected(self):
        for ids in (['unknown'],['model:a','model:a'],['model:a','model:b']):
            with self.assertRaises(ValueError):packet.canonical('a'*64,self.questions,self.routes,'q','bm25',1,ids,'')


if __name__ == '__main__':unittest.main()
