"""Analyze first retained routes only after terminal collection and byte sealing."""
import hashlib
import json
from pathlib import Path
import metrics
import retrieval
from run import verify_freeze
ROOT = Path(__file__).resolve().parent


def main():
    verify_freeze()
    marker = json.loads((ROOT / 'results/collection-complete.json').read_text())
    assert marker['terminal']
    assert hashlib.sha256((ROOT / 'results/routes.jsonl').read_bytes()).hexdigest() == marker['routes_sha256']
    sealed = json.loads((ROOT / 'results/first-output-manifest.json').read_text())
    for name, sha in sealed['files'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == sha
    questions = json.loads((ROOT / 'data/questions.json').read_text())
    records = [json.loads(line) for line in (ROOT / 'results/routes.jsonl').read_text().splitlines()]
    assert len(records) == len(questions) and len({row['question_id'] for row in records}) == len(questions)
    routes = {row['question_id']: row['routes'] for row in records}
    report = metrics.summarize(questions, routes, retrieval.POLICIES, (1, 3, 5, 10))
    report['scope'] = 'Held-out source groups from public raw AI/ML snapshot; source-bundle recovery, not answer accuracy or official LakeQuest results.'
    with (ROOT / 'results/summary.json').open('x') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    print(json.dumps(report['primary']))


if __name__ == '__main__':
    main()
