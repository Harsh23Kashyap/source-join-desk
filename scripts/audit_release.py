"""Recount exact raw/index identity compatibility through a separate SQL join."""
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import zipfile
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
archive = ROOT / 'sources/LakeQuest/public_data/public_lake_data.zip'
with zipfile.ZipFile(archive) as source:
    table = pq.read_table(io.BytesIO(source.read('lakes/aiml/corpus_objects.parquet')))
    indexed = [(r['object_type'].removesuffix('_card') + ':' + r['object_id'],) for r in table.to_pylist()]
    raw = set()
    for name in source.namelist():
        if not name.startswith('raw_lake_snapshot/lakes/aiml/cards/') or not name.endswith('.jsonl'):
            continue
        for line in source.read(name).splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            for kind in ('dataset', 'model'):
                if kind + '_card' in row:
                    raw.add(kind + ':' + row[kind + '_id'])
            if 'cards' in row:
                kind = 'dataset' if '/dataset_hop_' in name else 'model'
                raw.update(kind + ':' + key for key in row['cards'])
connection = sqlite3.connect(':memory:')
connection.execute('create table indexed(id text primary key)')
connection.execute('create table raw(id text primary key)')
connection.executemany('insert into indexed values(?)', indexed)
connection.executemany('insert into raw values(?)', [(key,) for key in raw])
scalar = lambda sql: connection.execute(sql).fetchone()[0]
report = {'archive_sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
          'declared_identities': scalar('select count(*) from indexed'),
          'raw_identities': scalar('select count(*) from raw'),
          'exact_intersection': scalar('select count(*) from indexed join raw using(id)'),
          'indexed_missing_raw': scalar('select count(*) from indexed left join raw using(id) where raw.id is null'),
          'raw_outside_index': scalar('select count(*) from raw left join indexed using(id) where indexed.id is null'),
          'scope': 'Exact typed identity join only; not semantic evidence coverage or hidden-corpus completeness.'}
assert [report[k] for k in ('declared_identities','raw_identities','exact_intersection','indexed_missing_raw','raw_outside_index')] == [4539,2394,266,4273,2128]
with (ROOT / 'data/release-compatibility-audit.json').open('x') as stream:
    json.dump(report, stream, indent=2); stream.write('\n')
print(json.dumps(report))
