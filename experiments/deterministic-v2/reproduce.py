"""Freshly recompute saved routes without changing first outputs."""
import hashlib
import json
import math
from pathlib import Path
import retrieval
from run import verify_freeze

ROOT = Path(__file__).resolve().parent


def main():
    verify_freeze()
    manifest = json.loads((ROOT / 'results/first-output-manifest.json').read_text())
    for name, sha in manifest['files'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == sha
    cards = json.loads((ROOT / 'data/cards.json').read_text())
    questions = json.loads((ROOT / 'data/questions.json').read_text())
    saved = [json.loads(line) for line in (ROOT / 'results/routes.jsonl').read_text().splitlines()]
    assert len(saved) == len(questions)
    index = retrieval.Index(cards)
    exact_scores = close_scores = 0
    for i, (question, old) in enumerate(zip(questions, saved)):
        assert question['id'] == old['question_id']
        for policy in retrieval.POLICIES:
            fresh = index.rank(question['question'], policy, 10)
            prior = old['routes'][policy]
            assert [(r['id'], r['reason']) for r in fresh] == [(r['id'], r['reason']) for r in prior], (question['id'], policy)
            for a, b in zip(fresh, prior):
                assert math.isclose(a['score'], b['score'], rel_tol=1e-12, abs_tol=1e-10)
                exact_scores += a['score'] == b['score']
                close_scores += 1
        if (i + 1) % 100 == 0:
            print('replayed', i + 1, '/', len(questions), flush=True)
    report = {'passed': True, 'questions': len(questions), 'routes': len(questions) * 4,
              'all_route_identities_and_reasons_exact': True, 'scores_within_tolerance': close_scores,
              'scores_bitwise_equal': exact_scores, 'timing_equality_claimed': False,
              'target_model_calls': 0, 'first_outputs_changed': False}
    with (ROOT / 'results/reproduction.json').open('x') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
