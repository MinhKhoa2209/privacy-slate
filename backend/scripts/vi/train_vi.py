"""Train the Vietnamese PERSON model from scratch (no pretrained weights, no vectors), on CPU.

  python backend/scripts/vi/train_vi.py [--epochs 12] [--seed 0]

Data: data/vi/{train,dev}.jsonl from generate_training.py. The checkpoint with the best synthetic-dev
F1 is kept. Whether the app uses it is decided on data/eval/vi_dev_v1 (hand-written), never on the test sets.
Writes artifacts/ner-vi/model-best and artifacts/ner-vi/training_manifest.json.
"""
from _bootstrap import ROOT
import argparse
import hashlib
import json
import random
import shutil
import time
from datetime import datetime, timezone

import spacy
from spacy.training import Example
from spacy.util import compounding, minibatch

from backend.artifacts import checkpoint_hash

OUT = ROOT / 'artifacts/ner-vi'


def load(name):
    return [json.loads(line) for line in (ROOT / f'data/vi/{name}.jsonl').read_text(encoding='utf-8').splitlines()]


def examples(nlp, docs):
    out = []
    for d in docs:
        doc = nlp.make_doc(d['text'])
        ents = [(e['start'], e['end'], e['label']) for e in d['entities']]
        spans = [doc.char_span(a, b, label=lab, alignment_mode='strict') for a, b, lab in ents]
        if any(s is None for s in spans):
            continue  # a name glued to punctuation the tokenizer does not split
        out.append(Example.from_dict(doc, {'entities': ents}))
    return out


def score(nlp, docs):
    tp = fp = fn = 0
    for d, doc in zip(docs, nlp.pipe(d['text'] for d in docs)):
        gold = {(e['start'], e['end']) for e in d['entities']}
        pred = {(e.start_char, e.end_char) for e in doc.ents if e.label_ == 'PERSON'}
        tp += len(gold & pred); fp += len(pred - gold); fn += len(gold - pred)
    return 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--epochs', type=int, default=12)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--dropout', type=float, default=0.2)
    args = ap.parse_args()
    random.seed(args.seed)
    spacy.util.fix_random_seed(args.seed)
    nlp = spacy.blank('xx')  # language-neutral tokenizer: splits punctuation, keeps Vietnamese syllables
    nlp.add_pipe('ner').add_label('PERSON')
    train, dev = examples(nlp, load('train')), load('dev')
    optimizer = nlp.initialize(lambda: train)
    best, history, started = -1.0, [], time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / 'tmp-best'
    for epoch in range(1, args.epochs + 1):
        random.shuffle(train)
        losses = {}
        for batch in minibatch(train, size=compounding(8, 64, 1.001)):
            nlp.update(batch, sgd=optimizer, drop=args.dropout, losses=losses)
        f1 = score(nlp, dev)
        history.append({'epoch': epoch, 'loss': round(float(losses.get('ner', 0.0)), 2), 'dev_f1': round(f1, 4)})
        print(history[-1], flush=True)
        if f1 > best:
            best = f1
            shutil.rmtree(tmp, ignore_errors=True)
            nlp.to_disk(tmp)
    final = OUT / 'model-best'
    shutil.rmtree(final, ignore_errors=True)
    tmp.rename(final)
    data_manifest = (ROOT / 'data/vi/manifest.json').read_bytes()
    digest = checkpoint_hash(final)
    manifest = {'initialization': 'from_scratch', 'external_weights': False, 'purpose': 'project_training',
                'model_version': f'ner-vi-{digest[:12]}', 'checkpoint_sha256': digest, 'language': 'vi', 'labels': ['PERSON'],
                'architecture': 'spaCy 3.8 blank "xx": HashEmbedCNN tok2vec (default width 96, depth 4) + transition-based NER; no vectors',
                'seed': args.seed, 'epochs': args.epochs, 'dropout': args.dropout, 'device': 'cpu',
                'synthetic_dev_f1': round(best, 4), 'history': history, 'train_seconds': round(time.time() - started),
                'data_manifest_sha256': hashlib.sha256(data_manifest).hexdigest(),
                'data': json.loads(data_manifest), 'trained_at_utc': datetime.now(timezone.utc).isoformat()}
    (OUT / 'training_manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('saved', manifest['model_version'], 'synthetic dev F1', best)


if __name__ == '__main__':
    main()
