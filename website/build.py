"""Project validated saved routes into bounded, attributed browser records."""
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import re
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import packet

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'website/data'


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    body = (json.dumps(value, ensure_ascii=False, separators=(',', ':')) + '\n').encode()
    path.write_bytes(gzip.compress(body, mtime=0) if path.suffix == '.gz' else body)


def project():
    study_hash, questions, routes, cards = packet.load()
    graph = packet.implementation().Index(cards)
    metadata = {}
    for i, card in enumerate(cards):
        kind, identity = card['id'].split(':', 1)
        prefix = 'https://huggingface.co/' + ('datasets/' if kind == 'dataset' else '')
        metadata[card['id']] = {'id': card['id'], 'kind': kind, 'href': prefix + identity,
                               'excerpt': ' '.join(card['text'].split()[:24])[:260],
                               'snapshot_sha256': hashlib.sha256(card['text'].encode()).hexdigest(),
                               'linked_ids': [graph.ids[j] for j in graph.links[i]]}
    index = []
    for qid, question in questions.items():
        allowed = {row['id'] for pool in routes[qid].values() for row in pool} | set(question['bundle_ids'])
        write(DATA / 'cases' / (qid + '.json.gz'), {'question': question, 'routes': routes[qid],
                                                  'cards': [metadata[key] for key in sorted(allowed)]})
        index.append({key: question[key] for key in ('id', 'question', 'family', 'split', 'group')} |
                     {'source_count': len(question['bundle_ids'])})
    write(DATA / 'index.json.gz', index)
    selection = json.loads((ROOT / 'data/illustration-selection.json').read_text())
    summary = json.loads((packet.STUDY / 'results/summary.json').read_text())
    validation = json.loads((packet.STUDY / 'results/validation.json').read_text())
    write(DATA / 'overview.json', {'study_sha256': study_hash, 'summary': summary,
                                  'paired_checks': validation['paired_checks'], 'illustration': selection,
                                  'opening_id': selection['chosen'], 'questions': len(questions), 'cards': len(cards),
                                  'scope': 'Public raw AI/ML snapshot, local source-connected split; source-bundle recovery only.',
                                  'correction': 'First run failed cross-process numerical tie reproducibility. Corrected before recollection; not an independent confirmatory replication.'})
    print(json.dumps({'questions': len(index), 'routes': len(index) * 4,
                      'browser_data_bytes': sum(p.stat().st_size for p in DATA.rglob('*') if p.is_file())}))


def release():
    target = ROOT / 'dist'
    if target.exists():
        shutil.rmtree(target)
    target.mkdir()
    for name in ('index.html', 'style.css', 'app.js', '404.html', 'favicon.svg'):
        shutil.copy2(ROOT / 'website' / name, target / name)
    for name in ('data', 'fonts'):
        shutil.copytree(ROOT / 'website' / name, target / name)
    page = (target / 'index.html').read_text().replace('<!--EDITOR-->', (ROOT / 'website/editor.html').read_text())
    for asset in ('app.js', 'style.css'):
        version = hashlib.sha256((target / asset).read_bytes()).hexdigest()[:16]
        page = page.replace(asset + '"', asset + '?v=' + version + '"')
    page = re.sub(r'<link[^>]*href="style\.css(?:\?[^"]*)?"[^>]*>', '', page)
    page = page.replace('<style id="ui-page-styles"></style>', '<style id="ui-page-styles">' + (target / 'style.css').read_text() + '</style>')
    (target / 'index.html').write_text(page)
    (target / '.nojekyll').touch()


if __name__ == '__main__':
    project()
    if (ROOT / 'website/index.html').exists():
        release()
