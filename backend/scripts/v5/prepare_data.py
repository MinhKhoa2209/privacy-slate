"""Lock holdout v5 and build the v5 train/validation files.

  python backend/scripts/v5/prepare_data.py holdout            # once, before any v5 training
  python backend/scripts/v5/prepare_data.py holdout --verify   # rebuild and compare with the lock
  python backend/scripts/v5/prepare_data.py splits             # train.jsonl + validation.jsonl

Holdout v5: 3,000 documents of the official test file, one per UID, disjoint (UID, normalised text and
near-duplicate Jaccard >= 0.8) from the official train file and from every earlier test set or holdout.
Validation v5 keeps the documents of validation v3 that stay valid under the nine-label policy, so the
v3 model can be compared on the same texts; train is every other UID of the official train file.
Data files are git-ignored; manifests in artifacts/v5 are tracked. The `splits` step refuses to write
files that differ from an existing manifest.
"""
from _bootstrap import ROOT
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import sys

import pyarrow.parquet as pq
import spacy

from backend.v5.records import InvalidRecord, NearDuplicateIndex, group_id
from backend.v5.data import POLICY_PATH, clean_and_align, normalize

SEED = 'holdout-v5-20261223'
TARGET = 3000
RAW = ROOT / 'data/raw/nemotron-pii/data'
OUT = ROOT / 'data/benchmark/v5'
ART = ROOT / 'artifacts/v5'
COLUMNS = ['uid', 'text', 'spans', 'domain', 'locale', 'document_type', 'document_format']
SPLIT_SEED = 'v3-split-20261218'  # same document order as v3


def load(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def source(split):
    path = RAW / f'{split}-00000-of-00001.parquet'
    expected = {i['path'].replace('\\', '/').split('/')[-1]: i['sha256'] for i in load('artifacts/dataset_manifest.json')['files']}
    if sha(path) != expected[path.name]:
        sys.exit(f'{path.name} does not match the pinned SHA-256.')
    return path, expected[path.name]


def rows(path, columns):
    for batch in pq.ParquetFile(path).iter_batches(batch_size=2000, columns=columns):
        yield from batch.to_pylist()


def rank(seed, *parts):
    return hashlib.sha256(':'.join((seed,) + parts).encode()).hexdigest()


def dump(records):
    return ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in records).encode('utf-8')


def describe(records):
    return {'documents': len(records), 'uids': len({r['uid'] for r in records}),
            'documents_without_entities': sum(not r['entities'] for r in records),
            'entities': dict(sorted(Counter(e['label'] for r in records for e in r['entities']).items())),
            'contrast': dict(sorted(Counter(e['label'] for r in records for e in r['contrast']).items())),
            'by_locale': dict(sorted(Counter(r['locale'] for r in records).items())),
            'by_document_format': dict(sorted(Counter(r['document_format'] for r in records).items()))}


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode('utf-8'))


def earlier_uids():
    used = {'holdout_v3': set(load('artifacts/v3/holdout_manifest.json')['uids']),
            'holdout_v2': set(load('artifacts/evaluation_manifest.json')['uids'])}
    for name, split in load('artifacts/split_manifest.json')['splits'].items():
        used[f'{name}_v1'] = set(split['uids'])
    return used


def holdout(verify=False):
    manifest_path = ART / 'holdout_manifest.json'
    if manifest_path.exists() and not verify:
        sys.exit('Holdout v5 is already locked. Use --verify.')
    train_path, train_sha = source('train')
    test_path, test_sha = source('test')
    index, uids, groups = NearDuplicateIndex(), set(), set()
    for row in rows(train_path, ['uid', 'text']):
        uids.add(row['uid'])
        if isinstance(row['text'], str):
            groups.add(group_id(row['text']))
            index.add(row['text'], 'official_train')
    used = set().union(*earlier_uids().values())
    pool, stats = [], Counter()
    for row in rows(test_path, COLUMNS):
        stats['raw_records'] += 1
        if row['uid'] in used and isinstance(row['text'], str):  # both locale variants of an earlier evaluation document
            stats['excluded_earlier_evaluation_uid'] += 1
            groups.add(group_id(row['text']))
            index.add(row['text'], 'earlier_evaluation')
            continue
        try:
            record = normalize(row, stats)
        except InvalidRecord as exc:
            stats[f'excluded_{exc}'] += 1
            continue
        if record['uid'] in uids:
            stats['excluded_uid_in_official_train'] += 1
            continue
        pool.append((rank(SEED, record['uid']), rank(SEED, record['uid'], record['group_id']), record))
    stats['eligible'] = len(pool)
    pool.sort(key=lambda item: item[:2])
    nlp, accepted, taken, misaligned = spacy.blank('en'), [], set(), Counter()
    for _, _, record in pool:
        if record['uid'] in taken:
            continue
        if record['group_id'] in groups:
            stats['scan_duplicate_text'] += 1
            continue
        match = index.best_match(record['text'])
        if match:
            stats[f'scan_near_duplicate_{match[1]}'] += 1
            continue
        index.add(record['text'], 'holdout_v5')
        groups.add(record['group_id'])
        taken.add(record['uid'])
        doc = nlp.make_doc(record['text'])
        misaligned.update(e['label'] for e in record['entities'] if doc.char_span(e['start'], e['end'], alignment_mode='strict') is None)
        accepted.append(record)
        if len(accepted) == TARGET:
            break
    assert len(accepted) == TARGET
    payload = dump(accepted)
    digest = hashlib.sha256(payload).hexdigest()
    path = OUT / 'holdout.jsonl'
    if verify:
        same = digest == load('artifacts/v5/holdout_manifest.json')['sha256_jsonl']
        if same and not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
        print('rebuild matches the lock:', same)
        return 0 if same else 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    write_json(manifest_path, {
        'name': 'holdout_v5', 'status': 'locked', 'locked_at_utc': datetime.now(timezone.utc).isoformat(),
        'purpose': 'one scoring of the frozen v5 system; never used for training, vectors, selection or error inspection before that',
        'seed': SEED, 'path': 'data/benchmark/v5/holdout.jsonl', 'sha256_jsonl': digest, 'bytes_jsonl': len(payload),
        'gold': 'nine labels of label policy v5; source gold unchanged; spans the tokenizer cannot represent are kept and count as errors',
        'label_policy_sha256': sha(POLICY_PATH), 'source_parquet_sha256': {'train': train_sha, 'test': test_sha},
        'disjoint_from': ['official train file (UID, text, near-duplicates)', *earlier_uids()],
        'near_duplicate': index.params(), 'pool_stats': dict(sorted(stats.items())),
        'gold_spans_not_representable_by_tokenizer': dict(sorted(misaligned.items())),
        'summary': describe(accepted), 'uids': [r['uid'] for r in accepted]})
    print(json.dumps({'sha256': digest, 'stats': stats, 'misaligned': misaligned, 'summary': describe(accepted)}, indent=1))
    return 0


def splits():
    held = set(load('artifacts/v5/holdout_manifest.json')['uids']) | earlier_uids()['holdout_v3']
    validation_uids = set(load('artifacts/v3/split_manifest.json')['splits']['validation']['uids'])
    path, digest = source('train')
    nlp, stats, by_uid = spacy.blank('en'), Counter(), defaultdict(list)
    for row in rows(path, COLUMNS):
        stats['raw_records'] += 1
        try:
            record = normalize(row, stats)
        except InvalidRecord as exc:
            stats[f'excluded_{exc}'] += 1
            continue
        if not clean_and_align(nlp, record, stats):
            stats['excluded_primary_misaligned'] += 1
            continue
        by_uid[record['uid']].append(record)
    assert not held & set(by_uid)
    train, validation, seen = [], [], set()
    for uid in sorted(by_uid, key=lambda u: rank(SPLIT_SEED, 'uid', u)):
        variants = sorted(by_uid[uid], key=lambda r: rank(SPLIT_SEED, 'variant', uid, r['group_id']))
        variants = [v for v in variants if v['group_id'] not in seen]
        seen.update(v['group_id'] for v in variants)
        if uid in validation_uids:
            validation += variants[:1]
        else:
            train += variants
    assert not {r['group_id'] for r in train} & {r['group_id'] for r in validation}
    OUT.mkdir(parents=True, exist_ok=True)
    result = {}
    for name, records in (('train', train), ('validation', validation)):
        payload = dump(records)
        result[name] = {**describe(records), 'sha256_jsonl': hashlib.sha256(payload).hexdigest()}
        (OUT / f'{name}.jsonl.tmp').write_bytes(payload)
    manifest_path = ART / 'split_manifest.json'
    if manifest_path.exists():
        locked = load('artifacts/v5/split_manifest.json')['splits']
        if any(locked[n]['sha256_jsonl'] != result[n]['sha256_jsonl'] for n in result):
            sys.exit('Rebuilt files differ from artifacts/v5/split_manifest.json.')
    else:
        write_json(manifest_path, {
            'name': 'v5_train_validation', 'created_at_utc': datetime.now(timezone.utc).isoformat(), 'seed': SPLIT_SEED,
            'source_parquet_sha256': digest, 'label_policy_sha256': sha(POLICY_PATH),
            'holdout_manifest_sha256': sha(ART / 'holdout_manifest.json'),
            'protocol': 'UID- and text-disjoint; validation = one variant of each validation-v3 UID that is valid under policy v5',
            'stats': dict(sorted(stats.items())),
            'splits': {**result, 'validation': {**result['validation'], 'uids': [r['uid'] for r in validation]}}})
    for name in result:
        (OUT / f'{name}.jsonl.tmp').replace(OUT / f'{name}.jsonl')
    print(json.dumps({'stats': dict(sorted(stats.items())), **result}, indent=1))
    return 0


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('step', choices=['holdout', 'splits'])
    p.add_argument('--verify', action='store_true')
    a = p.parse_args()
    sys.exit(holdout(a.verify) if a.step == 'holdout' else splits())
