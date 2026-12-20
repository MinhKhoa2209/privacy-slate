"""Unlabelled corpus for self-supervised pretraining and floret vectors (plan P2.1).

Texts from both official Parquet files, excluding every UID (both locale variants) of
validation v3 and holdout v3, deduplicated by normalised text. No labels are read.
  --format jsonl      -> data/pretrain/corpus.jsonl   ({"text": ...}, for `spacy pretrain`)
  --format tokens     -> data/pretrain/corpus.tok.txt (spaCy-tokenised, one doc per line, for floret)
"""
from _bootstrap import ROOT
import argparse
from datetime import datetime, timezone
import hashlib
import json

import pyarrow.parquet as pq

from backend.data_v3 import group_id

OUT = ROOT / 'data/pretrain'


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--format', choices=['jsonl', 'tokens'], default='jsonl')
    args = p.parse_args()
    excluded = set(json.loads((ROOT / 'artifacts/v3/holdout_manifest.json').read_text(encoding='utf-8'))['uids'])
    excluded |= set(json.loads((ROOT / 'artifacts/v3/split_manifest.json').read_text(encoding='utf-8'))
                    ['splits']['validation']['uids'])
    nlp = None
    if args.format == 'tokens':
        import spacy
        nlp = spacy.blank('en')
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / ('corpus.jsonl' if args.format == 'jsonl' else 'corpus.tok.txt')
    seen, stats = set(), {'excluded_validation_or_holdout_uid': 0, 'duplicate_text': 0, 'documents': 0, 'tokens': 0}
    digest = hashlib.sha256()
    with target.open('w', encoding='utf-8', newline='\n') as out:
        for split in ['train', 'test']:
            source = ROOT / f'data/raw/nemotron-pii/data/{split}-00000-of-00001.parquet'
            for batch in pq.ParquetFile(source).iter_batches(batch_size=2000, columns=['uid', 'text']):
                for row in batch.to_pylist():
                    text = row['text']
                    if not isinstance(text, str) or not text.strip():
                        continue
                    if row['uid'] in excluded:
                        stats['excluded_validation_or_holdout_uid'] += 1
                        continue
                    g = group_id(text)
                    if g in seen:
                        stats['duplicate_text'] += 1
                        continue
                    seen.add(g)
                    if nlp is None:
                        line = json.dumps({'text': text}, ensure_ascii=False)
                        stats['tokens'] += len(text.split())
                    else:
                        tokens = [t.text for t in nlp.make_doc(text) if not t.is_space]
                        line = ' '.join(tokens)
                        stats['tokens'] += len(tokens)
                    out.write(line + '\n')
                    digest.update((line + '\n').encode('utf-8'))
                    stats['documents'] += 1
    manifest = {'path': target.relative_to(ROOT).as_posix(), 'format': args.format, 'sha256': digest.hexdigest(),
                'created_at_utc': datetime.now(timezone.utc).isoformat(), **stats,
                'excluded': 'all UIDs of validation v3 and holdout v3 (both locale variants)',
                'labels_used': False}
    (ROOT / 'artifacts/v3').mkdir(parents=True, exist_ok=True)
    name = 'pretrain_corpus_manifest.json' if args.format == 'jsonl' else 'vectors_corpus_manifest.json'
    (ROOT / 'artifacts/v3' / name).write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(manifest, indent=1))


if __name__ == '__main__':
    main()
