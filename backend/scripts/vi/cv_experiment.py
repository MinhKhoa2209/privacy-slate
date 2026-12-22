"""Does a Vietnamese PERSON model trained on hand-written text add anything to the v4.2 rules?

  python backend/scripts/vi/cv_experiment.py [--folds 3] [--epochs 3]

The hand-written sets that are already "seen" (dev sets and the v1/v2 test sets) are split into folds by
document. For each fold a blank spaCy "xx" NER (no pretrained weights, no vectors) is trained on the other
folds (repeated 5 times) plus synthetic text from generate_training.py, and the engine is scored on the
held-out fold with and without the model. The rules were tuned on all folds, so this comparison favours
the rules: the model is only worth shipping if it still helps on held-out folds.
Test v3 is never read. Writes reports/vi/cv_experiment.json.
"""
from _bootstrap import ROOT
import argparse
import hashlib
import json
import random
import time

import spacy
from spacy.training import Example
from spacy.util import minibatch

from backend.app.nlp import engine
from backend.app.nlp.entities import LABELS
from backend.app.services.model_registry import ModelRegistry
from backend.v4_eval import evaluate

POOL = ['vi_dev_v1', 'vi_dev_v2', 'mixed_dev_v1', 'vi_test_v1', 'mixed_test_v1', 'vi_test_v2', 'mixed_test_v2']


def load(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]


def examples(nlp, docs):
    out = []
    for d in docs:
        doc = nlp.make_doc(d['text'])
        ents = [(e['start'], e['end'], 'PERSON') for e in d['entities'] if e['label'] == 'PERSON']
        if any(doc.char_span(a, b, label=lab, alignment_mode='strict') is None for a, b, lab in ents):
            continue
        out.append(Example.from_dict(doc, {'entities': ents}))
    return out


def train(train_docs, epochs, seed):
    random.seed(seed)
    spacy.util.fix_random_seed(seed)
    nlp = spacy.blank('xx')
    ner = nlp.add_pipe('ner')
    ner.add_label('PERSON')
    data = examples(nlp, train_docs)
    optimizer = nlp.initialize(lambda: data)
    for _ in range(epochs):
        random.shuffle(data)
        losses = {}
        for batch in minibatch(data, size=64):
            nlp.update(batch, sgd=optimizer, drop=0.2, losses=losses)
    return nlp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--folds', type=int, default=3)
    ap.add_argument('--epochs', type=int, default=3)
    ap.add_argument('--synthetic', type=int, default=12000)
    ap.add_argument('--seed', type=int, default=0)
    args = ap.parse_args()
    pool = []
    for name in POOL:
        for d in load(ROOT / f'data/eval/{name}.jsonl'):
            d['set'] = name
            pool.append(d)
    synthetic = load(ROOT / 'data/vi/train.jsonl')[:args.synthetic]
    registry = ModelRegistry()
    registry.load()
    fold_of = lambda d: int(hashlib.sha256(d['text'].encode()).hexdigest(), 16) % args.folds
    results = []
    for k in range(args.folds):
        held = [d for d in pool if fold_of(d) == k]
        rest = [d for d in pool if fold_of(d) != k]
        t0 = time.time()
        model = train(synthetic + rest * 5, args.epochs, args.seed)
        seconds = round(time.time() - t0)
        row = {'fold': k, 'held_out_documents': len(held), 'train_seconds': seconds}
        for name, vi in (('rules', None), ('rules_plus_model', model)):
            res = evaluate(held, lambda t, vi=vi: engine.analyze(t, registry.nlp, vi, 'balanced')[0], LABELS, 0)
            row[name] = {'micro_f1': res['micro']['f1'], 'person_f1': res['PERSON']['f1'],
                         'person_fp': res['PERSON']['fp'], 'person_fn': res['PERSON']['fn']}
        print(row, flush=True)
        results.append(row)
    summary = {}
    for name in ('rules', 'rules_plus_model'):
        summary[name] = {key: round(sum(r[name][key] for r in results) / len(results), 4) for key in ('micro_f1', 'person_f1')}
        summary[name].update({key: sum(r[name][key] for r in results) for key in ('person_fp', 'person_fn')})
    out = {'question': 'Does a PERSON model trained on hand-written Vietnamese text add to the v4.2 rules?',
           'protocol': f'{args.folds}-fold cross-validation over the seen hand-written sets ({len(pool)} documents); '
                       f'model = blank spaCy xx NER, {args.epochs} epochs, trained on the other folds x5 + '
                       f'{args.synthetic} synthetic documents; rules were tuned on all folds (bias towards rules); '
                       'test v3 not used',
           'folds': results, 'mean': summary,
           'decision_rule': 'ship only if rules_plus_model improves both mean micro F1 and mean PERSON F1'}
    (ROOT / 'reports/vi').mkdir(parents=True, exist_ok=True)
    (ROOT / 'reports/vi/cv_experiment.json').write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(summary)


if __name__ == '__main__':
    main()
