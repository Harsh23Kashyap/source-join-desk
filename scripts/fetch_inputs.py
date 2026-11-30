"""Acquire pinned public raw inputs and rebuild ignored prepared files when absent."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
REVISION = 'eee3d39878605261037719044293d8619a3e0b17'
SHA = 'a796ab7b03c83c4c569e2826704862d1207043e2e2e34134a94fbe499fdca4a8'
RELATIVE = Path('sources/LakeQuest/public_data/public_lake_data.zip')
archive = ROOT / RELATIVE
archive.parent.mkdir(parents=True, exist_ok=True)
if not archive.exists():
    request = urllib.request.Request('https://raw.githubusercontent.com/michael0402/LakeQuest/' + REVISION + '/public_data/public_lake_data.zip')
    with urllib.request.urlopen(request, timeout=90) as response:
        body = response.read()
    if hashlib.sha256(body).hexdigest() != SHA:
        raise ValueError('Pinned archive digest mismatch')
    with archive.open('xb') as stream:
        stream.write(body)
if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA:
    raise ValueError('Existing archive differs from pinned input')
for project in (ROOT, ROOT / 'experiments/deterministic-v2'):
    target = project / RELATIVE
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(archive, target)
    expected = json.loads((project / 'results/freeze.json').read_text())['files']
    names = ('data/cards.json', 'data/questions.json', 'data/source-manifest.json', 'data/preflight.json')
    missing = [name for name in names if not (project / name).exists()]
    if missing:
        # Preparation writes exclusively, so retain tracked metadata outside a temporary output copy.
        import tempfile
        import shutil
        with tempfile.TemporaryDirectory(prefix='lakequest-preparation-') as scratch:
            stage = Path(scratch)
            (stage / 'scripts').mkdir(); (stage / 'data').mkdir()
            shutil.copy2(project / 'scripts/prepare.py', stage / 'scripts/prepare.py')
            source = stage / RELATIVE; source.parent.mkdir(parents=True)
            os.link(archive, source)
            subprocess.run([sys.executable, str(stage / 'scripts/prepare.py')], check=True, stdout=subprocess.DEVNULL)
            for name in names:
                body = (stage / name).read_bytes()
                if hashlib.sha256(body).hexdigest() != expected[name]:
                    raise ValueError('Prepared input differs from freeze: ' + name)
                if not (project / name).exists():
                    with (project / name).open('xb') as stream:
                        stream.write(body)
    for name in names:
        if hashlib.sha256((project / name).read_bytes()).hexdigest() != expected[name]:
            raise ValueError('Frozen prepared input changed: ' + name)
print('Pinned raw archive and both prepared cohorts verified; no models or upstream scripts executed.')
