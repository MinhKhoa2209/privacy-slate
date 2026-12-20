"""Remove secret-like strings (e.g. sample API keys from synthetic training text) from the
promoted checkpoint's string store, without changing what the model predicts.

The string store only maps hashes back to text; features are recomputed from input text,
so pruning it cannot change predictions. This script still proves it: predictions of the
sanitized checkpoint must equal those of the frozen checkpoint on validation v3 and holdout v3
(span-for-span; no metric is computed here). Manifests and reports are then re-pointed to the
new checksum, recording the sanitization. Refuses to proceed if any prediction differs.
"""
from _bootstrap import ROOT
from datetime import datetime, timezone
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

import spacy
import srsly

import backend.v3.spacy_ext  # noqa: F401
from backend.artifacts import checkpoint_hash
from backend.v3.prepare import read_jsonl

SECRET = re.compile(r'^(?:sk|rk|pk)_(?:test|live)_|^AKIA[0-9A-Z]{12}|^gh[pousr]_[A-Za-z0-9]{20,}|^xox[bpas]-'
                    r'|^AIza[0-9A-Za-z_-]{20,}|^-----BEGIN [A-Z ]*PRIVATE KEY')
MODEL = ROOT / 'artifacts/ner/model-best'


def predict(path, texts):
    nlp = spacy.load(path)
    return [[(e.start_char, e.end_char, e.label_) for e in doc.ents] for doc in nlp.pipe(texts, batch_size=64)]


def update_json(path, fn):
    data = json.loads(path.read_text(encoding='utf-8'))
    fn(data)
    path.write_text(json.dumps(data, indent=2 if path.name != 'final_report.json' else 1, ensure_ascii=False) + '\n', encoding='utf-8')


def main():
    spacy.require_cpu()
    manifest_path = ROOT / 'artifacts/ner/training_manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    old_sha, old_version = manifest['checkpoint_sha256'], manifest['model_version']
    if checkpoint_hash(MODEL) != old_sha:
        sys.exit('Checkpoint does not match its manifest; refusing to sanitize.')
    strings = srsly.read_json(MODEL / 'vocab/strings.json')
    removed = [s for s in strings if SECRET.search(s)]
    if not removed:
        print('No secret-like strings found; nothing to do.')
        return
    with tempfile.TemporaryDirectory() as tmp:
        frozen = Path(tmp) / 'frozen'
        shutil.copytree(MODEL, frozen)
        srsly.write_json(MODEL / 'vocab/strings.json', [s for s in strings if not SECRET.search(s)])
        holdout_path = ROOT / json.loads((ROOT / 'artifacts/v3/holdout_manifest.json').read_text(encoding='utf-8'))['path']
        checks = {}
        for name, path in [('validation_v3', ROOT / 'data/benchmark/v3/validation.jsonl'), ('holdout_v3', holdout_path)]:
            texts = [r['text'] for r in read_jsonl(path)]
            same = predict(frozen, texts) == predict(MODEL, texts)
            checks[name] = {'documents': len(texts), 'identical_predictions': same}
            if not same:
                shutil.rmtree(MODEL)
                shutil.copytree(frozen, MODEL)
                sys.exit(f'Predictions changed on {name}; checkpoint restored.')
    new_sha = checkpoint_hash(MODEL)
    new_version = 'ner-' + new_sha[:12]
    record = {'sanitized_at_utc': datetime.now(timezone.utc).isoformat(), 'from_checkpoint_sha256': old_sha,
              'from_model_version': old_version, 'removed_strings': len(removed),
              'removed_kind': 'secret-like strings (sample API keys) in vocab/strings.json, from synthetic training text',
              'prediction_equality': checks,
              'note': 'string store only; weights, vectors and predictions unchanged, so holdout metrics are unchanged'}
    manifest.update(checkpoint_sha256=new_sha, model_version=new_version, sanitization=record)
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')

    def fix_freeze(d):
        d.update(model_version=new_version, checkpoint_sha256=new_sha, sanitization=record)
    update_json(ROOT / 'artifacts/v3/freeze_manifest.json', fix_freeze)

    def fix_report(d):
        d['freeze'].update(model_version=new_version, checkpoint_sha256=new_sha)
        d['holdout']['model_version'] = new_version
        d['sanitization'] = record
    update_json(ROOT / 'reports/v3/final_report.json', fix_report)
    update_json(ROOT / 'artifacts/metrics.json', lambda d: d.update(model_version=new_version, checkpoint_sha256=new_sha))
    for path in [ROOT / 'artifacts/error_examples.json', ROOT / 'reports/v3/holdout_error_examples.json', ROOT / 'reports/v3/latency.json']:
        update_json(path, lambda d: d.update(model_version=new_version))
    for path in [ROOT / 'docs/README.md']:
        path.write_text(path.read_text(encoding='utf-8').replace(old_version, new_version), encoding='utf-8')
    print(json.dumps({'old': old_version, 'new': new_version, 'removed': len(removed), 'checks': checks}, indent=1))


if __name__ == '__main__':
    main()
