"""Ship the run chosen on validation v5 (before holdout v5 is scored).

  python backend/scripts/v5/promote_model.py            # best run from artifacts/v5/experiments/state.json

1. Applies the shipping rules of configs/v5/selection_rule.json: each new label needs validation F1 >= 0.85,
   and PERSON/EMAIL/PHONE may not fall more than 0.005 below the v3 model on the same documents.
2. Copies model-best to artifacts/ner, without secret-like strings (sample API keys of the synthetic
   training text) in its string store; predictions on validation must stay identical.
3. Archives the v3 checkpoint's manifest and writes the served types to configs/rules.json.
"""
from _bootstrap import ROOT
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import re
import shutil
import sys

import spacy
import srsly

import backend.v5.spacy_ext  # noqa: F401
from backend.artifacts import checkpoint_hash
from backend.v5.scoring import counts_for, summarize
from backend.v5.data import LABELS, read_jsonl

SECRET = re.compile(r'^(?:sk|rk|pk)_(?:test|live)_|^AKIA[0-9A-Z]{12}|^gh[pousr]_[A-Za-z0-9]{20,}|^xox[bpas]-'
                    r'|^AIza[0-9A-Za-z_-]{20,}|^-----BEGIN [A-Z ]*PRIVATE KEY')
TARGET = ROOT / 'artifacts/ner'


def load(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def save(path, value):
    (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def predict(path, records):
    nlp = spacy.load(path)
    return [{(e.start_char, e.end_char, e.label_) for e in doc.ents} for doc in nlp.pipe((r['text'] for r in records), batch_size=64)]


def score(records, predictions, labels):
    return summarize(sum((counts_for(r, p, labels) for r, p in zip(records, predictions)), Counter()), labels)


def main():
    spacy.require_cpu()
    rule, state, previous = load('configs/v5/selection_rule.json'), load('artifacts/v5/experiments/state.json'), load('artifacts/ner/training_manifest.json')
    if not state['finished']:
        sys.exit('The experiment runner has not finished.')
    if 'v5' in previous.get('source_run', ''):
        sys.exit('A v5 model is already promoted.')
    run, old = ROOT / state['best_run'], tuple(rule['old_labels'])
    records = read_jsonl(ROOT / 'data/benchmark/v5/validation.jsonl')
    before = score(records, predict(TARGET / 'model-best', records), old)
    predictions = predict(run / 'model-best', records)
    after, every = score(records, predictions, old), score(records, predictions, LABELS)
    drop = before['micro']['f1'] - after['micro']['f1']
    if drop > rule['ship_model_if_old_labels_f1_drop_at_most']:
        sys.exit(f'Old labels fell by {drop:.4f}; keep the v3 model.')
    served = [k for k in LABELS if k in old or every[k]['f1'] >= rule['ship_label_if_validation_f1_at_least']]
    save('artifacts/history/v3/training_manifest.json', previous)
    shutil.rmtree(TARGET / 'model-best')
    shutil.copytree(run / 'model-best', TARGET / 'model-best')
    strings = srsly.read_json(TARGET / 'model-best/vocab/strings.json')
    clean = [s for s in strings if not SECRET.search(s)]
    srsly.write_json(TARGET / 'model-best/vocab/strings.json', clean)
    if predict(TARGET / 'model-best', records) != predictions:
        sys.exit('Predictions changed after cleaning the string store.')
    checksum = checkpoint_hash(TARGET / 'model-best')
    served_scores = score(records, predictions, served)
    save('artifacts/ner/training_manifest.json', {
        'initialization': 'from_scratch', 'external_weights': False, 'purpose': 'project_training',
        'model_version': 'ner-' + checksum[:12], 'checkpoint_sha256': checksum, 'source_run': state['best_run'],
        'spec': state['experiments'][state['best']]['spec'], 'device': 'gpu', 'backend': 'cupy', 'seed': int(run.name.replace('seed', '')),
        'served_labels': served, 'validation': {k: served_scores['micro'][k] for k in ('precision', 'recall', 'f1')},
        'split_manifest_path': 'artifacts/v5/split_manifest.json', 'split_manifest_sha256': sha('artifacts/v5/split_manifest.json'),
        'vectors_manifest_sha256': sha('artifacts/v5/vectors/vectors_manifest.json'),
        'secret_like_strings_removed': len(strings) - len(clean), 'promoted_at_utc': datetime.now(timezone.utc).isoformat()})
    save('reports/v5/validation.json', {
        'dataset': 'validation v5', 'documents': len(records), 'model_version': 'ner-' + checksum[:12], 'served_labels': served,
        'nine_labels': every, 'old_labels': {'v3_model': before, 'v5_model': after}, 'experiments': state})
    rules = load('configs/rules.json')
    rules.update(version='privacy-slate-rules-v5.1', supported_types=served)
    save('configs/rules.json', rules)
    print(json.dumps({'model': 'ner-' + checksum[:12], 'served': served, 'old_labels_f1': [before['micro']['f1'], after['micro']['f1']],
                      'f1': {k: round(every[k]['f1'], 4) for k in LABELS}}, indent=1))


if __name__ == '__main__':
    main()
