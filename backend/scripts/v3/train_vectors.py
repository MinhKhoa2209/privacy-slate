"""Self-trained static word vectors on the v3 unlabelled corpus (plan P2.2).

floret's Python package does not build on every platform, so vectors are trained with gensim
FastText (subword-aware) on data/pretrain/corpus.tok.txt and exported for the top-N words in
word2vec text format, then converted with `spacy init vectors`. No external weights are used.
"""
from _bootstrap import ROOT
import argparse
from datetime import datetime, timezone
import hashlib
import json
import subprocess
import sys
import time

DIM, WINDOW, MIN_COUNT, EPOCHS, SEED, TOP_N = 128, 5, 3, 5, 20261218, 100000


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workers', type=int, default=2)
    args = p.parse_args()
    from gensim.models import FastText
    from gensim.models.word2vec import LineSentence
    corpus = ROOT / 'data/pretrain/corpus.tok.txt'
    out = ROOT / 'artifacts/v3/vectors'
    out.mkdir(parents=True, exist_ok=True)
    started = time.time()
    model = FastText(vector_size=DIM, window=WINDOW, min_count=MIN_COUNT, sg=0, min_n=3, max_n=5,
                     bucket=200000, workers=args.workers, seed=SEED)
    model.build_vocab(corpus_file=str(corpus))
    model.train(corpus_file=str(corpus), total_examples=model.corpus_count, total_words=model.corpus_total_words,
                epochs=EPOCHS)
    words = model.wv.index_to_key[:TOP_N]
    text = out / 'vectors.w2v.txt'
    with text.open('w', encoding='utf-8', newline='\n') as f:
        f.write(f'{len(words)} {DIM}\n')
        for w in words:
            f.write(w + ' ' + ' '.join(f'{x:.5f}' for x in model.wv[w]) + '\n')
    spacy_dir = out / 'spacy'
    subprocess.run([sys.executable, '-m', 'spacy', 'init', 'vectors', 'en', str(text), str(spacy_dir)], check=True)
    manifest = {'tool': 'gensim FastText (cbow, subwords 3-5)', 'dim': DIM, 'window': WINDOW, 'min_count': MIN_COUNT,
                'epochs': EPOCHS, 'seed': SEED, 'rows_exported': len(words), 'vocab_size': len(model.wv.index_to_key),
                'corpus_manifest': 'artifacts/v3/vectors_corpus_manifest.json',
                'initialization': 'self_trained_on_nemotron_corpus', 'external_weights': False,
                'vectors_txt_sha256': hashlib.sha256(text.read_bytes()).hexdigest(),
                'spacy_vectors_path': spacy_dir.relative_to(ROOT).as_posix(),
                'seconds': round(time.time() - started), 'created_at_utc': datetime.now(timezone.utc).isoformat()}
    (out / 'vectors_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    text.unlink()  # spaCy copy is what training uses; the manifest keeps the hash
    print(json.dumps(manifest, indent=1))


if __name__ == '__main__':
    main()
