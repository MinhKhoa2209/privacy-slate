"""Evaluate the engine that the app serves now and write reports/current/evaluation.json.

  python backend/scripts/evaluate_current.py

The holdout is checked against its locked manifest before scoring. The evaluation page shows this report
only while the engine sources, rules, model and manifest still match.
"""
from _bootstrap import ROOT
from datetime import datetime, timezone
import hashlib
import json
import sys

from backend.app.nlp import engine
from backend.app.services.model_registry import ModelRegistry
from backend.v4_eval import evaluate

DATASETS = [
    {'id': 'en_holdout_v3', 'title': 'Holdout v3', 'labels': ('PERSON', 'EMAIL', 'PHONE'),
     'manifest_path': 'artifacts/v3/holdout_manifest.json', 'independent': False,
     'note': 'Synthetic English documents from NVIDIA Nemotron-PII, kept out of training. This set was scored once for v3 '
             'with the same model, so it is now a regression check.'},
]


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def main():
    registry = ModelRegistry()
    registry.load()
    if not registry.ready:
        print('Model not ready:', registry.failure)
        return 1
    report = {'evaluated_at_utc': datetime.now(timezone.utc).isoformat(),
              'engine': {'rules_version': engine.VERSION, 'source_hashes': engine.source_hashes(),
                         'en_model_version': registry.version},
              'datasets': []}
    for d in DATASETS:
        manifest = json.loads((ROOT / d['manifest_path']).read_text(encoding='utf-8'))
        if sha(manifest['path']) != manifest['sha256_jsonl']:
            print('dataset does not match its locked manifest:', d['id'])
            return 1
        records = [json.loads(line) for line in (ROOT / manifest['path']).read_text(encoding='utf-8').splitlines()]
        modes = {m: evaluate(records, lambda t, m=m: engine.analyze(t, registry.nlp, m), d['labels']) for m in engine.SENSITIVITY}
        report['datasets'].append({**{k: d[k] for k in ('id', 'title', 'independent', 'note', 'manifest_path')},
                                   'labels': list(d['labels']), 'documents': len(records),
                                   'manifest_sha256': sha(d['manifest_path']), 'modes': modes})
        print(d['id'], {m: round(v['micro']['f1'] or 0, 4) for m, v in modes.items()})
    out = ROOT / 'reports/current/evaluation.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('wrote', out.relative_to(ROOT))
    return 0


if __name__ == '__main__':
    sys.exit(main())
