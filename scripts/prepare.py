"""Extract source cards separately from questions and source-bundle annotations."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_SHA = 'a796ab7b03c83c4c569e2826704862d1207043e2e2e34134a94fbe499fdca4a8'


def digest(body):
    return hashlib.sha256(body).hexdigest()


def write(name, value):
    path = ROOT / 'data' / name
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def main():
    path = ROOT / 'sources/LakeQuest/public_data/public_lake_data.zip'
    assert digest(path.read_bytes()) == ARCHIVE_SHA
    cards, questions, sources = {}, [], []
    with zipfile.ZipFile(path) as archive:
        for name in sorted(archive.namelist()):
            if not name.startswith('raw_lake_snapshot/lakes/aiml/cards/') or not name.endswith('.jsonl'):
                continue
            body = archive.read(name)
            family = name.rsplit('/', 1)[-1].split('_questions')[0]
            rows = [json.loads(line) for line in body.splitlines() if line.strip()]
            sources.append({'path': name, 'sha256': digest(body), 'rows': len(rows)})
            for row in rows:
                bundle = {}
                for kind in ('model', 'dataset'):
                    if kind + '_card' in row:
                        bundle[kind + ':' + row[kind + '_id']] = row[kind + '_card']
                if 'cards' in row:
                    kind = 'model' if 'model_id' in row else 'dataset'
                    bundle.update({kind + ':' + key: text for key, text in row['cards'].items()})
                assert bundle and all(isinstance(text, str) and text.strip() for text in bundle.values())
                for identity, text in bundle.items():
                    if identity in cards:
                        assert cards[identity]['text'] == text, identity
                    else:
                        cards[identity] = {'id': identity, 'kind': identity.split(':', 1)[0], 'text': text}
                identity_body = json.dumps([family, row['question'], sorted(bundle)], separators=(',', ':')).encode()
                questions.append({'id': digest(identity_body), 'family': family, 'question': row['question'],
                                  'bundle_ids': sorted(bundle), 'original_qa_id': row.get('qa_id'),
                                  'source_file': name})
    assert len({row['id'] for row in questions}) == len(questions)
    # Every connected source bundle stays within one split, including cross-family reuse.
    parent = {key: key for key in cards}
    def find(key):
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key
    for row in questions:
        first = row['bundle_ids'][0]
        for key in row['bundle_ids'][1:]:
            a, b = sorted((find(first), find(key)))
            parent[b] = a
    groups = {}
    for key in cards:
        groups.setdefault(find(key), []).append(key)
    group_ids = {key: digest('\n'.join(sorted(keys)).encode()) for keys in groups.values() for key in keys}
    for row in questions:
        row['group'] = group_ids[row['bundle_ids'][0]]
        assert len({group_ids[key] for key in row['bundle_ids']}) == 1
        row['split'] = 'development' if int(row['group'][:8], 16) % 5 == 0 else 'test'
    write('cards.json', sorted(cards.values(), key=lambda row: row['id']))
    write('questions.json', sorted(questions, key=lambda row: row['id']))
    write('source-manifest.json', {'repository': 'michael0402/LakeQuest',
          'commit': 'eee3d39878605261037719044293d8619a3e0b17', 'archive_sha256': ARCHIVE_SHA,
          'files': sources, 'scope': 'Public raw AI/ML snapshot; not official validation/test or the paper cohort.'})
    counts = {'questions': len(questions), 'cards': len(cards), 'source_groups': len(groups),
              'split_questions': {split: sum(row['split'] == split for row in questions) for split in ('development', 'test')},
              'multi_card_questions': sum(len(row['bundle_ids']) > 1 for row in questions),
              'largest_component_cards': max(map(len, groups.values())),
              'retrieval_scoring_started': False}
    write('preflight.json', counts)
    print(json.dumps(counts))


if __name__ == '__main__':
    main()
