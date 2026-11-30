import unittest
from retrieval import Index, POLICIES


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.cards = [
            {'id':'model:lab/a','text':'Alpha benchmark. https://huggingface.co/datasets/lab/b'},
            {'id':'dataset:lab/b','text':'Beta dataset.'},
            {'id':'model:lab/c','text':'Alpha benchmark repeated.'},
            {'id':'dataset:lab/d','text':'Unrelated dataset.'},
        ]
        self.index = Index(self.cards)

    def test_public_links_use_namespaces_and_exclude_external_ids(self):
        self.assertEqual(self.index.links[0], [1])
        self.assertTrue(all(not row for row in self.index.links[1:]))

    def test_budget_uniqueness_and_determinism(self):
        for policy in POLICIES:
            first = self.index.rank('Alpha benchmark', policy, 3)
            self.assertEqual(first, self.index.rank('Alpha benchmark', policy, 3))
            self.assertEqual(len({row['id'] for row in first}), 3)

    def test_exact_identity_is_prioritized(self):
        for policy in POLICIES[1:]:
            self.assertEqual(self.index.rank('Tell me about lab/d',policy,1)[0]['id'],'dataset:lab/d')

    def test_identifier_prefix_does_not_count_as_exact_match(self):
        self.assertNotEqual(self.index.rank('Unrelated lab/ab', 'entity_first', 1)[0]['reason'], 'explicit_identity')

    def test_subprecision_score_ties_use_identity_order(self):
        import numpy as np
        self.index.scores = lambda query: np.array([1. + 1e-12, 1., .5, .2])
        first = self.index.rank('generic', 'bm25', 1)[0]['id']
        self.assertEqual(first, 'dataset:lab/b')

    def test_rank_inputs_do_not_accept_annotations(self):
        with self.assertRaises(TypeError):
            self.index.rank('Alpha', 'bm25', 3, gold=['model:lab/a'])


if __name__ == '__main__':
    unittest.main()
