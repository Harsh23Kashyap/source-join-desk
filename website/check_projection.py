"""Check every saved browser case and its bounded source-card attribution."""
import gzip
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import packet

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'website/data'
study_hash, questions, routes, cards = packet.load()
source = {row['id']: row for row in cards}
index = json.loads(gzip.decompress((DATA / 'index.json.gz').read_bytes()))
assert len(index) == len(questions) and {r['id'] for r in index} == set(questions)
comparisons = 0
for qid, question in questions.items():
    value = json.loads(gzip.decompress((DATA / 'cases' / (qid + '.json.gz')).read_bytes()))
    assert value['question'] == question and value['routes'] == routes[qid]
    expected = {r['id'] for pool in routes[qid].values() for r in pool} | set(question['bundle_ids'])
    assert {r['id'] for r in value['cards']} == expected
    assert len(value['cards']) == len(expected)
    for card in value['cards']:
        original = source[card['id']]
        assert card['excerpt'] == ' '.join(original['text'].split()[:24])[:260]
        assert card['snapshot_sha256'] == hashlib.sha256(original['text'].encode()).hexdigest()
        kind, identity = card['id'].split(':', 1)
        assert card['kind'] == kind
        assert card['href'] == 'https://huggingface.co/' + ('datasets/' if kind == 'dataset' else '') + identity
    comparisons += len(value['routes'])
overview = json.loads((DATA / 'overview.json').read_text())
assert overview['study_sha256'] == study_hash
assert overview['summary'] == json.loads((packet.STUDY / 'results/summary.json').read_text())
print(json.dumps({'passed': True, 'questions': len(questions), 'routes': comparisons,
                  'full_upstream_card_text_published': False, 'target_model_calls': 0}))
