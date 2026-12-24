"""Self-trained FastText vectors for v5 (same settings as v3, new corpus).

The corpus is the unlabelled text of both official files without any UID of validation v5, holdout v5
or holdout v3, so no evaluation text ever reaches the vectors. No external weights are used.
"""
from _bootstrap import ROOT
from datetime import datetime, timezone
import hashlib
import json
import subprocess
import sys
import time

DIM, WINDOW, MIN_COUNT, EPOCHS, SEED, TOP_N = 128, 5, 3, 5, 20261218, 100000


def uids(path, *keys):
    value = json.loads((ROOT / path).read_text(encoding='utf-8'))
    for key in keys:
        value = value[key]
    return set(value['uids'])


def build_corpus(target):
    import pyarrow.parquet as pq
    import spacy
    from backend.v5.records import group_id
    excluded = (uids('artifacts/v5/holdout_manifest.json') | uids('artifacts/v3/holdout_manifest.json')
                | uids('artifacts/v5/split_manifest.json', 'splits', 'validation')
                | uids('artifacts/v3/split_manifest.json', 'splits', 'validation'))
    nlp, seen, digest = spacy.blank('en'), set(), hashlib.sha256()
    stats = {'documents': 0, 'tokens': 0, 'duplicate_text': 0, 'excluded_evaluation_documents': 0}
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('w', encoding='utf-8', newline='\n') as out:
        for split in ('train', 'test'):
            source = ROOT / f'data/raw/nemotron-pii/data/{split}-00000-of-00001.parquet'
            for batch in pq.ParquetFile(source).iter_batches(batch_size=2000, columns=['uid', 'text']):
                for row in batch.to_pylist():
                    if not isinstance(row['text'], str) or not row['text'].strip():
                        continue
                    if row['uid'] in excluded:
                        stats['excluded_evaluation_documents'] += 1
                        continue
                    group = group_id(row['text'])
                    if group in seen:
                        stats['duplicate_text'] += 1
                        continue
                    seen.add(group)
                    tokens = [t.text for t in nlp.make_doc(row['text']) if not t.is_space]
                    line = ' '.join(tokens) + '\n'
                    out.write(line)
                    digest.update(line.encode('utf-8'))
                    stats['documents'] += 1
                    stats['tokens'] += len(tokens)
    return {**stats, 'sha256': digest.hexdigest(), 'labels_used': False,
            'excluded': 'every UID of holdout v5, holdout v3, validation v5 and validation v3'}


def main(workers=2):
    out = ROOT / 'artifacts/v5/vectors'
    if (out / 'vectors_manifest.json').exists() and (out / 'spacy').exists():
        print('vectors already trained')
        return
    from gensim.models import FastText
    out.mkdir(parents=True, exist_ok=True)
    corpus = ROOT / 'data/pretrain/corpus_v5.tok.txt'
    started = time.time()
    stats = build_corpus(corpus)
    print(json.dumps(stats), flush=True)
    model = FastText(vector_size=DIM, window=WINDOW, min_count=MIN_COUNT, sg=0, min_n=3, max_n=5,
                     bucket=200000, workers=workers, seed=SEED)
    model.build_vocab(corpus_file=str(corpus))
    model.train(corpus_file=str(corpus), total_examples=model.corpus_count, total_words=model.corpus_total_words, epochs=EPOCHS)
    words = model.wv.index_to_key[:TOP_N]
    text = out / 'vectors.w2v.txt'
    with text.open('w', encoding='utf-8', newline='\n') as f:
        f.write(f'{len(words)} {DIM}\n')
        for w in words:
            f.write(w + ' ' + ' '.join(f'{x:.5f}' for x in model.wv[w]) + '\n')
    subprocess.run([sys.executable, '-m', 'spacy', 'init', 'vectors', 'en', str(text), str(out / 'spacy')], check=True)
    manifest = {'tool': 'gensim FastText (cbow, subwords 3-5)', 'dim': DIM, 'window': WINDOW, 'min_count': MIN_COUNT,
                'epochs': EPOCHS, 'seed': SEED, 'workers': workers, 'rows_exported': len(words),
                'vocab_size': len(model.wv.index_to_key), 'corpus': stats,
                'initialization': 'self_trained_on_nemotron_corpus', 'external_weights': False,
                'vectors_txt_sha256': hashlib.sha256(text.read_bytes()).hexdigest(),
                'seconds': round(time.time() - started), 'created_at_utc': datetime.now(timezone.utc).isoformat()}
    (out / 'vectors_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    text.unlink()
    corpus.unlink()
    print(json.dumps(manifest, indent=1))


if __name__ == '__main__':
    main()
