"""Build v3 train/validation from the official train Parquet (plan P1.1-P1.6).

* label policy v3 (fax -> PHONE), record validity v3 (rescues records whose only invalid spans
  are non-primary), auxiliary labels (configs/v3/aux_mapping.json), declared train-side cleaning;
* UID-disjoint split: every UID has two locale variants. Validation keeps one variant of 3000 UIDs
  (its sibling is dropped), train keeps both variants of all remaining UIDs;
* nested train subsets (prefixes in UID-rank order) for the learning curve.

Outputs (git-ignored): data/benchmark/v3/{train,validation}.jsonl
Manifest (tracked):   artifacts/v3/split_manifest.json
"""
from _bootstrap import ROOT
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import sys

import pyarrow.parquet as pq
import spacy

from backend.data_v3 import InvalidRecord, normalize_record_v2
from backend.v3.prepare import aux_entities, align, clean_primary

VALIDATION_UIDS = 3000
SUBSETS = [6000, 12000, 25000, 50000]
SEED = 'v3-split-20261218'
OUT = ROOT / 'data/benchmark/v3'
MANIFEST = ROOT / 'artifacts/v3/split_manifest.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rank(*parts):
    return hashlib.sha256(':'.join((SEED,) + parts).encode()).hexdigest()


def main():
    holdout = json.loads((ROOT / 'artifacts/v3/holdout_manifest.json').read_text(encoding='utf-8'))
    pinned = {i['path'].replace('\\', '/').split('/')[-1]: i['sha256']
              for i in json.loads((ROOT / 'artifacts/dataset_manifest.json').read_text(encoding='utf-8'))['files']}
    source = ROOT / 'data/raw/nemotron-pii/data/train-00000-of-00001.parquet'
    if sha(source) != pinned[source.name]:
        sys.exit('Train Parquet does not match the pinned SHA-256.')
    nlp = spacy.blank('en')
    stats, by_uid = Counter(), defaultdict(list)
    columns = ['uid', 'text', 'spans', 'domain', 'locale', 'document_type', 'document_format']
    for batch in pq.ParquetFile(source).iter_batches(batch_size=2000, columns=columns):
        for row in batch.to_pylist():
            stats['raw_records'] += 1
            try:
                record = normalize_record_v2(row)
            except InvalidRecord as exc:
                stats[f'excluded_{exc}'] += 1
                continue
            record['entities'] = clean_primary(record['text'], record['entities'], stats)
            record['aux_entities'] = aux_entities(record, stats)
            if align(nlp, record, stats) is None:
                stats['excluded_primary_misaligned'] += 1
                continue
            stats['dropped_invalid_non_primary_spans'] += record['dropped_source_spans']
            by_uid[record['uid']].append({k: record[k] for k in [
                'uid', 'group_id', 'text', 'entities', 'aux_entities', 'domain', 'locale',
                'document_type', 'document_format']})
    held = set(holdout['uids'])
    if held & set(by_uid):
        sys.exit('Holdout v3 UID found in official train; protocol violated.')
    # Exact-text duplicates across UIDs: keep the first UID in rank order only.
    uids = sorted(by_uid, key=lambda u: rank('uid', u))
    seen_groups, validation, train = set(), [], []
    for uid in uids:
        variants = sorted(by_uid[uid], key=lambda r: rank('variant', uid, r['group_id']))
        variants = [v for v in variants if v['group_id'] not in seen_groups]
        if not variants:
            stats['excluded_duplicate_group'] += 1
            continue
        seen_groups.update(v['group_id'] for v in variants)
        if len(validation) < VALIDATION_UIDS:
            validation.append(variants[0])
            stats['validation_sibling_variants_dropped'] += len(variants) - 1
        else:
            train.extend(variants)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows in [('train', train), ('validation', validation)]:
        payload = ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows).encode('utf-8')
        (OUT / f'{name}.jsonl').write_bytes(payload)

    def describe(rows):
        primary = Counter(e['label'] for r in rows for e in r['entities'])
        aux = Counter(e['label'] for r in rows for e in r['aux_entities'])
        return {'documents': len(rows), 'uids': len({r['uid'] for r in rows}),
                'documents_without_primary_entities': sum(not r['entities'] for r in rows),
                'primary_entities': dict(sorted(primary.items())), 'aux_entities': dict(sorted(aux.items())),
                'by_locale': dict(sorted(Counter(r['locale'] for r in rows).items())),
                'by_document_format': dict(sorted(Counter(r['document_format'] for r in rows).items()))}
    train_uids, val_uids = {r['uid'] for r in train}, {r['uid'] for r in validation}
    assert not train_uids & val_uids and not (train_uids | val_uids) & held
    assert not {r['group_id'] for r in train} & {r['group_id'] for r in validation}
    manifest = {
        'name': 'v3_train_validation', 'created_at_utc': datetime.now(timezone.utc).isoformat(), 'seed': SEED,
        'source': {'parquet': source.name, 'sha256': pinned[source.name]},
        'label_policy_sha256': sha(ROOT / 'configs/v3/label_policy.json'),
        'aux_mapping_sha256': sha(ROOT / 'configs/v3/aux_mapping.json'),
        'holdout_manifest_sha256': sha(ROOT / 'artifacts/v3/holdout_manifest.json'),
        'protocol': {'uid_disjoint': True, 'group_disjoint': True, 'disjoint_from_holdout_v3': True,
                     'validation': f'{VALIDATION_UIDS} UIDs, one hash-chosen variant each; sibling dropped',
                     'train': 'both locale variants of every remaining UID',
                     'cleaning': 'train/validation only: drop EMAIL without @, PHONE < 7 digits, strip leading title from PERSON'},
        'stats': dict(sorted(stats.items())),
        'splits': {'train': {**describe(train), 'sha256_jsonl': sha(OUT / 'train.jsonl')},
                   'validation': {**describe(validation), 'sha256_jsonl': sha(OUT / 'validation.jsonl'),
                                  'uids': [r['uid'] for r in validation]}},
        'train_subsets': {str(n): 'first n documents of train.jsonl (UID-rank order; variants of a UID adjacent)'
                          for n in SUBSETS},
        'script_sha256': sha(ROOT / 'backend/scripts/v3/prepare_data.py'),
        'prepare_module_sha256': sha(ROOT / 'backend/v3/prepare.py'),
    }
    MANIFEST.write_bytes((json.dumps(manifest, indent=2, ensure_ascii=False) + '\n').encode('utf-8'))
    print(json.dumps({k: manifest[k] for k in ['stats']}, indent=1))
    print(json.dumps({k: {x: v[x] for x in v if x not in ('uids',)} for k, v in manifest['splits'].items()}, indent=1))


if __name__ == '__main__':
    main()
