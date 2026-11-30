"""Run the frozen source-discovery comparison, retaining every route before analysis."""
import datetime
import hashlib
import json
from pathlib import Path
import platform
import time
import numpy as np
import retrieval

ROOT = Path(__file__).resolve().parent


def verify_freeze():
    value = json.loads((ROOT / 'results/freeze.json').read_text())
    assert platform.python_version() == value['python']
    assert np.__version__ == value['numpy']
    for name, sha in value['files'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == sha, name
    return value


def main():
    freeze = verify_freeze()
    cards = json.loads((ROOT / 'data/cards.json').read_text())
    questions = json.loads((ROOT / 'data/questions.json').read_text())
    target = ROOT / 'results/routes.jsonl'
    if target.exists():
        raise FileExistsError('First routes already exist; do not overwrite or implicitly resume')
    index = retrieval.Index(cards)
    start = time.monotonic()
    with target.open('x') as stream:
        for i, question in enumerate(questions):
            routes = {}
            times = {}
            for policy in retrieval.POLICIES:
                before = time.monotonic()
                routes[policy] = index.rank(question['question'], policy, 10)
                times[policy] = time.monotonic() - before
            record = {'question_id': question['id'], 'routes': routes, 'elapsed_seconds': times}
            stream.write(json.dumps(record, separators=(',', ':')) + '\n')
            stream.flush()
            if (i + 1) % 100 == 0:
                print('saved', i + 1, '/', len(questions), flush=True)
    marker = {'terminal': True, 'questions': len(questions), 'routes': len(questions) * len(retrieval.POLICIES),
              'max_document_budget': 10, 'target_model_calls': 0, 'runtime_seconds': time.monotonic() - start,
              'recorded': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'routes_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
              'freeze_sha256': hashlib.sha256((ROOT / 'results/freeze.json').read_bytes()).hexdigest()}
    with (ROOT / 'results/collection-complete.json').open('x') as stream:
        json.dump(marker, stream, indent=2)
        stream.write('\n')
    print(json.dumps(marker), flush=True)


if __name__ == '__main__':
    main()
