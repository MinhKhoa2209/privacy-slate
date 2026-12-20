"""Reserve and lock evaluation holdout v3 (plan P0.1).

Run once, before any v3 training or tuning. The cohort is drawn from the official test Parquet,
excluding every document that could have influenced development:
  * any UID or normalised-text group present anywhere in the official train Parquet
    (v3 train/validation/pretraining all come from official train);
  * test v1 and holdout v2 (both have been inspected), by UID and group;
  * near-duplicates (word 5-gram Jaccard >= 0.8) of any of the above, and of documents already
    accepted into this cohort (keeps bootstrap resampling closer to independent);
  * records invalid under configs/v3/label_policy.json, and records whose primary gold spans do
    not align strictly with the spacy.blank('en') tokenizer.

Usage:
  python backend/scripts/v3/reserve_holdout.py            # create + lock (refuses if already locked)
  python backend/scripts/v3/reserve_holdout.py --verify   # rebuild in memory and check against the lock
"""
from _bootstrap import ROOT
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import platform
import sys
import time

from pathlib import Path

import numpy
import pyarrow
import pyarrow.parquet as pq
import spacy

from backend.data_v3 import InvalidRecord, NearDuplicateIndex, POLICY_PATH, group_id, normalize_record_v2

SEED = 'fresh-v3-20261218'
TARGET = 3000
RAW = ROOT / 'data/raw/nemotron-pii/data'
OUTPUT = ROOT / 'data/benchmark/v3/holdout.jsonl'
MANIFEST = ROOT / 'artifacts/v3/holdout_manifest.json'
PREVIOUS_COHORTS = {  # v1/v2 cohorts; the scripts that built them were removed after v3 (see git history before the v3 cleanup)
    'test_v1': ROOT / 'data/benchmark/test.jsonl',
    'holdout_v2': ROOT / 'data/benchmark/holdout-v2.jsonl',
}


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def verify_sources():
    pinned = json.loads((ROOT / 'artifacts/dataset_manifest.json').read_text(encoding='utf-8'))
    expected = {item['path'].replace('\\', '/').split('/')[-1]: item['sha256'] for item in pinned['files']}
    hashes = {}
    for split in ['train', 'test']:
        name = f'{split}-00000-of-00001.parquet'
        path = RAW / name
        if not path.exists():
            raise FileNotFoundError(f'{path} missing; run backend/scripts/fetch_dataset.py first.')
        hashes[name] = sha256_file(path)
        if hashes[name] != expected[name]:
            raise ValueError(f'{name} does not match the pinned SHA-256 in artifacts/dataset_manifest.json.')
    return hashes


def iter_rows(split, columns):
    for batch in pq.ParquetFile(RAW / f'{split}-00000-of-00001.parquet').iter_batches(batch_size=2000, columns=columns):
        yield from batch.to_pylist()


def build():
    started = time.perf_counter()
    source_hashes = verify_sources()
    index = NearDuplicateIndex()

    # 1) Reference set: everything development may touch.
    excluded_uids, excluded_groups = set(), set()
    train_rows = 0
    for row in iter_rows('train', ['uid', 'text']):
        train_rows += 1
        excluded_uids.add(row['uid'])
        if isinstance(row['text'], str):
            excluded_groups.add(group_id(row['text']))
            index.add(row['text'], 'official_train')
    previous = {}
    for name, path in PREVIOUS_COHORTS.items():
        if not path.exists():
            raise FileNotFoundError(f'{path} missing; the v1/v2 cohort builders are only in git history; the locked holdout manifest is authoritative.')
        rows = [json.loads(line) for line in path.open(encoding='utf-8')]
        previous[name] = {'documents': len(rows), 'sha256_jsonl': sha256_file(path)}
        for row in rows:
            excluded_uids.add(row['uid'])
            excluded_groups.add(group_id(row['text']))
            index.add(row['text'], name)
    print(f'reference index: {len(index.sets)} documents ({time.perf_counter()-started:.0f}s)', flush=True)

    # 2) Deterministic eligibility over the whole official test split.
    pool_stats = Counter()
    eligible = []
    for row in iter_rows('test', ['uid', 'text', 'spans', 'domain', 'locale', 'document_type', 'document_format']):
        pool_stats['raw_records'] += 1
        try:
            record = normalize_record_v2(row)
        except InvalidRecord as exc:
            pool_stats[f'excluded_{exc}'] += 1
            continue
        if record['uid'] in excluded_uids:
            pool_stats['excluded_uid_used_elsewhere'] += 1
            continue
        if record['group_id'] in excluded_groups:
            pool_stats['excluded_group_used_elsewhere'] += 1
            continue
        pool_stats['eligible_before_ranked_checks'] += 1
        # Official splits hold two locale variants per UID (same scenario, different text).
        # Order by UID first, then pick variants by their own hash; at most one per UID is kept.
        uid_rank = hashlib.sha256(f'{SEED}:{record["uid"]}'.encode()).hexdigest()
        variant_rank = hashlib.sha256(f'{SEED}:{record["uid"]}:{record["group_id"]}'.encode()).hexdigest()
        eligible.append((uid_rank, record['uid'], variant_rank, record))
    eligible.sort(key=lambda item: item[:3])

    # 3) Ranked scan: strict alignment, near-duplicates, within-cohort duplicates.
    nlp = spacy.blank('en')
    accepted, accepted_groups, accepted_uids, scan = [], set(), set(), Counter()
    for _, _, _, record in eligible:
        if record['uid'] in accepted_uids:
            continue  # sibling variant of an accepted UID; not a quality exclusion
        scan['scanned'] += 1
        if record['group_id'] in accepted_groups:
            scan['excluded_duplicate_group_in_cohort'] += 1
            continue
        doc = nlp.make_doc(record['text'])
        if any(doc.char_span(e['start'], e['end'], alignment_mode='strict') is None for e in record['entities']):
            scan['excluded_strict_alignment'] += 1
            continue
        match = index.best_match(record['text'])
        if match is not None:
            reason = 'within_cohort' if match[1] == 'holdout_v3' else match[1]
            scan[f'excluded_near_duplicate_{reason}'] += 1
            continue
        index.add(record['text'], 'holdout_v3')
        accepted.append(record)
        accepted_groups.add(record['group_id'])
        accepted_uids.add(record['uid'])
        if len(accepted) == TARGET:
            break
    if len(accepted) < TARGET:
        raise ValueError(f'Only {len(accepted)} eligible documents; cannot reserve {TARGET}.')

    payload = ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in accepted).encode('utf-8')
    labels = Counter(e['label'] for r in accepted for e in r['entities'])
    source_labels = Counter(s['label'] for r in accepted for s in r['source_spans'])
    summary = {
        'documents': len(accepted),
        'documents_without_primary_entities': sum(not r['entities'] for r in accepted),
        'primary_entities': dict(sorted(labels.items())),
        'primary_entities_total': sum(labels.values()),
        'fax_spans_mapped_to_phone': source_labels.get('fax_number', 0),
        'source_label_counts': dict(sorted(source_labels.items())),
        'dropped_invalid_non_primary_spans': sum(r['dropped_source_spans'] for r in accepted),
        'by_locale': dict(sorted(Counter(r['locale'] for r in accepted).items())),
        'by_document_format': dict(sorted(Counter(r['document_format'] for r in accepted).items())),
        'domains': len({r['domain'] for r in accepted}),
        'documents_over_api_text_limit_10000': sum(len(r['text']) > 10000 for r in accepted),
    }
    manifest = {
        'name': 'holdout_v3',
        'status': 'locked',
        'purpose': 'final one-time evaluation of v3; never used for selection, tuning, error inspection or pretraining',
        'seed': SEED,
        'target_documents': TARGET,
        'path': OUTPUT.relative_to(ROOT).as_posix(),
        'sha256_jsonl': hashlib.sha256(payload).hexdigest(),
        'bytes_jsonl': len(payload),
        'row_schema': ['uid', 'group_id', 'text', 'entities', 'source_spans', 'dropped_source_spans',
                       'domain', 'locale', 'document_type', 'document_format'],
        'gold': 'entities = primary labels under label_policy v3 (fax_number -> PHONE, adjacent name parts merged); '
                'source gold otherwise unchanged (no title stripping, no cleaning)',
        'label_policy': {'path': POLICY_PATH.relative_to(ROOT).as_posix(), 'sha256': sha256_file(POLICY_PATH)},
        'tokenizer': f"spacy.blank('en') default tokenizer, spaCy {spacy.__version__}, strict alignment of primary spans",
        'source_parquet_sha256': source_hashes,
        'exclusions': {
            'official_train_records': train_rows,
            'previous_cohorts': previous,
            'uid_and_group': 'every UID/group in official train, test v1 and holdout v2 (both locale variants of a used UID)',
            'one_document_per_uid': 'official splits contain two locale variants per UID; the cohort keeps at most one, '
                                    'chosen by sha256(seed:uid:group_id); the other variant is skipped, not counted as excluded',
            'near_duplicate': {**index.params(), 'reference': 'official train + test v1 + holdout v2 + accepted holdout v3'},
        },
        'pool_stats': dict(sorted(pool_stats.items())),
        'ranked_scan_stats': dict(sorted(scan.items())),
        'summary': summary,
        'uids': [r['uid'] for r in accepted],
        'script': {'path': Path(__file__).resolve().relative_to(ROOT).as_posix(),
                   'sha256': sha256_file(Path(__file__).resolve()),
                   'data_v3_sha256': sha256_file(ROOT / 'backend/data_v3.py')},
        'environment': {'python': platform.python_version(), 'platform': platform.platform(),
                        'spacy': spacy.__version__, 'pyarrow': pyarrow.__version__,
                        'numpy': numpy.__version__},
        'elapsed_seconds': round(time.perf_counter() - started, 1),
    }
    return payload, manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--verify', action='store_true', help='Rebuild in memory and compare with the locked manifest.')
    args = parser.parse_args()
    if args.verify:
        if not MANIFEST.exists():
            sys.exit('No locked holdout v3 manifest to verify.')
        locked = json.loads(MANIFEST.read_text(encoding='utf-8'))
        payload, rebuilt = build()
        same = (rebuilt['sha256_jsonl'] == locked['sha256_jsonl'] and rebuilt['uids'] == locked['uids'])
        on_disk = OUTPUT.exists() and sha256_file(OUTPUT) == locked['sha256_jsonl']
        print(json.dumps({'rebuild_matches_lock': same, 'file_on_disk_matches_lock': on_disk}, indent=2))
        if not same:
            sys.exit('Rebuild does NOT match the locked holdout v3.')
        if not OUTPUT.exists():
            OUTPUT.parent.mkdir(parents=True, exist_ok=True)
            OUTPUT.write_bytes(payload)  # restore the ignored data file from pinned sources
            print('Restored', OUTPUT.relative_to(ROOT).as_posix())
        return
    if MANIFEST.exists():
        sys.exit('Holdout v3 is already locked. Use --verify; reserving again would invalidate the protocol.')
    payload, manifest = build()
    manifest['locked_at_utc'] = datetime.now(timezone.utc).isoformat()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(payload)
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_bytes((json.dumps(manifest, indent=2, ensure_ascii=False) + '\n').encode('utf-8'))
    print(json.dumps({k: manifest[k] for k in ['sha256_jsonl', 'pool_stats', 'ranked_scan_stats', 'summary']}, indent=2))
    print('Locked:', MANIFEST.relative_to(ROOT).as_posix())


if __name__ == '__main__':
    main()
