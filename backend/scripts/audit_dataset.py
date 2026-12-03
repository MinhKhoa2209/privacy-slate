"""Audit every row, map labels, quarantine invalid rows and deduplicate splits."""
from _bootstrap import ROOT
from collections import Counter
import json
from pathlib import Path
import pyarrow.parquet as pq
from backend.data import normalize_record, parse_spans, MAPPING


def main():
    raw = ROOT / 'data/raw/nemotron-pii/data'
    output = ROOT / 'data/processed/nemotron-pii'
    output.mkdir(parents=True, exist_ok=True)
    report = {'mapping': MAPPING, 'observed_source_splits': {}, 'splits': {},
              'source_note': 'Counts below are from Parquet, not the README description.'}
    seen_groups, seen_ids = set(), set()
    quarantine = output / 'quarantine.jsonl'
    with quarantine.open('w', encoding='utf-8') as rejected:
        for split in ['train', 'test']:
            source = raw / f'{split}-00000-of-00001.parquet'
            if not source.exists():
                raise FileNotFoundError('Run fetch_dataset.py first.')
            parquet = pq.ParquetFile(source)
            report['observed_source_splits'][split] = parquet.metadata.num_rows
            stats, labels, canonical = Counter(), Counter(), Counter()
            temp = output / f'{split}.jsonl.part'
            with temp.open('w', encoding='utf-8') as out:
                for batch in parquet.iter_batches(batch_size=1000):
                    for row in batch.to_pylist():
                        stats['raw_records'] += 1
                        try:
                            spans = parse_spans(row['spans'])
                            labels.update(s['label'] for s in spans)
                            item = normalize_record({**row, 'spans': spans})
                        except (ValueError, TypeError, SyntaxError, KeyError) as exc:
                            stats['invalid_records'] += 1
                            reason = str(exc) if isinstance(exc, ValueError) and str(exc).startswith(('source_', 'canonical_', 'missing_', 'spans_')) else 'malformed_annotation'
                            rejected.write(json.dumps({'uid': row.get('uid'), 'split': split, 'reason': reason})+'\n')
                            continue
                        if item['uid'] in seen_ids or item['group_id'] in seen_groups:
                            stats['duplicate_records'] += 1
                            continue
                        seen_ids.add(item['uid']); seen_groups.add(item['group_id'])
                        stats['clean_records'] += 1
                        if not item['entities']:
                            stats['records_without_p0_entities'] += 1
                        canonical.update(s['label'] for s in item['entities'])
                        out.write(json.dumps(item, ensure_ascii=False)+'\n')
            temp.replace(output / f'{split}.jsonl')
            report['splits'][split] = {**dict(stats), 'raw_label_counts': dict(labels), 'canonical_counts': dict(canonical)}
            print(split, dict(stats), 'canonical labels:', dict(canonical), flush=True)
    destination = ROOT / 'artifacts/preprocessing_audit.json'
    destination.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('Saved full audit:', destination, flush=True)


if __name__ == '__main__':
    main()
