"""Independently reconstruct source extraction, route decisions and held-out metrics."""
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import zipfile
import numpy as np

ROOT = Path(__file__).resolve().parent


def check_inputs(cards, questions):
    source_cards, source_questions = {}, {}
    adjacency = defaultdict(set)
    with zipfile.ZipFile(ROOT / 'sources/LakeQuest/public_data/public_lake_data.zip') as archive:
        for name in archive.namelist():
            if not name.startswith('raw_lake_snapshot/lakes/aiml/cards/') or not name.endswith('.jsonl'):
                continue
            family = name.split('/')[-1].split('_questions')[0]
            for line in archive.read(name).splitlines():
                if not line.strip():
                    continue
                item = json.loads(line)
                sources = {}
                for kind in ('dataset', 'model'):
                    if kind + '_card' in item:
                        sources[kind + ':' + item[kind + '_id']] = item[kind + '_card']
                if 'cards' in item:
                    prefix = 'model:' if 'model_id' in item else 'dataset:'
                    sources.update({prefix + key: value for key, value in item['cards'].items()})
                for key, text in sources.items():
                    assert key not in source_cards or source_cards[key] == text
                    source_cards[key] = text
                    adjacency[key].update(sources)
                body = json.dumps([family, item['question'], sorted(sources)], separators=(',', ':')).encode()
                qid = hashlib.sha256(body).hexdigest()
                assert qid not in source_questions
                source_questions[qid] = (family, item['question'], sorted(sources))
    assert {row['id']: row['text'] for row in cards} == source_cards
    assert len(questions) == len(source_questions) == 1851
    visited, groups = set(), {}
    for start in sorted(source_cards):
        if start in visited:
            continue
        pending, component = [start], set()
        while pending:
            key = pending.pop()
            if key in component:
                continue
            component.add(key)
            pending.extend(adjacency[key] - component)
        visited.update(component)
        group = hashlib.sha256('\n'.join(sorted(component)).encode()).hexdigest()
        groups.update({key: group for key in component})
    for row in questions:
        assert (row['family'], row['question'], row['bundle_ids']) == source_questions[row['id']]
        assert {groups[key] for key in row['bundle_ids']} == {row['group']}
        assert row['split'] == ('development' if int(row['group'][:8], 16) % 5 == 0 else 'test')


class Reconstructor:
    def __init__(self, cards):
        self.ids = [row['id'] for row in cards]
        self.pos = {key: i for i, key in enumerate(self.ids)}
        self.words = [Counter(re.findall('[a-z0-9]+', (row['id'] + '\n' + row['text']).lower())) for row in cards]
        length = [sum(row.values()) for row in self.words]
        average = sum(length) / len(length)
        posting = defaultdict(list)
        for i, row in enumerate(self.words):
            for token, count in row.items():
                posting[token].append((i, count))
        self.weights = {}
        for token, rows in posting.items():
            factor = math.log(1 + (len(cards) - len(rows) + .5) / (len(rows) + .5))
            self.weights[token] = [(i, factor * count * 2.2 / (count + 1.2 * (.25 + .75 * length[i] / average))) for i, count in rows]
        self.edges = []
        for card in cards:
            linked = set()
            for match in re.finditer(r'https?://huggingface\.co/(datasets/)?([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)', card['text']):
                identity = ('dataset:' if match[1] else 'model:') + match[2].rstrip('.')
                if identity in self.pos and identity != card['id']:
                    linked.add(self.pos[identity])
            self.edges.append(linked)
        self.patterns = [re.compile('(?<![a-z0-9_.-])' + re.escape(key.split(':', 1)[1].lower()) + '(?![a-z0-9_.-])') for key in self.ids]

    def verify(self, question, routes):
        query = question['question']
        terms = set(re.findall('[a-z0-9]+', query.lower()))
        scores = [0.] * len(self.ids)
        for token in sorted(terms):
            for i, weight in self.weights.get(token, []):
                scores[i] += weight
        order = sorted(range(len(scores)), key=lambda i: (-round(scores[i], 10), self.ids[i]))
        explicit = [i for i in order if self.patterns[i].search(query.lower())][:10]
        sets = [set(row) & terms for row in self.words]
        for policy, actual in routes.items():
            assert len(actual) == 10 and len({r['id'] for r in actual}) == 10
            if policy == 'bm25':
                expected, reasons = order[:10], {}
            elif policy == 'entity_first':
                expected = explicit + [i for i in order if i not in explicit][:10 - len(explicit)]
                reasons = {i: 'explicit_identity' for i in explicit}
            else:
                expected = list(explicit)
                reasons = {i: 'explicit_identity' for i in explicit}
                for i in order:
                    if len(expected) >= 2:
                        break
                    if i not in expected:
                        expected.append(i)
                        reasons[i] = 'initial_bm25'
                while len(expected) < 10:
                    links = set().union(*(self.edges[i] for i in expected))
                    candidates = set(order[:100]) | (links if policy == 'linked_coverage' else set())
                    candidates -= set(expected)
                    if not candidates:
                        candidates = set(order) - set(expected)
                    covered = set().union(*(sets[i] for i in expected))
                    def value(i):
                        novelty = len(sets[i] - covered) / max(1, len(terms))
                        repeated = max((len(sets[i] & sets[j]) / max(1, len(sets[i] | sets[j])) for j in expected), default=0)
                        bonus = .15 if policy == 'linked_coverage' and i in links else 0
                        return scores[i] / max(1e-12, scores[order[0]]) + .25 * novelty - .15 * repeated + bonus
                    winner = min(candidates, key=lambda i: (-round(value(i), 12), self.ids[i]))
                    expected.append(winner)
                    reasons[winner] = 'card_link_and_coverage' if policy == 'linked_coverage' and winner in links else 'lexical_coverage'
            assert [self.ids[i] for i in expected] == [r['id'] for r in actual], (question['id'], policy)
            for i, saved in zip(expected, actual):
                assert saved['reason'] == reasons.get(i, 'bm25')
                assert math.isclose(saved['score'], scores[i], abs_tol=1e-10, rel_tol=1e-12)


def main():
    cards = json.loads((ROOT / 'data/cards.json').read_text())
    questions = json.loads((ROOT / 'data/questions.json').read_text())
    check_inputs(cards, questions)
    index = Reconstructor(cards)
    rows = [json.loads(line) for line in (ROOT / 'results/routes.jsonl').read_text().splitlines()]
    assert len(rows) == len(questions) and [r['question_id'] for r in rows] == [q['id'] for q in questions]
    policies = {'bm25', 'entity_first', 'lexical_diversity', 'linked_coverage'}
    by_id = {}
    for i, (question, row) in enumerate(zip(questions, rows)):
        assert set(row['routes']) == policies
        index.verify(question, row['routes'])
        by_id[row['question_id']] = row['routes']
        if (i + 1) % 100 == 0:
            print('checked', i + 1, '/', len(rows), flush=True)
    summary = json.loads((ROOT / 'results/summary.json').read_text())
    test = [q for q in questions if q['split'] == 'test']
    def score(q, policy, budget):
        gold = set(q['bundle_ids'])
        found = {r['id'] for r in by_id[q['id']][policy][:budget]}
        return (int(gold <= found), len(gold & found) / len(gold), len(gold & found) / len(found))
    for table in summary['tables']:
        selected = test if table['family'] == 'all' else [q for q in test if q['family'] == table['family']]
        assert table['questions'] == len(selected)
        values = [score(q, table['policy'], table['budget']) for q in selected]
        for j, key in enumerate(('complete', 'recall', 'precision')):
            assert math.isclose(table[key], sum(v[j] for v in values) / len(values), abs_tol=1e-12)
    primary = [q for q in test if len(q['bundle_ids']) > 1]
    for name, control in [('primary', 'entity_first'), ('strong_diversity_control', 'lexical_diversity')]:
        groups = defaultdict(lambda: [0, 0])
        wins = losses = 0
        for q in primary:
            delta = score(q, 'linked_coverage', 5)[0] - score(q, control, 5)[0]
            groups[q['group']][0] += delta
            groups[q['group']][1] += 1
            wins += delta > 0
            losses += delta < 0
        matrix = np.array([groups[key] for key in sorted(groups)], dtype=float)
        rng = np.random.RandomState(1702)
        picks = rng.randint(0, len(matrix), size=(10000, len(matrix)))
        totals = matrix[picks].sum(axis=1)
        bounds = np.percentile(100 * totals[:, 0] / totals[:, 1], [2.5, 97.5]).tolist()
        value = summary[name]
        assert math.isclose(value['difference_pp'], 100 * matrix[:, 0].sum() / matrix[:, 1].sum(), abs_tol=1e-12)
        assert np.allclose(value['ci95_pp'], bounds, rtol=0, atol=1e-12)
        assert value['questions'] == len(primary) and value['source_groups'] == len(groups)
        value['independent_win_loss_tie'] = [int(wins), int(losses), len(primary) - int(wins) - int(losses)]
    report = {'passed': True, 'questions': len(questions), 'routes': len(rows) * 4,
              'score_tolerance': 'abs1e-10/rel1e-12 for floating accumulation; identities and reasons exact',
              'inputs_reconstructed_from_raw': True, 'all_policy_routes_reconstructed': True,
              'summary_reconstructed': True, 'paired_checks': {k: summary[k] for k in ('primary','strong_diversity_control')}}
    with (ROOT / 'results/validation.json').open('x') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
