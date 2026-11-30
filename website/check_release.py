"""Verify retained scientific byte seals before assembling a public site."""
import hashlib
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT / 'results/release-evidence-manifest.json').read_text())
for name, sha in manifest['files'].items():
    assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == sha, name
for name in ('validation', 'reproduction'):
    assert json.loads((ROOT / 'experiments/deterministic-v2/results' / (name + '.json')).read_text())['passed']
assert not json.loads((ROOT / 'results/first-validation-failure.json').read_text())['passed']
print('Original failed run and corrected validated run remain byte-sealed; no fresh route execution claimed.')
