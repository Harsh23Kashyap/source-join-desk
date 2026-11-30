"""Export saved evidence packets or run a new local query against the frozen cards."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
STUDY = ROOT / 'experiments/deterministic-v2'
POLICIES = ('bm25', 'entity_first', 'lexical_diversity', 'linked_coverage')


def load():
    for name in ('validation', 'reproduction'):
        if not json.loads((STUDY / 'results' / (name + '.json')).read_text())['passed']:
            raise ValueError('Study has not passed its evidence checks')
    freeze = json.loads((STUDY / 'results/freeze.json').read_text())
    for name, sha in freeze['files'].items():
        if hashlib.sha256((STUDY / name).read_bytes()).hexdigest() != sha:
            raise ValueError('Frozen input changed: ' + name)
    first = json.loads((STUDY / 'results/first-output-manifest.json').read_text())
    for name, sha in first['files'].items():
        if hashlib.sha256((STUDY / name).read_bytes()).hexdigest() != sha:
            raise ValueError('First output changed: ' + name)
    body = (STUDY / 'results/routes.jsonl').read_bytes()
    routes = {row['question_id']: row['routes'] for row in map(json.loads, body.splitlines())}
    questions = {row['id']: row for row in json.loads((STUDY / 'data/questions.json').read_text())}
    cards = json.loads((STUDY / 'data/cards.json').read_text())
    return hashlib.sha256(body).hexdigest(), questions, routes, cards


def canonical(study_hash, questions, routes, question_id, policy, budget, selected, note):
    if question_id not in questions or policy not in POLICIES or type(budget) is not int or budget not in (1, 3, 5, 10):
        raise ValueError('Unknown saved case, policy or registered budget')
    if not isinstance(note, str) or len(note) > 1600:
        raise ValueError('Keep personal notes within 1,600 characters')
    if not isinstance(selected, list) or any(not isinstance(key, str) for key in selected):
        raise ValueError('Selected source identities must be a list of strings')
    allowed = {row['id'] for pool in routes[question_id].values() for row in pool}
    if len(selected) > budget or len(set(selected)) != len(selected) or not set(selected) <= allowed:
        raise ValueError('Select at most the budget from saved candidate sources, without duplicates')
    question = questions[question_id]
    gold, found = set(question['bundle_ids']), set(selected)
    return {'schema': 'source-join-packet-v1', 'study_sha256': study_hash,
            'question_id': question_id, 'policy': policy, 'budget': budget,
            'question': question['question'], 'split': question['split'], 'family': question['family'],
            'saved_route': routes[question_id][policy][:budget], 'selected_ids': selected,
            'attached_bundle_ids': question['bundle_ids'], 'personal_note': note,
            'audit': {'complete_attached_bundle': gold <= found, 'attached_source_recall': len(gold & found) / len(gold)},
            'scope': 'Personal selection from saved source-discovery candidates. Attached bundle recovery is not answer correctness or verified entailment.'}


def verify(value, study_hash, questions, routes):
    if not isinstance(value, dict):
        raise ValueError('Packet must be an object')
    try:
        expected = canonical(study_hash, questions, routes, value['question_id'], value['policy'], value['budget'], value['selected_ids'], value['personal_note'])
    except (KeyError, TypeError) as error:
        raise ValueError('Missing packet identity') from error
    if value != expected:
        raise ValueError('Packet differs from saved evidence')
    return value


def implementation():
    spec = importlib.util.spec_from_file_location('frozen_source_retrieval', STUDY / 'retrieval.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='command', required=True)
    check = sub.add_parser('check'); check.add_argument('packet', type=Path); check.add_argument('--replay', action='store_true')
    export = sub.add_parser('export'); export.add_argument('question_id'); export.add_argument('output', type=Path)
    export.add_argument('--policy', choices=POLICIES, default='linked_coverage'); export.add_argument('--budget', type=int, choices=(1,3,5,10), default=5)
    query = sub.add_parser('query'); query.add_argument('question'); query.add_argument('--policy', choices=POLICIES, default='linked_coverage'); query.add_argument('--budget',type=int,choices=(1,3,5,10),default=5)
    args = parser.parse_args()
    digest, questions, routes, cards = load()
    if args.command == 'export':
        if args.question_id not in questions:
            raise ValueError('Unknown saved question')
        selected = [row['id'] for row in routes[args.question_id][args.policy][:args.budget]]
        value = canonical(digest, questions, routes, args.question_id, args.policy, args.budget, selected, '')
        with args.output.open('x') as stream:
            json.dump(value, stream, indent=2); stream.write('\n')
        print('Saved checked evidence packet:', args.output)
    elif args.command == 'check':
        if args.packet.stat().st_size > 1024 * 1024:
            raise ValueError('Packet exceeds one MiB')
        value = verify(json.loads(args.packet.read_text()), digest, questions, routes)
        report = {'source_verified': True, 'personal_selection_changes_study': False, 'target_model_calls': 0}
        if args.replay:
            index = implementation().Index(cards)
            fresh = index.rank(value['question'], value['policy'], 10)[:value['budget']]
            report['fresh_route_identities_and_reasons_exact'] = [(r['id'],r['reason']) for r in fresh] == [(r['id'],r['reason']) for r in value['saved_route']]
            if not report['fresh_route_identities_and_reasons_exact']:
                raise ValueError('Fresh route differs')
        print(json.dumps(report, indent=2))
    else:
        if not 1 <= len(args.question) <= 8000:
            raise ValueError('Use a question between one and8,000 characters')
        index = implementation().Index(cards)
        # Use the same ten-step policy path whose prefixes were evaluated.
        route = index.rank(args.question, args.policy, 10)[:args.budget]
        print(json.dumps({'scope': 'New local query; no source-bundle oracle or answer-quality claim.',
                          'question': args.question, 'policy': args.policy, 'sources': route,
                          'target_model_calls': 0}, indent=2))


if __name__ == '__main__':
    main()
