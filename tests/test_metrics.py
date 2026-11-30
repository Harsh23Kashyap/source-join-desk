import unittest
from metrics import outcome, paired_interval


class MetricTests(unittest.TestCase):
    def test_missing_bundle_member_is_not_complete(self):
        self.assertEqual(outcome(['a','b'],['a','x']),{'complete':0,'recall':0.5,'precision':0.5})
        self.assertEqual(outcome(['a'],['a','a'])['precision'],1)

    def test_cluster_bootstrap_and_pair_direction(self):
        questions = [{'id':str(i),'group':'shared' if i < 2 else 'other','bundle_ids':['a']} for i in range(3)]
        records = {str(i):{'one':[{'id':'a'}], 'two':[{'id':'x'}]} for i in range(3)}
        result = paired_interval(questions,records,'one','two',1,100)
        self.assertEqual(result['difference_pp'],100)
        self.assertEqual(result['ci95_pp'],[100,100])
        self.assertEqual(result['source_groups'],2)


if __name__ == '__main__':
    unittest.main()
