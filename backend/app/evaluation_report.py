"""One source for the evaluation page: the report of the engine that is running now.

reports/current/evaluation.json is written by backend/scripts/evaluate_current.py. It counts as
current only when its rules version, engine source hashes, model versions and dataset manifests
all match what is loaded; otherwise the page says so and hides the headline numbers.
History is kept for one purpose only: v2 vs v3 on the same English holdout (reports/v3).
"""
import hashlib
import json

from .nlp import engine
from .services.model_registry import ROOT

CURRENT = ROOT / 'reports/current/evaluation.json'


def _load(relative):
    path = ROOT / relative
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None


def _sha(relative):
    path = ROOT / relative
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def _training(registry):
    path = getattr(registry, 'path', None)
    manifest = _load(path.parent.relative_to(ROOT) / 'training_manifest.json') if path else None
    if not manifest or manifest.get('model_version') != registry.version:
        return None
    split = _load('artifacts/v3/split_manifest.json') or {}
    run = _load(f"{manifest['source_run']}/result.json") if manifest.get('source_run') else None
    return {'model_version': manifest['model_version'], 'seed': manifest.get('seed'),
            'train_documents': split.get('splits', {}).get('train', {}).get('documents'),
            'validation_documents': split.get('splits', {}).get('validation', {}).get('documents'),
            'validation_f1': (manifest.get('validation') or {}).get('f1'),
            'train_seconds': (run or {}).get('train_seconds'), 'max_steps': (manifest.get('spec') or {}).get('max_steps')}


def _history():
    final = _load('reports/v3/final_report.json')
    if not final:
        return None
    engines = final['holdout']['engines']
    pick = {'hybrid_v2_shipped': 'v2 (bản trước)', 'hybrid_v3': 'v3', 'regex_v2': 'Chỉ regex'}
    paired = final['holdout'].get('paired', {}).get('hybrid_v3_vs_hybrid_v2_shipped', {}).get('f1')
    return {'dataset': 'Holdout tiếng Anh v3 (3.000 văn bản)', 'evaluated_at_utc': final.get('evaluated_at_utc'),
            'rows': [{'name': name, **{k: engines[key].get(k) for k in ('precision', 'recall', 'f1')},
                      'ci95_f1': (engines[key].get('ci95') or {}).get('f1')} for key, name in pick.items() if key in engines],
            'paired_f1': paired,
            'note': 'Giữ lại để so sánh v2 và v3 trên cùng một holdout, chấm một lần trước khi có v4.'}


def _experiments():
    summary = _load('artifacts/v3/experiments/summary.json') or {}
    state = _load('artifacts/v3/experiments/state.json') or {}
    return {'rows': [{'exp': v['exp'], 'variant': v['variant'], 'f1': v['f1_mean'], 'f1_std': v['f1_std'],
                      'seeds': len(v['seeds'])} for v in summary.values()],
            'decisions': [{'component': d['component'], 'kept': d['kept'], 'f1_gain': d['f1_gain']} for d in state.get('decisions', [])]}


def evaluation_payload(registry):
    report = _load('reports/current/evaluation.json')
    checks = {}
    if report:
        e = report['engine']
        checks = {
            'rules_version': e.get('rules_version') == engine.VERSION,
            'engine_sources': e.get('source_hashes') == engine.source_hashes(),
            'en_model': e.get('en_model_version') == registry.version,
            'vi_model': e.get('vi_model_version') == getattr(registry, 'vi_version', None),
            'datasets': all(_sha(d['manifest_path']) == d['manifest_sha256'] for d in report['datasets']),
        }
    status = 'missing' if not report else 'current' if all(checks.values()) and registry.ready else 'stale'
    return {'status': status, 'checks': checks,
            'models': {'en': registry.version, 'vi': getattr(registry, 'vi_version', None), 'rules': engine.VERSION},
            'report': report if status == 'current' else None,
            'stale_report_date': report.get('evaluated_at_utc') if report and status == 'stale' else None,
            'history': _history(), 'training': _training(registry) if registry.ready else None,
            'experiments': _experiments(), 'dataset_manifest': _load('artifacts/dataset_manifest.json'),
            'vi_training': _load('artifacts/ner-vi/training_manifest.json') if getattr(registry, 'vi_version', None) else None}
