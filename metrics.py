"""Source-bundle retrieval metrics and paired source-group uncertainty."""
from collections import defaultdict
import numpy as np


def outcome(gold, retrieved):
    expected, found = set(gold), set(retrieved)
    return {'complete': int(expected <= found), 'recall': len(expected & found) / len(expected),
            'precision': len(expected & found) / len(found) if found else 0}


def paired_interval(questions, records, first, second, budget, draws=10000):
    groups = defaultdict(lambda: [0, 0])
    for question in questions:
        route = records[question['id']]
        a = outcome(question['bundle_ids'], [r['id'] for r in route[first][:budget]])['complete']
        b = outcome(question['bundle_ids'], [r['id'] for r in route[second][:budget]])['complete']
        groups[question['group']][0] += a - b
        groups[question['group']][1] += 1
    if not groups:
        raise ValueError('No eligible questions')
    values = np.array([groups[key] for key in sorted(groups)], dtype=float)
    random = np.random.RandomState(1702)
    samples = random.randint(0, len(values), size=(draws, len(values)))
    totals = values[samples].sum(axis=1)
    differences = totals[:, 0] / totals[:, 1] * 100
    point = values[:, 0].sum() / values[:, 1].sum() * 100
    return {'difference_pp': float(point), 'ci95_pp': np.percentile(differences, [2.5, 97.5]).tolist(),
            'questions': len(questions), 'source_groups': len(groups), 'bootstrap_draws': draws}


def summarize(questions, records, policies, budgets):
    test = [row for row in questions if row['split'] == 'test']
    primary = [row for row in test if len(row['bundle_ids']) > 1]
    summary = {'primary': paired_interval(primary, records, 'linked_coverage', 'entity_first', 5), 'tables': []}
    summary['primary']['criterion_met'] = bool(summary['primary']['difference_pp'] >= 3 and summary['primary']['ci95_pp'][0] > 0)
    summary['strong_diversity_control'] = paired_interval(primary, records, 'linked_coverage', 'lexical_diversity', 5)
    for family in ['all', *sorted({row['family'] for row in test})]:
        selected = test if family == 'all' else [row for row in test if row['family'] == family]
        for policy in policies:
            for budget in budgets:
                values = [outcome(row['bundle_ids'], [r['id'] for r in records[row['id']][policy][:budget]]) for row in selected]
                summary['tables'].append({'family': family, 'policy': policy, 'budget': budget, 'questions': len(selected),
                                          **{key: float(np.mean([value[key] for value in values])) for key in ('complete', 'recall', 'precision')}})
    return summary
